import jwt
from datetime import datetime, timedelta
from config import JWT_SECRET, JWT_ALGO


def create_token(employee_id, role="employee"):
    payload = {
        "sub": employee_id,
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=8)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def verify_token(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
    except:
        return None
