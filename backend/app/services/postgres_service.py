import subprocess


def _psql(sql: str, db: str = "postgres"):
    result = subprocess.run(
        ["sudo", "-u", "postgres", "psql", "-d", db, "-c", sql],
        capture_output=True, text=True
    )
    return result.returncode == 0, result.stdout, result.stderr


def create_database(db_name: str) -> bool:
    ok, _, err = _psql(f"CREATE DATABASE \"{db_name}\";")
    if not ok and "already exists" not in err:
        raise RuntimeError(err)
    return True


def delete_database(db_name: str) -> bool:
    ok, _, err = _psql(f"DROP DATABASE IF EXISTS \"{db_name}\";")
    return ok


def create_user(username: str, password: str) -> bool:
    ok, _, err = _psql(f"CREATE USER \"{username}\" WITH PASSWORD '{password}';")
    if not ok and "already exists" not in err:
        raise RuntimeError(err)
    return True


def delete_user(username: str) -> bool:
    ok, _, _ = _psql(f"DROP USER IF EXISTS \"{username}\";")
    return ok


def grant_privileges(username: str, db_name: str) -> bool:
    _psql(f"GRANT ALL PRIVILEGES ON DATABASE \"{db_name}\" TO \"{username}\";")
    return True


def change_password(username: str, new_password: str) -> bool:
    ok, _, _ = _psql(f"ALTER USER \"{username}\" WITH PASSWORD '{new_password}';")
    return ok


def get_database_size(db_name: str) -> int:
    ok, out, _ = _psql(f"SELECT pg_database_size('{db_name}');")
    if ok:
        lines = out.strip().splitlines()
        for line in lines:
            stripped = line.strip()
            if stripped.isdigit():
                return int(stripped)
    return 0


def list_databases() -> list[str]:
    ok, out, _ = _psql("SELECT datname FROM pg_database WHERE datistemplate = false;")
    if not ok:
        return []
    lines = out.strip().splitlines()
    return [l.strip() for l in lines[2:-1] if l.strip() and l.strip() != "datname"]
