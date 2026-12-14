import subprocess, os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/gnupg", tags=["GnuPG Keys"])

class GPGKeyCreate(BaseModel):
    real_name: str
    email: str
    key_type: str = "RSA"
    key_length: int = 4096
    expire_days: int = 0

class GPGKeyImport(BaseModel):
    public_key: str

def _gpg_home(username: str) -> str:
    return f"/home/{username}/.gnupg"

def _run_gpg(username: str, args: list):
    gpg_home = _gpg_home(username)
    cmd = ["gpg", "--homedir", gpg_home, "--batch", "--yes"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0, r.stdout, r.stderr

@router.get("/")
async def list_keys(user: User = Depends(get_current_user)):
    ok, out, _ = _run_gpg(user.username, ["--list-keys", "--with-colons"])
    keys = []
    current = {}
    for line in out.splitlines():
        parts = line.split(":")
        if parts[0] == "pub":
            current = {"type": parts[3], "created": parts[5], "expires": parts[6], "fingerprint": ""}
        elif parts[0] == "uid" and current:
            current["uid"] = parts[9]
            keys.append({**current})
        elif parts[0] == "fpr" and current:
            current["fingerprint"] = parts[9]
    return keys

@router.post("/generate")
async def generate_key(body: GPGKeyCreate, user: User = Depends(get_current_user)):
    gpg_home = _gpg_home(user.username)
    os.makedirs(gpg_home, mode=0o700, exist_ok=True)
    batch = f"""%echo Generating key
Key-Type: {body.key_type}
Key-Length: {body.key_length}
Subkey-Type: {body.key_type}
Subkey-Length: {body.key_length}
Name-Real: {body.real_name}
Name-Email: {body.email}
Expire-Date: {body.expire_days}
%no-protection
%commit
"""
    batch_file = f"/tmp/gpg_batch_{user.username}.txt"
    with open(batch_file, "w") as f:
        f.write(batch)
    ok, out, err = _run_gpg(user.username, ["--gen-key", batch_file])
    os.remove(batch_file)
    return {"success": ok, "message": "Key generated" if ok else err}

@router.post("/import")
async def import_key(body: GPGKeyImport, user: User = Depends(get_current_user)):
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.asc', delete=False) as f:
        f.write(body.public_key)
        tmpfile = f.name
    ok, out, err = _run_gpg(user.username, ["--import", tmpfile])
    os.remove(tmpfile)
    return {"success": ok, "output": out if ok else err}

@router.get("/{fingerprint}/export")
async def export_key(fingerprint: str, user: User = Depends(get_current_user)):
    ok, out, err = _run_gpg(user.username, ["--armor", "--export", fingerprint])
    if not ok or not out.strip():
        raise HTTPException(404, "Key not found")
    return {"fingerprint": fingerprint, "public_key": out}

@router.delete("/{fingerprint}")
async def delete_key(fingerprint: str, user: User = Depends(get_current_user)):
    _run_gpg(user.username, ["--delete-secret-and-public-key", fingerprint])
    return {"message": "Key deleted"}
