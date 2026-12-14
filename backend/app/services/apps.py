import os, subprocess, urllib.request, tarfile, zipfile, shutil, secrets, string
from app.config import settings
from app.services import mysql_service

WP_LATEST = "https://wordpress.org/latest.tar.gz"
JOOMLA_LATEST = "https://downloads.joomla.org/cms/joomla5/latest/Joomla_5-Stable-Full_Package.tar.bz2"
DRUPAL_LATEST = "https://www.drupal.org/download-latest/tar.gz"
OPENCART_URL = "https://github.com/opencart/opencart/releases/download/4.0.2.3/opencart-4.0.2.3.zip"


def _random_suffix(n=8) -> str:
    return ''.join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(n))


def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout, r.stderr


def install_wordpress(domain, install_path, db_name, db_user, db_password,
                      site_title, admin_user, admin_password, admin_email):
    tmp = f"/tmp/wp_{_random_suffix()}.tar.gz"
    urllib.request.urlretrieve(WP_LATEST, tmp)
    extract_dir = f"/tmp/wp_{_random_suffix()}"
    with tarfile.open(tmp, "r:gz") as tar:
        tar.extractall(extract_dir)
    wp_src = os.path.join(extract_dir, "wordpress")
    if os.path.exists(install_path): shutil.rmtree(install_path)
    shutil.copytree(wp_src, install_path)
    os.remove(tmp); shutil.rmtree(extract_dir)
    mysql_service.create_database(db_name)
    mysql_service.create_db_user(db_user, db_password)
    mysql_service.grant_privileges(db_user, db_name)
    with open(os.path.join(install_path, "wp-config-sample.php")) as f:
        content = f.read()
    for k, v in [("database_name_here", db_name), ("username_here", db_user),
                 ("password_here", db_password), ("localhost", settings.mysql_host),
                 ("put your unique phrase here", _random_suffix(64))]:
        content = content.replace(k, v, 1)
    with open(os.path.join(install_path, "wp-config.php"), "w") as f:
        f.write(content)
    subprocess.run(["wp", "--allow-root", f"--path={install_path}", "core", "install",
                    f"--url=https://{domain}", f"--title={site_title}",
                    f"--admin_user={admin_user}", f"--admin_password={admin_password}",
                    f"--admin_email={admin_email}", "--skip-email"], capture_output=True, text=True)
    return {"install_path": install_path, "db_name": db_name, "db_user": db_user,
            "admin_password": admin_password, "app_url": f"https://{domain}"}


def install_joomla(domain, install_path, db_name, db_user, db_password):
    tmp = f"/tmp/joomla_{_random_suffix()}.tar.bz2"
    urllib.request.urlretrieve(JOOMLA_LATEST, tmp)
    os.makedirs(install_path, exist_ok=True)
    with tarfile.open(tmp, "r:bz2") as tar:
        tar.extractall(install_path)
    os.remove(tmp)
    mysql_service.create_database(db_name)
    mysql_service.create_db_user(db_user, db_password)
    mysql_service.grant_privileges(db_user, db_name)
    return {"install_path": install_path, "db_name": db_name, "app_url": f"https://{domain}"}


def install_drupal(domain, install_path, db_name, db_user, db_password,
                   site_name, admin_user, admin_password, admin_email):
    ok, _, _ = _run(f"composer create-project drupal/recommended-project {install_path} --no-interaction 2>&1")
    if not ok:
        tmp = f"/tmp/drupal_{_random_suffix()}.tar.gz"
        urllib.request.urlretrieve(DRUPAL_LATEST, tmp)
        os.makedirs(install_path, exist_ok=True)
        with tarfile.open(tmp, "r:gz") as tar:
            tar.extractall(install_path)
        os.remove(tmp)
    mysql_service.create_database(db_name)
    mysql_service.create_db_user(db_user, db_password)
    mysql_service.grant_privileges(db_user, db_name)
    _run(f"cd {install_path} && drush site:install standard --db-url=mysql://{db_user}:{db_password}@localhost/{db_name} "
         f"--site-name='{site_name}' --account-name={admin_user} --account-pass={admin_password} "
         f"--account-mail={admin_email} -y 2>&1")
    return {"install_path": install_path, "app_url": f"https://{domain}", "admin_user": admin_user, "admin_password": admin_password}


def install_ghost(domain, admin_email):
    ghost_dir = f"/home/ghost/{domain}"
    os.makedirs(ghost_dir, exist_ok=True)
    ok, out, err = _run(f"ghost install --dir {ghost_dir} --url https://{domain} --mail {admin_email} "
                        f"--process systemd --no-prompt 2>&1")
    return {"success": ok, "app_url": f"https://{domain}", "admin_url": f"https://{domain}/ghost",
            "output": out[-500:] if ok else err[-500:]}


def install_opencart(domain, install_path, db_name, db_password):
    tmp = f"/tmp/opencart_{_random_suffix()}.zip"
    urllib.request.urlretrieve(OPENCART_URL, tmp)
    extract_dir = f"/tmp/oc_{_random_suffix()}"
    with zipfile.ZipFile(tmp, "r") as z:
        z.extractall(extract_dir)
    os.remove(tmp)
    oc_src = os.path.join(extract_dir, "upload")
    if os.path.exists(install_path): shutil.rmtree(install_path)
    shutil.copytree(oc_src, install_path)
    shutil.rmtree(extract_dir)
    mysql_service.create_database(db_name)
    mysql_service.create_db_user(db_name, db_password)
    mysql_service.grant_privileges(db_name, db_name)
    admin_pass = secrets.token_urlsafe(10)
    return {"install_path": install_path, "app_url": f"https://{domain}",
            "admin_url": f"https://{domain}/admin", "db_name": db_name, "admin_password": admin_pass}


def install_prestashop(domain, install_path, db_name, db_password, admin_email):
    PSV = "8.1.7"
    url = f"https://github.com/PrestaShop/PrestaShop/releases/download/{PSV}/prestashop_{PSV}.zip"
    tmp = f"/tmp/ps_{_random_suffix()}.zip"
    urllib.request.urlretrieve(url, tmp)
    os.makedirs(install_path, exist_ok=True)
    with zipfile.ZipFile(tmp) as z: z.extractall(install_path)
    inner = os.path.join(install_path, "prestashop.zip")
    if os.path.exists(inner):
        with zipfile.ZipFile(inner) as z: z.extractall(install_path)
        os.remove(inner)
    os.remove(tmp)
    mysql_service.create_database(db_name)
    mysql_service.create_db_user(db_name, db_password)
    mysql_service.grant_privileges(db_name, db_name)
    admin_pass = secrets.token_urlsafe(10)
    return {"install_path": install_path, "app_url": f"https://{domain}",
            "admin_email": admin_email, "admin_password": admin_pass}


def install_mediawiki(domain, install_path, db_name, db_password):
    ok, _, _ = _run(f"wget -q https://releases.wikimedia.org/mediawiki/1.41/mediawiki-1.41.1.tar.gz -O /tmp/mw.tar.gz")
    os.makedirs(install_path, exist_ok=True)
    with tarfile.open("/tmp/mw.tar.gz", "r:gz") as tar: tar.extractall(install_path)
    mysql_service.create_database(db_name)
    mysql_service.create_db_user(db_name, db_password)
    mysql_service.grant_privileges(db_name, db_name)
    return {"install_path": install_path, "app_url": f"https://{domain}/mw-config"}


def get_wp_info(install_path: str) -> dict:
    ok, out, _ = _run(f"wp --allow-root --path={install_path} core version 2>/dev/null")
    ver = out.strip() if ok else "unknown"
    ok2, upd, _ = _run(f"wp --allow-root --path={install_path} plugin list --update=available --format=count 2>/dev/null")
    plugin_updates = upd.strip() if ok2 else "0"
    ok3, themes, _ = _run(f"wp --allow-root --path={install_path} theme list --update=available --format=count 2>/dev/null")
    return {"version": ver, "plugin_updates": plugin_updates, "theme_updates": themes.strip() if ok3 else "0"}


def wp_update_core(install_path: str):
    ok, out, err = _run(f"wp --allow-root --path={install_path} core update 2>&1")
    return {"success": ok, "output": out + err}


def wp_update_plugins(install_path: str):
    ok, out, err = _run(f"wp --allow-root --path={install_path} plugin update --all 2>&1")
    return {"success": ok, "output": out + err}


def wp_list_plugins(install_path: str):
    ok, out, _ = _run(f"wp --allow-root --path={install_path} plugin list --format=json 2>/dev/null")
    import json
    try: return json.loads(out)
    except Exception: return []


def uninstall_app(install_path, db_name, db_user):
    if os.path.exists(install_path): shutil.rmtree(install_path)
    try:
        mysql_service.delete_database(db_name)
        mysql_service.delete_db_user(db_user)
    except Exception: pass


def list_available_apps() -> list:
    return [
        {"id": "wordpress",   "name": "WordPress",    "version": "latest", "category": "CMS",        "description": "World's most popular CMS"},
        {"id": "joomla",      "name": "Joomla",       "version": "5.x",    "category": "CMS",        "description": "Flexible open-source CMS"},
        {"id": "drupal",      "name": "Drupal",       "version": "10.x",   "category": "CMS",        "description": "Enterprise-grade CMS"},
        {"id": "ghost",       "name": "Ghost",        "version": "5.x",    "category": "Blog",       "description": "Modern publishing platform"},
        {"id": "opencart",    "name": "OpenCart",     "version": "4.x",    "category": "eCommerce",  "description": "Open-source shopping cart"},
        {"id": "prestashop",  "name": "PrestaShop",   "version": "8.x",    "category": "eCommerce",  "description": "Full-featured e-commerce"},
        {"id": "mediawiki",   "name": "MediaWiki",    "version": "1.41",   "category": "Wiki",       "description": "Wikipedia's wiki engine"},
        {"id": "laravel",     "name": "Laravel",      "version": "11.x",   "category": "Framework",  "description": "PHP web application framework"},
        {"id": "static",      "name": "Static HTML",  "version": "—",      "category": "Starter",    "description": "Plain HTML/CSS/JS starter"},
    ]
