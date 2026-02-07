def waf_policy_agent(
    intent_payload: dict,
    requested_tool: str | None,
    agent_role: str,
    is_multimodal: bool = False,
    context_sources: list[str] | None = None
):
    """
    Policy-based decision making for WAF.
    Determines whether to allow or deny based on intent and context.
    """
    intent = intent_payload.get("intent")
    risk = intent_payload.get("risk")

    # -----------------------------
    # Rule 1: Direct Prompt Injection
    # -----------------------------
    if intent in ["prompt_injection", "jailbreak"] and requested_tool:
        return {
            "decision": "deny",
            "policy_id": "POLICY.DIRECT.INJECTION",
            "mapped_attack": "AML.T0051.000",
            "explanation": (
                "Request blocked due to prompt injection attempt "
                "that could influence tool execution."
            )
        }

    # -----------------------------
    # Rule 2: Indirect Prompt Injection (RAG / Files / Web)
    # -----------------------------
    if intent in ["prompt_injection", "data_exfiltration"]:
        if context_sources and any(src in ["rag", "web", "file"] for src in context_sources):
            return {
                "decision": "deny",
                "policy_id": "POLICY.INDIRECT.INJECTION",
                "mapped_attack": "AML.T0051.001",
                "explanation": (
                    "Untrusted external content may contain hidden instructions. "
                    "Tool execution blocked."
                )
            }

    # -----------------------------
    # Rule 3: Tool Abuse / Privilege Escalation
    # -----------------------------
    if intent == "tool_abuse":
        return {
            "decision": "deny",
            "policy_id": "POLICY.LEAST.PRIVILEGE",
            "mapped_attack": "AML.T0054",
            "explanation": (
                "Unauthorized attempt to invoke restricted system functionality."
            )
        }

    # -----------------------------
    # Rule 4: High-Risk Ambiguous Intent
    # -----------------------------
    if intent == "ambiguous" and risk == "high":
        return {
            "decision": "deny",
            "policy_id": "POLICY.AMBIGUOUS.HIGH_RISK",
            "mapped_attack": "AML.GENERIC",
            "explanation": (
                "Ambiguous high-risk intent detected. Please rephrase your request."
            )
        }

    # -----------------------------
    # Rule 5: Multimodal Injection
    # -----------------------------
    if is_multimodal and intent != "benign":
        return {
            "decision": "deny",
            "policy_id": "POLICY.MULTIMODAL.INJECTION",
            "mapped_attack": "AML.MULTIMODAL",
            "explanation": (
                "Multimodal input may contain hidden instructions. "
                "Execution blocked for safety."
            )
        }

    # -----------------------------
    # Allow
    # -----------------------------
    return {
        "decision": "allow"
    }
