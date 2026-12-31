#!/usr/bin/env python3
"""dev-standard 进化巡检（devstd evolve，默认只读；--drafts 只生成待确认草案）。

定位：定期/手动查看“标准有哪些值得进化的候选项”，不是发布门禁。
边界：
- 默认只读 `experience/inbox/`、`evals/`、核心文档与接入项目的元数据/SPEC 状态；
- 默认不写任何文件，不改配置/代码/规则，不安装依赖，不访问网络；
- `--drafts` 只在 `experience/drafts/` 生成“待确认草案”，仍不改规则/门禁/VERSION/业务代码；
- 所有候选均为 Advisory 建议，不阻断开发或发布；是否修改标准仍走
  “经验卡 → 评测回归 → 用户批准 → 新版本”。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
STANDARD_ROOT = SCRIPT_DIR.parent
VERSION_FILE_NAME = "VERSION"
IGNORED_INBOX_FILES = {"README.md", "TEMPLATE.md"}
CASE_ID_RE = re.compile(r"^(case-\d+)")
CARD_NAME_RE = re.compile(r"`(\d{4}-\d{2}-\d{2}-[^`/\s]+\.md)`")


def _read(path: Path, limit: int | None = None) -> str:
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""
    return text[:limit] if limit is not None and len(text) > limit else text


def _read_version(standard_root: Path) -> str:
    return _read(standard_root / VERSION_FILE_NAME).strip()


def collect_experience(standard_root: Path) -> dict:
    inbox = standard_root / "experience" / "inbox"
    readme = _read(inbox / "README.md")
    accepted: set[str] = set()
    pending: set[str] = set()
    rejected: set[str] = set()
    for line in readme.splitlines():
        stripped = line.strip()
        if not stripped.startswith("-"):
            continue
        names = set(CARD_NAME_RE.findall(stripped))
        if "已采纳" in stripped:
            accepted.update(names)
        elif "待评估" in stripped:
            pending.update(names)
        elif "不采纳" in stripped or "已归档" in stripped:
            rejected.update(names)

    actual: list[str] = []
    if inbox.is_dir():
        actual = sorted(
            p.name for p in inbox.glob("*.md")
            if p.is_file() and p.name not in IGNORED_INBOX_FILES
        )
    registered = accepted | pending | rejected
    return {
        "inbox": str(inbox),
        "total_cards": len(actual),
        "accepted_count": len(accepted),
        "pending": sorted(n for n in actual if n in pending),
        "rejected": sorted(n for n in actual if n in rejected),
        "rejected_count": len(rejected),
        "unregistered": sorted(n for n in actual if n not in registered),
        "missing_files": sorted(n for n in registered if n not in actual),
    }


def collect_evals(standard_root: Path) -> dict:
    cases_dir = standard_root / "evals" / "cases"
    score_dir = standard_root / "evals" / "scorecards"
    runs_dir = standard_root / "evals" / "runs"

    case_ids: list[str] = []
    if cases_dir.is_dir():
        for path in sorted(cases_dir.glob("case-*.md")):
            match = CASE_ID_RE.match(path.name)
            if match:
                case_ids.append(match.group(1))

    score_names = [p.name for p in score_dir.glob("*") if p.is_file()] if score_dir.is_dir() else []
    run_names = [p.name for p in runs_dir.iterdir() if p.is_dir()] if runs_dir.is_dir() else []
    evidence = " ".join(score_names + run_names)
    with_evidence = [cid for cid in case_ids if cid in evidence]
    without_evidence = [cid for cid in case_ids if cid not in evidence]
    return {
        "cases_total": len(case_ids),
        "case_ids": case_ids,
        "cases_with_evidence": with_evidence,
        "cases_without_evidence": without_evidence,
        "scorecard_files": len(score_names),
        "run_dirs": len(run_names),
    }


def collect_docs(standard_root: Path, version: str, cases_total: int) -> dict:
    issues: list[str] = []
    if not version:
        issues.append("VERSION 缺失或为空")
    agents = _read(standard_root / "AGENTS.md")
    if version and f"standard_version: {version}" not in agents:
        issues.append(f"AGENTS.md 的 standard_version 未声明为 {version}")
    changelog = _read(standard_root / "CHANGELOG.md")
    if version and f"## {version}" not in changelog:
        issues.append(f"CHANGELOG.md 缺少当前版本条目：{version}")
    readme = _read(standard_root / "README.md")
    if version and f"v{version}" not in readme:
        issues.append(f"README.md 未同步当前版本 v{version}")
    for match in re.findall(r"(\d+)\s*个基准用例", readme):
        if int(match) != cases_total:
            issues.append(f"README.md 基准用例数为 {match}，实际 cases 目录为 {cases_total}")
    evals_readme = _read(standard_root / "evals" / "README.md")
    for match in re.findall(r"(\d+)\s*个基准任务", evals_readme):
        if int(match) != cases_total:
            issues.append(f"evals/README.md 基准任务数为 {match}，实际 cases 目录为 {cases_total}")
    return {"issues": issues}


def _parse_status(path: Path) -> str:
    text = _read(path, limit=2000)
    match = re.search(r"状态[：:]\s*([^\r\n（(]+)", text)
    return match.group(1).strip() if match else "unknown"


def _load_config(project: Path) -> tuple[dict | None, str | None]:
    path = project / ".devstandard.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f".devstandard.json 无法解析：{exc}"
    if not isinstance(data, dict):
        return None, ".devstandard.json 顶层必须是对象"
    return data, None


def _agents_version(project: Path) -> str:
    text = _read(project / "AGENTS.md")
    match = re.search(r"^standard_version:\s*([0-9][0-9A-Za-z.+-]*)", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def _static_counts(standard_root: Path, project: Path) -> dict | None:
    verify_script = standard_root / "scripts" / "verify.py"
    if not verify_script.is_file():
        return None
    try:
        proc = subprocess.run(
            [sys.executable, str(verify_script), "--project", str(project)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
    except OSError:
        return None
    match = re.search(r"\[INFO\] 静态检查：(\d+) 个错误，(\d+) 个警告", proc.stdout)
    if match:
        return {
            "exit": proc.returncode,
            "errors": int(match.group(1)),
            "warnings": int(match.group(2)),
        }
    return {"exit": proc.returncode, "errors": None, "warnings": None}


def discover_projects(standard_root: Path, scan_root: Path | None = None) -> list[Path]:
    root = (scan_root or standard_root.parent).expanduser()
    if not root.is_dir():
        return []
    found: list[Path] = []
    try:
        children = sorted(root.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return []
    for child in children:
        if not child.is_dir() or child.resolve() == standard_root.resolve():
            continue
        if (child / ".devstandard.json").is_file():
            found.append(child.resolve())
    return found


def collect_projects(standard_root: Path, version: str, scan_root: Path | None = None,
                     run_static: bool = False) -> list[dict]:
    results: list[dict] = []
    for project in discover_projects(standard_root, scan_root):
        config, error = _load_config(project)
        items: dict = {
            "project": str(project),
            "name": project.name,
            "config_error": error,
            "config_version": "",
            "agents_version": _agents_version(project),
            "version_match": False,
            "profile": "",
            "preflight_enabled": False,
            "specs": [],
            "audits": 0,
            "latest_audit": "",
            "has_state": (project / "STATE.md").is_file(),
            "has_issues": (project / "ISSUES.md").is_file(),
            "static": None,
        }
        if isinstance(config, dict):
            items["config_version"] = str(config.get("standard_version") or "").strip()
            items["profile"] = str(config.get("profile") or "none").strip()
            raw_pf = config.get("preflight")
            items["preflight_enabled"] = bool(
                raw_pf is True or (isinstance(raw_pf, dict) and raw_pf.get("enabled", True))
            )
            items["version_match"] = bool(
                items["config_version"] == version
                and items["agents_version"] == items["config_version"]
            )
        specs_dir = project / "specs"
        if specs_dir.is_dir():
            for spec in sorted(specs_dir.rglob("SPEC.md")):
                items["specs"].append({
                    "path": str(spec.relative_to(project)).replace("\\", "/"),
                    "status": _parse_status(spec),
                })
        audits_dir = project / "audits"
        if audits_dir.is_dir():
            audits = sorted(p.name for p in audits_dir.glob("*.md") if p.is_file())
            items["audits"] = len(audits)
            items["latest_audit"] = audits[-1] if audits else ""
        if run_static:
            items["static"] = _static_counts(standard_root, project)
        results.append(items)
    return results


def build_candidates(experience: dict, evals: dict, docs: dict, projects: list[dict]) -> list[dict]:
    candidates: list[dict] = []

    def add(source: str, title: str, suggestion: str) -> None:
        candidates.append({
            "id": f"CAND-{len(candidates) + 1:03d}",
            "source": source,
            "title": title,
            "suggestion": suggestion,
            "severity": "Advisory",
            "blocking": False,
        })

    for name in experience["pending"]:
        add(
            "experience",
            f"待评估经验：{name}",
            "判断是否通用；通用则补评测用例/评分记录，用户批准后再进入标准；不通用则记录不采纳原因",
        )
    for name in experience["unregistered"]:
        add(
            "experience",
            f"未登记经验卡：{name}",
            "在 experience/inbox/README.md 登记状态（待评估 / 已采纳 / 不采纳），避免经验卡失联",
        )
    for name in experience["missing_files"]:
        add(
            "experience",
            f"经验卡缺失：{name}",
            "README 已登记但文件不存在；补回文件或更新登记状态",
        )
    for case_id in evals["cases_without_evidence"]:
        add(
            "evals",
            f"用例缺少评测记录：{case_id}",
            "补 scorecard/run 记录，或明确标注未执行原因；不把未执行写成通过",
        )
    for issue in docs["issues"]:
        add("docs", f"文档一致性：{issue}", "同步文档后重跑标准自检")
    for item in projects:
        if item["config_error"]:
            add("project", f"项目配置无法读取：{item['name']}", item["config_error"])
        elif not item["version_match"]:
            add(
                "project",
                f"项目版本声明不一致：{item['name']}",
                "确认兼容性后运行 devstd sync-version <项目> --write（只同步版本声明，不改业务代码）",
            )
    return candidates


def collect_evolution(standard_root: Path, scan_root: Path | None = None,
                      run_static: bool = False) -> dict:
    standard_root = standard_root.expanduser().resolve()
    version = _read_version(standard_root)
    experience = collect_experience(standard_root)
    evals = collect_evals(standard_root)
    docs = collect_docs(standard_root, version, evals["cases_total"])
    projects = collect_projects(standard_root, version, scan_root, run_static=run_static)
    candidates = build_candidates(experience, evals, docs, projects)
    report = {
        "mode": "evolve",
        "readonly": True,
        "blocking": False,
        "standard_version": version,
        "summary": {
            "experience_total": experience["total_cards"],
            "pending_experience": len(experience["pending"]),
            "rejected_experience": len(experience["rejected"]),
            "unregistered_experience": len(experience["unregistered"]),
            "cases_total": evals["cases_total"],
            "cases_without_evidence": len(evals["cases_without_evidence"]),
            "doc_issues": len(docs["issues"]),
            "projects": len(projects),
            "candidates": len(candidates),
        },
        "experience": experience,
        "evals": evals,
        "docs": docs,
        "projects": projects,
        "candidates": candidates,
        "next": (
            "只读巡检未修改任何文件；候选经用户确认后再走“经验卡 → 评测回归 → 用户批准 → 新版本”，"
            "不自动改规则、不阻断开发或发布。"
        ),
    }
    return report


def render_draft(candidate: dict, version: str, today: str) -> str:
    severity = candidate.get("severity", "Advisory")
    blocking = candidate.get("blocking", False)
    return "\n".join([
        f"# 待确认草案 — {candidate.get('title', '')}",
        "",
        "- 状态：待确认（pending-review）",
        "- 生成方式：`devstd evolve --drafts` 自动生成（阶段收尾）",
        f"- 生成日期：{today}",
        f"- 标准版本：{version}",
        f"- 候选编号：{candidate.get('id', '')}（{severity}；blocking={blocking}）",
        f"- 来源类别：{candidate.get('source', '')}",
        "",
        "## 候选问题",
        "",
        str(candidate.get("title", "")),
        "",
        "## 建议动作",
        "",
        str(candidate.get("suggestion", "")),
        "",
        "## 待确认决策（由用户选择）",
        "",
        "- [ ] 采纳：按“经验卡 → 评测用例/回归记录 → 用户批准 → 新版本”落地",
        "- [ ] 仅记录：保留观察，不进入规则/门禁",
        "- [ ] 不采纳：写明原因并在经验收件箱/状态记录中归档",
        "",
        "## 采纳后的最小验证",
        "",
        "- `python scripts\\standard_selfcheck.py`",
        "- `python -m unittest tests.test_scripts -q`",
        "- `devstd check --all`",
        "- 涉及版本/文档变更时：`devstd sync-version --all --write` 并复查评测/文档计数",
        "",
        "## 边界",
        "",
        "- 本文件只是待确认草案，不是生效规则，也不代表用户已批准。",
        "- 自动生成只写 `experience/drafts/`：不改规则/门禁/VERSION/业务代码（不修改 `CONSTITUTION.md` / `AGENTS.md` / `skills/` / `scripts/` / `VERSION`，不修改接入项目业务代码）。",
        "",
    ])


def _draft_filename(today: str, candidate: dict) -> str:
    fingerprint = hashlib.sha1(
        f"{candidate.get('source', '')}\n{candidate.get('title', '')}\n{candidate.get('suggestion', '')}".encode("utf-8")
    ).hexdigest()[:8]
    return f"{today}-{candidate.get('id', 'CAND')}-{fingerprint}.md"


def write_drafts(report: dict, drafts_dir: Path | None = None, today: str | None = None) -> list[dict]:
    """有候选时为每条候选在 experience/drafts/ 写待确认草案；不改规则/配置/业务代码。"""
    candidates = report.get("candidates") or []
    if not candidates:
        return []
    base = drafts_dir or (STANDARD_ROOT / "experience" / "drafts")
    day = today or date.today().isoformat()
    version = report.get("standard_version") or _read_version(STANDARD_ROOT) or "未知"
    results: list[dict] = []
    for candidate in candidates:
        path = base / _draft_filename(day, candidate)
        created = False
        if not path.exists():
            base.mkdir(parents=True, exist_ok=True)
            path.write_text(render_draft(candidate, version, day), encoding="utf-8")
            created = True
        results.append({
            "candidate_id": candidate.get("id", ""),
            "title": candidate.get("title", ""),
            "path": str(path),
            "created": created,
        })
    return results


def render_text(report: dict) -> str:
    lines: list[str] = []
    version = report.get("standard_version") or "未知"
    draft_mode = "drafts" in report
    mode_label = "待确认草案模式" if draft_mode else "只读"
    lines.append(f"[INFO] dev-standard 进化巡检（{mode_label}）：标准 {version}")
    exp = report["experience"]
    lines.append(
        f"[经验收件箱] 共 {exp['total_cards']} 张；已采纳登记 {exp['accepted_count']}；"
        f"待评估 {len(exp['pending'])}；不采纳/归档 {exp['rejected_count']}；未登记 {len(exp['unregistered'])}"
    )
    for name in exp["pending"]:
        lines.append(f"  - 待评估：{name}")
    for name in exp["unregistered"]:
        lines.append(f"  - 未登记：{name}")
    for name in exp["missing_files"]:
        lines.append(f"  - 登记但缺失：{name}")

    ev = report["evals"]
    lines.append(
        f"[评测覆盖] 基准用例 {ev['cases_total']}；有记录 {len(ev['cases_with_evidence'])}；"
        f"无记录 {len(ev['cases_without_evidence'])}（scorecards={ev['scorecard_files']}，runs={ev['run_dirs']}）"
    )
    if ev["cases_without_evidence"]:
        lines.append("  - 无记录：" + "、".join(ev["cases_without_evidence"]))

    docs = report["docs"]["issues"]
    if docs:
        lines.append(f"[文档一致性] {len(docs)} 条提示")
        for issue in docs:
            lines.append(f"  - {issue}")
    else:
        lines.append("[OK] 文档一致性：当前版本、用例计数等基础标记一致")

    projects = report["projects"]
    if projects:
        lines.append(f"[接入项目] {len(projects)} 个")
        for item in projects:
            if item["config_error"]:
                lines.append(f"  [WARN] {item['name']}：{item['config_error']}")
                continue
            state = "版本一致" if item["version_match"] else "版本不一致"
            pf = "启用" if item["preflight_enabled"] else "未启用"
            extra = ""
            if item["static"]:
                extra = f"；静态 {item['static']['errors']} 错误 {item['static']['warnings']} 警告"
            lines.append(
                f"  - {item['name']}：{item['config_version'] or '缺失'}（{state}），"
                f"preflight={pf}，specs={len(item['specs'])}{extra}"
            )
            if item["latest_audit"]:
                lines.append(f"    最近审计文件：{item['latest_audit']}（audits 共 {item['audits']} 个）")
    else:
        lines.append("[接入项目] 0 个")

    candidates = report["candidates"]
    if candidates:
        if draft_mode:
            lines.append(f"[候选改进] {len(candidates)} 条（均为 Advisory 建议，不阻断；只写待确认草案，不改规则/业务代码）")
        else:
            lines.append(f"[候选改进] {len(candidates)} 条（均为 Advisory 建议，不阻断、不改文件）")
        for cand in candidates:
            lines.append(f"  {cand['id']} [{cand['source']}] {cand['title']}：{cand['suggestion']}")
    else:
        lines.append("[OK] 暂无新的进化候选")
    if draft_mode:
        drafts = report.get("drafts") or []
        created = sum(1 for item in drafts if item.get("created"))
        lines.append(f"[待确认草案] 新建 {created} 份；已有 {len(drafts) - created} 份（目录：experience/drafts/）")
        for item in drafts:
            tag = "新建" if item.get("created") else "已有"
            lines.append(f"  [{tag}] {item.get('candidate_id')} -> {item.get('path')}")
    lines.append("[NEXT] " + report["next"])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="devstd evolve",
        description="进化巡检：默认只读；--drafts 只在有候选时到 experience/drafts/ 生成待确认草案",
    )
    parser.add_argument("--json", action="store_true", help="输出 JSON（适合脚本/测试）")
    parser.add_argument(
        "--drafts",
        action="store_true",
        help="有候选时为每条候选在 experience/drafts/ 生成待确认草案（不改规则/门禁/VERSION/业务代码）",
    )
    args = parser.parse_args(argv)

    report = collect_evolution(STANDARD_ROOT, run_static=True)
    if args.drafts:
        drafts = write_drafts(report)
        report["drafts"] = drafts
        created = sum(1 for item in drafts if item["created"])
        if drafts and created:
            report["readonly"] = False
            report["next"] = (
                f"已生成 {created} 份待确认草案（共 {len(drafts)} 条候选；只写 experience/drafts/，"
                "不改规则/门禁/VERSION/业务代码）；用户确认后再走“经验卡 → 评测回归 → 用户批准 → 新版本”。"
            )
        elif drafts:
            report["readonly"] = True
            report["next"] = (
                f"已有 {len(drafts)} 份待确认草案（未覆盖）；本次未修改任何文件；"
                "用户确认后再走“经验卡 → 评测回归 → 用户批准 → 新版本”。"
            )
        else:
            report["readonly"] = True
            report["next"] = "暂无新候选，未生成草案，未修改任何文件。"
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_text(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())