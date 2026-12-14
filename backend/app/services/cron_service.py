import subprocess
import re


def _get_crontab(username: str) -> list[str]:
    result = subprocess.run(["crontab", "-l", "-u", username], capture_output=True, text=True)
    if result.returncode != 0:
        return []
    return result.stdout.splitlines()


def _set_crontab(username: str, lines: list[str]):
    content = "\n".join(lines) + "\n"
    subprocess.run(["crontab", "-u", username, "-"], input=content, text=True, capture_output=True)


def add_cron_job(username: str, schedule: str, command: str, job_id: int):
    lines = _get_crontab(username)
    lines.append(f"{schedule} {command} # atlascp-job-{job_id}")
    _set_crontab(username, lines)


def remove_cron_job(username: str, job_id: int):
    lines = _get_crontab(username)
    lines = [l for l in lines if f"# atlascp-job-{job_id}" not in l]
    _set_crontab(username, lines)


def update_cron_job(username: str, job_id: int, schedule: str, command: str):
    remove_cron_job(username, job_id)
    add_cron_job(username, schedule, command, job_id)


def list_cron_jobs(username: str) -> list[dict]:
    jobs = []
    for line in _get_crontab(username):
        match = re.search(r"# atlascp-job-(\d+)$", line)
        if match:
            jobs.append({"job_id": int(match.group(1)), "line": line})
    return jobs
