#!/usr/bin/env python3
"""把已有/已完成项目薄接入 dev-standard（默认只预览，--write 才落盘）。

用法：
    python adopt_project.py --project $HOME\\dev\\my-app --profile electron-next
    python adopt_project.py --project $HOME\\dev\\my-app --profile electron-next --write
    python adopt_project.py --project $HOME\\dev\\my-app --profile electron-next --write --force

安全边界：
- 默认 dry-run：只打印将写入/更新的内容，不改任何文件；加 --write 才落盘。
- 写入前自动调用 backup_project.py 备份；备份失败立即中止。
- 只写两个薄接入点：`.devstandard.json` 与 `AGENTS.md` 中的 dev-standard 标记块；
  不修改业务代码、不迁移/删除旧文档、不自动提交、不推送远程、不真机、不发版。
- 已有 `.devstandard.json` 默认拒绝覆盖；已接入同一版本且 AGENTS 有 standard_version 时幂等返回 0（零写入、不重复备份、不追加标记块）；
  已接入旧版本未加 `--force` 返回 2 并提示先看 CHANGELOG；升级/补齐需显式 `--force`（先备份；保留已有字段；无标记块的自定义 AGENTS 只更新 standard_version 行）。
- 已有 `AGENTS.md` 只追加或更新 `<!-- dev-standard:begin -->...<!-- dev-standard:end -->` 标记块，保留原有内容。
- 写入后运行静态 verify.py + doc_check.py；命令级验证需用户自行运行 verify.py --run。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
STANDARD_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import backup_project  # noqa: E402

BLOCK_BEGIN = "<!-- dev-standard:begin -->"
BLOCK_END = "<!-- dev-standard:end -->"
BLOCK_RE = re.compile(r"<!-- dev-standard:begin -->.*?<!-- dev-standard:end -->", re.DOTALL)
LEGACY_CANDIDATES = [
    "README.md",
    "HANDOFF.md",
    "handto.md",
    "ISSUES.md",
    "STATE.md",
    "PROJECT.md",
    "DECISIONS.md",
]


def read_version() -> str:
    version_file = STANDARD_ROOT / "VERSION"
    if not version_file.is_file():
        raise RuntimeError(f"找不到标准版本文件：{version_file}")
    return version_file.read_text(encoding="utf-8-sig").strip()


def read_profile_defaults(profile: str) -> dict:
    if profile == "none":
        return {}
    path = STANDARD_ROOT / "profiles" / profile / "defaults.json"
    if not path.is_file():
        raise RuntimeError(f"找不到 profile 默认配置：{path}")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise RuntimeError(f"profile 默认配置不是 JSON 对象：{path}")
    return data


def read_package_scripts(project: Path) -> tuple[dict[str, str] | None, str | None]:
    package_json = project / "package.json"
    if not package_json.is_file():
        return None, None
    try:
        data = json.loads(package_json.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"package.json 无法解析，跳过 npm 命令探测：{exc}"
    scripts = data.get("scripts") if isinstance(data, dict) else None
    if not isinstance(scripts, dict):
        return {}, None
    return {str(k): str(v) for k, v in scripts.items()}, None


def _resolve_npm_command(command: str, scripts: dict[str, str]) -> str | None:
    if command == "npm test":
        if "test" in scripts:
            return "npm test"
        for alias in ("test:unit", "test:all"):
            if alias in scripts:
                return f"npm run {alias}"
        return None
    prefix = "npm run "
    if not command.startswith(prefix):
        return None
    script = command[len(prefix):].strip()
    if script in scripts:
        return command
    aliases = {
        "typecheck": ["type-check", "typecheck", "check-types", "tsc"],
        "smoke": ["smoke", "smoke:all", "smoke-test", "smoke:test"],
    }
    for alias in aliases.get(script, []):
        if alias in scripts:
            return f"npm run {alias}"
    return None


def detect_commands(project: Path, profile: str) -> tuple[list[dict], list[dict], list[str]]:
    """按 profile defaults 探测真实存在的命令；不编造不存在的脚本。

    保留 defaults 中的 type / required_for，供 verify.py --gate change|release 使用。
    """
    notes: list[str] = []
    if profile == "none":
        return [], [], ["profile=none：未预填 checks/release_commands，请按项目实际手工补充"]

    defaults = read_profile_defaults(profile)
    scripts, package_error = read_package_scripts(project)
    if package_error:
        notes.append(package_error)

    has_gradlew = (project / "gradlew.bat").is_file() or (project / "gradlew").is_file()
    gradlew = "gradlew.bat" if sys.platform == "win32" else "./gradlew"
    if has_gradlew and not (project / gradlew.lstrip("./")).is_file():
        gradlew = "gradlew.bat" if (project / "gradlew.bat").is_file() else "./gradlew"

    def collect(raw_items, default_required_for: str) -> list[dict]:
        if not isinstance(raw_items, list):
            return []
        collected: list[dict] = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or "").strip()
            command = str(item.get("command") or "").strip().replace("{{GRADLEW}}", gradlew)
            if not name or not command:
                continue
            resolved = None
            if "gradlew" in command:
                resolved = command if has_gradlew else None
            elif command.startswith("npm "):
                if scripts is None:
                    resolved = None
                else:
                    resolved = _resolve_npm_command(command, scripts)
            else:
                # 非 npm/gradle 的命令无法仅凭文件探测，保守不自动写入。
                resolved = None
            if resolved:
                entry = {"name": name, "command": resolved}
                timeout = item.get("timeout_sec")
                if isinstance(timeout, int) and timeout > 0:
                    entry["timeout_sec"] = timeout
                cmd_type = str(item.get("type") or "").strip().lower()
                if cmd_type:
                    entry["type"] = cmd_type
                required_for = str(item.get("required_for") or default_required_for).strip().lower()
                if required_for not in {"change", "release"}:
                    required_for = default_required_for
                entry["required_for"] = "release" if default_required_for == "release" else required_for
                collected.append(entry)
        return collected

    checks = collect(defaults.get("checks", []), "change")
    release_commands = collect(defaults.get("release_commands", []), "release")
    if not checks:
        notes.append(f"未按 profile={profile} 探测到可用 checks，请按项目实际手工补充 .devstandard.json")
    elif not any(str(c.get("type") or "") in {"unit", "integration", "e2e", "smoke"} for c in checks + release_commands):
        test_scripts = sorted(
            name for name in (scripts or {})
            if name == "test" or name.startswith("test:") or name == "smoke" or name.startswith("smoke:")
        )
        if test_scripts:
            notes.append(
                "检测到 package.json 测试脚本（" + ", ".join(test_scripts) + "）但未纳入 checks；"
                "请按 skills/test-standard/SKILL.md 手工补充并标注 type"
            )
    return checks, release_commands, notes


def detect_legacy_docs(project: Path) -> tuple[list[str], list[str]]:
    required_files = ["AGENTS.md"]
    for name in LEGACY_CANDIDATES:
        if (project / name).is_file() and name not in required_files:
            required_files.append(name)
    scan_roots = list(required_files)
    if ".devstandard.json" not in scan_roots:
        scan_roots.append(".devstandard.json")
    return required_files, scan_roots


def render_block(version: str, profile: str, project_name: str, adopted: str) -> str:
    std = str(STANDARD_ROOT)
    return f"""{BLOCK_BEGIN}
# dev-standard 接入（由 adopt_project.py 管理；请保留 begin/end 标记）

standard_version: {version}
standard_path: {std}
profile: {profile}
adopted_at: {adopted}

本项目（{project_name}）已接入用户个人开发标准 `dev-standard`。完整规则以 `{std}\\AGENTS.md` 与 `CONSTITUTION.md` 为准；本项目既有文档与产品红线优先。

## 自动生效（用户无需提醒）

- 用户只需正常描述需求，**不需要**说“按标准/集合讨论/写 SPEC/做调研”。
- 新功能/中改：按 L2 走 `spec-change`，先按 `templates/audit/FUNCTIONAL-CHECKLIST.md` P 节做集合讨论 + GitHub 开源/抖音等其他平台同类项目调研 + 功能性与操作体验建议，写 SPEC 并等用户确认后再改代码；只说“增加新功能”未说具体内容时先问清目标。
- 小修/单点 bug：按 L1 最小改动 + 针对性验证；bug 修复优先补回归测试，按 `{std}\\skills\\test-standard\\SKILL.md` 记录测试证据。
- 检查/走查：按 `walkthrough-audit` 与 `FUNCTIONAL-CHECKLIST.md` / `UI-QUALITY-CHECKLIST.md` / `PERFORMANCE-STABILITY-CHECKLIST.md` 核对并标注证据级别；测试计划/用例/覆盖率按 `{std}\\skills\\test-standard\\SKILL.md` 与 `templates\\audit\\TEST-PLAN.md`。
- 发版/打包：读 `release-audit` 并运行 `artifact_audit.py`；发布前执行 `verify.py --project . --gate release`（未执行写未执行）；仍需用户明确发版指令。
- 首次接入/升级改造：读 `{std}\\skills\\adopt-project\\SKILL.md`；任何升级改造改动前先备份（`python {std}\\scripts\\backup_project.py --project <项目目录>`）。
- 会话未加载本文件时，兜底口令“按标准做”。

## 常用命令

```powershell
python {std}\\scripts\\verify.py --project . --run --gate change
python {std}\\scripts\\verify.py --project . --run --gate release
python {std}\\scripts\\doc_check.py --project .
python {std}\\scripts\\backup_project.py --project .
```
{BLOCK_END}"""


def read_exact(path: Path) -> tuple[str, str, bool]:
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in text else "\n"
    return text.replace("\r\n", "\n"), newline, bom


def write_exact(path: Path, text: str, newline: str, bom: bool) -> None:
    normalized = text.replace("\r\n", "\n")
    if newline == "\r\n":
        normalized = normalized.replace("\n", "\r\n")
    data = normalized.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    tmp = path.with_name(path.name + ".devstandard.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def plan_agents(project: Path, block: str, version: str, update_version_only: bool = False) -> tuple[str, str, str, str, bool]:
    """返回 (action, new_content, newline, bom, changed)。"""
    path = project / "AGENTS.md"
    if path.is_file():
        text, newline, bom = read_exact(path)
        if BLOCK_RE.search(text):
            new_text = BLOCK_RE.sub(lambda _: block, text, count=1)
            action = "update_marker_block"
        elif update_version_only and re.search(r"^standard_version:\s*.*$", text, re.MULTILINE):
            new_text = re.sub(r"^standard_version:\s*.*$", f"standard_version: {version}", text, count=1, flags=re.MULTILINE)
            action = "update_version_line"
        else:
            stripped = text.rstrip("\n")
            new_text = (stripped + "\n\n" if stripped else "") + block + "\n"
            action = "append_marker_block"
        return action, new_text, newline, bom, new_text != text
    title = f"# {project.name} — Agent 入口\n\n"
    return "create_file", title + block + "\n", "\n", False, True


def plan_config(
    project: Path,
    version: str,
    profile_arg: str | None,
    force: bool,
    existing: dict | None,
    config_path: Path,
) -> tuple[str, dict | None, str | None]:
    """返回 (action, new_config_or_None, error_or_None)。"""
    detected_profile = profile_arg or (str(existing.get("profile") or "none") if isinstance(existing, dict) else "none")
    supported_profiles = {"none", "android-tv", "electron-next", "wechat-miniapp"}
    if profile_arg and profile_arg not in supported_profiles:
        return "error", None, f"不支持的 profile：{profile_arg}（支持 none/android-tv/electron-next/wechat-miniapp）"
    if not profile_arg and not isinstance(existing, dict) and detected_profile not in supported_profiles:
        detected_profile = "none"

    if config_path.exists():
        if not isinstance(existing, dict):
            if not force:
                return "error", None, "已有 .devstandard.json 无法解析/不是对象；默认拒绝覆盖，确认后用 --force 重建（会先备份）"
            required_files, scan_roots = detect_legacy_docs(project)
            checks, release_commands, _ = detect_commands(project, detected_profile)
            return "rebuild", {
                "standard_version": version,
                "standard_path": str(STANDARD_ROOT),
                "profile": detected_profile,
                "doc_check": {
                    "mode": "legacy",
                    "required_files": required_files,
                    "required_dirs": [],
                    "scan_roots": scan_roots,
                },
                "checks": checks,
                "release_commands": release_commands,
            }, None

        existing_version = str(existing.get("standard_version") or "").strip()
        if existing_version == version and not force:
            return "noop", existing, None
        if existing_version != version and not force:
            return "error", None, (
                f"已有 .devstandard.json（standard_version={existing_version or '未声明'}），"
                f"当前标准为 {version}；默认拒绝覆盖。确认升级/补齐请加 --force（会先备份并保留已有配置字段）"
            )
        if force:
            merged = dict(existing)
            merged["standard_version"] = version
            merged["standard_path"] = str(STANDARD_ROOT)
            if profile_arg:
                merged["profile"] = profile_arg
            elif not merged.get("profile"):
                merged["profile"] = "none"
            if "doc_check" not in merged:
                required_files, scan_roots = detect_legacy_docs(project)
                merged["doc_check"] = {
                    "mode": "legacy",
                    "required_files": required_files,
                    "required_dirs": [],
                    "scan_roots": scan_roots,
                }
            if "checks" not in merged or "release_commands" not in merged:
                checks, release_commands, _ = detect_commands(project, str(merged.get("profile") or "none"))
                merged.setdefault("checks", checks)
                merged.setdefault("release_commands", release_commands)
            return ("update" if merged != existing else "noop"), merged, None

    required_files, scan_roots = detect_legacy_docs(project)
    checks, release_commands, _ = detect_commands(project, detected_profile)
    cfg = {
        "standard_version": version,
        "standard_path": str(STANDARD_ROOT),
        "profile": detected_profile,
        "doc_check": {
            "mode": "legacy",
            "required_files": required_files,
            "required_dirs": [],
            "scan_roots": scan_roots,
        },
        "checks": checks,
        "release_commands": release_commands,
    }
    return "create", cfg, None


def load_existing_config(config_path: Path) -> tuple[dict | None, str | None]:
    if not config_path.exists():
        return None, None
    try:
        data = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f".devstandard.json 无法解析：{exc}"
    if not isinstance(data, dict):
        return None, ".devstandard.json 顶层不是对象"
    return data, None


def run_static_checks(project: Path) -> bool:
    success = True
    for script_name in ["verify.py", "doc_check.py"]:
        script = SCRIPT_DIR / script_name
        print(f"\n[RUN] {script_name}（静态检查，不执行项目测试/构建）")
        proc = subprocess.run(
            [sys.executable, str(script), "--project", str(project)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        output = (proc.stdout or "").rstrip()
        if output:
            print(output)
        if proc.stderr and proc.stderr.strip():
            print(proc.stderr.strip())
        if proc.returncode != 0:
            success = False
            print(f"[FAIL] {script_name} 静态检查失败（退出码 {proc.returncode}）")
    return success


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="把已有项目薄接入 dev-standard（默认 dry-run，--write 才落盘并先备份）")
    parser.add_argument("--project", required=True, help="已有项目目录")
    parser.add_argument("--profile", default=None, help="none / android-tv / electron-next / wechat-miniapp（默认 none；force 时省略则保留原值）")
    parser.add_argument("--name", default=None, help="项目显示名（仅新建 AGENTS.md 标题使用，默认目录名）")
    parser.add_argument("--write", action="store_true", help="实际写入（默认只预览）")
    parser.add_argument("--force", action="store_true", help="允许更新已有 .devstandard.json / 重建损坏配置（先备份；不覆盖 checks 等已有字段）")
    parser.add_argument("--backup-root", default=None, help="备份根目录（默认 $HOME\\Backups\\dev-standard 或 ~/Backups/dev-standard）")
    args = parser.parse_args(argv)

    project = Path(args.project).expanduser().resolve()
    if not project.is_dir():
        print(f"[FAIL] 项目目录不存在：{project}")
        return 1
    if not any(project.iterdir()):
        print(f"[FAIL] 项目目录为空：{project}")
        print("       新项目请用 scripts\\init_project.py；已有项目需目录内已有代码/文档")
        return 1
    if project == STANDARD_ROOT or STANDARD_ROOT in project.parents:
        print("[FAIL] 不能对 dev-standard 仓库自身或其子目录执行接入")
        return 1

    try:
        version = read_version()
    except RuntimeError as exc:
        print(f"[FAIL] {exc}")
        return 1

    config_path = project / ".devstandard.json"
    existing, load_error = load_existing_config(config_path)
    if load_error:
        print(f"[WARN] {load_error}")
        existing = None

    agents_path = project / "AGENTS.md"
    existing_agents_text = read_exact(agents_path)[0] if agents_path.is_file() else ""
    agents_has_version = bool(re.search(r"^standard_version:\s*\d+\.\d+\.\d+", existing_agents_text, re.MULTILINE))
    existing_version = str(existing.get("standard_version") or "").strip() if isinstance(existing, dict) else ""

    # 已接入项目被再次说“接入标准”：幂等识别，不重复薄接入、不追加/覆盖 AGENTS、不重复备份。
    if isinstance(existing, dict) and existing_version:
        if existing_version == version and agents_has_version:
            print(f"[OK] 项目已接入 dev-standard {version}（.devstandard.json 与 AGENTS.md standard_version 均存在），无需重复接入；未改动任何文件、未追加标记块、未重复备份。")
            static_ok = run_static_checks(project)
            return 0 if static_ok else 1
        if existing_version != version and not args.force:
            print(f"[WARN] 项目已接入 dev-standard {existing_version}，当前标准为 {version}；默认不覆盖已有配置与 AGENTS，未做任何写入。")
            print(f"[NEXT] 先看 CHANGELOG 决定是否升级；确认升级配置可运行：python \"{Path(__file__).resolve()}\" --project \"{project}\" --profile \"{existing.get('profile') or 'none'}\" --write --force")
            print("[NEXT] 如只想按当前标准做只读体检，可按 skills/adopt-project/SKILL.md 输出基线审计，不改配置/业务代码。")
            return 2
        if existing_version == version and not agents_has_version and not args.force:
            print("[FAIL] 存在 .devstandard.json，但 AGENTS.md 缺少 standard_version 声明；默认不修改。确认补全请加 --force（会先备份）。")
            return 1

    config_action, new_config, config_error = plan_config(
        project, version, args.profile, args.force, existing, config_path
    )
    if config_error:
        print(f"[FAIL] {config_error}")
        return 1
    if new_config is None:
        new_config = existing if isinstance(existing, dict) else {}

    effective_profile = str(new_config.get("profile") or (args.profile or "none"))
    project_name = args.name or project.name
    adopted_match = re.search(r"^adopted_at:\s*(\d{4}-\d{2}-\d{2})", existing_agents_text, re.MULTILINE)
    if config_action in {"create", "rebuild"}:
        adopted_date = date.today().isoformat()
    else:
        adopted_date = adopted_match.group(1) if adopted_match else date.today().isoformat()
    block = render_block(version, effective_profile, project_name, adopted_date)
    update_version_only = bool(isinstance(existing, dict) and existing_version and agents_has_version and existing_version != version)
    agents_action, new_agents_text, agents_newline, agents_bom, agents_changed = plan_agents(
        project, block, version, update_version_only=update_version_only
    )
    config_changed = config_action in {"create", "rebuild", "update"}

    if config_action == "noop" and not agents_changed:
        print(f"[OK] 项目已按 dev-standard {version} 接入且标记块完整，无需改动：{project}")
        static_ok = run_static_checks(project)
        return 0 if static_ok else 1

    if config_action == "error":
        return 1

    doc_config = new_config.get("doc_check") if isinstance(new_config, dict) else {}
    required_files = doc_config.get("required_files", []) if isinstance(doc_config, dict) else []
    checks = new_config.get("checks", []) if isinstance(new_config, dict) else []
    release_commands = new_config.get("release_commands", []) if isinstance(new_config, dict) else []
    notes = detect_commands(project, effective_profile)[2]

    print(f"[INFO] 项目：{project}")
    print(f"[INFO] 标准版本：{version}；profile：{effective_profile}")
    print(f"[INFO] .devstandard.json：{config_action}")
    print(f"[INFO] AGENTS.md：{agents_action}（保留原有内容，不覆盖项目自定义规则）")
    print(f"[INFO] legacy 必需文档：{', '.join(required_files) if required_files else '（无）'}")
    print(f"[INFO] 探测到的 checks：{', '.join(str(c.get('name')) for c in checks if isinstance(c, dict)) or '无'}")
    print(f"[INFO] 探测到的 release_commands：{', '.join(str(c.get('name')) for c in release_commands if isinstance(c, dict)) or '无'}")
    for note in notes:
        print(f"[INFO] {note}")

    if not args.write:
        print("\n[DRY-RUN] 未写入任何文件。将写入的 .devstandard.json 预览：")
        print(json.dumps(new_config, ensure_ascii=False, indent=2))
        print("[DRY-RUN] AGENTS.md 将只追加/更新 `<!-- dev-standard:begin -->...<!-- dev-standard:end -->` 标记块")
        print("[NEXT] 确认无误后加 --write 执行（会先自动备份，再薄接入 + 静态自检）")
        return 0

    try:
        manifest = backup_project.backup_project(
            project,
            Path(args.backup_root) if args.backup_root else None,
        )
    except backup_project.BackupError as exc:
        print(f"[FAIL] 改前备份失败，已中止接入、未写入任何接入文件：{exc}")
        print("[NEXT] 未修改项目任何文件；请先修复备份问题（备份目录权限/磁盘空间/git 状态）后重试，或改用项目外可写目录作为 --backup-root")
        return 1
    print(f"\n[OK] 改前备份完成：{manifest['backup_dir']}")
    print(f"     备份 tag：{(manifest.get('git') or {}).get('backup_tag') or '无（非 Git 或尚无提交）'}")

    if config_changed:
        config_path.write_text(
            json.dumps(new_config, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"[OK] 已写入 .devstandard.json（action={config_action}）")
    if agents_changed:
        write_exact(project / "AGENTS.md", new_agents_text, agents_newline, agents_bom)
        print(f"[OK] 已更新 AGENTS.md（action={agents_action}）")

    static_ok = run_static_checks(project)
    print("\n[NOTE] 本轮只做薄接入 + 静态自检；未修改业务代码、未运行项目测试/构建、未提交、未推送、未发版。")
    print("[NEXT] 1) 按 skills/adopt-project/SKILL.md 做只读基线审计并输出 audits/<日期>-baseline.md；")
    print("       2) 确认改造清单后再说“改P0 / 改P1 / 改全部”；")
    print(f"       3) 需要命令级验证时再手动运行：python \"{SCRIPT_DIR / 'verify.py'}\" --project \"{project}\" --run")
    print(f"[RESTORE] 备份目录：{manifest['backup_dir']}（含 backup-manifest.json 与 RESTORE.md）")
    return 0 if static_ok else 1


if __name__ == "__main__":
    sys.exit(main())