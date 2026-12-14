import os
import subprocess
from app.config import settings

NGINX_SITES_AVAILABLE = getattr(settings, "nginx_sites_available", "/etc/nginx/sites-available")
NGINX_SITES_ENABLED = getattr(settings, "nginx_sites_dir", "/etc/nginx/sites-enabled")

# Security headers snippet included in every vhost
_SECURITY_HEADERS = """\
    add_header X-Frame-Options           "SAMEORIGIN"              always;
    add_header X-Content-Type-Options    "nosniff"                 always;
    add_header X-XSS-Protection          "1; mode=block"           always;
    add_header Referrer-Policy           "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy        "camera=(), microphone=(), geolocation=()" always;
"""

_HSTS_HEADER = """\
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
"""

HTTP_TEMPLATE = """\
server {{
    listen 80;
    server_name {domain} www.{domain};
    root {doc_root};
    index index.php index.html index.htm;

    # Let's Encrypt webroot challenge
    location ^~ /.well-known/acme-challenge/ {{
        root /var/www/letsencrypt;
        default_type "text/plain";
    }}

    access_log /var/log/nginx/{domain}.access.log;
    error_log  /var/log/nginx/{domain}.error.log;

{security_headers}
    location / {{
        try_files $uri $uri/ /index.php?$query_string;
    }}

    location ~ \\.php$ {{
        include snippets/fastcgi-php.conf;
        fastcgi_pass unix:/run/php/php{php_ver}-fpm.sock;
    }}

    location ~ /\\.ht {{
        deny all;
    }}
}}
"""

HTTPS_TEMPLATE = """\
server {{
    listen 80;
    server_name {domain} www.{domain};

    location ^~ /.well-known/acme-challenge/ {{
        root /var/www/letsencrypt;
        default_type "text/plain";
    }}

    location / {{
        return 301 https://$host$request_uri;
    }}
}}

server {{
    listen 443 ssl http2;
    server_name {domain} www.{domain};
    root {doc_root};
    index index.php index.html index.htm;

    ssl_certificate           {cert};
    ssl_certificate_key       {key};
    ssl_protocols             TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers on;
    ssl_ciphers               ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES128-GCM-SHA256;
    ssl_session_timeout       1d;
    ssl_session_cache         shared:SSL:50m;
    ssl_stapling              on;
    ssl_stapling_verify       on;

    access_log /var/log/nginx/{domain}.access.log;
    error_log  /var/log/nginx/{domain}.error.log;

{security_headers}{hsts_header}
    location / {{
        try_files $uri $uri/ /index.php?$query_string;
    }}

    location ~ \\.php$ {{
        include snippets/fastcgi-php.conf;
        fastcgi_pass unix:/run/php/php{php_ver}-fpm.sock;
    }}

    location ~ /\\.ht {{
        deny all;
    }}
}}
"""


def _config_path(domain: str) -> str:
    return os.path.join(NGINX_SITES_AVAILABLE, domain)


def _enabled_path(domain: str) -> str:
    return os.path.join(NGINX_SITES_ENABLED, domain)


def create_vhost(domain: str, doc_root: str, php_version: str = "8.2"):
    os.makedirs("/var/www/letsencrypt/.well-known/acme-challenge", exist_ok=True)
    config = HTTP_TEMPLATE.format(
        domain=domain, doc_root=doc_root, php_ver=php_version,
        security_headers=_SECURITY_HEADERS
    )
    with open(_config_path(domain), "w") as f:
        f.write(config)
    if not os.path.exists(_enabled_path(domain)):
        os.symlink(_config_path(domain), _enabled_path(domain))
    reload_nginx()


def enable_ssl(domain: str, doc_root: str, cert: str, key: str, php_version: str = "8.2"):
    config = HTTPS_TEMPLATE.format(
        domain=domain, doc_root=doc_root, cert=cert, key=key, php_ver=php_version,
        security_headers=_SECURITY_HEADERS, hsts_header=_HSTS_HEADER
    )
    with open(_config_path(domain), "w") as f:
        f.write(config)
    reload_nginx()


def delete_vhost(domain: str):
    for path in (_enabled_path(domain), _config_path(domain)):
        if os.path.exists(path):
            os.remove(path)
    reload_nginx()


def add_error_pages(domain: str, error_map: dict[int, str]):
    """Inject custom error page directives into an existing vhost config."""
    conf_path = _config_path(domain)
    if not os.path.exists(conf_path):
        return
    with open(conf_path, "r") as f:
        content = f.read()
    directives = "\n".join(f"    error_page {code} {page};" for code, page in error_map.items())
    content = content.replace("    location ~ /\\.ht {", directives + "\n\n    location ~ /\\.ht {", 1)
    with open(conf_path, "w") as f:
        f.write(content)
    reload_nginx()


def _nginx_bin():
    for p in ("/usr/sbin/nginx", "/usr/bin/nginx", "nginx"):
        import shutil
        if shutil.which(p) or p.startswith("/"):
            return p
    return "nginx"


def reload_nginx():
    nginx = _nginx_bin()
    r = subprocess.run([nginx, "-t"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"nginx -t failed: {r.stderr.decode()}")
    subprocess.run(["systemctl", "reload", "nginx"], check=True, capture_output=True)
