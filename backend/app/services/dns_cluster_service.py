"""
DNS clustering: sync zones to secondary PowerDNS servers (or any AXFR slave).
Primary server is the local PowerDNS (via REST API).
Secondaries receive zones via AXFR + notify.
"""
import httpx
from app.config import settings

SECONDARY_SERVERS: list[str] = []  # populate from settings or DB


def add_secondary(ip: str):
    if ip not in SECONDARY_SERVERS:
        SECONDARY_SERVERS.append(ip)


def remove_secondary(ip: str):
    if ip in SECONDARY_SERVERS:
        SECONDARY_SERVERS.remove(ip)


def configure_zone_for_axfr(domain: str, secondary_ips: list[str]) -> dict:
    """Add ALSO-NOTIFY and ALLOW-AXFR records to the zone on the primary."""
    headers = {"X-API-Key": settings.pdns_api_key}
    zone_id = f"{domain}."

    notify_ips = ";".join(secondary_ips)
    allow_axfr_ips = ";".join(secondary_ips)

    metadata = [
        {"kind": "ALSO-NOTIFY", "metadata": secondary_ips},
        {"kind": "ALLOW-AXFR-FROM", "metadata": secondary_ips},
    ]
    results = []
    for m in metadata:
        r = httpx.put(
            f"{settings.pdns_api_url}/zones/{zone_id}/metadata/{m['kind']}",
            headers=headers,
            json={"metadata": m["metadata"]},
        )
        results.append({"kind": m["kind"], "status": r.status_code})
    return {"domain": domain, "secondaries": secondary_ips, "results": results}


def notify_secondaries(domain: str) -> dict:
    """Send DNS NOTIFY to trigger AXFR on secondaries."""
    headers = {"X-API-Key": settings.pdns_api_key}
    zone_id = f"{domain}."
    r = httpx.put(
        f"{settings.pdns_api_url}/zones/{zone_id}/notify",
        headers=headers
    )
    return {"domain": domain, "status": r.status_code}


def get_cluster_status() -> dict:
    return {
        "primary": settings.pdns_api_url,
        "secondaries": SECONDARY_SERVERS,
        "total_secondaries": len(SECONDARY_SERVERS),
    }
