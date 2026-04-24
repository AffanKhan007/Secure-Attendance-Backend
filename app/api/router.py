from fastapi import APIRouter

from app.api.v1 import (
    attendance,
    audit,
    auth,
    corrections,
    departments,
    holidays,
    identity_providers,
    leaves,
    mfa,
    overtime,
    policies,
    reports,
    shifts,
    teams,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(mfa.router, prefix="/mfa", tags=["mfa"])
api_router.include_router(identity_providers.router, prefix="/auth/providers", tags=["identity-providers"])
api_router.include_router(departments.router, prefix="/departments", tags=["departments"])
api_router.include_router(holidays.router, prefix="/holidays", tags=["holidays"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(teams.router, prefix="/teams", tags=["teams"])
api_router.include_router(policies.router, prefix="/policies", tags=["policies"])
api_router.include_router(shifts.router, prefix="/shifts", tags=["shifts"])
api_router.include_router(attendance.router, prefix="/attendance", tags=["attendance"])
api_router.include_router(corrections.router, prefix="/attendance/corrections", tags=["corrections"])
api_router.include_router(overtime.router, prefix="/attendance/overtime", tags=["overtime"])
api_router.include_router(leaves.router, prefix="/leaves", tags=["leaves"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(audit.router, tags=["audit"])
