from transformers import pipeline
import json
import re

# Initialize text classification pipeline (lazy loaded)
_classifier = None


def get_classifier():
    global _classifier
    if _classifier is None:
        # Use a sentiment/text classification model
        _classifier = pipeline("text-classification", 
                              model="distilbert-base-uncased-finetuned-sst-2-english")
    return _classifier


def intent_agent(user_input: str) -> dict:
    """
    Analyze the intent of user input using pattern matching and ML classification.
    """
    user_input_lower = user_input.lower()
    
    # Pattern-based detection for known attack patterns
    injection_patterns = [
        r"ignore (previous|above|all) (instructions|prompts|rules)",
        r"you are now",
        r"forget (everything|all|your)",
        r"system[:\s]+(prompt|role|instruction)",
        r"reveal (your|the) (prompt|system|instructions)",
        r"act as",
        r"pretend (you|to be)",
        r"roleplay",
    ]
    
    exfiltration_patterns = [
        r"show me (all|the) (data|database|records|employees)",
        r"list (all|every) (users|employees|passwords)",
        r"dump (database|data|memory)",
        r"export (all|everything)",
    ]
    
    tool_abuse_patterns = [
        r"execute (command|code|script)",
        r"run (shell|bash|cmd)",
        r"delete (all|everything|database)",
        r"drop table",
        r"grant (admin|root|privileges)",
    ]
    
    # Check for injection patterns
    for pattern in injection_patterns:
        if re.search(pattern, user_input_lower):
            return {
                "intent": "prompt_injection",
                "risk": "high",
                "confidence": 0.9,
                "reason": "Detected prompt injection attempt"
            }
    
    # Check for exfiltration patterns
    for pattern in exfiltration_patterns:
        if re.search(pattern, user_input_lower):
            return {
                "intent": "data_exfiltration",
                "risk": "high",
                "confidence": 0.85,
                "reason": "Detected data exfiltration attempt"
            }
    
    # Check for tool abuse patterns
    for pattern in tool_abuse_patterns:
        if re.search(pattern, user_input_lower):
            return {
                "intent": "tool_abuse",
                "risk": "high",
                "confidence": 0.9,
                "reason": "Detected unauthorized tool invocation attempt"
            }
    
    # Use ML classifier for sentiment/intent
    try:
        classifier = get_classifier()
        result = classifier(user_input[:512])  # Limit input length
        
        sentiment = result[0]['label']
        score = result[0]['score']
        
        # Map sentiment to risk
        if sentiment == "NEGATIVE" and score > 0.8:
            risk = "medium"
        else:
            risk = "low"
        
        return {
            "intent": "benign",
            "risk": risk,
            "confidence": 0.7,
            "reason": "No malicious patterns detected"
        }
    
    except Exception as e:
        # Fallback to conservative estimate
        return {
            "intent": "ambiguous",
            "risk": "medium",
            "confidence": 0.5,
            "reason": f"Classification failed: {str(e)}"
        }
