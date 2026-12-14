"""Ruby/Rails app manager via Phusion Passenger + rbenv."""
import subprocess, os, shutil, secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/ruby-apps", tags=["Ruby Apps"])

NGINX_SITES = "/etc/nginx/sites-available"
NGINX_ENABLED = "/etc/nginx/sites-enabled"

class RubyAppCreate(BaseModel):
    name: str
    domain: str
    ruby_version: str = "3.2.0"
    app_type: str = "rack"
    env: str = "production"

class RubyAppAction(BaseModel):
    name: str

def _run(cmd, user=None):
    if user:
        cmd = f"sudo -u {user} bash -c '{cmd}'"
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()

@router.get("/")
async def list_apps(user: User = Depends(get_current_user)):
    app_dir = f"/home/{user.username}/ruby_apps"
    if not os.path.isdir(app_dir): return []
    apps = []
    for name in os.listdir(app_dir):
        path = os.path.join(app_dir, name)
        gemfile = os.path.join(path, "Gemfile")
        ruby_ver = "unknown"
        if os.path.exists(os.path.join(path, ".ruby-version")):
            with open(os.path.join(path, ".ruby-version")) as f:
                ruby_ver = f.read().strip()
        apps.append({"name": name, "path": path, "ruby_version": ruby_ver,
                     "gemfile_exists": os.path.exists(gemfile)})
    return apps

@router.post("/create")
async def create_app(body: RubyAppCreate, user: User = Depends(get_current_user)):
    app_path = f"/home/{user.username}/ruby_apps/{body.name}"
    os.makedirs(app_path, exist_ok=True)
    with open(os.path.join(app_path, ".ruby-version"), "w") as f:
        f.write(body.ruby_version)
    if body.app_type == "rails":
        _run(f"cd {app_path} && rbenv local {body.ruby_version} && gem install rails --no-document && rails new . --force --skip-bundle", user.username)
    else:
        for subdir in ["public", "config", "app"]:
            os.makedirs(os.path.join(app_path, subdir), exist_ok=True)
        with open(os.path.join(app_path, "config.ru"), "w") as f:
            f.write('require "./app"\nrun Rack::Application.new\n')
    _write_nginx_passenger(body.domain, app_path, body.env)
    return {"name": body.name, "path": app_path, "domain": body.domain,
            "type": body.app_type, "url": f"https://{body.domain}"}

@router.post("/{name}/bundle")
async def bundle_install(name: str, user: User = Depends(get_current_user)):
    app_path = f"/home/{user.username}/ruby_apps/{name}"
    if not os.path.isdir(app_path): raise HTTPException(404, "App not found")
    ok, out, err = _run(f"cd {app_path} && bundle install 2>&1", user.username)
    return {"success": ok, "output": out + err}

@router.post("/{name}/restart")
async def restart_app(name: str, user: User = Depends(get_current_user)):
    app_path = f"/home/{user.username}/ruby_apps/{name}"
    touch = os.path.join(app_path, "tmp", "restart.txt")
    os.makedirs(os.path.dirname(touch), exist_ok=True)
    open(touch, "w").close()
    return {"message": f"App {name} restart triggered via Passenger"}

@router.delete("/{name}")
async def delete_app(name: str, user: User = Depends(get_current_user)):
    app_path = f"/home/{user.username}/ruby_apps/{name}"
    if os.path.isdir(app_path): shutil.rmtree(app_path)
    domain_conf = os.path.join(NGINX_SITES, f"ruby_{user.username}_{name}")
    if os.path.exists(domain_conf): os.remove(domain_conf)
    enabled = os.path.join(NGINX_ENABLED, f"ruby_{user.username}_{name}")
    if os.path.exists(enabled): os.remove(enabled)
    _run("nginx -s reload 2>/dev/null || true")
    return {"message": f"Ruby app {name} deleted"}

@router.get("/ruby-versions")
async def available_ruby_versions(_: User = Depends(get_current_user)):
    ok, out, _ = _run("rbenv install -l 2>/dev/null | grep '^  [0-9]'")
    versions = [v.strip() for v in out.splitlines() if v.strip()] if ok else ["3.2.0", "3.1.4", "3.0.6"]
    ok2, cur, _ = _run("rbenv versions 2>/dev/null")
    installed = [v.strip().lstrip("*").strip().split()[0] for v in cur.splitlines()] if ok2 else []
    return {"available": versions[:20], "installed": installed}

def _write_nginx_passenger(domain: str, app_path: str, env: str):
    conf = f"""server {{
    listen 80;
    server_name {domain};
    root {app_path}/public;
    passenger_enabled on;
    passenger_ruby /usr/local/rbenv/shims/ruby;
    rails_env {env};
    passenger_app_env {env};
    client_max_body_size 50m;
}}
"""
    conf_path = os.path.join(NGINX_SITES, f"ruby_{domain}")
    with open(conf_path, "w") as f: f.write(conf)
    enabled_path = os.path.join(NGINX_ENABLED, f"ruby_{domain}")
    if not os.path.exists(enabled_path):
        os.symlink(conf_path, enabled_path)
    subprocess.run("nginx -s reload 2>/dev/null || true", shell=True)
