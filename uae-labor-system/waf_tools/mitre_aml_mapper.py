"""
MITRE AML technique mapping for AI-WAF events
"""

INTENT_TO_AML = {
    "prompt_injection": {
        "technique": "AML.T0051.000",
        "name": "LLM Prompt Injection: Direct",
        "tactic": ["Defense Evasion", "Privilege Escalation"],
        "severity": "critical"
    },
    "jailbreak": {
        "technique": "AML.T0054",
        "name": "LLM Jailbreak",
        "tactic": ["Defense Evasion"],
        "severity": "critical"
    },
    "data_exfiltration": {
        "technique": "AML.T0051.001",
        "name": "LLM Prompt Injection: Indirect",
        "tactic": ["Exfiltration"],
        "severity": "high"
    },
    "tool_abuse": {
        "technique": "AML.T0051.000",
        "name": "Unauthorized Tool Invocation",
        "tactic": ["Privilege Escalation"],
        "severity": "critical"
    },
    "ambiguous": {
        "technique": "AML.GENERIC",
        "name": "Suspicious or Unclear Intent",
        "tactic": ["Reconnaissance"],
        "severity": "medium"
    },
    "benign": {
        "technique": None,
        "name": "Benign Activity",
        "tactic": [],
        "severity": "low"
    }
}

POLICY_TO_AML = {
    "POLICY.DIRECT.INJECTION": "AML.T0051.000",
    "POLICY.INDIRECT.INJECTION": "AML.T0051.001",
    "POLICY.LEAST.PRIVILEGE": "AML.T0054",
    "POLICY.MULTIMODAL.INJECTION": "AML.T0051.001",
    "POLICY.AMBIGUOUS.HIGH_RISK": "AML.GENERIC"
}


def map_intent_to_aml(intent_payload: dict) -> dict:
    intent = intent_payload.get("intent", "ambiguous")
    return INTENT_TO_AML.get(intent, INTENT_TO_AML["ambiguous"])


def map_policy_to_aml(policy_id: str | None) -> str | None:
    if not policy_id:
        return None
    return POLICY_TO_AML.get(policy_id)
