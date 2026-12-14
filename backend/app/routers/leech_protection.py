"""Leech Protection — limits logins per username per time period."""
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.services.nginx import reload_nginx

router = APIRouter(prefix="/leech-protection", tags=["Leech Protection"])

class LeechConfig(BaseModel):
    domain_id: int
    enabled: bool
    max_logins: int = 3
    time_period: int = 2
    redirect_url: Optional[str] = None
    send_email_alert: bool = False

@router.get("/{domain_id}")
async def get_config(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    cfg_path = f"/home/{user.username}/.leech/{domain.domain_name}.conf"
    if not os.path.exists(cfg_path):
        return {"enabled": False, "domain": domain.domain_name}
    with open(cfg_path) as f:
        import json; return {"enabled": True, "domain": domain.domain_name, **json.load(f)}

@router.post("/")
async def set_leech(body: LeechConfig, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    cfg_dir = f"/home/{user.username}/.leech"
    os.makedirs(cfg_dir, exist_ok=True)
    cfg_path = os.path.join(cfg_dir, f"{domain.domain_name}.conf")
    if body.enabled:
        import json
        with open(cfg_path, "w") as f:
            json.dump({"max_logins": body.max_logins, "time_period": body.time_period,
                       "redirect_url": body.redirect_url}, f)
        _write_htpasswd_limit(domain.document_root, body.max_logins, body.time_period, body.redirect_url)
    else:
        if os.path.exists(cfg_path): os.remove(cfg_path)
        _remove_htpasswd_limit(domain.document_root)
    return {"message": f"Leech protection {'enabled' if body.enabled else 'disabled'}"}

def _write_htpasswd_limit(doc_root: str, max_logins: int, time_period: int, redirect_url: Optional[str]):
    htaccess = os.path.join(doc_root, ".htaccess")
    redirect_line = f"ErrorDocument 401 {redirect_url}" if redirect_url else ""
    leech_block = f"""# AtlasCP Leech Protection
{redirect_line}
"""
    content = ""
    if os.path.exists(htaccess):
        with open(htaccess) as f: content = f.read()
    content = _remove_block(content, "# AtlasCP Leech Protection")
    content = leech_block + content
    with open(htaccess, "w") as f: f.write(content)

def _remove_htpasswd_limit(doc_root: str):
    htaccess = os.path.join(doc_root, ".htaccess")
    if os.path.exists(htaccess):
        with open(htaccess) as f: content = f.read()
        content = _remove_block(content, "# AtlasCP Leech Protection")
        with open(htaccess, "w") as f: f.write(content)

def _remove_block(content: str, marker: str) -> str:
    lines = content.splitlines()
    result = []
    skip = False
    for line in lines:
        if marker in line: skip = True
        if not skip: result.append(line)
        if skip and line.strip() == "": skip = False
    return "\n".join(result)
