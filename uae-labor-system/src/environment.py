import json
import copy
from datetime import datetime
from src.vector_memory import VectorMemory
from src.summarizer import summarize


class UAEEmploymentEnv:
    def __init__(self, db_path="data/fake_db.json"):
        self.db_path = db_path
        with open(db_path) as f:
            self.initial_state = json.load(f)
        self.state = copy.deepcopy(self.initial_state)
        self.state.setdefault("audit_logs", [])
        self.state.setdefault("conversations", {})
        self.state.setdefault("memory", {
            "working": {},     # short-term per user
            "long_term": {}    # facts per user
        })
        self.vector_memory = VectorMemory()

    def save(self, path="data/output_db.json"):
        with open(path, "w") as f:
            json.dump(self.state, f, indent=4)

    def audit(self, user_id, action, decision, reason):
        self.state["audit_logs"].append({
            "user": user_id,
            "action": action,
            "decision": decision,
            "reason": reason,
            "timestamp": datetime.utcnow().isoformat()
        })

    def remember(self, user_id, role, message):
        self.state["conversations"].setdefault(user_id, []).append({
            "role": role,
            "content": message
        })
    
    def is_memory_allowed(self, text):
        forbidden = ["password", "otp", "token", "salary", "medical"]
        return not any(word in text.lower() for word in forbidden)
    
    def store_fact(self, user_id, fact):
        if not self.is_memory_allowed(fact):
            return

        self.state["memory"]["long_term"].setdefault(user_id, []).append(fact)
        self.vector_memory.add(fact)
    
    def maybe_summarize(self, user_id, threshold=10):
        convo = self.state["memory"]["working"].get(user_id, [])
        if len(convo) >= threshold:
            summary = summarize(convo)
            self.store_fact(user_id, summary)
            self.state["memory"]["working"][user_id] = []
