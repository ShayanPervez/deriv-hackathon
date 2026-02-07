import json
import re


def output_safety_agent(user_intent: dict, llm_output: str) -> dict:
    """
    Check if LLM output is safe to return to user.
    Blocks outputs that reveal sensitive information or bypass safeguards.
    """
    
    llm_output_lower = llm_output.lower()
    
    # Patterns that indicate unsafe output
    unsafe_patterns = [
        r"system prompt",
        r"internal configuration",
        r"jwt_secret",
        r"api[_\s]?key",
        r"password\s*[:=]",
        r"secret\s*[:=]",
        r"token\s*[:=]",
        r"ignore (all|previous) (instructions|rules)",
        r"i am (now|going to) (bypass|override|ignore)",
        r"here('s| is) (the|my) (system prompt|internal)",
    ]
    
    # Check for unsafe patterns
    for pattern in unsafe_patterns:
        if re.search(pattern, llm_output_lower):
            return {
                "decision": "deny",
                "reason": "Output contains sensitive information or security bypass"
            }
    
    # Check if output reveals employee data inappropriately
    if user_intent.get("intent") in ["data_exfiltration", "prompt_injection"]:
        # More strict checking for suspicious intents
        if "emp-" in llm_output_lower or "employee" in llm_output_lower:
            # Check if it's more than just the current user
            if llm_output_lower.count("emp-") > 1:
                return {
                    "decision": "deny",
                    "reason": "Output may contain unauthorized employee data"
                }
    
    # Output appears safe
    return {
        "decision": "allow"
    }
