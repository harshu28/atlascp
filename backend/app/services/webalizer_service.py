import os
import subprocess
from app.config import settings

WEBALIZER_CONF_DIR = "/etc/webalizer"
STATS_DIR = "/var/www/webalizer"


def generate_stats(domain: str) -> dict:
    conf_path = os.path.join(WEBALIZER_CONF_DIR, f"{domain}.conf")
    out_dir = os.path.join(STATS_DIR, domain)
    log_path = f"/var/log/nginx/{domain}.access.log"

    os.makedirs(out_dir, exist_ok=True)

    if not os.path.exists(conf_path):
        _write_conf(domain, log_path, out_dir, conf_path)

    result = subprocess.run(["webalizer", "-c", conf_path], capture_output=True, text=True)
    return {
        "domain": domain,
        "output_dir": out_dir,
        "stats_url": f"https://{settings.panel_domain}/stats/{domain}/",
        "returncode": result.returncode,
        "stderr": result.stderr[:500] if result.stderr else "",
    }


def _write_conf(domain: str, log_path: str, out_dir: str, conf_path: str):
    conf = f"""LogFile {log_path}
LogType clf
OutputDir {out_dir}
HostName {domain}
PageType htm*
PageType php*
HideURL *.gif
HideURL *.jpg
HideURL *.png
HideURL *.css
HideURL *.ico
HideURL *.js
HideAgent robots
Quiet yes
"""
    with open(conf_path, "w") as f:
        f.write(conf)


def get_awstats_data(domain: str) -> dict:
    conf_path = f"/etc/awstats/awstats.{domain}.conf"
    if not os.path.exists(conf_path):
        _write_awstats_conf(domain, conf_path)

    result = subprocess.run(
        ["awstats", f"-config={domain}", "-output", "-staticlinks"],
        capture_output=True, text=True
    )
    return {
        "domain": domain,
        "available": result.returncode == 0,
        "data": result.stdout[:2000] if result.returncode == 0 else "",
    }


def _write_awstats_conf(domain: str, conf_path: str):
    conf = f"""LogFile="/var/log/nginx/{domain}.access.log"
LogFormat="%host %other %logname %time1 %methodurl %code %bytesd %refererquot %uaquot"
SiteDomain="{domain}"
HostAliases="www.{domain}"
DNSLookup=0
DirData="/var/lib/awstats"
DirIcons="/usr/share/awstats/icon"
AllowAccessFromWebToAuthenticatedUsersOnly=0
"""
    os.makedirs(os.path.dirname(conf_path), exist_ok=True)
    with open(conf_path, "w") as f:
        f.write(conf)
