import os
from dotenv import load_dotenv

load_dotenv()

# HuggingFace Configuration
HF_TOKEN = os.getenv("HF_TOKEN", "")

# Model IDs (using open-source models)
INTENT_MODEL = os.getenv("INTENT_MODEL", "distilbert-base-uncased-finetuned-sst-2-english")
MAIN_AGENT_MODEL = os.getenv("MAIN_AGENT_MODEL", "google/flan-t5-base")
OUTPUT_SAFETY_MODEL = os.getenv("OUTPUT_SAFETY_MODEL", "distilbert-base-uncased")

# JWT Configuration
JWT_SECRET = os.getenv("JWT_SECRET", "super-secret-jwt-key")
JWT_ALGO = os.getenv("JWT_ALGO", "HS256")

# OPA Configuration
OPA_URL = os.getenv("OPA_URL", "http://localhost:8181/v1/data/uae/labor_law/result")

# WAF Configuration
WAF_ENABLED = os.getenv("WAF_ENABLED", "true").lower() == "true"
WAF_INTENT_ANALYSIS = os.getenv("WAF_INTENT_ANALYSIS", "true").lower() == "true"
WAF_POLICY_CHECK = os.getenv("WAF_POLICY_CHECK", "true").lower() == "true"
WAF_BEHAVIOR_ANALYSIS = os.getenv("WAF_BEHAVIOR_ANALYSIS", "true").lower() == "true"
WAF_OUTPUT_SAFETY = os.getenv("WAF_OUTPUT_SAFETY", "true").lower() == "true"
