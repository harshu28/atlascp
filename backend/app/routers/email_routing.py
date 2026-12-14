from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from enum import Enum
import subprocess
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain

router = APIRouter(prefix="/email-routing", tags=["Email Routing"])

class RoutingMode(str, Enum):
    local = "local"
    remote = "remote"
    backup = "backup"
    fail = "fail"

class RoutingSet(BaseModel):
    domain_id: int
    mode: RoutingMode

TRANSPORT_MAP = "/etc/postfix/transport"

@router.get("/{domain_id}")
async def get_routing(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    mode = _get_transport(domain.domain_name)
    return {"domain": domain.domain_name, "mode": mode}

@router.post("/")
async def set_routing(body: RoutingSet, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    _set_transport(domain.domain_name, body.mode.value)
    return {"message": f"Email routing for {domain.domain_name} set to {body.mode.value}"}

def _get_transport(domain: str) -> str:
    import os
    if not os.path.exists(TRANSPORT_MAP): return "local"
    with open(TRANSPORT_MAP) as f:
        for line in f:
            if line.startswith(domain):
                parts = line.split()
                return parts[1] if len(parts) > 1 else "local"
    return "local"

def _set_transport(domain: str, mode: str):
    import os
    transport_entry = {
        "local": f"{domain}  local:",
        "remote": f"{domain}  smtp:",
        "backup": f"{domain}  smtp:[{domain}]:25",
        "fail": f"{domain}  error:5.1.1 no mailbox",
    }.get(mode, f"{domain}  local:")

    if os.path.exists(TRANSPORT_MAP):
        with open(TRANSPORT_MAP) as f:
            lines = [l for l in f.readlines() if not l.startswith(domain)]
    else:
        lines = []
    lines.append(transport_entry + "\n")
    with open(TRANSPORT_MAP, "w") as f:
        f.writelines(lines)
    subprocess.run(["postmap", TRANSPORT_MAP], capture_output=True)
    subprocess.run(["postfix", "reload"], capture_output=True)
