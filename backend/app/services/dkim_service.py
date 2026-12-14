import os
import subprocess
from app.services.powerdns import add_record

DKIM_DIR = "/etc/opendkim/keys"


def generate_dkim_keys(domain: str, selector: str = "default") -> dict:
    domain_dir = os.path.join(DKIM_DIR, domain)
    os.makedirs(domain_dir, exist_ok=True)
    subprocess.run(
        ["opendkim-genkey", "-b", "2048", "-d", domain, "-D", domain_dir, "-s", selector, "-v"],
        capture_output=True, check=True
    )
    public_key_txt = os.path.join(domain_dir, f"{selector}.txt")
    public_key = ""
    if os.path.exists(public_key_txt):
        with open(public_key_txt) as f:
            content = f.read()
        parts = content.split('"')
        public_key = "".join(parts[1::2])
    return {"domain": domain, "selector": selector, "public_key": public_key}


def publish_dns_records(domain: str, selector: str, public_key: str, mail_ip: str, dmarc_email: str):
    add_record(domain, f"{selector}._domainkey.{domain}.", "TXT", f"v=DKIM1; k=rsa; p={public_key}", 3600)
    add_record(domain, f"{domain}.", "TXT", f"v=spf1 ip4:{mail_ip} a mx ~all", 3600)
    add_record(domain, f"_dmarc.{domain}.", "TXT", f"v=DMARC1; p=none; rua=mailto:{dmarc_email}; fo=1", 3600)


def configure_opendkim(domain: str, selector: str = "default"):
    key_path = os.path.join(DKIM_DIR, domain, f"{selector}.private")
    for path, line in [
        ("/etc/opendkim/KeyTable", f"{selector}._domainkey.{domain} {domain}:{selector}:{key_path}\n"),
        ("/etc/opendkim/SigningTable", f"*@{domain} {selector}._domainkey.{domain}\n"),
        ("/etc/opendkim/TrustedHosts", f"{domain}\n"),
    ]:
        if os.path.exists(path):
            with open(path, "r") as f:
                existing = f.read()
            if domain not in existing:
                with open(path, "a") as f:
                    f.write(line)
    subprocess.run(["systemctl", "reload", "opendkim"], capture_output=True)


def get_dkim_status(domain: str, selector: str = "default") -> dict:
    private_key = os.path.join(DKIM_DIR, domain, f"{selector}.private")
    return {"domain": domain, "selector": selector, "keys_exist": os.path.exists(private_key)}
