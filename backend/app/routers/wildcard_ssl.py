"""Wildcard SSL via Let's Encrypt DNS-01 challenge using PowerDNS."""
import subprocess, asyncio
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from app.core.deps import get_current_user
from app.models.user import User
from app.config import settings

router = APIRouter(prefix="/wildcard-ssl", tags=["Wildcard SSL"])

class WildcardRequest(BaseModel):
    domain: str
    email: str = ""

def _issue_wildcard(domain: str, email: str):
    contact = email or settings.letsencrypt_email
    r = subprocess.run([
        "certbot", "certonly", "--dns-rfc2136",
        "--dns-rfc2136-credentials", "/etc/letsencrypt/rfc2136.ini",
        "--dns-rfc2136-propagation-seconds", "30",
        "-d", domain, "-d", f"*.{domain}",
        "--non-interactive", "--agree-tos", "-m", contact,
    ], capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr

def _issue_wildcard_pdns(domain: str, email: str):
    contact = email or settings.letsencrypt_email
    r = subprocess.run([
        "certbot", "certonly",
        "--manual", "--preferred-challenges", "dns",
        "--manual-auth-hook", "/usr/local/bin/atlascp-dns-auth.sh",
        "--manual-cleanup-hook", "/usr/local/bin/atlascp-dns-cleanup.sh",
        "-d", domain, "-d", f"*.{domain}",
        "--non-interactive", "--agree-tos", "-m", contact,
    ], capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr

@router.post("/issue")
async def issue_wildcard(body: WildcardRequest, bg: BackgroundTasks, _: User = Depends(get_current_user)):
    bg.add_task(_async_issue, body.domain, body.email)
    return {"message": f"Wildcard SSL issuance started for *.{body.domain}. This runs in background (1–2 min)."}

def _async_issue(domain: str, email: str):
    ok, out = _issue_wildcard(domain, email)
    if not ok:
        ok, out = _issue_wildcard_pdns(domain, email)
    import logging; logging.getLogger("atlascp").info("Wildcard SSL %s: %s", domain, "OK" if ok else out)

@router.get("/status/{domain}")
async def wildcard_status(domain: str, _: User = Depends(get_current_user)):
    r = subprocess.run(["certbot", "certificates", "--domain", domain, "--domain", f"*.{domain}"],
                       capture_output=True, text=True)
    issued = "VALID" in r.stdout or "Certificate Name" in r.stdout
    expiry = ""
    for line in r.stdout.splitlines():
        if "Expiry Date" in line:
            expiry = line.strip()
    return {"domain": domain, "wildcard_issued": issued, "expiry": expiry, "raw": r.stdout[:500]}
