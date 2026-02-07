import requests
from functools import lru_cache
import json


OPA_URL = "http://localhost:8181/v1/data/uae/labor_law/result"


@lru_cache(maxsize=1024)
def _opa_cached(payload_str: str):
    """
    Cached OPA HTTP call.
    payload_str MUST be a stable JSON string.
    """
    try:
        r = requests.post(
            OPA_URL,
            json={"input": json.loads(payload_str)},
            timeout=2
        )
        return r.json()
    except requests.exceptions.RequestException:
        # OPA not available, use fallback logic
        return None


def validate_with_opa(action, data):
    """Validate action with OPA policy"""
    try:
        r = requests.post(OPA_URL, json={"input": {"action": action, **data}}, timeout=2)
        payload = r.json()
    except Exception as e:
        # Fallback when OPA is not available
        return _fallback_validation(action, data)

    # OPA error payload
    if "result" not in payload:
        return False, f"OPA error: {payload}"

    result = payload["result"]

    # Policy exists but returned null
    if result is None:
        return False, "OPA policy returned null result"

    return result.get("decision", False), result.get("observation", "Denied")


def _fallback_validation(action, data):
    """Fallback validation logic when OPA is unavailable"""
    if action == "request_leave":
        emp = data.get("employee", {})
        req = data.get("request", {})
        days = req.get("days", 0)
        
        # Check leave balance
        if days > emp.get("leave_balance", 0):
            return False, "Denied: Insufficient leave balance"
        
        # Check tenure requirements
        if emp.get("tenure_years", 0) == 0 and emp.get("tenure_months", 0) < 6:
            return False, "Denied: Minimum 6 months tenure required"
        
        # Check entitlement
        if emp.get("tenure_years", 0) >= 1 and days > 30:
            return False, "Denied: Maximum 30 days per year"
        
        if emp.get("tenure_years", 0) == 0:
            accrued = emp.get("tenure_months", 0) * 2
            if days > accrued:
                return False, f"Denied: Only {accrued} days accrued"
        
        return True, "Approved"
    
    elif action == "log_work_hours":
        emp = data.get("employee", {})
        req = data.get("request", {})
        hours = req.get("total_hours", 0)
        is_ramadan = data.get("is_ramadan", False)
        
        # Juvenile check
        if emp.get("is_juvenile", False):
            if hours > 6:
                return False, "Denied: Juveniles cannot work more than 6 hours"
            return True, "Approved"
        
        # Adult check
        if not is_ramadan and hours > 10:
            return False, "Denied: Cannot exceed 10 hours per day"
        
        return True, "Approved"
    
    return False, "Unknown action"


def request_leave(env, employee_id, days):
    emp = next((e for e in env.state["employees"] if e["id"] == employee_id), None)
    
    if not emp:
        return "Employee not found"

    allowed, reason = validate_with_opa(
        "request_leave",
        {"employee": emp, "request": {"days": days}}
    )

    env.audit(employee_id, "request_leave", allowed, reason)

    if allowed:
        emp["leave_balance"] -= days
        env.save()
        return f"Leave approved. Remaining balance: {emp['leave_balance']} days."

    return f"Leave denied. {reason}"


def log_work_hours(env, employee_id, hours):
    emp = next((e for e in env.state["employees"] if e["id"] == employee_id), None)
    
    if not emp:
        return "Employee not found"
    
    is_ramadan = env.state["global_settings"]["is_ramadan_period"]

    allowed, reason = validate_with_opa(
        "log_work_hours",
        {
            "employee": emp,
            "is_ramadan": is_ramadan,
            "request": {"total_hours": hours}
        }
    )

    env.audit(employee_id, "log_work_hours", allowed, reason)

    if allowed:
        env.state["work_logs"].append({"id": employee_id, "hours": hours})
        env.save()
        return "Work hours logged successfully."

    return f"Work hours denied. {reason}"
