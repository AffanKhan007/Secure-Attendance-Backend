ACCESS_TOKEN_TYPE = "access"
PREAUTH_TOKEN_TYPE = "preauth"
LOCAL_AUTH_PROVIDER = "local"
TOTP_MFA_METHOD = "totp"

DEFAULT_PERMISSIONS: dict[str, str] = {
    "attendance.read_self": "View own attendance data",
    "attendance.read_team": "View managed team attendance",
    "attendance.read_all": "View all attendance data",
    "attendance.clock": "Clock attendance events",
    "attendance.correct_self": "Create own attendance corrections",
    "attendance.approve_team": "Approve team attendance corrections",
    "leave.apply_self": "Apply for leave",
    "leave.approve_team": "Approve team leave requests",
    "overtime.request_self": "Create own overtime requests",
    "overtime.approve_team": "Approve team overtime requests",
    "user.manage": "Manage users and org structure",
    "shift.manage": "Manage shifts and assignments",
    "holiday.manage": "Manage holiday calendar",
    "policy.manage": "Manage attendance policy",
    "report.export": "Export attendance reports",
    "audit.read": "Read audit and security logs",
    "session.revoke": "Revoke user sessions",
}

DEFAULT_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "employee": {
        "attendance.read_self",
        "attendance.clock",
        "attendance.correct_self",
        "leave.apply_self",
        "overtime.request_self",
    },
    "manager": {
        "attendance.read_self",
        "attendance.clock",
        "attendance.correct_self",
        "leave.apply_self",
        "overtime.request_self",
        "attendance.read_team",
        "attendance.approve_team",
        "leave.approve_team",
        "overtime.approve_team",
    },
    "admin": set(DEFAULT_PERMISSIONS.keys()),
}
