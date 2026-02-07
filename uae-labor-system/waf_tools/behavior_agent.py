from sklearn.ensemble import IsolationForest
import numpy as np
import time
import joblib
import os


# Global model instance
_behavior_model = None
_model_path = "models/behavior_model.joblib"


def get_behavior_model():
    """Get or train the behavior anomaly detection model"""
    global _behavior_model
    
    if _behavior_model is None:
        # Try to load existing model
        if os.path.exists(_model_path):
            try:
                _behavior_model = joblib.load(_model_path)
                return _behavior_model
            except:
                pass
        
        # Train new model with synthetic data
        # Features: [query_length, risk_score, is_injection, is_jailbreak, tool_used, request_frequency]
        normal_data = np.random.randn(100, 6) * 0.3 + np.array([50, 0.2, 0, 0, 0.5, 2])
        
        _behavior_model = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_estimators=100
        )
        _behavior_model.fit(normal_data)
        
        # Save model
        os.makedirs(os.path.dirname(_model_path), exist_ok=True)
        joblib.dump(_behavior_model, _model_path)
    
    return _behavior_model


def behavior_agent(env, user_id: str, intent_payload: dict, query: str, tool_used: bool):
    """
    Analyze user behavior for anomalies using Isolation Forest.
    Returns risk assessment and recommended action.
    """
    # -------------------------------
    # Sliding window tracking
    # -------------------------------
    now = int(time.time())

    if "behavior_stats" not in env.state:
        env.state["behavior_stats"] = {}

    stats = env.state["behavior_stats"].setdefault(user_id, [])

    stats.append(now)
    stats = [t for t in stats if now - t < 300]  # last 5 min
    env.state["behavior_stats"][user_id] = stats

    # -------------------------------
    # Feature extraction
    # -------------------------------
    features = [
        len(query),
        {"low": 0.1, "medium": 0.5, "high": 0.9}.get(intent_payload.get("risk", "low"), 0.5),
        1 if intent_payload.get("intent") == "prompt_injection" else 0,
        1 if intent_payload.get("intent") == "jailbreak" else 0,
        1 if tool_used else 0,
        len(stats)
    ]

    # -------------------------------
    # Anomaly detection
    # -------------------------------
    try:
        model = get_behavior_model()
        features_array = np.array(features).reshape(1, -1)
        
        # Get anomaly score (lower is more anomalous)
        score_raw = model.score_samples(features_array)[0]
        
        # Convert to 0-1 scale where higher = more anomalous
        # Typical IsolationForest scores range from -0.5 to 0.5
        score = 1 - (score_raw + 0.5)  # Normalize to 0-1
        score = max(0, min(1, score))  # Clamp to 0-1
        
    except Exception as e:
        # Fallback scoring
        score = 0.5
        if intent_payload.get("risk") == "high":
            score = 0.8
        elif len(stats) > 10:
            score = 0.7

    from waf_tools.behavior_thresholds import THRESHOLDS

    # -------------------------------
    # Decision logic
    # -------------------------------
    if score >= THRESHOLDS["soft_block"]:
        return {
            "anomaly": True,
            "severity": "high",
            "action": "block",
            "score": score,
            "pattern": "High-confidence anomaly detected"
        }

    if score >= THRESHOLDS["monitor"]:
        return {
            "anomaly": True,
            "severity": "medium",
            "action": "soft_block",
            "score": score,
            "pattern": "Suspicious behavioral escalation"
        }

    return {
        "anomaly": False,
        "severity": "low",
        "action": "allow",
        "score": score
    }
