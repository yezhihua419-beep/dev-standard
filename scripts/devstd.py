#!/usr/bin/env python3
"""dev-standard 统一命令入口（薄封装，不替代现有脚本与技能规则）。

约定：
- 只做路由、状态汇总和友好提示；真正的检查/接入/备份/验证仍由 scripts/ 下现有脚本完成。
- 所有转发命令都保留原脚本参数；位置参数 <项目目录> 会自动映射成 --project。
- 默认不执行发布、推送、真机、部署、付费等外部动作。

用法（在任意目录）：
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py status
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py status --all
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py init $HOME\\dev\\my-app --profile wechat-miniapp --git-init
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py adopt $HOME\\dev\\my-app --profile electron-next
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py backup $HOME\\dev\\my-app
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py check $HOME\\dev\\my-app
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py check --all
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py sync-version --all
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py sync-version --all --write
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py verify $HOME\\dev\\my-app --gate change
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py verify $HOME\\dev\\my-app --gate release
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py preflight $HOME\\dev\\my-app --mode scenario
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py coverage $HOME\\dev\\my-app --report coverage\\lcov.info
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py evolve
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py evolve --json
    python $HOME\\dev\\dev-standard\\scripts\\devstd.py evolve --drafts

退出码：0 成功/通过；1 检查失败或脚本失败；2 命令用法错误（由 argparse 返回）。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
STANDARD_ROOT = SCRIPT_DIR.parent
VERSION_FILE = STANDARD_ROOT / "VERSION"

FORWARD_SCRIPTS = {
    "init": "init_project.py",
    "adopt": "adopt_project.py",
    "backup": "backup_project.py",
    "verify": "verify.py",
    "preflight": "preflight.py",
    "coverage": "coverage_check.py",
    "doc": "doc_check.py",
    "radar": "feature_radar.py",
    "evolve": "evolve_check.py",
}
PROJECT_SCRIPTS = {"adopt", "backup", "verify", "preflight", "coverage", "doc", "radar"}

USAGE = """dev-standard 统一命令入口（devstd）

直接运行 devstd（不带参数）：查看标准版本、全部接入项目状态与每个项目的下一步
devstd --help：显示本帮助

常用命令：
  devstd status [<项目>] [--all] [--json]   查看标准/项目版本、preflight、checks、静态检查与下一步
  devstd init <目录> --profile <profile> [--name 名称] [--git-init]
  devstd adopt <目录> --profile <profile> [--write] [--force]
  devstd backup <目录> [--backup-root <目录>]
  devstd check <目录> [--mode feature|scenario]   静态/文档检查 + preflight（该跑时）
  devstd check --all [--mode feature|scenario]    汇总检查全部已接入项目（不执行项目测试命令）
  devstd sync-version [<项目>] [--all] [--write]  预览/同步项目版本声明到当前标准版本（默认 dry-run）
  devstd verify <目录> --gate change|release [原 verify.py 参数]
  devstd preflight <目录> [--mode feature|scenario] [原 preflight.py 参数]
  devstd coverage <目录> --report <文件> [原 coverage_check.py 参数]
  devstd doc <目录> [原 doc_check.py 参数]
  devstd radar <目录> [原 feature_radar.py 参数]
  devstd evolve [--json]                       进化巡检（默认只读）：汇总候选，不改规则/文件、不阻断
  devstd evolve --drafts [--json]              阶段收尾自动巡检：有候选时在 experience/drafts/ 生成待确认草案（不改规则/业务代码）

说明：
  - 位置参数 <目录> 会自动转换为现有脚本的 --project；不写目录时默认当前目录。
  - devstd 只是薄封装；规则与细节仍看 QUICKSTART.md、AGENTS.md、skills/<name>/SKILL.md。
  - 不会自动 push、发版、真机、部署或付费。
"""


def read_version() -> str:
    try:
        return VERSION_FILE.read_text(encoding="utf-8-sig").strip()
    except OSError:
        return ""


def _child_env() -> dict:
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return env


def find_git() -> str | None:
    found = shutil.which("git")
    if found:
        return found
    if sys.platform == "win32":
        candidate = Path("C:/Program Files/Git/cmd/git.exe")
        if candidate.is_file():
            return str(candidate)
    return None


def git_summary(root: Path) -> dict:
    git = find_git()
    if not git:
        return {"available": False, "commit": "", "tag": "", "dirty": None}
    try:
        commit = subprocess.run(
            [git, "-C", str(root), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        ).stdout.strip()
        tag = subprocess.run(
            [git, "-C", str(root), "tag", "--points-at", "HEAD", "--list", "v*"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        ).stdout.strip()
        status = subprocess.run(
            [git, "-C", str(root), "status", "--porcelain"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        ).stdout.strip()
    except OSError:
        return {"available": False, "commit": "", "tag": "", "dirty": None}
    return {
        "available": True,
        "commit": commit,
        "tag": " ".join(tag.splitlines()) if tag else "",
        "dirty": bool(status),
    }


def load_config(project: Path) -> tuple[dict | None, str | None]:
    path = project / ".devstandard.json"
    if not path.is_file():
        return None, f"缺少 {path}（项目尚未接入 dev-standard）"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f".devstandard.json 无法解析：{exc}"
    if not isinstance(data, dict):
        return None, ".devstandard.json 顶层必须是对象"
    return data, None


def preflight_enabled(config: dict | None) -> bool:
    if not isinstance(config, dict):
        return False
    raw = config.get("preflight")
    return raw is True or (isinstance(raw, dict) and bool(raw.get("enabled", True)))


def agents_version(project: Path) -> str:
    path = project / "AGENTS.md"
    if not path.is_file():
        return ""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return ""
    match = re.search(r"^standard_version:\s*([0-9][0-9A-Za-z.+-]*)", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def has_standard_file(project: Path, name: str) -> bool:
    """只检查标准目录 specs/ 下的 SPEC/场景检查表，避免把老项目自带的同名文件误当标准 SPEC。"""
    specs_dir = project / "specs"
    if not specs_dir.is_dir():
        return False
    return any(p.is_file() for p in specs_dir.rglob(name))


def parse_static_counts(code: int, out: str) -> tuple[int | None, int]:
    match = re.search(r"\[INFO\] 静态检查：(\d+) 个错误，(\d+) 个警告", out)
    if match:
        return int(match.group(1)), int(match.group(2))
    return (None if code == 0 else 1), 0


def run_capture(script_name: str, args: list[str]) -> tuple[int, str, str]:
    script = SCRIPT_DIR / script_name
    try:
        proc = subprocess.run(
            [sys.executable, str(script), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=_child_env(),
        )
    except OSError as exc:
        return 1, "", str(exc)
    return proc.returncode, proc.stdout, proc.stderr


def run_forward(script_name: str, args: list[str]) -> int:
    script = SCRIPT_DIR / script_name
    try:
        proc = subprocess.run([sys.executable, str(script), *args], env=_child_env())
    except OSError as exc:
        print(f"[FAIL] 无法启动 {script_name}：{exc}")
        print(f"[NEXT] 检查 Python 环境与脚本是否存在：{script}")
        return 1
    return proc.returncode


def discover_projects(scan_root: Path | None = None) -> list[Path]:
    """自动发现 scan_root（默认 $HOME\\dev）一级子目录中的接入项目。"""
    root = (scan_root or STANDARD_ROOT.parent).expanduser()
    if not root.is_dir():
        return []
    found: list[Path] = []
    try:
        children = sorted(root.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return []
    for child in children:
        if not child.is_dir() or child.resolve() == STANDARD_ROOT.resolve():
            continue
        if (child / ".devstandard.json").is_file():
            found.append(child.resolve())
    return found


def collect_project_status(project: Path, run_static: bool = True) -> dict:
    standard = read_version()
    project = project.expanduser().resolve()
    info: dict = {
        "project": str(project),
        "exists": project.is_dir(),
        "ok": False,
        "standard_version": standard,
        "config_version": "",
        "agents_version": "",
        "version_match": False,
        "agents_match": False,
        "config_error": None,
        "profile": "",
        "preflight_enabled": False,
        "checks": 0,
        "release_commands": 0,
        "spec_exists": False,
        "scenario_exists": False,
        "static_run": False,
        "static_exit": None,
        "static_errors": None,
        "static_warnings": None,
        "next": "",
    }
    if not info["exists"]:
        info["config_error"] = f"项目目录不存在：{project}"
        info["next"] = "确认项目路径，或运行 devstd init <目录> --profile <profile> 新建项目"
        return info

    config, config_error = load_config(project)
    info["config_error"] = config_error
    info["agents_version"] = agents_version(project)
    info["spec_exists"] = has_standard_file(project, "SPEC.md")
    info["scenario_exists"] = has_standard_file(project, "SCENARIO-EXPANSION.md")
    if isinstance(config, dict):
        info["config_version"] = str(config.get("standard_version") or "").strip()
        info["profile"] = str(config.get("profile") or "none").strip()
        info["preflight_enabled"] = preflight_enabled(config)
        checks = config.get("checks")
        releases = config.get("release_commands")
        info["checks"] = len(checks) if isinstance(checks, list) else 0
        info["release_commands"] = len(releases) if isinstance(releases, list) else 0
        info["version_match"] = bool(info["config_version"]) and info["config_version"] == standard
        info["agents_match"] = bool(info["agents_version"]) and info["agents_version"] == info["config_version"]

    if run_static:
        info["static_run"] = True
        code, out, _err = run_capture("verify.py", ["--project", str(project)])
        info["static_exit"] = code
        info["static_errors"], info["static_warnings"] = parse_static_counts(code, out)

    info["ok"] = bool(
        info["exists"]
        and not info["config_error"]
        and info["version_match"]
        and info["agents_match"]
        and (not info["static_run"] or info["static_exit"] == 0)
    )

    if info["config_error"]:
        info["next"] = (
            f"先接入项目（默认 dry-run 预览；确认后加 --write）："
            f"devstd adopt \"{project}\" --profile <profile>"
        )
    elif not info["version_match"]:
        info["next"] = (
            f"项目版本 {info['config_version'] or '缺失'} 与标准 {standard} 不一致："
            f"先看 CHANGELOG 确认兼容性，再运行 devstd adopt \"{project}\" --write --force（会先备份）"
        )
    elif not info["agents_match"]:
        info["next"] = (
            "AGENTS.md 的 standard_version 与 .devstandard.json 不一致："
            f"修复版本声明，或运行 devstd adopt \"{project}\" --write --force"
        )
    elif info["static_run"] and info["static_exit"] != 0:
        info["next"] = f"先修复上方静态/文档检查错误：devstd check \"{project}\""
    elif info["preflight_enabled"] and not info["spec_exists"]:
        info["next"] = (
            "preflight 已启用但暂无已确认 SPEC：先按 spec-change 写 specs/<id>/SPEC.md 并获确认，"
            f"再运行 devstd preflight \"{project}\""
        )
    else:
        info["next"] = (
            f"可继续开发：改业务代码前运行 devstd preflight \"{project}\"；"
            f"改完运行 devstd verify \"{project}\" --gate change"
        )
    return info


def print_standard_header() -> None:
    version = read_version()
    git = git_summary(STANDARD_ROOT)
    parts = [f"[INFO] dev-standard 标准版本：{version or '未知'}"]
    if git.get("available"):
        extra = f"git={git['commit'] or '未知'}"
        if git.get("tag"):
            extra += f"（标签 {git['tag']}）"
        if git.get("dirty"):
            extra += "，工作区有未提交改动"
        else:
            extra += "，工作区干净"
        parts.append(extra)
    else:
        parts.append("git 信息不可用")
    print("；".join(parts))


def print_project_status(info: dict) -> None:
    print(f"[INFO] 项目：{info['project']}")
    if not info["exists"] or info["config_error"]:
        print(f"[FAIL] {info['config_error'] or '项目目录不存在'}")
        print(f"[NEXT] {info['next']}")
        return
    version_ok = info["version_match"] and info["agents_match"]
    mark = "[OK]" if version_ok else "[FAIL]"
    version_state = "一致" if info["version_match"] else "不一致"
    print(
        f"{mark} 版本：项目 {info['config_version'] or '缺失'} / 标准 {info['standard_version']}（{version_state}）；"
        f"AGENTS={info['agents_version'] or '缺失'}；profile={info['profile']}；"
        f"preflight={'启用' if info['preflight_enabled'] else '未启用'}；"
        f"checks={info['checks']}；release_commands={info['release_commands']}"
    )
    if info["static_run"]:
        static_ok = info["static_exit"] == 0
        errors = info["static_errors"]
        warnings = info["static_warnings"]
        if errors is None:
            errors_text = "见上方输出" if not static_ok else "0"
        else:
            errors_text = str(errors)
        print(
            f"{'[OK]' if static_ok else '[FAIL]'} 静态/文档检查：{errors_text} 个错误，"
            f"{warnings if warnings is not None else '?'} 个警告"
        )
    print(f"[NEXT] {info['next']}")


def cmd_status(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="devstd status", description="查看 dev-standard 与项目状态")
    parser.add_argument("project", nargs="?", default=None, help="项目目录（默认当前目录）")
    parser.add_argument("--project", dest="project_opt", default=None, help="项目目录（可替代位置参数）")
    parser.add_argument("--all", action="store_true", help="自动发现 $HOME\\dev 一级目录中的接入项目")
    parser.add_argument("--json", action="store_true", help="输出 JSON（适合脚本/测试）")
    args = parser.parse_args(argv)

    std_version = read_version()
    git = git_summary(STANDARD_ROOT)
    standard_info = {"version": std_version, "git": git}

    if args.all:
        scan_root = STANDARD_ROOT.parent
        projects = discover_projects(scan_root)
        infos = [collect_project_status(p) for p in projects]
        payload = {
            "mode": "all",
            "standard": standard_info,
            "scan_root": str(scan_root),
            "projects": infos,
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0 if all(i["ok"] for i in infos) else 1
        print_standard_header()
        if not infos:
            print(f"[INFO] 在 {scan_root} 一级目录未发现已接入项目（.devstandard.json）")
            print("[NEXT] 接入已有项目：devstd adopt <目录> --profile <profile>；新建项目：devstd init <目录> --profile <profile>")
            return 0
        for info in infos:
            name = Path(info["project"]).name
            if info["ok"]:
                print(
                    f"[OK] {name}：{info['config_version']}（与标准一致）；profile={info['profile']}；"
                    f"preflight={'启用' if info['preflight_enabled'] else '未启用'}；"
                    f"静态 {info['static_errors'] if info['static_errors'] is not None else '?'} 错误 "
                    f"{info['static_warnings'] if info['static_warnings'] is not None else '?'} 警告"
                )
                print(f"       [NEXT] {info['next']}")
            else:
                print(
                    f"[FAIL] {name}：项目 {info['config_version'] or '缺失'} / 标准 {std_version}；"
                    f"profile={info['profile'] or '?'}；"
                    f"静态退出码={info['static_exit'] if info['static_exit'] is not None else '?'}"
                )
                print(f"       [NEXT] {info['next']}")
        return 0 if all(i["ok"] for i in infos) else 1

    explicit = args.project_opt or args.project
    project = Path(explicit).expanduser() if explicit else Path.cwd()
    project = project.resolve()
    if not explicit and project == STANDARD_ROOT.resolve():
        payload = {"mode": "standard", "standard": standard_info}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        print_standard_header()
        print("[INFO] 当前目录是 dev-standard 标准仓库，不是接入项目")
        print("[NEXT] 查看接入项目：devstd status --all；标准自检：python scripts\\standard_selfcheck.py")
        return 0

    info = collect_project_status(project)
    payload = {"mode": "project", "standard": standard_info, "project": info}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if info["ok"] else 1
    print_standard_header()
    if not explicit and not (project / ".devstandard.json").is_file():
        print(f"[INFO] 当前目录未接入 dev-standard：{project}")
        print("[NEXT] 查看全部接入项目：devstd status --all；接入当前项目：devstd adopt . --profile <profile>")
        return 0
    print_project_status(info)
    return 0 if info["ok"] else 1


def _split_project_arg(argv: list[str], default: str = ".") -> tuple[list[str], str]:
    """若没有 --project，则取首个位置参数作为项目目录并转换为 --project。"""
    if any(a == "--project" or a.startswith("--project=") for a in argv):
        for idx, token in enumerate(argv):
            if token == "--project" and idx + 1 < len(argv):
                return argv, argv[idx + 1]
            if token.startswith("--project="):
                return argv, token.split("=", 1)[1]
        return argv, default
    if argv and not argv[0].startswith("-"):
        return ["--project", argv[0], *argv[1:]], argv[0]
    return ["--project", default, *argv], default


def cmd_init(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="devstd init", description="新建独立项目（薄封装 init_project.py）")
    parser.add_argument("target", help="新项目目录，例如 $HOME\\dev\\my-app")
    parser.add_argument("--name", default=None, help="项目显示名（默认目录名）")
    parser.add_argument("--profile", default="none", help="技术栈 profile（默认 none）")
    args, extra = parser.parse_known_args(argv)
    name = args.name or Path(args.target).expanduser().name or "app"
    return run_forward(
        "init_project.py",
        ["--target", args.target, "--name", name, "--profile", args.profile, *extra],
    )


def collect_check_summary(project: Path, mode: str = "feature") -> dict:
    """汇总单个项目的静态/文档检查与按需 preflight 结果（供 check --all 使用）。"""
    project = project.expanduser().resolve()
    info = {
        "project": str(project),
        "exists": project.is_dir(),
        "ok": False,
        "config_error": None,
        "static_exit": None,
        "static_errors": None,
        "static_warnings": None,
        "preflight": "skipped",
        "mode": mode,
        "next": "",
    }
    if not info["exists"]:
        info["config_error"] = f"项目目录不存在：{project}"
        info["next"] = f"确认路径：devstd status \"{project}\""
        return info
    config, config_error = load_config(project)
    if config_error:
        info["config_error"] = config_error
        info["next"] = f"先接入项目（默认 dry-run 预览）：devstd adopt \"{project}\" --profile <profile>"
        return info
    code, out, _err = run_capture("verify.py", ["--project", str(project)])
    info["static_exit"] = code
    info["static_errors"], info["static_warnings"] = parse_static_counts(code, out)
    enabled = preflight_enabled(config)
    target_name = "SPEC.md" if mode == "feature" else "SCENARIO-EXPANSION.md"
    has_target = has_standard_file(project, target_name)
    if enabled or has_target:
        pf_code, _pf_out, _pf_err = run_capture("preflight.py", ["--project", str(project), "--mode", mode])
        info["preflight"] = "passed" if pf_code == 0 else "failed"
    info["ok"] = code == 0 and info["preflight"] != "failed"
    if not info["ok"]:
        info["next"] = f"详细检查并修复：devstd check \"{project}\""
    return info


def cmd_check_all(mode: str) -> int:
    scan_root = STANDARD_ROOT.parent
    projects = discover_projects(scan_root)
    print(f"[INFO] devstd check --all：扫描 {scan_root}（{len(projects)} 个接入项目，mode={mode}）")
    if not projects:
        print("[INFO] 未发现已接入项目（.devstandard.json）")
        print("[NEXT] 接入项目：devstd adopt <目录> --profile <profile>；新建项目：devstd init <目录> --profile <profile>")
        return 0
    results = [collect_check_summary(p, mode) for p in projects]
    for info in results:
        name = Path(info["project"]).name
        if info["config_error"]:
            print(f"[FAIL] {name}：{info['config_error']}")
            print(f"       [NEXT] {info['next']}")
            continue
        pf_text = {
            "passed": "preflight 通过",
            "failed": "preflight 失败",
            "skipped": "preflight 已跳过",
        }.get(info["preflight"], f"preflight {info['preflight']}")
        mark = "[OK]" if info["ok"] else "[FAIL]"
        errors = info["static_errors"] if info["static_errors"] is not None else "?"
        warnings = info["static_warnings"] if info["static_warnings"] is not None else "?"
        print(f"{mark} {name}：静态 {errors} 错误 {warnings} 警告；{pf_text}")
        if not info["ok"]:
            print(f"       [NEXT] {info['next']}")
    failed = [i for i in results if not i["ok"]]
    if not failed:
        print(f"[OK] 共 {len(results)} 个接入项目检查通过")
        return 0
    print(f"[FAIL] {len(failed)}/{len(results)} 个接入项目未通过")
    print("[NEXT] 按上方提示逐个修复后重跑 devstd check --all")
    return 1


def cmd_check(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="devstd check", description="静态/文档检查 + 按需 preflight")
    parser.add_argument("project", nargs="?", default=None, help="项目目录（默认当前目录）")
    parser.add_argument("--project", dest="project_opt", default=None, help="项目目录（可替代位置参数）")
    parser.add_argument("--all", action="store_true", help="汇总检查 $HOME\\dev 一级目录中的全部接入项目")
    parser.add_argument("--mode", choices=["feature", "scenario"], default="feature", help="preflight 模式")
    args = parser.parse_args(argv)
    if args.all:
        if args.project or args.project_opt:
            print("[FAIL] --all 不能同时指定项目目录")
            print("[NEXT] 二选一：devstd check --all 或 devstd check <目录>")
            return 2
        return cmd_check_all(args.mode)
    project = Path(args.project_opt or args.project or ".").expanduser().resolve()

    if project == STANDARD_ROOT.resolve():
        print("[INFO] 检测到 dev-standard 标准仓库：运行 standard_selfcheck.py")
        rc = run_forward("standard_selfcheck.py", [])
        if rc != 0:
            print("[NEXT] 按上方 [FAIL] 修复标准仓库一致性问题后重跑 devstd check")
        return rc

    if not project.is_dir():
        print(f"[FAIL] 项目目录不存在：{project}")
        print("[NEXT] 确认路径，或用 devstd init <目录> --profile <profile> 新建项目")
        return 1
    config, config_error = load_config(project)
    if config_error:
        print(f"[FAIL] {config_error}")
        print(f"[NEXT] 先接入项目（默认 dry-run 预览）：devstd adopt \"{project}\" --profile <profile>")
        return 1

    print(f"[INFO] devstd check：{project}")
    static_rc = run_forward("verify.py", ["--project", str(project)])
    enabled = preflight_enabled(config)
    if args.mode == "feature":
        has_target = has_standard_file(project, "SPEC.md")
        target_name = "specs/**/SPEC.md"
    else:
        has_target = has_standard_file(project, "SCENARIO-EXPANSION.md")
        target_name = "specs/**/SCENARIO-EXPANSION.md"
    preflight_rc: int | None = None
    if enabled or has_target:
        print(f"[INFO] 运行 preflight（mode={args.mode}）")
        preflight_rc = run_forward("preflight.py", ["--project", str(project), "--mode", args.mode])
    else:
        print(
            f"[SKIP] preflight（mode={args.mode}）：项目未启用 preflight 且未发现 {target_name}，"
            "跳过（未执行，不冒充通过）"
        )

    ok = static_rc == 0 and (preflight_rc is None or preflight_rc == 0)
    if ok:
        preflight_text = "preflight 通过" if preflight_rc is not None else "preflight 已跳过"
        print(f"[OK] devstd check 通过：静态/文档检查通过；{preflight_text}")
        print(f"[NEXT] 改业务代码前运行 devstd preflight \"{project}\"；改完运行 devstd verify \"{project}\" --gate change")
        return 0
    print("[FAIL] devstd check 未通过")
    print(f"[NEXT] 按上方 [FAIL] 修复后重跑 devstd check \"{project}\"")
    return 1


JSON_VERSION_RE = re.compile(r'("standard_version"\s*:\s*")([^"]*)(")')
AGENTS_VERSION_RE = re.compile(r"^(standard_version:\s*)([^\r\n]+)", re.MULTILINE)


def _read_text_preserve(path: Path) -> tuple[str, bool]:
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    return raw.decode("utf-8-sig"), has_bom


def _write_text_preserve(path: Path, text: str, has_bom: bool) -> None:
    data = text.encode("utf-8")
    if has_bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)


def plan_version_sync(project: Path, target_version: str) -> dict:
    """规划版本声明同步：只改 .devstandard.json 的 standard_version 与 AGENTS.md 的版本行。"""
    project = project.expanduser().resolve()
    plan = {
        "project": str(project),
        "exists": project.is_dir(),
        "ok": False,
        "needed": False,
        "changes": [],
        "updates": [],
        "errors": [],
        "next": "",
    }
    if not project.is_dir():
        plan["errors"].append(f"项目目录不存在：{project}")
        plan["next"] = "确认路径，或运行 devstd init <目录> --profile <profile> 新建项目"
        return plan
    _config, config_error = load_config(project)
    if config_error:
        plan["errors"].append(config_error)
        plan["next"] = f"先接入项目（默认 dry-run）：devstd adopt \"{project}\" --profile <profile>"
        return plan

    config_path = project / ".devstandard.json"
    agents_path = project / "AGENTS.md"
    try:
        config_text, config_bom = _read_text_preserve(config_path)
    except OSError as exc:
        plan["errors"].append(f".devstandard.json 无法读取：{exc}")
    else:
        match = JSON_VERSION_RE.search(config_text)
        if not match:
            plan["errors"].append(".devstandard.json 未找到字符串字段 standard_version")
        else:
            old = match.group(2)
            new_text = config_text[:match.start(2)] + target_version + config_text[match.end(2):]
            if old != target_version:
                plan["updates"].append({
                    "path": config_path,
                    "file": ".devstandard.json",
                    "old": old,
                    "new": target_version,
                    "text": new_text,
                    "orig_text": config_text,
                    "bom": config_bom,
                })
                plan["changes"].append({
                    "file": ".devstandard.json", "old": old, "new": target_version,
                })

    if not agents_path.is_file():
        plan["errors"].append("缺少 AGENTS.md（无法同步 standard_version）")
    else:
        try:
            agents_text, agents_bom = _read_text_preserve(agents_path)
        except OSError as exc:
            plan["errors"].append(f"AGENTS.md 无法读取：{exc}")
        else:
            match = AGENTS_VERSION_RE.search(agents_text)
            if not match:
                plan["errors"].append("AGENTS.md 未找到 standard_version: 行")
            else:
                old = match.group(2).strip()
                new_text = agents_text[:match.start(2)] + target_version + agents_text[match.end(2):]
                if old != target_version:
                    plan["updates"].append({
                        "path": agents_path,
                        "file": "AGENTS.md",
                        "old": old,
                        "new": target_version,
                        "text": new_text,
                        "orig_text": agents_text,
                        "bom": agents_bom,
                    })
                    plan["changes"].append({
                        "file": "AGENTS.md", "old": old, "new": target_version,
                    })

    plan["ok"] = not plan["errors"]
    plan["needed"] = bool(plan["changes"])
    if not plan["ok"]:
        plan["next"] = f"先修复项目声明：devstd status \"{project}\""
    return plan


def cmd_sync_version(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="devstd sync-version",
        description="预览/同步项目 .devstandard.json 与 AGENTS.md 的版本声明到当前标准版本",
    )
    parser.add_argument("project", nargs="?", default=None, help="项目目录（默认当前目录）")
    parser.add_argument("--project", dest="project_opt", default=None, help="项目目录（可替代位置参数）")
    parser.add_argument("--all", action="store_true", help="同步 $HOME\\dev 一级目录中的全部接入项目")
    parser.add_argument("--write", action="store_true", help="实际写入；不加时只预览（dry-run）")
    args = parser.parse_args(argv)
    target = read_version()
    if not target:
        print("[FAIL] 无法读取标准版本（VERSION 缺失或为空）")
        print(f"[NEXT] 检查 {VERSION_FILE}")
        return 1
    if args.all:
        if args.project or args.project_opt:
            print("[FAIL] --all 不能同时指定项目目录")
            print("[NEXT] 二选一：devstd sync-version --all 或 devstd sync-version <目录>")
            return 2
        scan_root = STANDARD_ROOT.parent
        projects = discover_projects(scan_root)
        if not projects:
            print(f"[INFO] 在 {scan_root} 一级目录未发现已接入项目（.devstandard.json）")
            print("[NEXT] 接入项目：devstd adopt <目录> --profile <profile>；新建项目：devstd init <目录> --profile <profile>")
            return 0
    else:
        explicit = args.project_opt or args.project
        if not explicit:
            project = Path.cwd().resolve()
            if project == STANDARD_ROOT.resolve():
                print("[FAIL] 当前目录是 dev-standard 标准仓库，请指定项目或使用 --all")
                print("[NEXT] 预览全部项目：devstd sync-version --all；确认后加 --write")
                return 2
        else:
            project = Path(explicit).expanduser().resolve()
        projects = [project]

    mode_text = "写入" if args.write else "预览（dry-run）"
    print(f"[INFO] devstd sync-version（{mode_text}）：标准版本 {target}，共 {len(projects)} 个项目")
    all_ok = True
    for project in projects:
        name = project.name
        plan = plan_version_sync(project, target)
        if not plan["ok"]:
            all_ok = False
            print(f"[FAIL] {name}：无法同步版本声明")
            for err in plan["errors"]:
                print(f"       - {err}")
            print(f"       [NEXT] {plan['next']}")
            continue
        if not plan["needed"]:
            print(f"[OK] {name}：版本声明已是 {target}，无需修改")
            if args.write:
                code, out, _err = run_capture("verify.py", ["--project", str(project)])
                errors, warnings = parse_static_counts(code, out)
                print(f"  {'[OK]' if code == 0 else '[FAIL]'} 静态/文档检查：{errors if errors is not None else '?'} 个错误，{warnings} 个警告")
                if code != 0:
                    all_ok = False
                    print(f"  [NEXT] 修复后运行：devstd check \"{project}\"")
            continue
        if not args.write:
            print(f"[DRY-RUN] {name}：将同步到 {target}")
            for change in plan["changes"]:
                print(f"  {change['file']}: {change['old']} -> {change['new']}")
            continue
        written: list[dict] = []
        try:
            for update in plan["updates"]:
                _write_text_preserve(update["path"], update["text"], update["bom"])
                written.append(update)
        except OSError as exc:
            for done in written:
                try:
                    _write_text_preserve(done["path"], done["orig_text"], done["bom"])
                except OSError:
                    pass
            all_ok = False
            print(f"[FAIL] {name}：写入失败：{exc}（已回滚本次已写文件）")
            print(f"       [NEXT] 检查文件权限后重试：devstd sync-version \"{project}\" --write")
            continue
        print(f"[OK] {name}：已同步到 {target}")
        for change in plan["changes"]:
            print(f"  {change['file']}: {change['old']} -> {change['new']}")
        code, out, _err = run_capture("verify.py", ["--project", str(project)])
        errors, warnings = parse_static_counts(code, out)
        print(f"  {'[OK]' if code == 0 else '[FAIL]'} 静态/文档检查：{errors if errors is not None else '?'} 个错误，{warnings} 个警告")
        if code != 0:
            all_ok = False
            print(f"  [NEXT] 修复后运行：devstd check \"{project}\"")

    if not args.write:
        print("[NEXT] 以上仅预览未写入；确认后加 --write 实际写入（如 devstd sync-version --all --write）")
        return 0 if all_ok else 1
    if all_ok:
        if len(projects) > 1:
            print(f"[OK] 版本同步完成：{len(projects)} 个项目已处理；下一步 devstd check --all")
        else:
            print(f"[OK] 版本同步完成；下一步 devstd check \"{projects[0]}\"")
        return 0
    print("[FAIL] 有项目未能完成版本同步，请按上方 [NEXT] 处理")
    return 1


def cmd_passthrough(command: str, argv: list[str]) -> int:
    script = FORWARD_SCRIPTS[command]
    if command in PROJECT_SCRIPTS:
        args, _project = _split_project_arg(argv)
        return run_forward(script, args)
    return run_forward(script, argv)


def cmd_overview() -> int:
    """无参数默认总览：标准版本 + 全部接入项目状态 + 每个项目下一步。"""
    rc = cmd_status(["--all"])
    print("[NEXT] 单项目详情：devstd status <目录>；汇总检查：devstd check --all；完整命令：devstd --help")
    return rc


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        return cmd_overview()
    if argv[0] in {"-h", "--help", "help"}:
        print(USAGE)
        return 0
    command, rest = argv[0], argv[1:]
    if command in {"--version", "version"}:
        print(f"dev-standard {read_version() or '未知'}")
        return 0
    if command == "status":
        return cmd_status(rest)
    if command == "init":
        return cmd_init(rest)
    if command == "check":
        return cmd_check(rest)
    if command == "sync-version":
        return cmd_sync_version(rest)
    if command in FORWARD_SCRIPTS:
        return cmd_passthrough(command, rest)
    print(f"[FAIL] 未知命令：{command}")
    print("[NEXT] 可用命令：status、init、adopt、backup、check、sync-version、verify、preflight、coverage、doc、radar、evolve")
    print("       查看帮助：devstd --help")
    return 2


if __name__ == "__main__":
    sys.exit(main())