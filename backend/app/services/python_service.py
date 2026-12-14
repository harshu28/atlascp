import subprocess, os, configparser

SUPERVISOR_CONF_DIR = "/etc/supervisor/conf.d"
APPS_DIR = "/home"


def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()


def list_apps(username: str):
    ok, out, _ = _run("supervisorctl status 2>/dev/null")
    apps = []
    for line in out.splitlines():
        if f"python_{username}_" in line:
            parts = line.split()
            if len(parts) >= 2:
                apps.append({"name": parts[0].replace(f"python_{username}_", ""),
                             "status": parts[1], "raw": line})
    return apps


def create_app(username: str, app_name: str, entry_file: str, port: int,
               python_version: str = "3.11", venv_path: str = None):
    app_dir = f"{APPS_DIR}/{username}/python_apps/{app_name}"
    os.makedirs(app_dir, exist_ok=True)
    subprocess.run(["chown", "-R", f"{username}:{username}", app_dir], capture_output=True)

    if not venv_path:
        venv_path = os.path.join(app_dir, "venv")
        _run(f"sudo -u {username} python{python_version} -m venv {venv_path}")

    gunicorn = os.path.join(venv_path, "bin", "gunicorn")
    conf_name = f"python_{username}_{app_name}"
    conf_path = os.path.join(SUPERVISOR_CONF_DIR, f"{conf_name}.conf")

    conf = f"""[program:{conf_name}]
command={gunicorn} --workers 2 --bind 127.0.0.1:{port} {entry_file}
directory={app_dir}
user={username}
autostart=true
autorestart=true
stderr_logfile=/var/log/supervisor/{conf_name}.err.log
stdout_logfile=/var/log/supervisor/{conf_name}.out.log
environment=PORT="{port}"
"""
    with open(conf_path, "w") as f:
        f.write(conf)

    _run("supervisorctl reread")
    _run(f"supervisorctl start {conf_name}")
    return {"success": True, "app_dir": app_dir, "supervisor_name": conf_name, "port": port}


def stop_app(username: str, app_name: str):
    conf_name = f"python_{username}_{app_name}"
    ok, out, _ = _run(f"supervisorctl stop {conf_name}")
    return {"success": ok, "output": out}


def restart_app(username: str, app_name: str):
    conf_name = f"python_{username}_{app_name}"
    ok, out, _ = _run(f"supervisorctl restart {conf_name}")
    return {"success": ok, "output": out}


def delete_app(username: str, app_name: str):
    conf_name = f"python_{username}_{app_name}"
    _run(f"supervisorctl stop {conf_name}")
    conf_path = os.path.join(SUPERVISOR_CONF_DIR, f"{conf_name}.conf")
    if os.path.exists(conf_path):
        os.remove(conf_path)
    _run("supervisorctl reread")
    _run("supervisorctl update")
    return {"success": True}


def get_logs(username: str, app_name: str, lines: int = 50):
    conf_name = f"python_{username}_{app_name}"
    log_path = f"/var/log/supervisor/{conf_name}.out.log"
    if not os.path.exists(log_path):
        return {"lines": []}
    with open(log_path) as f:
        all_lines = f.readlines()
    return {"lines": [l.rstrip() for l in all_lines[-lines:]]}


def setup_nginx_proxy(domain: str, port: int):
    from app.services.nginx import reload_nginx
    conf_path = f"/etc/nginx/sites-available/{domain}"
    proxy_block = f"""    location / {{
        proxy_pass http://127.0.0.1:{port};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }}"""
    if os.path.exists(conf_path):
        with open(conf_path) as f:
            content = f.read()
        content = content.replace("try_files $uri $uri/ =404;", proxy_block)
        with open(conf_path, "w") as f:
            f.write(content)
        reload_nginx()
