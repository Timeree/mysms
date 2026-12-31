from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path


class UpdateError(RuntimeError):
    pass


def find_repo_root() -> Path | None:
    package = Path(__file__).resolve().parent
    root = package.parent.parent
    if package == root / "src" / "mysms" and (root / ".git").exists():
        return root
    return None


def _strip_credentials(text: str) -> str:
    return re.sub(r"(https?://)[^\s/@]+@", r"\1[已隐藏]@", text)


def _git(repo: Path, timeout: float):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    for key in ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(key, None)

    def run(*args: str) -> str:
        try:
            proc = subprocess.run(
                ["git", *args],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except FileNotFoundError:
            raise UpdateError("更新需要安装 git") from None
        except subprocess.TimeoutExpired:
            raise UpdateError(f"git {args[0]} 超时（{timeout:g}s）") from None
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip() or f"退出码 {proc.returncode}"
            raise UpdateError(f"git {args[0]} 失败：{_strip_credentials(detail)}")
        return proc.stdout.strip()

    return run


def update_repo(
    *,
    repo: Path | str | None = None,
    remote: str | None = None,
    check: bool = False,
    timeout: float = 120.0,
) -> dict:
    root = Path(repo).resolve() if repo else find_repo_root()
    if root is None or not (root / ".git").exists():
        raise UpdateError("当前安装不是 Git 源码检出，无法自动更新；请在仓库内运行或使用 pip install -e . 安装")
    git = _git(root, timeout)

    branch = git("branch", "--show-current")
    if not branch:
        raise UpdateError("当前处于 detached HEAD，无法自动更新")
    before = git("rev-parse", "--verify", "HEAD")

    def assert_clean() -> None:
        if git("status", "--porcelain=v1", "--ignore-submodules=none"):
            raise UpdateError("工作区有未提交修改，请先提交或 git stash 后再更新")

    if not check:
        assert_clean()

    upstream = git("for-each-ref", "--format=%(upstream:remotename)%00%(upstream:remoteref)", f"refs/heads/{branch}")
    upstream_remote, _, upstream_ref = upstream.partition("\0")
    remote = remote or upstream_remote or "origin"
    if remote not in git("remote").splitlines():
        raise UpdateError(f"未找到 Git 远程仓库：{remote}")
    remote_branch = upstream_ref if upstream_remote == remote and upstream_ref else f"refs/heads/{branch}"
    remote_branch = remote_branch.removeprefix("refs/heads/")

    git("fetch", "--no-tags", "--no-recurse-submodules", "--", remote, f"refs/heads/{remote_branch}")
    remote_head = git("rev-parse", "--verify", "FETCH_HEAD^{commit}")
    ahead, behind = (int(part) for part in git("rev-list", "--left-right", "--count", f"{before}...{remote_head}").split())
    if ahead and behind:
        state = "diverged"
    elif ahead:
        state = "ahead"
    elif behind:
        state = "behind"
    else:
        state = "current"
    info = {
        "repo": str(root),
        "remote": remote,
        "branch": branch,
        "remote_branch": remote_branch,
        "remote_head": remote_head,
        "current": before,
        "ahead": ahead,
        "behind": behind,
        "state": state,
        "up_to_date": behind == 0,
    }
    if check:
        return info
    if state == "diverged":
        raise UpdateError(f"本地与 {remote}/{remote_branch} 已分叉，请手动处理；工作区未修改")
    if state != "behind":
        return {**info, "before": before, "after": before, "updated": False, "commits": []}
    if git("branch", "--show-current") != branch or git("rev-parse", "HEAD") != before:
        raise UpdateError("更新期间本地分支已变化，请重试")
    assert_clean()
    git("merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", "--", remote_head)
    after = git("rev-parse", "HEAD")
    commits = [line for line in git("log", "--oneline", f"{before}..{after}").splitlines() if line]
    return {**info, "before": before, "after": after, "updated": after != before, "commits": commits}
