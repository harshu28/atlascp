import os
import subprocess
from app.config import settings

NGINX_IP_BLOCK_FILE = "/etc/nginx/conf.d/atlascp_blocked_ips.conf"


def _reload_nginx():
    subprocess.run(["systemctl", "reload", "nginx"], capture_output=True)


def block_ip(ip_address: str):
    existing = _load_blocked_ips()
    if ip_address not in existing:
        existing.append(ip_address)
        _save_blocked_ips(existing)
        _reload_nginx()


def unblock_ip(ip_address: str):
    existing = _load_blocked_ips()
    if ip_address in existing:
        existing.remove(ip_address)
        _save_blocked_ips(existing)
        _reload_nginx()


def _load_blocked_ips() -> list[str]:
    if not os.path.exists(NGINX_IP_BLOCK_FILE):
        return []
    ips = []
    with open(NGINX_IP_BLOCK_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if line.startswith("deny "):
                ips.append(line.replace("deny ", "").replace(";", "").strip())
    return ips


def _save_blocked_ips(ips: list[str]):
    with open(NGINX_IP_BLOCK_FILE, "w") as f:
        for ip in ips:
            f.write(f"deny {ip};\n")
        f.write("allow all;\n")


def get_fail2ban_status() -> dict:
    import shutil
    if not shutil.which("fail2ban-client"):
        return {"available": False, "jails": [], "message": "fail2ban not installed"}
    try:
        result = subprocess.run(["fail2ban-client", "status"], capture_output=True, text=True, timeout=5)
        if result.returncode != 0:
            return {"available": False, "jails": [], "message": result.stderr}
        jails = []
        for line in result.stdout.splitlines():
            if "Jail list:" in line:
                jail_list = line.split(":", 1)[1].strip()
                jails = [j.strip() for j in jail_list.split(",") if j.strip()]
        return {"available": True, "jails": jails, "raw": result.stdout}
    except Exception as e:
        return {"available": False, "jails": [], "message": str(e)}


def get_jail_status(jail: str) -> dict:
    result = subprocess.run(["fail2ban-client", "status", jail], capture_output=True, text=True)
    if result.returncode != 0:
        return {"error": result.stderr}
    return {"jail": jail, "output": result.stdout}


def fail2ban_ban_ip(jail: str, ip: str):
    subprocess.run(["fail2ban-client", "set", jail, "banip", ip], capture_output=True)


def fail2ban_unban_ip(jail: str, ip: str):
    subprocess.run(["fail2ban-client", "set", jail, "unbanip", ip], capture_output=True)


def add_hotlink_protection(domain: str, allowed_domains: list[str]):
    conf_path = os.path.join(settings.nginx_sites_available, domain)
    if not os.path.exists(conf_path):
        return

    with open(conf_path, "r") as f:
        content = f.read()

    allowed = " ".join(f'"{d}"' for d in allowed_domains)
    hotlink_block = f"""
    location ~* \\.(jpg|jpeg|png|gif|webp|svg|ico|css|js)$ {{
        valid_referers none blocked {allowed};
        if ($invalid_referer) {{
            return 403;
        }}
    }}
"""
    if "valid_referers" not in content:
        content = content.replace("location ~ /\\.ht {", hotlink_block + "\n    location ~ /\\.ht {")
        with open(conf_path, "w") as f:
            f.write(content)
        _reload_nginx()


def add_password_protection(directory: str, username: str, password: str):
    htpasswd_file = f"{directory}/.htpasswd"
    subprocess.run(["htpasswd", "-bc", htpasswd_file, username, password], capture_output=True)
    htaccess = f"{directory}/.htaccess"
    with open(htaccess, "w") as f:
        f.write(f"AuthType Basic\nAuthName \"Protected\"\nAuthUserFile {htpasswd_file}\nRequire valid-user\n")


def get_modsecurity_status() -> dict:
    result = subprocess.run(["nginx", "-V"], capture_output=True, text=True)
    enabled = "modsecurity" in result.stderr.lower()
    return {"available": enabled, "status": "active" if enabled else "not_installed"}
