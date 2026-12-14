import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.email_account import EmailAccount

router = APIRouter(prefix="/boxtrapper", tags=["BoxTrapper"])

BOXTRAPPER_DIR = "/etc/boxtrapper"

class BoxTrapperConfig(BaseModel):
    email_id: int
    enabled: bool
    min_confirm_weight: int = 1
    spam_score_threshold: float = 5.0
    queue_days: int = 15

class WhitelistEntry(BaseModel):
    email_id: int
    address: str

@router.get("/{email_id}")
async def get_config(email_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(EmailAccount).where(EmailAccount.id == email_id, EmailAccount.user_id == user.id))
    acct = r.scalar_one_or_none()
    if not acct: raise HTTPException(404, "Email account not found")
    cfg_path = _config_path(acct.email)
    if not os.path.exists(cfg_path):
        return {"enabled": False, "email": acct.email}
    with open(cfg_path) as f:
        return {"enabled": True, "email": acct.email, "config": f.read()}

@router.post("/configure")
async def configure(body: BoxTrapperConfig, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(EmailAccount).where(EmailAccount.id == body.email_id, EmailAccount.user_id == user.id))
    acct = r.scalar_one_or_none()
    if not acct: raise HTTPException(404, "Email account not found")

    local, domain = acct.email.split("@")
    bt_dir = os.path.join(BOXTRAPPER_DIR, domain, local)
    if body.enabled:
        os.makedirs(bt_dir, exist_ok=True)
        cfg = f"""min_confirm_weight={body.min_confirm_weight}
spam_score_threshold={body.spam_score_threshold}
queue_days={body.queue_days}
enabled=1
"""
        with open(os.path.join(bt_dir, "boxtrapper.conf"), "w") as f:
            f.write(cfg)
    else:
        cfg_path = os.path.join(bt_dir, "boxtrapper.conf")
        if os.path.exists(cfg_path):
            os.remove(cfg_path)
    return {"message": "BoxTrapper configured", "enabled": body.enabled}

@router.get("/{email_id}/whitelist")
async def get_whitelist(email_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(EmailAccount).where(EmailAccount.id == email_id, EmailAccount.user_id == user.id))
    acct = r.scalar_one_or_none()
    if not acct: raise HTTPException(404, "Email account not found")
    local, domain = acct.email.split("@")
    wl_path = os.path.join(BOXTRAPPER_DIR, domain, local, "whitelist")
    if not os.path.exists(wl_path): return []
    with open(wl_path) as f:
        return [line.strip() for line in f if line.strip()]

@router.post("/{email_id}/whitelist")
async def add_whitelist(email_id: int, body: WhitelistEntry, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(EmailAccount).where(EmailAccount.id == email_id, EmailAccount.user_id == user.id))
    acct = r.scalar_one_or_none()
    if not acct: raise HTTPException(404, "Email account not found")
    local, domain = acct.email.split("@")
    wl_dir = os.path.join(BOXTRAPPER_DIR, domain, local)
    os.makedirs(wl_dir, exist_ok=True)
    with open(os.path.join(wl_dir, "whitelist"), "a") as f:
        f.write(body.address + "\n")
    return {"message": f"Added {body.address} to whitelist"}

def _config_path(email: str) -> str:
    local, domain = email.split("@")
    return os.path.join(BOXTRAPPER_DIR, domain, local, "boxtrapper.conf")
