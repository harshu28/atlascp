import os
import subprocess
from datetime import datetime


def init_repo(repo_path: str) -> dict:
    os.makedirs(repo_path, exist_ok=True)
    subprocess.run(["git", "init", "--bare", repo_path], check=True, capture_output=True)
    _write_post_receive_hook(repo_path, repo_path)
    return {"repo_path": repo_path, "initialized": True}


def clone_remote(remote_url: str, deploy_path: str, branch: str = "main") -> dict:
    if os.path.exists(deploy_path):
        result = subprocess.run(["git", "-C", deploy_path, "pull", "origin", branch],
                                capture_output=True, text=True)
        return {"action": "pull", "output": result.stdout, "branch": branch}
    else:
        result = subprocess.run(["git", "clone", "-b", branch, remote_url, deploy_path],
                                capture_output=True, text=True)
        return {"action": "clone", "output": result.stdout, "branch": branch}


def deploy(repo_path: str, deploy_path: str, branch: str = "main") -> dict:
    env = os.environ.copy()
    env["GIT_WORK_TREE"] = deploy_path
    env["GIT_DIR"] = repo_path
    result = subprocess.run(
        ["git", "checkout", "-f", branch],
        capture_output=True, text=True, env=env
    )
    return {
        "deployed": result.returncode == 0,
        "output": result.stdout,
        "error": result.stderr,
        "deployed_at": datetime.utcnow().isoformat(),
    }


def get_log(repo_path: str, n: int = 20) -> list[dict]:
    result = subprocess.run(
        ["git", "--git-dir", repo_path, "log", f"-{n}",
         "--pretty=format:%H|%an|%ae|%ai|%s"],
        capture_output=True, text=True
    )
    commits = []
    for line in result.stdout.splitlines():
        parts = line.split("|", 4)
        if len(parts) == 5:
            commits.append({"hash": parts[0], "author": parts[1], "email": parts[2],
                             "date": parts[3], "message": parts[4]})
    return commits


def get_branches(repo_path: str) -> list[str]:
    result = subprocess.run(["git", "--git-dir", repo_path, "branch", "-a"],
                            capture_output=True, text=True)
    return [b.strip().lstrip("* ") for b in result.stdout.splitlines() if b.strip()]


def _write_post_receive_hook(repo_path: str, deploy_path: str):
    hook_path = os.path.join(repo_path, "hooks", "post-receive")
    hook = f"""#!/bin/bash
GIT_WORK_TREE={deploy_path} git checkout -f main
echo "Deployed to {deploy_path}"
"""
    with open(hook_path, "w") as f:
        f.write(hook)
    os.chmod(hook_path, 0o755)
