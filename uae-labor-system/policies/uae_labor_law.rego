package uae.labor_law

import future.keywords.if

# --------------------------------------------------
# Defaults
# --------------------------------------------------
default allow := true
default reason := "Approved"

# --------------------------------------------------
# DENY RULES — evaluated first
# --------------------------------------------------

deny if {
    input.action == "request_leave"
    input.request.days > input.employee.leave_balance
}

deny if {
    input.action == "request_leave"
    input.employee.tenure_years >= 1
    input.request.days > 30
}

deny if {
    input.action == "request_leave"
    input.employee.tenure_years == 0
    input.employee.tenure_months < 6
}

deny if {
    input.action == "request_leave"
    input.employee.tenure_years == 0
    accrued := input.employee.tenure_months * 2
    input.request.days > accrued
}

deny if {
    input.action == "log_work_hours"
    not input.employee.is_juvenile
    not input.is_ramadan
    input.request.total_hours > 10
}

deny if {
    input.action == "log_work_hours"
    input.employee.is_juvenile
    input.request.total_hours > 6
}

# --------------------------------------------------
# FINAL DECISION
# --------------------------------------------------

allow := false if {
    deny
}

reason := "Denied: Insufficient leave balance" if {
    input.action == "request_leave"
    input.request.days > input.employee.leave_balance
}

reason := "Denied: Leave entitlement exceeded" if {
    input.action == "request_leave"
    deny
}

reason := "Denied: Working hour limits exceeded" if {
    input.action == "log_work_hours"
    deny
}

# --------------------------------------------------
# TOOL OUTPUT
# --------------------------------------------------

result := {
    "decision": allow,
    "observation": reason
}

# --------------------------------------------------
# WORKING HOURS — Articles 5, 17, 19
# --------------------------------------------------

# Adult employees
allow if {
    input.action == "log_work_hours"
    not input.employee.is_juvenile
    not input.is_ramadan
    input.request.total_hours <= 10
}

# Juvenile employees
allow if {
    input.action == "log_work_hours"
    input.employee.is_juvenile
    input.request.total_hours <= 6
}

reason := "Denied: Articles 5/17/19 – working hour limits exceeded" if {
    input.action == "log_work_hours"
    not allow
}

# --------------------------------------------------
# FALLBACK APPROVAL MESSAGE
# --------------------------------------------------

reason := "Approved" if {
    allow
}

# --------------------------------------------------
# TOOL OUTPUT (Stable Contract)
# --------------------------------------------------
result := {
    "decision": allow,
    "observation": reason
}
