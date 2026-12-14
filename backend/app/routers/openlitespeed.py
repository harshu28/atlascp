"""
OpenLiteSpeed (OLS) integration — free, open-source web server.
3–6× faster than Nginx for PHP-heavy sites. Optional alternative to Nginx.
Built-in LSCache plugin for WordPress/Joomla acceleration.
HTTP/3 (QUIC) support natively.
"""
import subprocess, os, json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core.deps import require_admin, get_current_user
from app.models.user import User

router = APIRouter(prefix="/openlitespeed", tags=["OpenLiteSpeed"])

OLS_ROOT = "/usr/local/lsws"
OLS_CONF = f"{OLS_ROOT}/conf/httpd_config.xml"
OLS_VHOSTS = f"{OLS_ROOT}/conf/vhosts"
OLS_ADMIN_PORT = 7080


def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()


class OLSVhostCreate(BaseModel):
    domain: str
    document_root: str
    php_version: str = "8.2"
    enable_lscache: bool = True


class WebServerSwitch(BaseModel):
    domain: str
    server: str


@router.get("/status")
async def ols_status(_: User = Depends(require_admin)):
    ok, out, _ = _run("systemctl is-active lsws 2>/dev/null || /usr/local/lsws/bin/lswsctrl status 2>/dev/null")
    ok2, ver, _ = _run(f"{OLS_ROOT}/bin/openlitespeed -v 2>/dev/null | head -1")
    ok3, _, _ = _run("which openlitespeed 2>/dev/null || ls /usr/local/lsws/bin/openlitespeed 2>/dev/null")
    return {
        "installed": ok3,
        "active": ok,
        "version": ver,
        "admin_url": f"https://YOUR_SERVER:{OLS_ADMIN_PORT}",
        "note": "OLS admin panel at port 7080 (HTTPS)"
    }


@router.post("/install")
async def install_ols(_: User = Depends(require_admin)):
    install_script = """#!/bin/bash
# Install OpenLiteSpeed
wget -qO - http://rpms.litespeedtech.com/debian/enable_lst_debian_repo.sh | bash 2>/dev/null || \
  (curl -fsSL https://repo.litespeed.sh | bash 2>/dev/null)
apt-get install -y openlitespeed 2>/dev/null || yum install -y openlitespeed 2>/dev/null
# Install PHP via LSPHP
apt-get install -y lsphp82 lsphp82-common lsphp82-curl lsphp82-mysql lsphp82-opcache 2>/dev/null || true
systemctl enable lsws && systemctl start lsws
"""
    with open("/tmp/install_ols.sh", "w") as f: f.write(install_script)
    ok, out, err = _run("bash /tmp/install_ols.sh 2>&1")
    return {"success": ok, "output": out[-500:] if ok else err[-500:],
            "note": "OLS admin: https://YOUR_SERVER:7080 (default admin/123456 — change immediately!)"}


@router.post("/vhost/create")
async def create_vhost(body: OLSVhostCreate, _: User = Depends(require_admin)):
    vhost_dir = os.path.join(OLS_VHOSTS, body.domain)
    os.makedirs(os.path.join(vhost_dir, "conf"), exist_ok=True)
    os.makedirs(body.document_root, exist_ok=True)

    lscache_block = ""
    if body.enable_lscache:
        lscache_block = """
  module mod_lscache {
    ls_enabled 1
    checkPrivateCache 1
    checkPublicCache 1
    maxCacheObjSize 10000000
    maxStaleAge 200
    qsCache 1
    reqCookieCache 0
    respCookieCache 0
    ignorereqcachectrl 1
    ignorerespccctrl 0
  }"""

    vhost_conf = f"""<?xml version="1.0" encoding="UTF-8"?>
<virtualHostConfig>
  <docRoot>{body.document_root}</docRoot>
  <enableGzip>1</enableGzip>
  <enableBr>1</enableBr>
  <index>
    <useServer>0</useServer>
    <indexFiles>index.php, index.html</indexFiles>
  </index>
  <errorPages>
    <errorPage>
      <errCode>404</errCode>
      <url>/404.html</url>
    </errorPage>
  </errorPages>
  <scripthandler>
    <add>
      <suffix>php</suffix>
      <type>lsapi</type>
      <handler>lsphp{body.php_version.replace('.', '')}</handler>
    </add>
  </scripthandler>
  <rewrite>
    <enable>1</enable>
    <rules><![CDATA[
RewriteEngine On
RewriteCond %{{REQUEST_FILENAME}} !-f
RewriteCond %{{REQUEST_FILENAME}} !-d
RewriteRule ^ /index.php [QSA,L]
    ]]></rules>
  </rewrite>
  <security>
    <accessControl>
      <allow>ALL</allow>
    </accessControl>
  </security>
  {lscache_block}
</virtualHostConfig>
"""
    with open(os.path.join(vhost_dir, "conf", "vhost.xml"), "w") as f:
        f.write(vhost_conf)
    _run(f"{OLS_ROOT}/bin/lswsctrl graceful 2>/dev/null || systemctl reload lsws 2>/dev/null || true")
    return {"domain": body.domain, "document_root": body.document_root,
            "lscache_enabled": body.enable_lscache, "php_version": body.php_version}


@router.delete("/vhost/{domain}")
async def delete_vhost(domain: str, _: User = Depends(require_admin)):
    import shutil
    vhost_dir = os.path.join(OLS_VHOSTS, domain)
    if os.path.isdir(vhost_dir): shutil.rmtree(vhost_dir)
    _run(f"{OLS_ROOT}/bin/lswsctrl graceful 2>/dev/null || true")
    return {"message": f"OLS vhost {domain} removed"}


@router.post("/restart")
async def restart_ols(_: User = Depends(require_admin)):
    ok, out, err = _run(f"{OLS_ROOT}/bin/lswsctrl restart 2>&1 || systemctl restart lsws 2>&1")
    return {"success": ok, "output": out + err}


@router.post("/lscache/flush/{domain}")
async def flush_lscache(domain: str, _: User = Depends(require_admin)):
    ok, out, err = _run(f"curl -sf 'http://localhost/wp-admin/admin-ajax.php?action=litespeed_purge_all' 2>/dev/null; "
                        f"rm -rf /tmp/lscache/{domain}/* 2>/dev/null; "
                        f"find {OLS_ROOT}/cachedata -name '{domain}' -exec rm -rf {{}} \\; 2>/dev/null")
    return {"message": f"LSCache flushed for {domain}"}


@router.get("/compare")
async def compare_web_servers(_: User = Depends(require_admin)):
    return {
        "nginx": {
            "type": "Event-driven async",
            "php_handling": "PHP-FPM via FastCGI (separate process pool)",
            "http3": "Requires nginx-quic build (not in standard repos)",
            "caching": "FastCGI cache (needs manual config)",
            "htaccess": "Not supported (use nginx.conf directives)",
            "lscache": "Not available",
            "best_for": "High-concurrency, reverse proxy, Node.js/Python apps",
            "cost": "Free (Open Source)",
        },
        "openlitespeed": {
            "type": "Event-driven async",
            "php_handling": "LSAPI (much faster than FastCGI — shared memory)",
            "http3": "Built-in QUIC/HTTP3 support",
            "caching": "LSCache built-in (best-in-class for WordPress/Joomla)",
            "htaccess": "Full .htaccess compatibility",
            "lscache": "Free LSCache plugin — zero-config WordPress caching",
            "best_for": "PHP-heavy sites, WordPress, Joomla, e-commerce",
            "cost": "Free (Open Source)",
            "speed_vs_nginx": "3–6× faster for PHP workloads (LSAPI vs FastCGI)",
        },
        "recommendation": "Run both: OLS for PHP/WordPress domains, Nginx as reverse proxy for Node.js/Python apps. Use Nginx on port 80/443 as front-end proxy to OLS on port 8080 for mixed environments."
    }
