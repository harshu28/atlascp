from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AtlasCP"
    secret_key: str = "change-this-secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    jwt_access_expire_minutes: int = 60
    jwt_refresh_expire_days: int = 30

    database_url: str = "postgresql://atlascp:password@localhost/atlascp"
    async_database_url: str = "postgresql+asyncpg://atlascp:password@localhost/atlascp"

    pdns_api_url: str = "http://127.0.0.1:8081"
    pdns_api_key: str = ""
    pdns_server: str = "localhost"

    nginx_sites_dir: str = "/etc/nginx/sites-enabled"
    nginx_sites_available: str = "/etc/nginx/sites-available"
    web_root: str = "/var/www"

    mail_vdomains_file: str = "/etc/postfix/virtual_domains"
    mail_vmailboxes_file: str = "/etc/postfix/virtual_mailboxes"
    dovecot_passwd_file: str = "/etc/dovecot/users"

    ssl_cert_dir: str = "/etc/letsencrypt/live"
    certbot_webroot: str = "/var/www/html"
    letsencrypt_email: str = "admin@example.com"

    mysql_host: str = "localhost"
    mysql_root_password: str = ""

    admin_email: str = "admin@example.com"
    panel_domain: str = "cp.example.com"

    redis_url: str = "redis://127.0.0.1:6379/0"
    ols_enabled: bool = False

    s3_bucket: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_region: str = "us-east-1"

    anthropic_api_key: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
