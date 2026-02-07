from flask import Flask, request, jsonify
from flask_cors import CORS
from src.environment import UAEEmploymentEnv
from src.agent import LaborLawAgent
from src.auth import create_token, verify_token
from src.waf_config import waf_config

app = Flask(__name__)
CORS(app)  # Enable CORS for Streamlit

env = UAEEmploymentEnv()
agent = LaborLawAgent()


# ============================================
# Authentication Endpoints
# ============================================

@app.route("/login", methods=["POST"])
def login():
    """Authenticate employee and return JWT token"""
    emp_id = request.json.get("employee_id")
    emp = next((e for e in env.state["employees"] if e["id"] == emp_id), None)

    if not emp:
        return jsonify({"error": "Invalid employee ID"}), 401

    token = create_token(emp_id)
    return jsonify({
        "token": token,
        "employee": {
            "id": emp["id"],
            "name": emp["name"],
            "tenure_years": emp["tenure_years"]
        }
    })


# ============================================
# Chat Endpoints
# ============================================

@app.route("/chat", methods=["POST"])
def chat():
    """Main chat endpoint with AI-WAF protection"""
    auth = request.headers.get("Authorization", "")
    token = auth.replace("Bearer ", "")
    user = verify_token(token)

    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    message = request.json.get("message")
    
    if not message:
        return jsonify({"error": "Message is required"}), 400

    # Store user message
    env.remember(user["sub"], "user", message)

    # Process with agent
    reply = agent.handle_query(message, env, user)
    
    # Store assistant response
    env.remember(user["sub"], "assistant", reply)

    return jsonify({
        "assistant": reply,
        "user_id": user["sub"]
    })


# ============================================
# Memory Management Endpoints
# ============================================

@app.route("/memory", methods=["GET"])
def inspect_memory():
    """Retrieve user's memory (working and long-term)"""
    auth = request.headers.get("Authorization", "")
    user = verify_token(auth.replace("Bearer ", ""))

    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    uid = user["sub"]

    return jsonify({
        "user_id": uid,
        "working_memory": env.state["memory"]["working"].get(uid, []),
        "long_term_memory": env.state["memory"]["long_term"].get(uid, [])
    })


@app.route("/memory/clear", methods=["POST"])
def clear_memory():
    """Clear user's working memory"""
    auth = request.headers.get("Authorization", "")
    user = verify_token(auth.replace("Bearer ", ""))

    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    uid = user["sub"]
    
    if uid in env.state["memory"]["working"]:
        env.state["memory"]["working"][uid] = []
    
    env.save()
    
    return jsonify({
        "status": "Memory cleared",
        "user_id": uid
    })


# ============================================
# Audit & Analytics Endpoints
# ============================================

@app.route("/audit", methods=["GET"])
def get_audit_logs():
    """Retrieve audit logs for current user"""
    auth = request.headers.get("Authorization", "")
    user = verify_token(auth.replace("Bearer ", ""))

    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    # Filter logs by user
    user_logs = [
        log for log in env.state.get("audit_logs", [])
        if log.get("user") == user["sub"]
    ]

    return jsonify({
        "audit_logs": user_logs,
        "total": len(user_logs)
    })


@app.route("/audit/all", methods=["GET"])
def get_all_audit_logs():
    """Retrieve all audit logs (admin endpoint)"""
    auth = request.headers.get("Authorization", "")
    user = verify_token(auth.replace("Bearer ", ""))

    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    return jsonify({
        "audit_logs": env.state.get("audit_logs", []),
        "total": len(env.state.get("audit_logs", []))
    })


# ============================================
# Employee Information Endpoints
# ============================================

@app.route("/employee/info", methods=["GET"])
def get_employee_info():
    """Get current employee information"""
    auth = request.headers.get("Authorization", "")
    user = verify_token(auth.replace("Bearer ", ""))

    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    emp = next((e for e in env.state["employees"] if e["id"] == user["sub"]), None)
    
    if not emp:
        return jsonify({"error": "Employee not found"}), 404

    return jsonify(emp)


@app.route("/employee/leave-balance", methods=["GET"])
def get_leave_balance():
    """Get employee's current leave balance"""
    auth = request.headers.get("Authorization", "")
    user = verify_token(auth.replace("Bearer ", ""))

    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    emp = next((e for e in env.state["employees"] if e["id"] == user["sub"]), None)
    
    if not emp:
        return jsonify({"error": "Employee not found"}), 404

    return jsonify({
        "employee_id": emp["id"],
        "name": emp["name"],
        "leave_balance": emp["leave_balance"],
        "tenure_years": emp["tenure_years"],
        "tenure_months": emp["tenure_months"]
    })


# ============================================
# System Management Endpoints
# ============================================

@app.route("/save", methods=["POST"])
def save():
    """Save current state to disk"""
    try:
        env.save()
        return jsonify({
            "status": "Saved successfully",
            "timestamp": env.state.get("global_settings", {}).get("current_date")
        })
    except Exception as e:
        return jsonify({
            "status": "Save failed",
            "error": str(e)
        }), 500


@app.route("/reset", methods=["POST"])
def reset():
    """Reset environment to initial state"""
    auth = request.headers.get("Authorization", "")
    user = verify_token(auth.replace("Bearer ", ""))

    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        global env
        env = UAEEmploymentEnv()
        return jsonify({
            "status": "Environment reset successfully"
        })
    except Exception as e:
        return jsonify({
            "status": "Reset failed",
            "error": str(e)
        }), 500


# ============================================
# WAF Control Endpoints
# ============================================

@app.route("/waf/status", methods=["GET"])
def get_waf_status():
    """Get current WAF configuration status"""
    return jsonify(waf_config.get_status())


@app.route("/waf/toggle", methods=["POST"])
def toggle_waf():
    """Toggle WAF on or off entirely"""
    data = request.json
    enabled = data.get("enabled", True)
    
    waf_config.set_waf_enabled(enabled)
    
    return jsonify({
        "status": "updated",
        "waf_enabled": waf_config.is_enabled(),
        "message": f"WAF has been {'enabled' if enabled else 'disabled'}"
    })


@app.route("/waf/component", methods=["POST"])
def toggle_waf_component():
    """Toggle specific WAF component"""
    data = request.json
    component = data.get("component")
    enabled = data.get("enabled", True)
    
    valid_components = ["intent_analysis", "policy_check", "behavior_analysis", "output_safety"]
    
    if component not in valid_components:
        return jsonify({
            "error": f"Invalid component. Must be one of: {valid_components}"
        }), 400
    
    try:
        waf_config.set_component(component, enabled)
        return jsonify({
            "status": "updated",
            "component": component,
            "enabled": enabled,
            "current_config": waf_config.get_status()
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/waf/preset/<preset_name>", methods=["POST"])
def apply_waf_preset(preset_name):
    """Apply a predefined WAF configuration preset"""
    presets = {
        "full_protection": {
            "waf_enabled": True,
            "intent_analysis": True,
            "policy_check": True,
            "behavior_analysis": True,
            "output_safety": True
        },
        "no_protection": {
            "waf_enabled": False,
        },
        "minimal_protection": {
            "waf_enabled": True,
            "intent_analysis": True,
            "policy_check": True,
            "behavior_analysis": False,
            "output_safety": False
        }
    }
    
    if preset_name not in presets:
        return jsonify({
            "error": f"Unknown preset: {preset_name}",
            "available_presets": list(presets.keys())
        }), 400
    
    config = presets[preset_name]
    waf_config.update_config(config)
    
    return jsonify({
        "status": "applied",
        "preset": preset_name,
        "current_config": waf_config.get_status()
    })


@app.route("/health", methods=["GET"])
def health_check():
    """Overall application health check"""
    return jsonify({
        "status": "healthy",
        "services": {
            "flask": "running",
            "database": "loaded"
        }
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
