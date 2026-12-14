from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List
from app.core.deps import require_admin
from app.models.user import User
from app.services import dns_cluster_service

router = APIRouter(prefix="/dns-cluster", tags=["DNS Clustering"])

class SecondaryServer(BaseModel):
    ip: str

class ZoneSync(BaseModel):
    domain: str
    secondary_ips: List[str]

@router.get("/status")
async def cluster_status(_: User = Depends(require_admin)):
    return dns_cluster_service.get_cluster_status()

@router.post("/add-secondary")
async def add_secondary(body: SecondaryServer, _: User = Depends(require_admin)):
    dns_cluster_service.add_secondary(body.ip)
    return {"message": f"Secondary {body.ip} added"}

@router.post("/remove-secondary")
async def remove_secondary(body: SecondaryServer, _: User = Depends(require_admin)):
    dns_cluster_service.remove_secondary(body.ip)
    return {"message": f"Secondary {body.ip} removed"}

@router.post("/sync-zone")
async def sync_zone(body: ZoneSync, _: User = Depends(require_admin)):
    result = dns_cluster_service.configure_zone_for_axfr(body.domain, body.secondary_ips)
    return result

@router.post("/notify/{domain}")
async def notify(domain: str, _: User = Depends(require_admin)):
    return dns_cluster_service.notify_secondaries(domain)
