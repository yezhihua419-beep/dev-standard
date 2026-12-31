#!/usr/bin/env python3
"""为已有项目创建本地可回滚备份（不联网、不推送、不修改业务文件）。

用法：
    python backup_project.py --project $HOME\\dev\\my-app
    python backup_project.py --project $HOME\\dev\\my-app --backup-root $HOME\\Backups\\dev-standard

备份内容（默认写到项目外的 <backup-root>/<项目名>/<时间戳>/）：
- repo.bundle：Git 全历史 bundle（有 Git 且有提交时），并用 git bundle verify 校验；
- working-tree.zip：当前工作区（含未提交/未跟踪文件，排除依赖与缓存目录）；
- uncommitted.patch：未提交的已跟踪文件 diff（有 Git 且有提交时）；
- backup-manifest.json / RESTORE.md：备份元数据、校验值与恢复说明。

有 Git 时还会创建本地轻量备份 tag：backup/pre-standard-<时间戳>（仅本地，不 push）。
若备份失败，会清理未完成的备份目录并删除本次新建的本地备份 tag。
备份失败返回非 0；调用方不得在备份失败后继续写入项目。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

EXCLUDED_DIRS = {
    ".git",
    "node_modules",
    ".gradle",
    ".idea",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".turbo",
    ".parcel-cache",
    ".next",
    "coverage",
}


class BackupError(RuntimeError):
    """备份失败（调用方必须中止后续写入）。"""


def default_backup_root() -> Path:
    env = os.environ.get("DEV_STANDARD_BACKUP_ROOT", "").strip()
    if env:
        return Path(env).expanduser()
    return Path.home() / "Backups" / "dev-standard"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _run_git(project: Path, args: list[str], check: bool = False) -> subprocess.CompletedProcess:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(project),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise BackupError("未找到 git 命令，无法执行 Git 备份") from exc
    except OSError as exc:
        raise BackupError(f"执行 git 命令失败：{exc}") from exc
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise BackupError(f"git {' '.join(args)} 失败：{detail}")
    return proc


def _collect_files(project: Path, extra_excludes: set[str]) -> list[Path]:
    excludes = EXCLUDED_DIRS | extra_excludes
    files: list[Path] = []
    for root, dirs, names in os.walk(project):
        dirs[:] = sorted(
            d for d in dirs
            if d not in excludes and not (Path(root) / d).is_symlink()
        )
        for name in sorted(names):
            path = Path(root) / name
            if path.is_symlink():
                continue
            files.append(path)
    return files


def _make_working_zip(project: Path, zip_path: Path, files: list[Path]) -> None:
    try:
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
            for path in files:
                arcname = path.relative_to(project).as_posix()
                zf.write(path, arcname)
    except OSError as exc:
        raise BackupError(f"写入工作区压缩包失败：{exc}") from exc
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            bad = zf.testzip()
    except zipfile.BadZipFile as exc:
        raise BackupError(f"工作区压缩包校验失败：{exc}") from exc
    if bad is not None:
        raise BackupError(f"工作区压缩包内文件损坏：{bad}")


def _unique_backup_dir(backup_root: Path, project_name: str, stamp: str) -> Path:
    base = backup_root / project_name
    candidate = base / stamp
    index = 2
    while candidate.exists():
        candidate = base / f"{stamp}-{index}"
        index += 1
    candidate.mkdir(parents=True, exist_ok=False)
    return candidate


def _delete_local_tag(project: Path, tag: str) -> str | None:
    """尽力删除本次新建的本地备份 tag；返回错误说明，成功返回 None。"""
    try:
        proc = _run_git(project, ["tag", "-d", tag])
    except BackupError as exc:
        return str(exc)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        return detail or f"退出码 {proc.returncode}"
    return None


def backup_project(
    project: Path,
    backup_root: Path | None = None,
    extra_excludes: list[str] | None = None,
) -> dict:
    """创建项目备份并返回 manifest；任何关键步骤失败抛出 BackupError。"""
    project = Path(project).expanduser().resolve()
    if not project.is_dir():
        raise BackupError(f"项目目录不存在：{project}")
    if not any(project.iterdir()):
        raise BackupError(f"项目目录为空，无需备份或请确认路径：{project}")

    root = (Path(backup_root).expanduser().resolve() if backup_root else default_backup_root().resolve())
    if root == project or project in root.parents:
        raise BackupError(f"备份目录不能位于项目内部：{root}（请换到项目外目录）")

    extra = {item.strip() for item in (extra_excludes or []) if item.strip()}
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise BackupError(f"无法创建备份根目录：{root}（{exc}）") from exc
    if not root.is_dir():
        raise BackupError(f"备份根路径不是目录：{root}（请改为项目外可写目录）")
    try:
        backup_dir = _unique_backup_dir(root, project.name, stamp)
    except OSError as exc:
        raise BackupError(f"无法创建备份目录：{root / project.name}（{exc}）") from exc

    warnings: list[str] = []
    created_tag: str | None = None
    try:
        files = _collect_files(project, extra)

        zip_path = backup_dir / "working-tree.zip"
        _make_working_zip(project, zip_path, files)

        git_info: dict | None = None
        bundle_info: dict | None = None
        patch_info: dict | None = None

        git_probe = _run_git(project, ["rev-parse", "--is-inside-work-tree"])
        is_git = git_probe.returncode == 0 and git_probe.stdout.strip() == "true"
        if is_git:
            head_probe = _run_git(project, ["rev-parse", "--verify", "HEAD"])
            has_head = head_probe.returncode == 0
            branch_probe = _run_git(project, ["rev-parse", "--abbrev-ref", "HEAD"])
            branch = branch_probe.stdout.strip() if branch_probe.returncode == 0 else ""
            head = head_probe.stdout.strip() if has_head else ""
            status_probe = _run_git(project, ["status", "--porcelain=v1", "--untracked-files=all"])
            status_lines = [line for line in status_probe.stdout.splitlines() if line.strip()]

            git_info = {
                "branch": branch,
                "head": head,
                "dirty": bool(status_lines),
                "status_lines": status_lines,
            }

            if has_head:
                # 先打本地轻量 tag，再生成 bundle，确保 bundle 包含备份 tag。
                tag_base = f"backup/pre-standard-{stamp}"
                tag = tag_base
                suffix = 2
                while _run_git(project, ["rev-parse", "-q", "--verify", f"refs/tags/{tag}"]).returncode == 0:
                    tag = f"{tag_base}-{suffix}"
                    suffix += 1
                tag_proc = _run_git(project, ["tag", tag, "HEAD"])
                if tag_proc.returncode == 0:
                    created_tag = tag
                    git_info["backup_tag"] = tag
                else:
                    warnings.append(f"创建备份 tag 失败（不阻塞备份）：{(tag_proc.stderr or '').strip()}")

                bundle_path = backup_dir / "repo.bundle"
                bundle_proc = _run_git(project, ["bundle", "create", str(bundle_path), "--all"])
                if bundle_proc.returncode != 0 or not bundle_path.is_file() or bundle_path.stat().st_size == 0:
                    raise BackupError(
                        f"生成 Git bundle 失败：{(bundle_proc.stderr or bundle_proc.stdout or '').strip()}"
                    )
                verify_proc = _run_git(project, ["bundle", "verify", str(bundle_path)])
                if verify_proc.returncode != 0:
                    raise BackupError(
                        f"Git bundle 校验失败：{(verify_proc.stderr or verify_proc.stdout or '').strip()}"
                    )
                bundle_info = {
                    "path": bundle_path.name,
                    "bytes": bundle_path.stat().st_size,
                    "sha256": _sha256(bundle_path),
                    "verified": True,
                }

                diff_proc = _run_git(project, ["diff", "HEAD", "--binary"])
                if diff_proc.returncode != 0:
                    raise BackupError(f"生成未提交补丁失败：{(diff_proc.stderr or '').strip()}")
                if diff_proc.stdout:
                    patch_path = backup_dir / "uncommitted.patch"
                    patch_path.write_text(diff_proc.stdout, encoding="utf-8", newline="")
                    patch_info = {
                        "path": patch_path.name,
                        "bytes": patch_path.stat().st_size,
                        "sha256": _sha256(patch_path),
                    }
            else:
                warnings.append("Git 仓库还没有提交，已跳过 tag/bundle/patch，仅保留工作区备份")

        manifest = {
            "tool": "dev-standard/backup_project.py",
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "project": str(project),
            "backup_dir": str(backup_dir),
            "is_git": is_git,
            "git": git_info,
            "working_tree": {
                "zip": zip_path.name,
                "file_count": len(files),
                "bytes": zip_path.stat().st_size,
                "sha256": _sha256(zip_path),
                "excluded_dirs": sorted(EXCLUDED_DIRS | extra),
            },
            "bundle": bundle_info,
            "patch": patch_info,
            "warnings": warnings,
        }
        manifest_path = backup_dir / "backup-manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )

        restore_lines = [
            "# 备份恢复说明",
            "",
            f"- 项目：{project}",
            f"- 备份时间：{manifest['created_at']}",
            f"- 备份目录：{backup_dir}",
            "",
            "## 有 Git 时",
            "",
            f"1. 校验/恢复历史：`git bundle verify \"{backup_dir / 'repo.bundle'}\"`；必要时从 bundle 克隆到新目录：`git clone \"{backup_dir / 'repo.bundle'}\" <新目录>`。",
            "2. 查看备份 tag：`git tag -l \"backup/pre-standard-*\"`；恢复工作区前先 `git switch -c restore-<日期> <备份tag>`（不要直接 reset 覆盖未保存改动）。",
            f"3. 未提交改动：`git apply \"{backup_dir / 'uncommitted.patch'}\"`（如存在）。",
            f"4. 工作区压缩包：解压 `{backup_dir / 'working-tree.zip'}` 到临时目录后人工核对/拷贝。",
            "",
            "## 非 Git 或补充恢复",
            "",
            f"- 直接解压 `{backup_dir / 'working-tree.zip'}` 到新目录，核对后再替换项目文件。",
            "- 依赖缓存目录（node_modules/.gradle/.next 等）未打入压缩包，恢复后需重新安装依赖/构建。",
            "",
            "## 校验",
            "",
            "- 校验值见 `backup-manifest.json`；恢复前先确认压缩包/bundle 存在且校验通过。",
            "- 备份只在本机，不上传云端、不推送远程。",
        ]
        (backup_dir / "RESTORE.md").write_text("\n".join(restore_lines) + "\n", encoding="utf-8", newline="\n")
        return manifest
    except Exception as exc:
        # 失败的半成品备份不应被误当成可用回退点；同时清理本次新建的本地备份 tag。
        shutil.rmtree(backup_dir, ignore_errors=True)
        cleanup_note = ""
        if created_tag:
            tag_error = _delete_local_tag(project, created_tag)
            if tag_error:
                cleanup_note = f"；另外清理本地备份 tag {created_tag} 失败：{tag_error}（请手动 git tag -d {created_tag}）"
        if isinstance(exc, OSError):
            raise BackupError(f"写入备份失败：{exc}{cleanup_note}") from exc
        if cleanup_note:
            raise BackupError(f"{exc}{cleanup_note}") from exc
        raise


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="为已有项目创建本地可回滚备份（不联网、不推送）")
    parser.add_argument("--project", default=".", help="项目目录（默认当前目录）")
    parser.add_argument("--backup-root", default=None, help="备份根目录（必须在项目外；默认 $HOME\\Backups\\dev-standard 或 ~/Backups/dev-standard）")
    parser.add_argument("--exclude", action="append", default=[], help="额外排除的工作区目录名（可重复）")
    args = parser.parse_args(argv)

    try:
        manifest = backup_project(Path(args.project), Path(args.backup_root) if args.backup_root else None, args.exclude)
    except BackupError as exc:
        print(f"[FAIL] 备份失败：{exc}")
        print("[NEXT] 未修改项目任何文件；请先修复备份问题（目录权限/磁盘空间/git 状态）后重试")
        return 1

    print(f"[OK] 备份完成：{manifest['backup_dir']}")
    print(f"     工作区文件：{manifest['working_tree']['file_count']} 个（{manifest['working_tree']['bytes']} 字节）")
    if manifest.get("git"):
        git_info = manifest["git"]
        print(f"     Git：branch={git_info.get('branch') or '?'} head={git_info.get('head') or '?'} dirty={git_info.get('dirty')}")
        if git_info.get("backup_tag"):
            print(f"     备份 tag：{git_info['backup_tag']}（仅本地，不 push）")
    if manifest.get("bundle"):
        print(f"     bundle 校验：通过（{manifest['bundle']['path']}）")
    if manifest.get("patch"):
        print(f"     未提交补丁：{manifest['patch']['path']}")
    for warn in manifest.get("warnings", []):
        print(f"[WARN] {warn}")
    print(f"BACKUP_DIR={manifest['backup_dir']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())