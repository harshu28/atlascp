from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AtlasCP"
    secret_key: str = "change-this-secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    database_url: str = "postgresql://atlascp:password@localhost/atlascp"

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

    mysql_host: str = "localhost"
    mysql_root_password: str = ""

    admin_email: str = "admin@example.com"
    panel_domain: str = "cp.example.com"

    class Config:
        env_file = ".env"


settings = Settings()
