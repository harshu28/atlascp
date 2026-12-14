"""
EasyApache equivalent — manage PHP versions and extensions system-wide.
Maps to 'php:easapache' in cPanel. Runs apt for Ubuntu/Debian.
"""
import subprocess
import os


AVAILABLE_PHP_VERSIONS = ["7.4", "8.0", "8.1", "8.2", "8.3"]

COMMON_EXTENSIONS = [
    "bcmath", "bz2", "calendar", "curl", "dba", "enchant", "gd",
    "gmp", "imap", "intl", "ldap", "mbstring", "mysql", "mysqli",
    "opcache", "pcov", "pdo", "pdo-mysql", "pdo-pgsql", "pgsql",
    "redis", "soap", "sqlite3", "xdebug", "xml", "xmlrpc", "xsl",
    "yaml", "zip", "zstd",
]


def get_installed_php_versions() -> list[dict]:
    versions = []
    for v in AVAILABLE_PHP_VERSIONS:
        result = subprocess.run([f"php{v}", "--version"], capture_output=True, text=True)
        versions.append({"version": v, "installed": result.returncode == 0,
                          "output": result.stdout.splitlines()[0] if result.returncode == 0 else None})
    return versions


def install_php_version(version: str) -> dict:
    if version not in AVAILABLE_PHP_VERSIONS:
        return {"error": f"Unsupported version: {version}"}
    packages = [f"php{version}", f"php{version}-fpm", f"php{version}-common",
                f"php{version}-cli", f"php{version}-mysql", f"php{version}-curl",
                f"php{version}-gd", f"php{version}-mbstring", f"php{version}-xml",
                f"php{version}-zip", f"php{version}-opcache"]
    result = subprocess.run(["apt-get", "install", "-y"] + packages, capture_output=True, text=True)
    return {"version": version, "installed": result.returncode == 0, "output": result.stdout[-500:]}


def remove_php_version(version: str) -> dict:
    result = subprocess.run(["apt-get", "remove", "-y", f"php{version}*"], capture_output=True, text=True)
    return {"version": version, "removed": result.returncode == 0}


def get_extensions(php_ver: str) -> list[dict]:
    result = subprocess.run([f"php{php_ver}", "-m"], capture_output=True, text=True)
    installed = {m.strip().lower() for m in result.stdout.splitlines() if m.strip()}
    return [{"extension": ext, "installed": ext in installed} for ext in COMMON_EXTENSIONS]


def install_extension(php_ver: str, extension: str) -> dict:
    result = subprocess.run(["apt-get", "install", "-y", f"php{php_ver}-{extension}"],
                            capture_output=True, text=True)
    if result.returncode == 0:
        subprocess.run(["systemctl", "reload", f"php{php_ver}-fpm"], capture_output=True)
    return {"version": php_ver, "extension": extension, "installed": result.returncode == 0}


def remove_extension(php_ver: str, extension: str) -> dict:
    result = subprocess.run(["apt-get", "remove", "-y", f"php{php_ver}-{extension}"],
                            capture_output=True, text=True)
    if result.returncode == 0:
        subprocess.run(["systemctl", "reload", f"php{php_ver}-fpm"], capture_output=True)
    return {"version": php_ver, "extension": extension, "removed": result.returncode == 0}


def get_global_php_ini(php_ver: str) -> dict:
    ini_path = f"/etc/php/{php_ver}/fpm/php.ini"
    if not os.path.exists(ini_path):
        return {"error": "php.ini not found"}
    with open(ini_path) as f:
        content = f.read()
    settings = {}
    for line in content.splitlines():
        line = line.strip()
        if line and not line.startswith(";") and "=" in line:
            k, _, v = line.partition("=")
            settings[k.strip()] = v.strip()
    return {"version": php_ver, "settings": settings}


def set_global_php_ini(php_ver: str, key: str, value: str) -> dict:
    ini_path = f"/etc/php/{php_ver}/fpm/php.ini"
    if not os.path.exists(ini_path):
        return {"error": "php.ini not found"}
    with open(ini_path) as f:
        lines = f.readlines()
    new_lines = []
    replaced = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(key) and "=" in stripped:
            new_lines.append(f"{key} = {value}\n")
            replaced = True
        else:
            new_lines.append(line)
    if not replaced:
        new_lines.append(f"\n{key} = {value}\n")
    with open(ini_path, "w") as f:
        f.writelines(new_lines)
    subprocess.run(["systemctl", "reload", f"php{php_ver}-fpm"], capture_output=True)
    return {"version": php_ver, "key": key, "value": value, "applied": True}
