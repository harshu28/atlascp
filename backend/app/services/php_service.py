import os
import subprocess
import configparser

PHP_FPM_POOL_DIR = "/etc/php/{ver}/fpm/pool.d"
PHP_INI_DIR = "/etc/php/{ver}/fpm/conf.d"


def _pool_path(domain: str, php_ver: str) -> str:
    return os.path.join(PHP_FPM_POOL_DIR.format(ver=php_ver), f"{domain}.conf")


def create_php_pool(domain: str, username: str, php_ver: str = "8.2"):
    pool_conf = f"""[{domain}]
user = {username}
group = {username}
listen = /run/php/{php_ver}-fpm-{domain}.sock
listen.owner = www-data
listen.group = www-data
pm = dynamic
pm.max_children = 5
pm.start_servers = 2
pm.min_spare_servers = 1
pm.max_spare_servers = 3
php_admin_value[error_log] = /var/log/php/{domain}_error.log
php_admin_flag[log_errors] = on
"""
    path = _pool_path(domain, php_ver)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(pool_conf)
    subprocess.run(["systemctl", "reload", f"php{php_ver}-fpm"], capture_output=True)


def delete_php_pool(domain: str, php_ver: str = "8.2"):
    path = _pool_path(domain, php_ver)
    if os.path.exists(path):
        os.remove(path)
    subprocess.run(["systemctl", "reload", f"php{php_ver}-fpm"], capture_output=True)


def set_php_ini(domain: str, php_ver: str, settings_dict: dict):
    """Write per-domain PHP ini overrides into the pool conf."""
    path = _pool_path(domain, php_ver)
    if not os.path.exists(path):
        return
    with open(path, "r") as f:
        content = f.read()
    ini_lines = ""
    for k, v in settings_dict.items():
        ini_lines += f"php_admin_value[{k}] = {v}\n"
    if "# atlascp-ini-start" in content:
        import re
        content = re.sub(r"# atlascp-ini-start.*# atlascp-ini-end\n", "", content, flags=re.DOTALL)
    content += f"\n# atlascp-ini-start\n{ini_lines}# atlascp-ini-end\n"
    with open(path, "w") as f:
        f.write(content)
    subprocess.run(["systemctl", "reload", f"php{php_ver}-fpm"], capture_output=True)


def get_php_versions() -> list[str]:
    versions = []
    for v in ["7.4", "8.0", "8.1", "8.2", "8.3"]:
        result = subprocess.run([f"php{v}", "--version"], capture_output=True)
        if result.returncode == 0:
            versions.append(v)
    return versions


def get_installed_extensions(php_ver: str) -> list[str]:
    result = subprocess.run([f"php{php_ver}", "-m"], capture_output=True, text=True)
    return [line.strip() for line in result.stdout.splitlines() if line.strip() and not line.startswith("[")]


def install_extension(php_ver: str, extension: str):
    subprocess.run(["apt-get", "install", "-y", f"php{php_ver}-{extension}"], capture_output=True)
    subprocess.run(["systemctl", "reload", f"php{php_ver}-fpm"], capture_output=True)
