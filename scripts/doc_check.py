#!/usr/bin/env python3
"""检查使用 dev-standard 的项目文档是否完整、可继续。

用法：
    python doc_check.py --project $HOME\\dev\\my-app
    python doc_check.py --project . --strict

退出码：0 表示无错误（默认警告不阻断）；1 表示存在错误或 --strict 下有警告。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import json
import os
import re
import sys
from datetime import date, datetime
from pathlib import Path

REQUIRED_FILES = [
    "AGENTS.md",
    "PROJECT.md",
    "STATE.md",
    "DECISIONS.md",
    "ISSUES.md",
]
REQUIRED_DIRS = ["specs", "checkpoints"]
TEXT_SUFFIXES = {".md", ".markdown", ".txt", ".json", ".yml", ".yaml"}
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
UI_SPEC_FILE = "UI-SPEC.md"
UI_PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}|按项目实际填写|待填写|待补|TODO|TBD", re.IGNORECASE)
UI_TARGET_KEYWORDS = {
    "手机/平板": re.compile(r"手机|安卓|android|ios|iphone|ipad|平板|折叠|移动", re.IGNORECASE),
    "微信小程序": re.compile(r"微信|小程序|miniapp|wechat", re.IGNORECASE),
    "Android TV": re.compile(r"\btv\b|电视|机顶盒|投影", re.IGNORECASE),
    "Electron 桌面": re.compile(r"electron|桌面|desktop|windows|wpf|macos|mac\s*os|linux", re.IGNORECASE),
    "Web/H5": re.compile(r"\bweb\b|webview|h5|网页|浏览器|html", re.IGNORECASE),
}
UI_TARGET_ROW_HINTS = {
    "手机/平板": re.compile(r"手机|安卓|android|ios|平板|折叠|窄屏|竖屏", re.IGNORECASE),
    "微信小程序": re.compile(r"微信|小程序|miniapp", re.IGNORECASE),
    "Android TV": re.compile(r"tv|电视|机顶盒|投影", re.IGNORECASE),
    "Electron 桌面": re.compile(r"electron|桌面|desktop|windows|wpf|macos|mac\s*os|linux", re.IGNORECASE),
    "Web/H5": re.compile(r"web|webview|h5|网页|浏览器|手机竖屏|竖屏", re.IGNORECASE),
}
DEFAULT_EXCLUDED_DIRS = {
    ".git",
    "node_modules",
    "build",
    "dist",
    ".gradle",
    ".next",
    "out",
    "desktop-dist",
    "desktop-release",
    "vendor",
    "coverage",
    ".kotlin",
    ".idea",
    "__pycache__",
}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def _load_doc_config(project: Path) -> dict:
    config_path = project / ".devstandard.json"
    if not config_path.is_file():
        return {}
    try:
        data = json.loads(_read(config_path))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}
    doc_config = data.get("doc_check") if isinstance(data, dict) else None
    return doc_config if isinstance(doc_config, dict) else {}


def _configured_list(doc_config: dict, key: str, default: list[str], errors: list[str]) -> list[str]:
    if key not in doc_config:
        return list(default)
    raw = doc_config.get(key)
    if not isinstance(raw, list) or not all(isinstance(item, str) and item.strip() for item in raw):
        errors.append(f"doc_check.{key} 必须是字符串数组")
        return list(default)
    return [item.strip() for item in raw]


def _scan_files(project: Path, doc_config: dict):
    scan_roots = doc_config.get("scan_roots")
    excludes = set(DEFAULT_EXCLUDED_DIRS)
    extra_excludes = doc_config.get("exclude_dirs")
    if isinstance(extra_excludes, list):
        excludes.update(item.strip() for item in extra_excludes if isinstance(item, str) and item.strip())

    if isinstance(scan_roots, list) and scan_roots:
        roots = []
        for raw in scan_roots:
            if not isinstance(raw, str) or not raw.strip():
                continue
            candidate = (project / raw.strip()).resolve()
            if candidate != project and project not in candidate.parents:
                continue
            if candidate.exists():
                roots.append(candidate)
    else:
        roots = [project]

    seen: set[Path] = set()
    for root_path in roots:
        if root_path.is_file():
            if root_path.suffix.lower() in TEXT_SUFFIXES and root_path not in seen:
                seen.add(root_path)
                yield root_path
            continue
        for root, dirs, files in os.walk(root_path):
            dirs[:] = sorted(d for d in dirs if d not in excludes)
            for name in sorted(files):
                path = Path(root) / name
                if path.suffix.lower() not in TEXT_SUFFIXES or path in seen:
                    continue
                seen.add(path)
                yield path


def _extract_ui_adaptive_section(text: str) -> str | None:
    lines = text.splitlines()
    start = None
    heading_re = re.compile(r"^##\s+3(?:\.|、)\s*布局与自适应矩阵.*$")
    for idx, line in enumerate(lines):
        if heading_re.match(line.strip()):
            start = idx + 1
            break
    if start is None:
        return None
    body: list[str] = []
    for line in lines[start:]:
        if re.match(r"^##\s+", line.strip()):
            break
        body.append(line)
    return "\n".join(body).strip()


def _parse_ui_matrix_rows(section: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for raw in section.splitlines():
        line = raw.strip()
        if not line.startswith("|") or "|" not in line[1:]:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if all(cell and re.fullmatch(r":?-{2,}:?", cell) for cell in cells[:3]):
            continue
        if cells[0].replace(" ", "") in {"端/视口", "端／视口"}:
            continue
        rows.append(cells)
    return rows


def check_ui_spec(project: Path, errors: list[str], warnings: list[str], ok: list[str]) -> None:
    """检查存在 UI-SPEC.md 时的第 3 节布局与自适应矩阵是否可验证。

    - 覆盖端必须填写实际目标端（不能留模板占位或“待定”）。
    - 第 3 节必须存在并包含有效矩阵行（端 / 视口、必须验证、关键约束）；不适用也需写明原因。
    - “覆盖端”声明的目标端必须能在矩阵有效行中找到对应行（不适用行不算覆盖）。
    """
    path = project / UI_SPEC_FILE
    if not path.is_file():
        return
    local_errors: list[str] = []
    try:
        text = _read(path)
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"UI-SPEC.md 无法读取：{exc}")
        return

    coverage_match = re.search(r"^-\s*覆盖端[：:]\s*(.*)$", text, re.MULTILINE)
    coverage = coverage_match.group(1).strip() if coverage_match else ""
    coverage_invalid = (
        not coverage
        or bool(UI_PLACEHOLDER_RE.search(coverage))
        or coverage.startswith("待定")
    )
    if coverage_invalid:
        local_errors.append(
            "UI-SPEC.md 的 `- 覆盖端：` 未填写实际目标端（不能留模板占位或待定；无界面写“无界面（纯后端/CLI）”并注明不适用）"
        )

    section = _extract_ui_adaptive_section(text)
    if not section:
        local_errors.append("UI-SPEC.md 缺少第 3 节「布局与自适应矩阵」或第 3 节为空（涉及界面的项目必须填写）")
        errors.extend(local_errors)
        return

    rows = _parse_ui_matrix_rows(section)
    if not rows:
        local_errors.append("UI-SPEC.md 第 3 节缺少布局与自适应矩阵表格（表头：端 / 视口 | 必须验证 | 关键约束）")
        errors.extend(local_errors)
        return

    complete_rows: list[list[str]] = []
    incomplete: list[str] = []
    for cells in rows:
        cells = (cells + ["", "", ""])[:3]
        if not any(cells):
            continue
        joined = " ".join(cells)
        if UI_PLACEHOLDER_RE.search(joined) or any(not cell for cell in cells):
            incomplete.append(" / ".join(cell or "（空）" for cell in cells))
            continue
        complete_rows.append(cells)

    if incomplete:
        local_errors.append(
            "UI-SPEC.md 第 3 节存在未填写完整或含模板占位的矩阵行："
            + "；".join(incomplete[:3])
        )
    if not complete_rows:
        local_errors.append(
            "UI-SPEC.md 第 3 节布局与自适应矩阵没有有效行（每个目标端至少 1 行填写“端 / 视口、必须验证、关键约束”）"
        )
        errors.extend(local_errors)
        return

    if coverage and not coverage_invalid:
        normalized = re.split(r"[—–]{1,2}|--", coverage, maxsplit=1)[0]
        normalized = re.sub(r"[（(][^）)]*[）)]", "", normalized).strip() or coverage
        if re.search(r"无界面|不适用|纯后端|no\s*ui|\bcli\b", normalized, re.IGNORECASE):
            has_na_row = any(
                re.search(r"不适用|无界面|不涉及", row[0] + " " + row[1]) for row in complete_rows
            )
            if not has_na_row:
                local_errors.append(
                    "UI-SPEC.md 声明无界面/不适用，但第 3 节没有写明“不适用 + 原因”的有效行"
                )
        else:
            for end_name, pattern in UI_TARGET_KEYWORDS.items():
                if not pattern.search(normalized):
                    continue
                hint = UI_TARGET_ROW_HINTS[end_name]
                covered = any(
                    hint.search(row[0]) and "不适用" not in row[0] and "不适用" not in row[1]
                    for row in complete_rows
                )
                if not covered:
                    local_errors.append(
                        f"UI-SPEC.md 第 3 节目标端矩阵缺少“覆盖端”声明的 {end_name} 行"
                        "（不适用也需写“不适用 + 原因”）"
                    )

    if local_errors:
        errors.extend(local_errors)
    else:
        ok.append("UI-SPEC.md 第 3 节布局与自适应矩阵已填写")


def check_project(project: Path, doc_config: dict | None = None):
    """返回 (errors, warnings, ok) 三个字符串列表。

    doc_config 来自 .devstandard.json 的可选 doc_check 字段：
    - mode: standard（默认五件套检查）或 legacy（已有项目的自定义文档清单）
    - required_files / required_dirs: 覆盖默认必需项（legacy 常用）
    - scan_roots: 只在这些文件/目录中扫描未替换占位符（相对项目根目录）
    - exclude_dirs: 追加占位符扫描跳过的目录名
    """
    errors: list[str] = []
    warnings: list[str] = []
    ok: list[str] = []

    project = project.resolve()
    if not project.is_dir():
        errors.append(f"项目目录不存在：{project}")
        return errors, warnings, ok

    doc_config = doc_config if isinstance(doc_config, dict) else {}
    mode = str(doc_config.get("mode") or "standard").strip()
    if mode not in {"standard", "legacy"}:
        errors.append(f"doc_check.mode 非法：{mode}（只支持 standard / legacy）")
        mode = "standard"

    required_files = _configured_list(doc_config, "required_files", REQUIRED_FILES, errors)
    required_dirs = _configured_list(doc_config, "required_dirs", REQUIRED_DIRS, errors)

    scan_roots = doc_config.get("scan_roots")
    if scan_roots is not None:
        if not isinstance(scan_roots, list) or not all(isinstance(item, str) and item.strip() for item in scan_roots):
            errors.append("doc_check.scan_roots 必须是非空字符串数组")
        else:
            for raw in scan_roots:
                candidate = (project / raw.strip()).resolve()
                if candidate != project and project not in candidate.parents:
                    errors.append(f"doc_check.scan_roots 不能指向项目外：{raw}")
    if "exclude_dirs" in doc_config:
        extra_excludes = doc_config.get("exclude_dirs")
        if not isinstance(extra_excludes, list) or not all(isinstance(item, str) for item in extra_excludes):
            errors.append("doc_check.exclude_dirs 必须是字符串数组")

    # 1. 必需文件与目录
    for name in required_files:
        path = project / name
        if path.is_file():
            ok.append(f"必需文件存在：{name}")
        else:
            errors.append(f"缺少必需文件：{name}（可从 dev-standard/templates/project 参考）")
    for name in required_dirs:
        path = project / name
        if path.is_dir():
            ok.append(f"必需目录存在：{name}/")
        else:
            errors.append(f"缺少必需目录：{name}/")
    if mode == "legacy":
        ok.append(f"文档检查使用 legacy 模式：必需文件 {len(required_files)} 项，跳过标准五件套内容检查")

    # 2. 未替换的模板占位符（os.walk 剪枝，避免遍历 node_modules / 构建产物）
    for path in _scan_files(project, doc_config):
        try:
            text = _read(path)
        except (UnicodeDecodeError, OSError):
            continue
        found = sorted(set(PLACEHOLDER_RE.findall(text)))
        if found:
            try:
                rel = path.relative_to(project)
            except ValueError:
                rel = path
            errors.append(f"{rel} 存在未替换占位符：{', '.join(found)}")

    agents_md = project / "AGENTS.md"
    if agents_md.is_file():
        text = _read(agents_md)
        if not re.search(r"^standard_version:\s*\d+\.\d+\.\d+", text, re.MULTILINE):
            errors.append("AGENTS.md 缺少 `standard_version: x.y.z` 声明")
        else:
            ok.append("AGENTS.md 已声明 standard_version")
        if "（在 PROJECT.md / DECISIONS.md 中补充" in text:
            warnings.append("AGENTS.md 的“项目红线”仍有模板提示，请补全本项目红线")

    # 2.5 UI-SPEC 自适应矩阵（存在即检查；standard 模式必须存在；legacy 无文件不回溯强制）
    if (project / UI_SPEC_FILE).is_file():
        check_ui_spec(project, errors, warnings, ok)
    elif mode == "standard":
        errors.append(
            "缺少必需文件：UI-SPEC.md（新项目由 devstd init 生成；纯后端/无界面项目也需写明“无界面（纯后端/CLI）”与第 3 节不适用行）"
        )

    if mode == "legacy":
        return errors, warnings, ok

    # 3. PROJECT.md
    project_md = project / "PROJECT.md"
    if project_md.is_file():
        text = _read(project_md)
        required = ["一句话定位", "目标用户与场景", "第一版范围", "非目标", "约束与红线"]
        for heading in required:
            if heading not in text:
                errors.append(f"PROJECT.md 缺少必要内容：{heading}")
        if "（给谁在什么场景下解决什么问题" in text:
            warnings.append("PROJECT.md 的“一句话定位”仍是模板提示，尚未填写实际内容")

    # 4. STATE.md
    state_md = project / "STATE.md"
    if state_md.is_file():
        text = _read(state_md)
        for token in ["已完成", "进行中", "下一步", "未验证项"]:
            if token not in text:
                errors.append(f"STATE.md 缺少必要段落/字段：{token}")
        if "阻塞" not in text:
            errors.append("STATE.md 缺少必要段落/字段：阻塞")
        match = re.search(r"Last updated:\s*(\d{4}-\d{2}-\d{2})", text)
        if not match:
            errors.append("STATE.md 缺少 `- Last updated: YYYY-MM-DD`（或格式不正确）")
        else:
            try:
                updated = datetime.strptime(match.group(1), "%Y-%m-%d").date()
                age_days = (date.today() - updated).days
                if age_days > 60:
                    warnings.append(f"STATE.md 已 {age_days} 天未更新（Last updated: {updated}）")
            except ValueError:
                errors.append(f"STATE.md 的 Last updated 不是有效日期：{match.group(1)}")

    # 5. DECISIONS.md
    decisions_md = project / "DECISIONS.md"
    if decisions_md.is_file():
        text = _read(decisions_md)
        if not re.search(r"^##\s+\S", text, re.MULTILINE):
            errors.append("DECISIONS.md 还没有任何决策条目（应至少有一个 `## YYYY-MM-DD — ...`）")

    # 6. ISSUES.md
    issues_md = project / "ISSUES.md"
    if issues_md.is_file():
        text = _read(issues_md)
        if not re.search(r"\|\s*ID\s*\|", text):
            errors.append("ISSUES.md 缺少问题表格表头 `| ID | ... |`")
        if "状态" not in text:
            errors.append("ISSUES.md 缺少状态说明")

    # 7. 规格与检查点提醒
    specs_dir = project / "specs"
    if specs_dir.is_dir():
        specs = list(specs_dir.rglob("SPEC.md"))
        if not specs:
            warnings.append("specs/ 下还没有 SPEC.md（尚未进入功能规格阶段）")

    return errors, warnings, ok


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="检查 dev-standard 项目文档完整性")
    parser.add_argument("--project", default=".", help="项目目录（默认当前目录）")
    parser.add_argument("--strict", action="store_true", help="把警告也视为失败")
    args = parser.parse_args(argv)

    project = Path(args.project).resolve()
    doc_config = _load_doc_config(project) if project.is_dir() else {}
    errors, warnings, ok = check_project(project, doc_config)
    for msg in ok:
        print(f"[OK] {msg}")
    for msg in warnings:
        print(f"[WARN] {msg}")
    for msg in errors:
        print(f"[FAIL] {msg}")

    print(f"结果：{len(errors)} 个错误，{len(warnings)} 个警告")
    if errors:
        return 1
    if args.strict and warnings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())