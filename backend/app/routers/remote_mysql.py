from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import subprocess
from app.core.deps import get_current_user, require_admin
from app.models.user import User
from app.config import settings

router = APIRouter(prefix="/remote-mysql", tags=["Remote MySQL"])

class RemoteAccess(BaseModel):
    ip_address: str
    username: str
    db_name: str

class RevokeAccess(BaseModel):
    ip_address: str
    username: str

def _mysql(sql: str):
    result = subprocess.run(
        ["mysql", f"--password={settings.mysql_root_password}", "-u", "root", "-e", sql],
        capture_output=True, text=True
    )
    return result.returncode == 0, result.stdout, result.stderr

@router.post("/grant")
async def grant_remote(body: RemoteAccess, user: User = Depends(get_current_user)):
    prefixed_db = f"{user.username}_{body.db_name}" if not body.db_name.startswith(user.username) else body.db_name
    sql = f"GRANT ALL ON `{prefixed_db}`.* TO '{body.username}'@'{body.ip_address}' IDENTIFIED BY ''; FLUSH PRIVILEGES;"
    ok, _, err = _mysql(sql)
    if not ok: raise HTTPException(500, f"MySQL error: {err}")
    return {"message": f"Remote access granted for {body.ip_address}"}

@router.post("/revoke")
async def revoke_remote(body: RevokeAccess, user: User = Depends(get_current_user)):
    sql = f"REVOKE ALL ON *.* FROM '{body.username}'@'{body.ip_address}'; DROP USER IF EXISTS '{body.username}'@'{body.ip_address}'; FLUSH PRIVILEGES;"
    ok, _, err = _mysql(sql)
    if not ok: raise HTTPException(500, f"MySQL error: {err}")
    return {"message": "Remote access revoked"}

@router.get("/list")
async def list_remote(user: User = Depends(get_current_user)):
    sql = f"SELECT user, host, db FROM mysql.db WHERE user LIKE '{user.username}%' AND host NOT IN ('localhost', '127.0.0.1', '::1');"
    ok, out, _ = _mysql(sql)
    rows = []
    if ok:
        lines = out.strip().splitlines()
        for line in lines[1:]:
            parts = [p.strip() for p in line.split("\t")]
            if len(parts) == 3:
                rows.append({"user": parts[0], "host": parts[1], "db": parts[2]})
    return rows
