import subprocess
import os
from datetime import datetime
from app.config import settings


def issue_certificate(domain: str, email: str) -> dict:
    cmd = [
        "certbot", "certonly", "--webroot",
        "-w", settings.certbot_webroot,
        "-d", domain, "-d", f"www.{domain}",
        "--email", email,
        "--agree-tos", "--non-interactive", "--quiet",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Certbot failed: {result.stderr}")

    cert_dir = os.path.join(settings.ssl_cert_dir, domain)
    return {
        "cert_path": os.path.join(cert_dir, "fullchain.pem"),
        "key_path": os.path.join(cert_dir, "privkey.pem"),
        "chain_path": os.path.join(cert_dir, "chain.pem"),
    }


def renew_certificate(domain: str):
    cmd = ["certbot", "renew", "--cert-name", domain, "--quiet", "--non-interactive"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Certbot renew failed: {result.stderr}")


def revoke_certificate(domain: str):
    cert_path = os.path.join(settings.ssl_cert_dir, domain, "cert.pem")
    cmd = ["certbot", "revoke", "--cert-path", cert_path, "--non-interactive", "--quiet"]
    subprocess.run(cmd, capture_output=True, text=True)
    cmd_delete = ["certbot", "delete", "--cert-name", domain, "--non-interactive"]
    subprocess.run(cmd_delete, capture_output=True, text=True)


def get_expiry_date(domain: str) -> datetime | None:
    cert_path = os.path.join(settings.ssl_cert_dir, domain, "cert.pem")
    if not os.path.exists(cert_path):
        return None
    result = subprocess.run(
        ["openssl", "x509", "-enddate", "-noout", "-in", cert_path],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        return None
    date_str = result.stdout.strip().replace("notAfter=", "")
    try:
        return datetime.strptime(date_str, "%b %d %H:%M:%S %Y %Z")
    except ValueError:
        return None
