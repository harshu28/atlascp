import httpx
from app.config import settings

BASE = f"{settings.pdns_api_url}/api/v1/servers/{settings.pdns_server}"
HEADERS = {"X-API-Key": settings.pdns_api_key, "Content-Type": "application/json"}


def _client() -> httpx.Client:
    return httpx.Client(headers=HEADERS, timeout=10)


def create_zone(domain: str, nameservers: list[str] = None):
    ns = nameservers or ["ns1.atlascp.io.", "ns2.atlascp.io."]
    payload = {
        "name": f"{domain}.",
        "kind": "Native",
        "nameservers": ns,
        "rrsets": [
            {"name": f"{domain}.", "type": "SOA", "ttl": 3600,
             "records": [{"content": f"{ns[0]} hostmaster.{domain}. 1 10800 3600 604800 300", "disabled": False}]},
        ],
    }
    with _client() as c:
        r = c.post(f"{BASE}/zones", json=payload)
        r.raise_for_status()


def delete_zone(domain: str):
    with _client() as c:
        c.delete(f"{BASE}/zones/{domain}.")


def list_records(domain: str) -> list[dict]:
    with _client() as c:
        r = c.get(f"{BASE}/zones/{domain}.")
        r.raise_for_status()
        return r.json().get("rrsets", [])


def add_record(domain: str, name: str, rtype: str, content: str, ttl: int = 3600, priority: int = None):
    record_content = f"{priority} {content}" if priority and rtype == "MX" else content
    payload = {"rrsets": [{"name": f"{name}.", "type": rtype, "ttl": ttl,
                            "changetype": "REPLACE",
                            "records": [{"content": record_content, "disabled": False}]}]}
    with _client() as c:
        r = c.patch(f"{BASE}/zones/{domain}.", json=payload)
        r.raise_for_status()


def delete_record(domain: str, name: str, rtype: str):
    payload = {"rrsets": [{"name": f"{name}.", "type": rtype, "changetype": "DELETE"}]}
    with _client() as c:
        r = c.patch(f"{BASE}/zones/{domain}.", json=payload)
        r.raise_for_status()


def get_zone(domain: str) -> dict:
    with _client() as c:
        r = c.get(f"{BASE}/zones/{domain}.")
        r.raise_for_status()
        return r.json()
