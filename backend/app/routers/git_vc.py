from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.models.git_repo import GitRepo
from app.services import git_service

router = APIRouter(prefix="/git", tags=["Git Version Control"])

GIT_BASE = "/home/git/repos"

class GitRepoCreate(BaseModel):
    domain_id: int
    branch: str = "main"
    remote_url: Optional[str] = None

class GitDeploy(BaseModel):
    repo_id: int

@router.get("/")
async def list_repos(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(GitRepo).where(GitRepo.user_id == user.id))
    return r.scalars().all()

@router.post("/", status_code=201)
async def create_repo(body: GitRepoCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")

    repo_path = f"{GIT_BASE}/{user.username}/{domain.domain_name}.git"
    deploy_path = domain.document_root

    if body.remote_url:
        git_service.clone_remote(body.remote_url, deploy_path, body.branch)
    else:
        git_service.init_repo(repo_path)

    repo = GitRepo(user_id=user.id, domain_id=domain.id, repo_path=repo_path,
                   deploy_path=deploy_path, branch=body.branch, remote_url=body.remote_url)
    db.add(repo); await db.commit(); await db.refresh(repo)
    return {**repo.__dict__, "push_url": f"git+ssh://root@{domain.domain_name}/{repo_path}"}

@router.post("/{repo_id}/deploy")
async def deploy(repo_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(GitRepo).where(GitRepo.id == repo_id, GitRepo.user_id == user.id))
    repo = r.scalar_one_or_none()
    if not repo: raise HTTPException(404, "Repo not found")
    if repo.remote_url:
        result = git_service.clone_remote(repo.remote_url, repo.deploy_path, repo.branch)
    else:
        result = git_service.deploy(repo.repo_path, repo.deploy_path, repo.branch)
    repo.last_deploy_at = datetime.utcnow(); await db.commit()
    return result

@router.get("/{repo_id}/log")
async def git_log(repo_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(GitRepo).where(GitRepo.id == repo_id, GitRepo.user_id == user.id))
    repo = r.scalar_one_or_none()
    if not repo: raise HTTPException(404, "Repo not found")
    return git_service.get_log(repo.repo_path)

@router.get("/{repo_id}/branches")
async def git_branches(repo_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(GitRepo).where(GitRepo.id == repo_id, GitRepo.user_id == user.id))
    repo = r.scalar_one_or_none()
    if not repo: raise HTTPException(404, "Repo not found")
    return git_service.get_branches(repo.repo_path)

@router.delete("/{repo_id}")
async def delete_repo(repo_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(GitRepo).where(GitRepo.id == repo_id, GitRepo.user_id == user.id))
    repo = r.scalar_one_or_none()
    if not repo: raise HTTPException(404, "Repo not found")
    await db.delete(repo); await db.commit()
    return {"message": "Repo removed"}
