from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import subprocess, os
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain

router = APIRouter(prefix="/catchall", tags=["Catch-all Email"])

VIRTUAL_DIR = "/etc/postfix/virtual"

class CatchAllSet(BaseModel):
    domain_id: int
    destination: str

class CatchAllDelete(BaseModel):
    domain_id: int

@router.get("/{domain_id}")
async def get_catchall(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    catchall_file = os.path.join(VIRTUAL_DIR, f"{domain.domain_name}.catchall")
    if not os.path.exists(catchall_file):
        return {"enabled": False, "domain": domain.domain_name}
    with open(catchall_file) as f:
        dest = f.read().strip()
    return {"enabled": True, "domain": domain.domain_name, "destination": dest}

@router.post("/")
async def set_catchall(body: CatchAllSet, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    os.makedirs(VIRTUAL_DIR, exist_ok=True)
    catchall_file = os.path.join(VIRTUAL_DIR, f"{domain.domain_name}.catchall")
    with open(catchall_file, "w") as f:
        f.write(f"@{domain.domain_name}\t{body.destination}\n")
    _update_virtual_maps(domain.domain_name, body.destination)
    return {"message": f"Catch-all set → {body.destination}"}

@router.delete("/{domain_id}")
async def delete_catchall(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    catchall_file = os.path.join(VIRTUAL_DIR, f"{domain.domain_name}.catchall")
    if os.path.exists(catchall_file):
        os.remove(catchall_file)
        _remove_catchall_from_virtual(domain.domain_name)
    return {"message": "Catch-all removed"}

def _update_virtual_maps(domain: str, destination: str):
    virtual_map = "/etc/postfix/virtual"
    entry = f"@{domain}\t{destination}"
    if os.path.exists(virtual_map):
        with open(virtual_map) as f:
            lines = f.readlines()
        lines = [l for l in lines if f"@{domain}" not in l or "_catchall_" in l]
        lines.append(entry + "\n")
        with open(virtual_map, "w") as f:
            f.writelines(lines)
    else:
        with open(virtual_map, "w") as f:
            f.write(entry + "\n")
    subprocess.run(["postmap", virtual_map], capture_output=True)
    subprocess.run(["postfix", "reload"], capture_output=True)

def _remove_catchall_from_virtual(domain: str):
    virtual_map = "/etc/postfix/virtual"
    if not os.path.exists(virtual_map): return
    with open(virtual_map) as f:
        lines = f.readlines()
    with open(virtual_map, "w") as f:
        f.writelines([l for l in lines if f"@{domain}" not in l])
    subprocess.run(["postmap", virtual_map], capture_output=True)
    subprocess.run(["postfix", "reload"], capture_output=True)
