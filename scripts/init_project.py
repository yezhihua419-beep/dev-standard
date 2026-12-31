#!/usr/bin/env python3
"""从 dev-standard 模板创建一个新的独立应用项目目录。

用法：
    python init_project.py --target $HOME\\dev\\my-app --name "My App" --profile wechat-miniapp
    python init_project.py --target $HOME\\dev\\my-app --name "My App" --profile none --git-init

说明：
- 不会在 dev-standard 仓库内部创建项目；
- 目标目录非空时默认拒绝覆盖，需显式 --force；
- 按 profile 预填 `.devstandard.json` 的 checks/release_commands（来自 profiles/<name>/defaults.json）；
- 自动生成项目级 `UI-SPEC.md` 与 `feature-watchlist.json` 观察清单；模板含设计前置“同类参考与体验对标”章节；
- 输出 `[NEXT]` 提醒：方案设计/初版前先完成设计前置对标，不要把调研留到初版后；
- --git-init 仅执行 git init，不自动提交、不添加远程、不推送。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
STANDARD_ROOT = SCRIPT_DIR.parent
TEMPLATE_ROOT = STANDARD_ROOT / "templates" / "project"
UI_SPEC_TEMPLATE = STANDARD_ROOT / "templates" / "ui" / "UI-SPEC.md"
WATCHLIST_TEMPLATE = STANDARD_ROOT / "templates" / "radar" / "FEATURE-WATCHLIST.json"


def slugify(name: str, fallback: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or fallback


def render_text(src: Path, replacements: dict[str, str]) -> str:
    text = src.read_text(encoding="utf-8-sig")
    for token, value in replacements.items():
        text = text.replace(token, value)
    return text


def write_rendered(src: Path, dest: Path, replacements: dict[str, str], force: bool) -> str:
    """写入模板文件；返回 written / skipped。"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        return "skipped"
    try:
        text = render_text(src, replacements)
    except UnicodeDecodeError:
        dest.write_bytes(src.read_bytes())
        return "written"
    dest.write_text(text, encoding="utf-8", newline="\n")
    return "written"


def load_profile_defaults(profile: str) -> dict:
    if profile == "none":
        return {}
    path = STANDARD_ROOT / "profiles" / profile / "defaults.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"profile 默认配置不是 JSON 对象：{path}")
    return data


def replace_deep(value, token: str, replacement: str):
    if isinstance(value, str):
        return value.replace(token, replacement)
    if isinstance(value, list):
        return [replace_deep(v, token, replacement) for v in value]
    if isinstance(value, dict):
        return {k: replace_deep(v, token, replacement) for k, v in value.items()}
    return value


def main(argv=None) -> int:
    profiles = ["none"] + sorted(
        p.name for p in (STANDARD_ROOT / "profiles").iterdir() if p.is_dir()
    ) if (STANDARD_ROOT / "profiles").is_dir() else ["none"]

    parser = argparse.ArgumentParser(description="从 dev-standard 模板初始化独立应用项目")
    parser.add_argument("--target", required=True, help="新项目目录，例如 $HOME\\dev\\my-app")
    parser.add_argument("--name", required=True, help="项目显示名称")
    parser.add_argument("--profile", default="none", choices=profiles, help="技术栈 profile")
    parser.add_argument("--force", action="store_true", help="目标非空时仍覆盖同名模板文件（不删除额外文件）")
    parser.add_argument("--git-init", action="store_true", help="创建后执行 git init（不提交、不推送）")
    args = parser.parse_args(argv)

    if not TEMPLATE_ROOT.is_dir():
        print(f"[FAIL] 找不到项目模板目录：{TEMPLATE_ROOT}")
        return 1
    if not UI_SPEC_TEMPLATE.is_file():
        print(f"[FAIL] 找不到 UI-SPEC 模板：{UI_SPEC_TEMPLATE}")
        return 1
    if not WATCHLIST_TEMPLATE.is_file():
        print(f"[FAIL] 找不到功能观察清单模板：{WATCHLIST_TEMPLATE}")
        return 1

    version_file = STANDARD_ROOT / "VERSION"
    if not version_file.is_file():
        print(f"[FAIL] 找不到标准版本文件：{version_file}")
        return 1
    version = version_file.read_text(encoding="utf-8-sig").strip()

    target = Path(args.target).expanduser().resolve()
    if target == STANDARD_ROOT or STANDARD_ROOT in target.parents:
        print("[FAIL] 不能把新项目创建在 dev-standard 仓库内部；请选独立目录，例如 $HOME\\dev\\my-app")
        return 1
    if target.exists() and not target.is_dir():
        print(f"[FAIL] 目标路径已存在且不是目录：{target}")
        return 1
    if target.is_dir() and any(target.iterdir()) and not args.force:
        print(f"[FAIL] 目标目录非空：{target}")
        print("       如确认只覆盖同名模板文件，请加 --force；不会删除目录里的额外文件")
        return 1

    try:
        defaults = load_profile_defaults(args.profile)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"[FAIL] 读取 profile 默认配置失败：{exc}")
        return 1

    target.mkdir(parents=True, exist_ok=True)
    slug = slugify(args.name, target.name)
    created_date = date.today().isoformat()
    replacements = {
        "{{PROJECT_NAME}}": args.name,
        "{{PROJECT_SLUG}}": slug,
        "{{PROFILE}}": args.profile,
        "{{CREATED_DATE}}": created_date,
        "{{STANDARD_VERSION}}": version,
        "{{STANDARD_PATH}}": str(STANDARD_ROOT),
        "{{STANDARD_PATH_JSON}}": STANDARD_ROOT.as_posix(),
    }

    written = 0
    skipped = 0
    for src in sorted(TEMPLATE_ROOT.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(TEMPLATE_ROOT)
        dest = target / rel
        result = write_rendered(src, dest, replacements, args.force)
        if result == "written":
            written += 1
        else:
            skipped += 1

    for dirname in ["specs", "checkpoints", "audits", "releases", "radar/reports"]:
        (target / dirname).mkdir(parents=True, exist_ok=True)

    # 1) 项目级 UI-SPEC
    ui_replacements = dict(replacements)
    ui_replacements.update(
        {
            "- 项目：": f"- 项目：{args.name}",
            "- 版本 / 日期：": f"- 版本 / 日期：v0.1 / {created_date}",
        }
    )
    result = write_rendered(UI_SPEC_TEMPLATE, target / "UI-SPEC.md", ui_replacements, args.force)
    if result == "written":
        written += 1
    else:
        skipped += 1

    # 2) 项目级功能观察清单
    result = write_rendered(WATCHLIST_TEMPLATE, target / "feature-watchlist.json", replacements, args.force)
    if result == "written":
        written += 1
    else:
        skipped += 1

    # 3) 预填 profile 默认门禁到 .devstandard.json
    cfg_path = target / ".devstandard.json"
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[FAIL] 生成的 .devstandard.json 无法解析：{exc}")
        return 1

    gradlew = "gradlew.bat" if sys.platform == "win32" else "./gradlew"
    applied_checks: list[str] = []
    if defaults:
        checks = replace_deep(defaults.get("checks", []), "{{GRADLEW}}", gradlew)
        release_commands = replace_deep(defaults.get("release_commands", []), "{{GRADLEW}}", gradlew)
        if isinstance(checks, list):
            cfg["checks"] = checks
            applied_checks = [str(c.get("name", "?")) for c in checks if isinstance(c, dict)]
        if isinstance(release_commands, list):
            cfg["release_commands"] = release_commands
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    # 校验生成的 JSON 配置与观察清单确实合法
    for json_path in [cfg_path, target / "feature-watchlist.json"]:
        try:
            json.loads(json_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[FAIL] 生成的 {json_path.name} 无法解析：{exc}")
            return 1

    if args.git_init:
        try:
            subprocess.run(["git", "init"], cwd=str(target), check=True)
            print("[OK] 已执行 git init（未提交、未添加远程、未推送）")
        except FileNotFoundError:
            print("[WARN] 未找到 git 命令，跳过 git init；可在安装 Git 后手动执行")
        except subprocess.CalledProcessError as exc:
            print(f"[WARN] git init 失败（退出码 {exc.returncode}）；可稍后手动执行")

    print(f"[OK] 已创建项目：{target}")
    print(f"     项目名：{args.name}；profile：{args.profile}；标准版本：{version}")
    print(f"     写入 {written} 个文件" + (f"，跳过已存在 {skipped} 个" if skipped else ""))
    if args.profile == "none":
        print("     profile=none：.devstandard.json 的 checks/release_commands 保持为空，请按项目实际补全")
    else:
        names = "、".join(applied_checks) if applied_checks else "无"
        print(f"     已按 profile 预填 .devstandard.json 门禁：{names}（命令可按项目调整）")
        if "gradlew" in str(defaults):
            print(f"     Gradle 包装器命令使用：{gradlew}")
    print("     已生成 UI-SPEC.md（含设计前置：同类界面与交互参考对标；视觉/自适应/防穿透/操作便利性规范）")
    print("     已生成 feature-watchlist.json 与 radar/reports/（功能雷达观察清单，先填自己的竞品与模块）")
    print("\n下一步：")
    print("1. 阅读项目 AGENTS.md / PROJECT.md / UI-SPEC.md，补全产品定义、项目红线和界面 Token")
    print("2. 方案设计/初版前先完成设计前置对标：填 product-brief/PROJECT.md 的“同类参考与体验对标（设计前置）”与 UI-SPEC.md 第 0 节（GitHub 开源/抖音等其他平台 + 功能与操作体验建议；不得等初版后再补）")
    print("3. 按项目实际调整 .devstandard.json 的 checks / release_commands")
    print(f"4. 运行：python \"{SCRIPT_DIR / 'doc_check.py'}\" --project \"{target}\"")
    print(f"5. 运行：python \"{SCRIPT_DIR / 'verify.py'}\" --project \"{target}\"")
    print(f"6. 填写 feature-watchlist.json 后运行：python \"{SCRIPT_DIR / 'feature_radar.py'}\" --project \"{target}\"")
    print("7. 写第一个 specs/<YYYYMMDD>-<slug>/SPEC.md 后再开始写业务代码")
    return 0


if __name__ == "__main__":
    sys.exit(main())