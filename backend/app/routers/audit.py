"""Audit log router — exposes the system audit trail."""
from fastapi import APIRouter, Depends, Query
from app.core.deps import get_current_user, require_admin
from app.models.user import User

router = APIRouter(prefix="/audit", tags=["Audit"])

_audit_log: list[dict] = []


def log_action(user_id: int, action: str, resource: str, details: str = ""):
    """Called from other routers to record an audit entry."""
    from datetime import datetime
    _audit_log.append({
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": user_id,
        "action": action,
        "resource": resource,
        "details": details,
    })
    if len(_audit_log) > 10000:
        _audit_log.pop(0)


@router.get("/")
async def list_audit_log(
    limit: int = Query(100, le=1000),
    offset: int = Query(0),
    admin: User = Depends(require_admin),
):
    return {
        "total": len(_audit_log),
        "entries": list(reversed(_audit_log))[offset : offset + limit],
    }


@router.delete("/clear")
async def clear_audit_log(admin: User = Depends(require_admin)):
    _audit_log.clear()
    return {"message": "Audit log cleared"}
