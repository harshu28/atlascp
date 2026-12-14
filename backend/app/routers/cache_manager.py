"""Redis, Memcached, and OPcache management."""
import subprocess, os, re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core.deps import require_admin, get_current_user
from app.models.user import User

router = APIRouter(prefix="/cache", tags=["Cache Manager"])

def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()


# ─── Redis ───────────────────────────────────────────────────────────────────

@router.get("/redis/status")
async def redis_status(_: User = Depends(require_admin)):
    ok, _, _ = _run("systemctl is-active redis-server 2>/dev/null || systemctl is-active redis 2>/dev/null")
    ok2, info, _ = _run("redis-cli info server 2>/dev/null | head -10")
    ok3, mem, _ = _run("redis-cli info memory 2>/dev/null | grep used_memory_human | cut -d: -f2")
    ok4, keys, _ = _run("redis-cli dbsize 2>/dev/null")
    ok5, ver, _ = _run("redis-cli --version 2>/dev/null | awk '{print $2}'")
    return {"active": ok, "version": ver, "memory_used": mem.strip(), "total_keys": keys, "info": info}

@router.post("/redis/flush")
async def redis_flush(_: User = Depends(require_admin)):
    ok, out, err = _run("redis-cli FLUSHALL ASYNC 2>&1")
    return {"success": ok, "output": out + err}

@router.post("/redis/restart")
async def redis_restart(_: User = Depends(require_admin)):
    ok, out, err = _run("systemctl restart redis-server 2>&1 || systemctl restart redis 2>&1")
    return {"success": ok}

@router.post("/redis/install")
async def redis_install(_: User = Depends(require_admin)):
    ok, out, err = _run("apt-get install -y redis-server 2>&1 | tail -5 && systemctl enable redis-server && systemctl start redis-server")
    return {"success": ok, "output": out + err}


# ─── Memcached ────────────────────────────────────────────────────────────────

@router.get("/memcached/status")
async def memcached_status(_: User = Depends(require_admin)):
    ok, _, _ = _run("systemctl is-active memcached 2>/dev/null")
    ok2, stats, _ = _run("echo stats | nc -q 1 127.0.0.1 11211 2>/dev/null | head -20")
    return {"active": ok, "stats": stats}

@router.post("/memcached/flush")
async def memcached_flush(_: User = Depends(require_admin)):
    ok, out, err = _run("echo 'flush_all' | nc -q 1 127.0.0.1 11211 2>&1")
    return {"success": ok, "output": out + err}

@router.post("/memcached/install")
async def memcached_install(_: User = Depends(require_admin)):
    ok, out, err = _run("apt-get install -y memcached 2>&1 | tail -5 && systemctl enable memcached && systemctl start memcached")
    return {"success": ok, "output": out + err}


# ─── PHP OPcache ─────────────────────────────────────────────────────────────

@router.get("/opcache/status")
async def opcache_status(_: User = Depends(require_admin)):
    php_script = """<?php
header('Content-Type: application/json');
if (function_exists('opcache_get_status')) {
    echo json_encode(opcache_get_status(false));
} else {
    echo json_encode(['error' => 'OPcache not available']);
}
"""
    with open("/tmp/_atlascp_opcache.php", "w") as f: f.write(php_script)
    ok, out, _ = _run("php /tmp/_atlascp_opcache.php 2>/dev/null")
    os.remove("/tmp/_atlascp_opcache.php")
    if ok:
        import json
        try: return json.loads(out)
        except Exception: return {"raw": out}
    return {"error": "PHP OPcache not available"}

@router.post("/opcache/flush")
async def opcache_flush(_: User = Depends(require_admin)):
    php_script = "<?php opcache_reset(); echo json_encode(['flushed' => true]);"
    with open("/tmp/_atlascp_opcache_flush.php", "w") as f: f.write(php_script)
    ok, out, _ = _run("php /tmp/_atlascp_opcache_flush.php 2>/dev/null")
    os.remove("/tmp/_atlascp_opcache_flush.php")
    return {"success": ok}

@router.post("/opcache/configure")
async def opcache_configure(_: User = Depends(require_admin)):
    conf = """; AtlasCP OPcache optimization
opcache.enable=1
opcache.memory_consumption=256
opcache.interned_strings_buffer=16
opcache.max_accelerated_files=20000
opcache.revalidate_freq=2
opcache.fast_shutdown=1
opcache.enable_cli=0
opcache.validate_timestamps=1
opcache.jit_buffer_size=64M
opcache.jit=1255
"""
    for php_ver_dir in os.listdir("/etc/php") if os.path.isdir("/etc/php") else []:
        mods_dir = f"/etc/php/{php_ver_dir}/mods-available"
        if os.path.isdir(mods_dir):
            with open(os.path.join(mods_dir, "atlascp-opcache.ini"), "w") as f:
                f.write(conf)
            _run(f"phpenmod -v {php_ver_dir} atlascp-opcache 2>/dev/null || true")
    return {"message": "OPcache configured for all PHP versions", "config": conf}


# ─── Page Cache (FastCGI) ─────────────────────────────────────────────────────

class PageCacheConfig(BaseModel):
    domain: str
    enabled: bool
    cache_valid_seconds: int = 3600

@router.post("/page-cache")
async def set_page_cache(body: PageCacheConfig, _: User = Depends(require_admin)):
    conf_path = f"/etc/nginx/sites-available/{body.domain}"
    if not os.path.exists(conf_path):
        raise HTTPException(404, "Domain not found")
    with open(conf_path) as f:
        content = f.read()
    content = re.sub(r"\n\s*fastcgi_cache[^\n]+\n", "\n", content)
    content = re.sub(r"\n\s*fastcgi_cache_[^\n]+\n", "\n", content)

    if body.enabled:
        cache_block = f"""
    fastcgi_cache ATLASCP_CACHE;
    fastcgi_cache_valid 200 {body.cache_valid_seconds}s;
    fastcgi_cache_use_stale error timeout updating http_500 http_503;
    fastcgi_cache_min_uses 1;
    fastcgi_cache_lock on;
    add_header X-Cache-Status $upstream_cache_status;
"""
        content = content.replace("    location ~ \\.php$", cache_block + "\n    location ~ \\.php$", 1)

    with open(conf_path, "w") as f: f.write(content)

    # Ensure global FastCGI cache zone
    global_cache = """\nfastcgi_cache_path /var/cache/nginx levels=1:2 keys_zone=ATLASCP_CACHE:100m inactive=60m max_size=1g;\nfastcgi_cache_key "$scheme$request_method$host$request_uri";\n"""
    main_conf = "/etc/nginx/conf.d/atlascp-cache.conf"
    if not os.path.exists(main_conf):
        with open(main_conf, "w") as f: f.write(global_cache)
    _run("mkdir -p /var/cache/nginx && nginx -s reload 2>/dev/null || true")
    return {"domain": body.domain, "page_cache": body.enabled}
