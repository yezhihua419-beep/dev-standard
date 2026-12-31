#!/usr/bin/env python3
"""防跳过 preflight：改业务代码前核对场景扩展/SPEC 是否真实完成并已获确认。

它检查事实完整性，不替代用户确认：
- feature（默认）：项目必须存在状态为 approved / in-progress / done 的 SPEC，且 2.1 同类项目调研、
  2.2 集体讨论、2.3 功能性与操作体验优化建议均有真实内容、未执行项如实说明，不是未改模板；
  §2.1 需有可核查来源或如实未执行原因，§2.3 每条建议有是否纳入本轮结论，至少 1 条纳入或写明全部不采纳原因，
  §3/§4/§5 有实质内容以确认建议已回流目标/验收/方案；
  §5.1 影响面判断（0.1.27+）：若 SPEC 包含该节，表格各单元格与旧功能/旧场景回归清单不得留空；
  旧版 SPEC 未包含该节只输出 warning 不阻断。
- scenario：项目必须存在填写完成的 SCENARIO-EXPANSION.md（11 节、档位/结论/确认门/执行记录非模板默认）。

用法：
    python preflight.py --project $HOME\\dev\\my-app
    python preflight.py --project $HOME\\dev\\my-app --mode feature --spec specs/20261229-x/SPEC.md
    python preflight.py --project $HOME\\dev\\my-app --mode scenario
    python preflight.py --project $HOME\\dev\\my-app --json-report preflight.json

退出码：0 通过；1 缺少/未填写/未确认/版本不一致。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
STANDARD_ROOT = SCRIPT_DIR.parent

SPEC_HEADINGS = [
    "## 1. 背景与证据",
    "## 2. 前置调研与集体讨论",
    "### 2.1 同类项目调研",
    "### 2.2 集体讨论",
    "### 2.3 功能性与操作体验优化建议",
    "## 3. 目标与非目标",
    "## 4. 用户故事与可观察验收标准",
    "## 5. 方案",
    "## 6. 风险与回滚",
    "## 7. 验证计划",
    "## 8. 任务拆分",
]
SPEC_PLACEHOLDERS = [
    "<change-id>",
    "（为什么做",
    "（GitHub 开源 / 抖音 / 其他平台）",
    "作为【谁】，我希望【做什么】，从而【得到什么】",
    "draft / approved / in-progress / done / cancelled",
]
SCENARIO_HEADINGS = [
    "## 1. 基本信息",
    "## 2. 场景定义",
    "## 3. 目标匹配判断",
    "## 4. 证据与调研",
    "## 5. 现有能力盘点与缺口清单",
    "## 6. 档位判断与决策",
    "## 7. 非目标与冻结项",
    "## 8. 影响面评估",
    "## 9. 验收与测试计划",
    "## 10. 文档与决策更新",
    "## 11. 结论与确认门",
]
SCENARIO_PLACEHOLDERS = [
    "<scenario-slug>",
    "A 文案说明 / B 能力组合小改 / C 新功能 / D 产品方向重评",
    "否（仅文档/文案） / 是（需用户确认 SPEC 与范围后实施）",
]
PLACEHOLDER_CELLS = {
    "", "—", "-", "是 / 否", "是/否", "受影响 / 不涉及",
    "（GitHub 开源 / 抖音 / 其他平台）",
    "（为什么做：用户问题、现有 workaround、证据链接或原话）",
}
SPEC_IMPACT_HEADING = "### 5.1 影响面判断"
IMPACT_PLACEHOLDERS = {"待填", "待补", "TODO", "TBD", "待定", "..."}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def find_latest(project: Path, filename: str) -> Path | None:
    candidates: list[Path] = []
    direct = project / filename
    if direct.is_file():
        candidates.append(direct)
    specs_dir = project / "specs"
    if specs_dir.is_dir():
        candidates.extend(p for p in specs_dir.rglob(filename) if p.is_file())
    if not candidates:
        return None
    return max(candidates, key=lambda p: (p.stat().st_mtime, p.as_posix()))


def extract_section(text: str, heading: str) -> str:
    lines = text.splitlines()
    level = len(heading) - len(heading.lstrip("#"))
    start = None
    for idx, line in enumerate(lines):
        if line.strip().startswith(heading):
            start = idx + 1
            break
    if start is None:
        return ""
    out: list[str] = []
    for line in lines[start:]:
        match = re.match(r"^(#{1,6})\s", line)
        if match and len(match.group(1)) <= level:
            break
        out.append(line)
    return "\n".join(out)


def table_rows(section: str) -> list[list[str]]:
    rows: list[list[str]] = []
    first_table_line = True
    for raw in section.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            first_table_line = True
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        if first_table_line:
            first_table_line = False
            continue  # 表头
        rows.append(cells)
    return rows


def is_filled(cell: str) -> bool:
    value = (cell or "").strip().strip("*` ")
    return value not in PLACEHOLDER_CELLS


def is_impact_filled(value: str) -> bool:
    cleaned = (value or "").strip().strip("*` ")
    return bool(cleaned) and is_filled(cleaned) and cleaned not in IMPACT_PLACEHOLDERS


def inspect_impact_section(section: str) -> tuple[bool, str]:
    """校验 SPEC §5.1 影响面判断：表格逐格填写 + 至少 1 项旧功能回归清单。"""
    rows = table_rows(section)
    if not rows:
        return False, "没有影响面判断表（至少填写 1 行，含维度/是否受影响/受影响对象或依据/回归验证）"
    for idx, row in enumerate(rows, start=1):
        if len(row) < 4:
            return False, f"影响面判断表第 {idx} 行少于 4 列（需：维度 / 是否受影响 / 受影响对象或“不涉及”依据 / 回归验证）"
        if any(not is_impact_filled(cell) for cell in row[:4]):
            return False, f"影响面判断表第 {idx} 行有留空或占位单元格（不涉及也要写依据，不能留空）"

    pos = section.find("回归清单")
    if pos < 0:
        return False, "缺少“旧功能 / 旧场景回归清单”"
    tail = section[pos + len("回归清单"):]
    regression_items: list[str] = []
    for raw in tail.splitlines():
        line = raw.strip()
        if not line.startswith(("-", "*")):
            continue
        item = re.sub(r"^[-*]\s*", "", line).strip()
        item = re.sub(r"^\[[ xX]?\]\s*", "", item).strip()
        if is_impact_filled(item):
            regression_items.append(item)
    if not regression_items:
        return False, "旧功能 / 旧场景回归清单为空（至少 1 项；不涉及写“不涉及 + 依据”）"
    return True, ""


def filled_cells(row: list[str]) -> int:
    return sum(1 for cell in row if is_filled(cell))


SOURCE_HINTS = (
    "http://", "https://", "github.com", "docs.", "公开", "内部", "既有",
    "specs/", ".md", "应用商店", "官方",
)


def is_decision_filled(value: str) -> bool:
    v = (value or "").strip().strip("*` ")
    if not v or not is_filled(v):
        return False
    return any(key in v for key in ("是", "否", "纳入", "非目标", "排期"))


def is_included_decision(value: str) -> bool:
    v = (value or "").strip().strip("*` ")
    if not is_decision_filled(v):
        return False
    if v.startswith("否") or any(key in v for key in ("不纳入", "未纳入", "非目标", "排期", "暂不")):
        return False
    return "是" in v or "纳入" in v


def substantive_section(section: str) -> bool:
    parts: list[str] = []
    for raw in section.splitlines():
        s = raw.strip()
        if not s or s.startswith(("#", ">", "|")):
            continue
        s = re.sub(r"^[-*]\s*", "", s).strip()
        if s and is_filled(s):
            parts.append(s)
    return len("".join(parts)) >= 8


def collect_line_value(text: str, label: str) -> str | None:
    """查找包含 label 的行：可读冒号后同一行内容，或紧随其后的缩进子列表。"""
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if label not in line:
            continue
        parts = re.split(r"[：:]", line, maxsplit=1)
        after = parts[1].strip().strip("*` ") if len(parts) == 2 else ""
        if is_filled(after):
            return after
        collected: list[str] = []
        for nxt in lines[idx + 1:]:
            if not nxt.strip():
                continue
            if nxt.startswith(("  ", "\t")) and nxt.lstrip().startswith("- "):
                collected.append(nxt.lstrip()[2:].strip())
            else:
                break
        return " ".join(collected)
    return None


def check_project_config(project: Path) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []
    cfg_path = project / ".devstandard.json"
    if not cfg_path.is_file():
        return [f"缺少 {cfg_path.name}（项目尚未接入 dev-standard）"], warnings, info
    try:
        cfg = json.loads(read_text(cfg_path))
    except (OSError, json.JSONDecodeError) as exc:
        return [f".devstandard.json 无法解析：{exc}"], warnings, info
    if not isinstance(cfg, dict):
        return [".devstandard.json 顶层必须是对象"], warnings, info
    config_version = str(cfg.get("standard_version") or "").strip()
    version_file = STANDARD_ROOT / "VERSION"
    current = read_text(version_file).strip() if version_file.is_file() else ""
    if not config_version:
        errors.append(".devstandard.json 缺少 standard_version")
    elif current and config_version != current:
        errors.append(
            f"项目锁定标准版本 {config_version} 与当前标准 {current} 不一致；先按 CHANGELOG 升级配置，不得跳过"
        )
    else:
        info.append(f"标准版本一致：{config_version}")

    agents_path = project / "AGENTS.md"
    if not agents_path.is_file():
        errors.append("缺少项目 AGENTS.md（需声明 standard_version 与标准流程）")
    else:
        agents_text = read_text(agents_path)
        match = re.search(r"standard_version:\s*([0-9][0-9A-Za-z.+-]*)", agents_text)
        if not match:
            errors.append("项目 AGENTS.md 未声明 standard_version")
        elif config_version and match.group(1).strip() != config_version:
            errors.append(
                f"项目 AGENTS.md 的 standard_version={match.group(1).strip()} 与 .devstandard.json={config_version} 不一致"
            )
        elif "preflight" not in agents_text and "SPEC" not in agents_text:
            warnings.append("项目 AGENTS.md 未提及 preflight/SPEC 流程；请确认项目模板未被裁剪")
    return errors, warnings, info


def check_spec(path: Path) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []
    try:
        text = read_text(path)
    except OSError as exc:
        return [f"SPEC 无法读取：{exc}"], warnings, info
    if not text.strip():
        return ["SPEC 内容为空"], warnings, info

    for heading in SPEC_HEADINGS:
        if not re.search(rf"^{re.escape(heading)}", text, re.MULTILINE):
            errors.append(f"SPEC 缺少章节：{heading}")

    status_match = re.search(r"^\s*-\s*状态[：:]\s*(.+)$", text, re.MULTILINE)
    status = ""
    if not status_match:
        errors.append("SPEC 缺少“- 状态：”行")
    else:
        raw_status = status_match.group(1).strip()
        normalized = raw_status.replace("*", "").replace("`", "").strip().lower()
        status = re.split(r"[（(\s/]", normalized, maxsplit=1)[0]
        if status not in {"approved", "in-progress", "done"}:
            errors.append(
                f"SPEC 状态为 {raw_status!r}，不是 approved / in-progress / done；草稿需先获用户确认"
            )
        else:
            info.append(f"SPEC 状态：{status}")
    if status == "draft":
        errors.append("SPEC 仍是 draft，不得开始改业务代码")

    for token in SPEC_PLACEHOLDERS:
        if token in text:
            errors.append(f"SPEC 仍含未替换模板占位：{token}")

    research = extract_section(text, "### 2.1 同类项目调研")
    research_rows = table_rows(research)
    valid_research_rows = [
        row for row in research_rows
        if len(row) >= 5 and filled_cells(row) >= 5
    ]
    if not valid_research_rows:
        errors.append("SPEC §2.1 同类项目调研没有真实填写行（至少 1 条竞品/开源/其他平台调研，来源/做法/借鉴或未执行说明）")
    unverified = re.search(r"^\s*-\s*未核实\s*/\s*未执行项及原因[：:]\s*(.+)$", research, re.MULTILINE)
    if not unverified or not is_filled(unverified.group(1)):
        errors.append("SPEC §2.1 未填写“未核实 / 未执行项及原因”（没有也要明确写未执行及原因）")
    if "未执行" not in research and "未核实" not in research:
        warnings.append("SPEC §2.1 未见未核实/未执行说明；请确认没有把未做的事写成已核实")
    if valid_research_rows:
        has_verifiable_source = any(
            len(row) >= 2 and any(hint in row[1] for hint in SOURCE_HINTS)
            for row in valid_research_rows
        )
        reason_value = unverified.group(1).strip().strip("*` ") if unverified else ""
        honest_reason = len(reason_value) >= 4 and "未" in reason_value
        if not has_verifiable_source and not honest_reason:
            errors.append(
                "SPEC §2.1 同类项目调研缺少可核查来源（至少 1 条链接/公开文档/内部可查位置）；"
                "若未检索到，须在“未核实 / 未执行项及原因”如实写明原因"
            )

    discussion = extract_section(text, "### 2.2 集体讨论")
    discussion_rows = table_rows(discussion)
    role_map: dict[str, bool] = {}
    for row in discussion_rows:
        if len(row) < 2:
            continue
        role = row[0].replace("*", "").replace("`", "").strip()
        if is_filled(row[1]):
            for key in ("产品", "架构", "体验", "QA"):
                if key in role:
                    role_map[key] = True
    missing_roles = [key for key in ("产品", "架构", "体验", "QA") if not role_map.get(key)]
    if missing_roles:
        errors.append(f"SPEC §2.2 集体讨论缺少已填写视角：{'、'.join(missing_roles)}")

    suggestions = extract_section(text, "### 2.3 功能性与操作体验优化建议")
    suggestion_rows = table_rows(suggestions)
    has_functional = False
    has_ux = False
    included_count = 0
    invalid_decision_rows: list[str] = []
    for row in suggestion_rows:
        if len(row) >= 5 and filled_cells(row) >= 5:
            category = row[0]
            if "功能性" in category:
                has_functional = True
            if "操作体验" in category:
                has_ux = True
            decision = row[5] if len(row) >= 6 else ""
            if not is_decision_filled(decision):
                label = row[1].strip()[:24] if len(row) > 1 else "?"
                invalid_decision_rows.append(label)
            elif is_included_decision(decision):
                included_count += 1
    if not has_functional:
        errors.append("SPEC §2.3 缺少已填写的“功能性”建议行")
    if not has_ux:
        errors.append("SPEC §2.3 缺少已填写的“操作体验”建议行")
    if invalid_decision_rows:
        errors.append(
            "SPEC §2.3 建议缺少明确的“是否纳入本轮”结论（是/否）："
            + "、".join(invalid_decision_rows)
        )
    if included_count == 0:
        not_adopted = collect_line_value(discussion, "本轮不采纳 / 非目标 / 冻结项")
        if not is_filled(not_adopted or ""):
            errors.append(
                "SPEC §2.3 没有任何建议被纳入本轮；若全部不采纳，须在 §2.2 填写“本轮不采纳 / 非目标 / 冻结项”及原因，"
                "不能只列建议不回流"
            )
    else:
        info.append(f"P 节建议纳入本轮 {included_count} 条")

    for heading, label in (
        ("## 3. 目标与非目标", "§3 目标与非目标"),
        ("## 4. 用户故事与可观察验收标准", "§4 用户故事与可观察验收标准"),
        ("## 5. 方案", "§5 方案"),
    ):
        if not substantive_section(extract_section(text, heading)):
            errors.append(f"SPEC {label} 未填写实质内容，P 节建议未回流到目标/验收/方案取舍")

    has_impact = bool(re.search(rf"^{re.escape(SPEC_IMPACT_HEADING)}", text, re.MULTILINE))
    if not has_impact:
        warnings.append(
            "SPEC 未包含 §5.1 影响面判断（0.1.27+ 模板新增）；旧 SPEC 仅提示不阻断，"
            "新改动请补填受影响已有功能/页面/共享组件、不涉及依据与旧功能回归清单"
        )
    else:
        impact_ok, impact_reason = inspect_impact_section(extract_section(text, SPEC_IMPACT_HEADING))
        if not impact_ok:
            errors.append(f"SPEC §5.1 影响面判断不能留空：{impact_reason}")
        else:
            info.append("SPEC §5.1 影响面判断已填写")
    return errors, warnings, info


def check_scenario(path: Path) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []
    try:
        text = read_text(path)
    except OSError as exc:
        return [f"SCENARIO-EXPANSION 无法读取：{exc}"], warnings, info
    if not text.strip():
        return ["SCENARIO-EXPANSION 内容为空"], warnings, info

    for heading in SCENARIO_HEADINGS:
        if not re.search(rf"^{re.escape(heading)}", text, re.MULTILINE):
            errors.append(f"SCENARIO-EXPANSION 缺少章节：{heading}")
    for token in SCENARIO_PLACEHOLDERS:
        if token in text:
            errors.append(f"SCENARIO-EXPANSION 仍含未替换模板占位：{token}")

    basic = extract_section(text, "## 1. 基本信息")
    tier_value = ""
    for row in table_rows(basic):
        if row and "本次处理档位" in row[0]:
            tier_value = row[1] if len(row) > 1 else ""
            break
    if not is_filled(tier_value) or " / " in tier_value:
        errors.append("SCENARIO-EXPANSION §1“本次处理档位”仍是模板枚举或为空，需写明实际档位（A/B/C/D）")
    else:
        info.append(f"档位：{tier_value.strip('*` ')[:30]}")

    decision = extract_section(text, "## 6. 档位判断与决策")
    decision_value = ""
    for row in table_rows(decision):
        if row and "判档" in row[0]:
            decision_value = (row[1] if len(row) > 1 else "").replace("*", "").strip()
            break
    if not decision_value or re.match(r"^[ABCD]\s*/\s*[ABCD]", decision_value):
        errors.append("SCENARIO-EXPANSION §6“判档”未填写实际档位（不能保留 A / B / C / D 模板枚举）")
    else:
        info.append(f"判档：{decision_value[:30]}")

    evidence = extract_section(text, "## 4. 证据与调研")
    evidence_rows = table_rows(evidence)
    if sum(1 for row in evidence_rows if len(row) >= 2 and is_filled(row[1])) < 2:
        errors.append("SCENARIO-EXPANSION §4 证据与调研至少需填写 2 条可核对证据（未执行如实写原因）")

    conclusion = collect_line_value(text, "结论摘要")
    if not conclusion or not is_filled(conclusion) or "（1–3 句）" in conclusion:
        errors.append("SCENARIO-EXPANSION §11 结论摘要为空或仍为模板占位")

    code_change = collect_line_value(text, "是否改代码")
    if not code_change or not is_filled(code_change) or "需用户确认 SPEC 与范围后实施" in code_change:
        errors.append("SCENARIO-EXPANSION §11“是否改代码”为空或仍为模板占位")

    executed = collect_line_value(text, "本轮实际执行动作与未执行项")
    if not executed or not is_filled(executed):
        errors.append("SCENARIO-EXPANSION §11 未填写“本轮实际执行动作与未执行项”")
    return errors, warnings, info


def resolve_inside(project: Path, raw_path: str) -> tuple[Path | None, str | None]:
    p = Path(raw_path).expanduser()
    if not p.is_absolute():
        p = project / p
    p = p.resolve()
    try:
        p.relative_to(project.resolve())
    except ValueError:
        return None, f"文件必须位于项目目录内：{p}"
    return p, None


def check_project(
    project: Path,
    mode: str = "feature",
    spec_path: str | None = None,
    scenario_path: str | None = None,
) -> dict:
    project = project.expanduser().resolve()
    result = {
        "ok": False,
        "mode": mode,
        "project": str(project),
        "target": None,
        "errors": [],
        "warnings": [],
        "info": [],
    }
    if not project.is_dir():
        result["errors"].append(f"项目目录不存在：{project}")
        return result

    cfg_errors, cfg_warnings, cfg_info = check_project_config(project)
    result["errors"].extend(cfg_errors)
    result["warnings"].extend(cfg_warnings)
    result["info"].extend(cfg_info)

    if mode == "feature":
        if spec_path:
            spec, path_error = resolve_inside(project, spec_path)
            if path_error:
                result["errors"].append(path_error)
                spec = None
        else:
            spec = find_latest(project, "SPEC.md")
        if spec is None:
            if not spec_path:
                result["errors"].append(
                    "未找到 SPEC.md（新功能/中改必须先写 specs/<change-id>/SPEC.md 并获用户确认）"
                )
        elif not spec.is_file():
            result["errors"].append(f"SPEC 不存在：{spec}")
        else:
            result["target"] = spec.relative_to(project).as_posix()
            errs, warns, infos = check_spec(spec)
            result["errors"].extend(errs)
            result["warnings"].extend(warns)
            result["info"].extend(infos)
    elif mode == "scenario":
        if scenario_path:
            scenario, path_error = resolve_inside(project, scenario_path)
            if path_error:
                result["errors"].append(path_error)
                scenario = None
        else:
            scenario = find_latest(project, "SCENARIO-EXPANSION.md")
        if scenario is None:
            if not scenario_path:
                result["errors"].append(
                    "未找到 SCENARIO-EXPANSION.md（应用场景扩展必须先完成场景准入检查表）"
                )
        elif not scenario.is_file():
            result["errors"].append(f"SCENARIO-EXPANSION 不存在：{scenario}")
        else:
            result["target"] = scenario.relative_to(project).as_posix()
            errs, warns, infos = check_scenario(scenario)
            result["errors"].extend(errs)
            result["warnings"].extend(warns)
            result["info"].extend(infos)
    else:
        result["errors"].append(f"不支持的 mode：{mode}（可选 feature / scenario）")

    result["ok"] = not result["errors"]
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="dev-standard 防跳过 preflight 检查")
    parser.add_argument("--project", required=True, help="项目目录")
    parser.add_argument("--mode", choices=["feature", "scenario"], default="feature",
                        help="feature=改动前核对 SPEC；scenario=核对场景扩展检查表")
    parser.add_argument("--spec", default=None, help="指定 SPEC 路径（默认取 specs 下最新 SPEC.md）")
    parser.add_argument("--scenario", default=None, help="指定 SCENARIO-EXPANSION.md 路径（默认取最新）")
    parser.add_argument("--json-report", default=None, help="输出 JSON 报告路径")
    args = parser.parse_args(argv)

    project = Path(args.project)
    result = check_project(project, args.mode, args.spec, args.scenario)
    print(f"[PREFLIGHT] 项目：{result['project']}；模式：{result['mode']}")
    if result["target"]:
        print(f"[INFO] 检查目标：{result['target']}")
    for msg in result["info"]:
        print(f"[OK] {msg}")
    for msg in result["warnings"]:
        print(f"[WARN] {msg}")
    for msg in result["errors"]:
        print(f"[FAIL] {msg}")
    if result["ok"]:
        print("[RESULT] PASS — 流程前提已具备；仍需用户确认的范围不得跳过")
    else:
        print("[RESULT] FAIL — 不得开始改业务代码")
        print("[NEXT] 先补齐/确认 SPEC 或场景扩展检查表（含 P 节调研与集合讨论），再重跑 preflight；"
              "确属已验证的微小修复请按 L1 处理，不要伪装成 L2 跳过")
    print(f"[SUMMARY] 错误 {len(result['errors'])}；警告 {len(result['warnings'])}")

    if args.json_report:
        report_path = Path(args.json_report).expanduser().resolve()
        try:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[REPORT] JSON preflight 报告：{report_path}")
        except OSError as exc:
            print(f"[FAIL] 无法写入 preflight 报告：{exc}")
            return 1
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())