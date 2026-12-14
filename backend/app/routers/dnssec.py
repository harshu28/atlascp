"""DNSSEC via PowerDNS."""
import subprocess
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.deps import require_admin
from app.models.user import User
from app.config import settings

router = APIRouter(prefix="/dnssec", tags=["DNSSEC"])

PDNSUTIL = "/usr/bin/pdnsutil"

def _pdnsutil(args: list):
    r = subprocess.run([PDNSUTIL] + args, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()

class ZoneAction(BaseModel):
    zone: str

@router.post("/enable")
async def enable_dnssec(body: ZoneAction, _: User = Depends(require_admin)):
    ok, out, err = _pdnsutil(["secure-zone", body.zone])
    if ok:
        _pdnsutil(["rectify-zone", body.zone])
    return {"success": ok, "output": out if ok else err}

@router.post("/disable")
async def disable_dnssec(body: ZoneAction, _: User = Depends(require_admin)):
    ok, out, err = _pdnsutil(["disable-dnssec", body.zone])
    return {"success": ok, "output": out if ok else err}

@router.get("/ds-records/{zone}")
async def get_ds_records(zone: str, _: User = Depends(require_admin)):
    ok, out, err = _pdnsutil(["show-zone", zone])
    ds_records = [l for l in out.splitlines() if "DS" in l or "DNSKEY" in l]
    return {"zone": zone, "ds_records": ds_records, "raw": out}

@router.post("/rectify")
async def rectify_zone(body: ZoneAction, _: User = Depends(require_admin)):
    ok, out, err = _pdnsutil(["rectify-zone", body.zone])
    return {"success": ok, "output": out if ok else err}

@router.get("/status/{zone}")
async def dnssec_status(zone: str, _: User = Depends(require_admin)):
    ok, out, err = _pdnsutil(["show-zone", zone])
    enabled = "DNSSEC" in out or "KSK" in out
    return {"zone": zone, "enabled": enabled, "details": out}
