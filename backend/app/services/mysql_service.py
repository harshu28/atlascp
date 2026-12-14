import mysql.connector
from app.config import settings


def _conn():
    return mysql.connector.connect(
        host=settings.mysql_host,
        user="root",
        password=settings.mysql_root_password,
    )


def create_database(db_name: str):
    with _conn() as conn:
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        conn.commit()


def delete_database(db_name: str):
    with _conn() as conn:
        cursor = conn.cursor()
        cursor.execute(f"DROP DATABASE IF EXISTS `{db_name}`")
        conn.commit()


def create_db_user(username: str, password: str):
    with _conn() as conn:
        cursor = conn.cursor()
        cursor.execute(f"CREATE USER IF NOT EXISTS '{username}'@'localhost' IDENTIFIED BY '{password}'")
        conn.commit()


def delete_db_user(username: str):
    with _conn() as conn:
        cursor = conn.cursor()
        cursor.execute(f"DROP USER IF EXISTS '{username}'@'localhost'")
        conn.commit()


def grant_privileges(username: str, db_name: str):
    with _conn() as conn:
        cursor = conn.cursor()
        cursor.execute(f"GRANT ALL PRIVILEGES ON `{db_name}`.* TO '{username}'@'localhost'")
        cursor.execute("FLUSH PRIVILEGES")
        conn.commit()


def change_db_password(username: str, new_password: str):
    with _conn() as conn:
        cursor = conn.cursor()
        cursor.execute(f"ALTER USER '{username}'@'localhost' IDENTIFIED BY '{new_password}'")
        cursor.execute("FLUSH PRIVILEGES")
        conn.commit()


def get_database_size(db_name: str) -> int:
    with _conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT SUM(data_length + index_length) FROM information_schema.tables WHERE table_schema = %s",
            (db_name,)
        )
        result = cursor.fetchone()
        return result[0] or 0
