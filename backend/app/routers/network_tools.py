import subprocess, asyncio
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/network-tools", tags=["Network Tools"])

class LookupReq(BaseModel):
    target: str
    record_type: str = "A"

class PingReq(BaseModel):
    host: str
    count: int = 4

class TraceReq(BaseModel):
    host: str

class PortCheckReq(BaseModel):
    host: str
    port: int

def _safe_host(host: str) -> str:
    import re
    host = host.strip()
    if not re.match(r'^[a-zA-Z0-9.\-]+$', host):
        raise ValueError("Invalid hostname")
    return host

@router.post("/dig")
async def dig(body: LookupReq, _: User = Depends(get_current_user)):
    host = _safe_host(body.target)
    allowed_types = {"A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA", "PTR", "SRV"}
    rtype = body.record_type.upper()
    if rtype not in allowed_types:
        rtype = "A"
    r = subprocess.run(["dig", "+noall", "+answer", "+stats", rtype, host],
                       capture_output=True, text=True, timeout=10)
    return {"query": f"dig {rtype} {host}", "output": r.stdout.strip(), "error": r.stderr.strip()}

@router.post("/ping")
async def ping(body: PingReq, _: User = Depends(get_current_user)):
    host = _safe_host(body.host)
    count = max(1, min(body.count, 10))
    r = subprocess.run(["ping", "-c", str(count), "-W", "2", host],
                       capture_output=True, text=True, timeout=30)
    return {"host": host, "output": r.stdout.strip(), "reachable": r.returncode == 0}

@router.post("/traceroute")
async def traceroute(body: TraceReq, _: User = Depends(get_current_user)):
    host = _safe_host(body.host)
    r = subprocess.run(["traceroute", "-m", "20", "-w", "2", host],
                       capture_output=True, text=True, timeout=60)
    return {"host": host, "output": r.stdout.strip()}

@router.post("/port-check")
async def port_check(body: PortCheckReq, _: User = Depends(get_current_user)):
    host = _safe_host(body.host)
    port = body.port
    if not 1 <= port <= 65535:
        return {"error": "Invalid port"}
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    try:
        s.connect((host, port))
        s.close()
        return {"host": host, "port": port, "open": True}
    except Exception:
        return {"host": host, "port": port, "open": False}

@router.post("/whois")
async def whois(body: LookupReq, _: User = Depends(get_current_user)):
    host = _safe_host(body.target)
    r = subprocess.run(["whois", host], capture_output=True, text=True, timeout=15)
    return {"domain": host, "output": r.stdout.strip()[:3000]}
