"""Dynamic DNS — update A record via authenticated GET/POST."""
import hashlib, hmac, secrets
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
import httpx
from app.config import settings

router = APIRouter(prefix="/ddns", tags=["Dynamic DNS"])

DDNS_TOKENS: dict = {}

class DDNSCreate(BaseModel):
    hostname: str
    domain: str

class DDNSUpdate(BaseModel):
    token: str
    ip: str

@router.get("/")
async def list_ddns(user: User = Depends(get_current_user)):
    return [{"hostname": k, **v} for k, v in DDNS_TOKENS.items() if v.get("user_id") == user.id]

@router.post("/create")
async def create_ddns(body: DDNSCreate, user: User = Depends(get_current_user)):
    fqdn = f"{body.hostname}.{body.domain}"
    token = secrets.token_urlsafe(32)
    DDNS_TOKENS[fqdn] = {"token": token, "user_id": user.id, "last_update": None, "last_ip": None}
    update_url = f"/api/ddns/update?hostname={fqdn}&token={token}&ip=YOUR_IP"
    return {"hostname": fqdn, "token": token, "update_url": update_url,
            "ddns_instructions": f"To update: GET {update_url.replace('YOUR_IP', '<your-ip>')}"}

@router.get("/update")
async def update_ddns(hostname: str = Query(...), token: str = Query(...), ip: str = Query(...)):
    entry = DDNS_TOKENS.get(hostname)
    if not entry or entry["token"] != token:
        raise HTTPException(401, "Invalid token")
    import ipaddress
    try: ipaddress.ip_address(ip)
    except ValueError: raise HTTPException(400, "Invalid IP")

    domain_parts = hostname.split(".")
    zone = ".".join(domain_parts[-2:]) + "."
    name = hostname + "."
    base = f"{settings.pdns_api_url}/api/v1/servers/{settings.pdns_server}"
    hdrs = {"X-API-Key": settings.pdns_api_key, "Content-Type": "application/json"}
    rrset = {"name": name, "type": "A", "ttl": 60,
             "changetype": "REPLACE", "records": [{"content": ip, "disabled": False}]}
    try:
        r = httpx.patch(f"{base}/zones/{zone}", json={"rrsets": [rrset]}, headers=hdrs, timeout=10)
        r.raise_for_status()
    except Exception as e:
        raise HTTPException(500, f"DNS update failed: {e}")

    DDNS_TOKENS[hostname]["last_ip"] = ip
    DDNS_TOKENS[hostname]["last_update"] = datetime.utcnow().isoformat()
    return {"status": "nochg" if entry.get("last_ip") == ip else "good", "ip": ip}

@router.delete("/{hostname}")
async def delete_ddns(hostname: str, user: User = Depends(get_current_user)):
    entry = DDNS_TOKENS.get(hostname)
    if not entry or entry.get("user_id") != user.id:
        raise HTTPException(404, "Not found")
    del DDNS_TOKENS[hostname]
    return {"message": f"DDNS entry for {hostname} removed"}
