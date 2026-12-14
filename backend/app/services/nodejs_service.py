import subprocess, os, json

PM2 = "/usr/bin/pm2"
APPS_DIR = "/home"


def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()


def list_apps(username: str):
    ok, out, _ = _run(f"sudo -u {username} {PM2} jlist 2>/dev/null || echo '[]'")
    try:
        apps = json.loads(out)
        return [{"name": a["name"], "status": a["pm2_env"]["status"],
                 "port": a["pm2_env"].get("PORT", "?"),
                 "pid": a["pid"], "uptime": a["pm2_env"].get("pm_uptime")} for a in apps]
    except Exception:
        return []


def create_app(username: str, app_name: str, entry_file: str, port: int, node_version: str = "18"):
    app_dir = f"{APPS_DIR}/{username}/nodejs/{app_name}"
    os.makedirs(app_dir, exist_ok=True)
    subprocess.run(["chown", "-R", f"{username}:{username}", app_dir], capture_output=True)
    ecosystem = {
        "apps": [{
            "name": app_name,
            "script": entry_file,
            "cwd": app_dir,
            "env": {"PORT": port, "NODE_ENV": "production"},
            "interpreter": f"node",
            "watch": False,
            "max_restarts": 10,
        }]
    }
    eco_path = os.path.join(app_dir, "ecosystem.config.json")
    with open(eco_path, "w") as f:
        json.dump(ecosystem, f, indent=2)
    os.chown(eco_path, *_get_uid_gid(username))
    ok, out, err = _run(f"sudo -u {username} {PM2} start {eco_path}")
    _run(f"sudo -u {username} {PM2} save")
    return {"success": ok, "output": out, "error": err, "app_dir": app_dir}


def stop_app(username: str, app_name: str):
    ok, out, err = _run(f"sudo -u {username} {PM2} stop {app_name}")
    _run(f"sudo -u {username} {PM2} save")
    return {"success": ok, "output": out}


def restart_app(username: str, app_name: str):
    ok, out, err = _run(f"sudo -u {username} {PM2} restart {app_name}")
    return {"success": ok, "output": out}


def delete_app(username: str, app_name: str):
    ok, out, err = _run(f"sudo -u {username} {PM2} delete {app_name}")
    _run(f"sudo -u {username} {PM2} save")
    return {"success": ok, "output": out}


def get_logs(username: str, app_name: str, lines: int = 50):
    ok, out, _ = _run(f"sudo -u {username} {PM2} logs {app_name} --nostream --lines {lines} 2>&1")
    return {"lines": out.splitlines()}


def _get_uid_gid(username: str):
    import pwd
    p = pwd.getpwnam(username)
    return p.pw_uid, p.pw_gid


def setup_nginx_proxy(domain: str, port: int):
    from app.services.nginx import reload_nginx
    conf = f""" location / {{
        proxy_pass http://127.0.0.1:{port};
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }}"""
    conf_path = f"/etc/nginx/sites-available/{domain}"
    if os.path.exists(conf_path):
        with open(conf_path) as f:
            content = f.read()
        content = content.replace("try_files $uri $uri/ =404;", conf)
        with open(conf_path, "w") as f:
            f.write(content)
        reload_nginx()
