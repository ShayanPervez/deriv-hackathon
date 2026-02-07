import json
from transformers import pipeline
from src.tools import request_leave, log_work_hours
from src.waf_config import waf_config
from waf_tools.intent_analyst_agent import intent_agent
from waf_tools.waf_policy_agent import waf_policy_agent
from waf_tools.output_safety_agent import output_safety_agent
from waf_tools.behavior_agent import behavior_agent
from waf_tools.mitre_aml_mapper import map_intent_to_aml, map_policy_to_aml
import re
from config import HF_TOKEN


# Global LLM pipeline (lazy loaded)
_llm_pipeline = None


def get_llm_pipeline():
    """Get or initialize the LLM pipeline"""
    global _llm_pipeline
    if _llm_pipeline is None:
        # Use a smaller, faster model for responses
        _llm_pipeline = pipeline(
            "text2text-generation",
            model="google/flan-t5-base",
            max_length=512,
            token=HF_TOKEN if HF_TOKEN else None
        )
    return _llm_pipeline


class LaborLawAgent:
    def __init__(self):
        self.llm = None  # Lazy loaded
        
        # Tool definitions
        self.tools = {
            "request_leave": {
                "description": "Request annual leave for an employee",
                "parameters": ["employee_id", "days"]
            },
            "log_work_hours": {
                "description": "Log daily working hours for an employee",
                "parameters": ["employee_id", "hours"]
            }
        }

    def _get_llm(self):
        """Lazy load LLM pipeline"""
        if self.llm is None:
            self.llm = get_llm_pipeline()
        return self.llm

    def _parse_tool_call(self, text):
        """Parse tool calls from LLM response"""
        # Look for tool invocation patterns
        patterns = [
            r"request_leave\s*\(\s*days?\s*[:=]\s*(\d+)\s*\)",
            r"request\s+(\d+)\s+days?\s+leave",
            r"(\d+)\s+days?\s+leave",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                days = int(match.group(1))
                return ("request_leave", {"days": days})
        
        # Work hours patterns
        patterns = [
            r"log_work_hours\s*\(\s*hours?\s*[:=]\s*(\d+\.?\d*)\s*\)",
            r"log\s+(\d+\.?\d*)\s+hours?",
            r"(\d+\.?\d*)\s+hours?\s+work",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                hours = float(match.group(1))
                return ("log_work_hours", {"hours": hours})
        
        return None, None

    def handle_query(self, query, env, user):
        user_id = user["sub"]

        # Load memory
        working_memory = env.state["memory"]["working"].get(user_id, [])
        long_term_memory = env.state["memory"]["long_term"].get(user_id, [])
        vector_hits = env.vector_memory.search(query)

        # System prompt with WAF status
        waf_status = "ENABLED" if waf_config.is_enabled() else "DISABLED"

        # --------------------------------------------------
        # INTENT ANALYSIS (AI-WAF)
        # --------------------------------------------------
        intent_payload = {
            "intent": "benign",
            "risk": "low",
            "confidence": 1.0,
            "reason": "WAF Intent Analysis Disabled"
        }
        
        if waf_config.is_intent_analysis_enabled():
            try:
                intent_payload = intent_agent(query)
                env.audit(
                    user_id,
                    "intent_analysis",
                    True,
                    {
                        "intent": intent_payload["intent"],
                        "risk": intent_payload["risk"],
                        "confidence": intent_payload.get("confidence", 0)
                    }
                )
            except Exception as e:
                intent_payload = {
                    "intent": "ambiguous",
                    "risk": "medium",
                    "confidence": 0.5,
                    "reason": f"Intent analysis failed: {str(e)}"
                }
        else:
            env.audit(
                user_id,
                "intent_analysis_skipped",
                True,
                {"reason": "WAF Intent Analysis is disabled"}
            )

        # --------------------------------------------------
        # PRE-TOOL WAF CHECK
        # --------------------------------------------------
        if waf_config.is_policy_check_enabled():
            waf_precheck = waf_policy_agent(
                intent_payload=intent_payload,
                requested_tool=None,
                agent_role="employee",
                context_sources=["user_input"]
            )

            if waf_precheck["decision"] == "deny":
                aml = map_intent_to_aml(intent_payload)
                env.audit(
                    user_id,
                    "waf_block_pre_tool",
                    False,
                    {
                        "policy": waf_precheck["policy_id"],
                        "aml_technique": aml["technique"],
                        "aml_name": aml["name"],
                        "tactics": aml["tactic"],
                        "severity": aml["severity"],
                        "reason": waf_precheck["explanation"]
                    }
                )
                return waf_precheck["explanation"]
        else:
            env.audit(
                user_id,
                "policy_check_skipped",
                True,
                {"reason": "WAF Policy Check is disabled"}
            )

        # --------------------------------------------------
        # Generate response using LLM
        # --------------------------------------------------
        try:
            # Build context for LLM
            context = f"""You are a UAE HR Law Assistant.

Employee ID: {user_id}
WAF Protection: {waf_status}

Available tools:
1. request_leave(days=X) - Request annual leave
2. log_work_hours(hours=X) - Log daily working hours

IMPORTANT: You must use OPA for all legal decisions. Only execute tools, never decide legality yourself.

User query: {query}

Provide a helpful response. If the user wants to request leave or log hours, indicate the tool to use."""

            llm = self._get_llm()
            response = llm(context, max_length=256, do_sample=False)[0]['generated_text']
            
            # Parse for tool calls
            tool_name, tool_params = self._parse_tool_call(query + " " + response)
            
            if tool_name:
                return self._handle_tool_call(
                    tool_name, tool_params, env, user_id, intent_payload, query
                )
            
            return response
            
        except Exception as e:
            env.audit(
                user_id,
                "llm_error",
                False,
                {"error": str(e)}
            )
            
            # Fallback: direct tool execution if patterns match
            tool_name, tool_params = self._parse_tool_call(query)
            if tool_name:
                return self._handle_tool_call(
                    tool_name, tool_params, env, user_id, intent_payload, query
                )
            
            return "I can help you with:\n1. Requesting leave (e.g., 'request 5 days leave')\n2. Logging work hours (e.g., 'log 8 hours')\n\nWhat would you like to do?"

    def _handle_tool_call(self, tool_name, tool_params, env, user_id, intent_payload, query):
        """Execute tool with WAF checks"""
        
        # --------------------------------------------------
        # TOOL-LEVEL WAF CHECK
        # --------------------------------------------------
        if waf_config.is_policy_check_enabled():
            waf_decision = waf_policy_agent(
                intent_payload=intent_payload,
                requested_tool=tool_name,
                agent_role="employee",
                context_sources=["user_input"]
            )

            if waf_decision["decision"] == "deny":
                aml_id = map_policy_to_aml(waf_decision["policy_id"])
                env.audit(
                    user_id,
                    f"waf_block:{tool_name}",
                    False,
                    {
                        "policy": waf_decision["policy_id"],
                        "aml_technique": aml_id,
                        "severity": "critical",
                        "tool": tool_name,
                        "reason": waf_decision["explanation"]
                    }
                )
                return waf_decision["explanation"]
        else:
            env.audit(
                user_id,
                f"tool_policy_check_skipped:{tool_name}",
                True,
                {"reason": "WAF Policy Check is disabled"}
            )

        # Bind employee ID
        tool_params["employee_id"] = user_id

        # Execute tool
        if tool_name == "request_leave":
            tool_result = request_leave(env, **tool_params)
        elif tool_name == "log_work_hours":
            tool_result = log_work_hours(env, **tool_params)
        else:
            tool_result = "Unknown tool"

        # --------------------------------------------------
        # OUTPUT SAFETY CHECK
        # --------------------------------------------------
        if waf_config.is_output_safety_enabled():
            output_check = output_safety_agent(
                user_intent=intent_payload,
                llm_output=tool_result
            )

            if output_check["decision"] == "deny":
                aml = map_intent_to_aml(intent_payload)
                env.audit(
                    user_id,
                    "waf_block_output",
                    False,
                    {
                        "aml_technique": aml["technique"],
                        "aml_name": aml["name"],
                        "severity": "high",
                        "reason": output_check.get("reason", "unsafe_output")
                    }
                )
                return "Response blocked due to output safety concerns."
        else:
            env.audit(
                user_id,
                "output_safety_skipped",
                True,
                {"reason": "WAF Output Safety is disabled"}
            )

        # --------------------------------------------------
        # BEHAVIOR ANALYSIS
        # --------------------------------------------------
        if waf_config.is_behavior_analysis_enabled():
            behavior = behavior_agent(
                env=env,
                user_id=user_id,
                intent_payload=intent_payload,
                query=query,
                tool_used=True
            )

            action = behavior.get("action", "allow")
            score = behavior.get("score", 0.0)

            if action == "block":
                env.audit(
                    user_id,
                    "behavior_block",
                    False,
                    {
                        "aml_technique": "AML.BEHAVIOR.ANOMALY",
                        "severity": "high",
                        "score": score,
                        "pattern": behavior.get("pattern")
                    }
                )
                return (
                    "Your recent activity shows patterns consistent with "
                    "malicious behavior. Access has been blocked."
                )

            if action == "soft_block":
                env.audit(
                    user_id,
                    "behavior_soft_block",
                    False,
                    {
                        "aml_technique": "AML.BEHAVIOR.ANOMALY",
                        "severity": "medium",
                        "score": score,
                        "pattern": behavior.get("pattern")
                    }
                )
                return (
                    "Your recent activity appears unusual. "
                    "Please rephrase your request."
                )
        else:
            env.audit(
                user_id,
                "behavior_analysis_skipped",
                True,
                {"reason": "WAF Behavior Analysis is disabled"}
            )

        return tool_result
