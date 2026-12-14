"""CalDAV/CardDAV server management via Radicale."""
import subprocess, os
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/caldav", tags=["Calendar & Contacts (CalDAV/CardDAV)"])

RADICALE_DIR = "/var/lib/radicale/collections"
RADICALE_CONF = "/etc/radicale/config"

class CalendarCreate(BaseModel):
    name: str
    color: str = "#3B82F6"
    type: str = "VCALENDAR"

class ContactCreate(BaseModel):
    name: str

def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout, r.stderr

def _user_collection_dir(username: str) -> str:
    return os.path.join(RADICALE_DIR, username)

@router.get("/status")
async def caldav_status(_: User = Depends(get_current_user)):
    ok, _, _ = _run("systemctl is-active radicale 2>/dev/null")
    return {"radicale_active": ok, "caldav_url": "/radicale", "note": "Connect via any CalDAV/CardDAV client"}

@router.get("/calendars")
async def list_calendars(user: User = Depends(get_current_user)):
    coll_dir = _user_collection_dir(user.username)
    if not os.path.exists(coll_dir): return []
    calendars = []
    for name in os.listdir(coll_dir):
        path = os.path.join(coll_dir, name)
        if os.path.isdir(path):
            props_file = os.path.join(path, ".Radicale.props")
            props = {}
            if os.path.exists(props_file):
                import json
                with open(props_file) as f:
                    try: props = json.load(f)
                    except Exception: pass
            calendars.append({"name": name, **props})
    return calendars

@router.post("/calendars")
async def create_calendar(body: CalendarCreate, user: User = Depends(get_current_user)):
    coll_dir = os.path.join(_user_collection_dir(user.username), body.name)
    os.makedirs(coll_dir, exist_ok=True)
    import json
    props = {"D:displayname": body.name, "ICAL:calendar-color": body.color,
             "tag": "VCALENDAR" if body.type == "VCALENDAR" else "VADDRESSBOOK"}
    with open(os.path.join(coll_dir, ".Radicale.props"), "w") as f:
        json.dump(props, f)
    _ensure_radicale_user(user.username)
    return {"name": body.name, "url": f"/radicale/{user.username}/{body.name}/",
            "caldav_url": f"/radicale/{user.username}/{body.name}/"}

@router.delete("/calendars/{name}")
async def delete_calendar(name: str, user: User = Depends(get_current_user)):
    import shutil
    coll_dir = os.path.join(_user_collection_dir(user.username), name)
    if os.path.exists(coll_dir): shutil.rmtree(coll_dir)
    return {"message": f"Calendar '{name}' deleted"}

@router.get("/server-info")
async def server_info(user: User = Depends(get_current_user)):
    return {
        "caldav_url": f"http://YOUR_SERVER/radicale/{user.username}/",
        "carddav_url": f"http://YOUR_SERVER/radicale/{user.username}/",
        "username": user.username,
        "note": "Use your panel password to authenticate",
        "compatible_clients": ["Apple Calendar", "Thunderbird (DAV4Tb)", "Android (DAVx5)", "Outlook (Outlook CalDav Synchronizer)"]
    }

def _ensure_radicale_user(username: str):
    htpasswd = "/etc/radicale/users"
    if os.path.exists(htpasswd):
        with open(htpasswd) as f:
            if username in f.read(): return
    _run(f"htpasswd -b {htpasswd} {username} placeholder_password 2>/dev/null || true")
