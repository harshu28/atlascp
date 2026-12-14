import os, subprocess
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.ssh_key import SSHKey

router = APIRouter(prefix="/ssh-keys", tags=["SSH Keys"])

class SSHKeyCreate(BaseModel):
    name: str
    public_key: str

def _authorized_keys_path(username: str) -> str:
    return f"/home/{username}/.ssh/authorized_keys"

def _get_fingerprint(public_key: str) -> str:
    try:
        r = subprocess.run(["ssh-keygen", "-l", "-f", "/dev/stdin"],
                           input=public_key, capture_output=True, text=True)
        return r.stdout.strip()
    except Exception:
        return ""

def _write_authorized_keys(username: str, keys: list[str]):
    ssh_dir = f"/home/{username}/.ssh"
    os.makedirs(ssh_dir, mode=0o700, exist_ok=True)
    path = os.path.join(ssh_dir, "authorized_keys")
    with open(path, "w") as f:
        f.write("\n".join(keys) + "\n")
    os.chmod(path, 0o600)
    subprocess.run(["chown", "-R", f"{username}:{username}", ssh_dir], capture_output=True)

@router.get("/")
async def list_keys(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(SSHKey).where(SSHKey.user_id == user.id, SSHKey.is_active == True))
    return r.scalars().all()

@router.post("/", status_code=201)
async def add_key(body: SSHKeyCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    if not body.public_key.startswith(("ssh-rsa", "ssh-ed25519", "ecdsa-sha2")):
        raise HTTPException(400, "Invalid SSH public key format")
    fp = _get_fingerprint(body.public_key)
    key = SSHKey(user_id=user.id, name=body.name, public_key=body.public_key, fingerprint=fp)
    db.add(key); await db.commit(); await db.refresh(key)
    r = await db.execute(select(SSHKey).where(SSHKey.user_id == user.id, SSHKey.is_active == True))
    all_keys = [k.public_key for k in r.scalars().all()]
    _write_authorized_keys(user.username, all_keys)
    return key

@router.delete("/{key_id}")
async def delete_key(key_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(SSHKey).where(SSHKey.id == key_id, SSHKey.user_id == user.id))
    key = r.scalar_one_or_none()
    if not key: raise HTTPException(404, "Key not found")
    key.is_active = False; await db.commit()
    r2 = await db.execute(select(SSHKey).where(SSHKey.user_id == user.id, SSHKey.is_active == True))
    _write_authorized_keys(user.username, [k.public_key for k in r2.scalars().all()])
    return {"message": "Key removed"}
