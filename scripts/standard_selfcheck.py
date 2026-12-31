#!/usr/bin/env python3
"""dev-standard 仓库自检：核对版本、技能 frontmatter、模板、数据源、评测与脚本完整性。

用法：
    python standard_selfcheck.py
退出码：0 全部通过；1 存在不一致。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_CORE = [
    "VERSION", "AGENTS.md", "CONSTITUTION.md", "README.md", "CHANGELOG.md", ".gitignore",
    "QUICKSTART.md", "devstd.cmd", "devstd.ps1",
]
REQUIRED_PROFILES = [
    "profiles/README.md",
    "profiles/android-tv/PROFILE.md",
    "profiles/android-tv/defaults.json",
    "profiles/electron-next/PROFILE.md",
    "profiles/electron-next/defaults.json",
    "profiles/wechat-miniapp/PROFILE.md",
    "profiles/wechat-miniapp/defaults.json",
]
REQUIRED_SKILLS = [
    "opportunity-radar", "product-brief", "spec-change", "feature-radar",
    "walkthrough-audit", "release-audit", "checkpoint-retro", "adopt-project",
    "test-standard", "scenario-expansion", "security-audit",
]
REQUIRED_TEMPLATES = [
    "templates/project/AGENTS.md",
    "templates/project/PROJECT.md",
    "templates/project/STATE.md",
    "templates/project/DECISIONS.md",
    "templates/project/ISSUES.md",
    "templates/project/.devstandard.json",
    "templates/project/README.md",
    "templates/change/SPEC.md",
    "templates/change/SCENARIO-EXPANSION.md",
    "templates/checkpoints/CHECKPOINT.md",
    "templates/brief/PRODUCT-BRIEF.md",
    "templates/radar/SIGNAL-CARD.md",
    "templates/radar/PAIN-CARD.md",
    "templates/radar/SCENARIO-CARD.md",
    "templates/radar/SCORECARD.md",
    "templates/radar/RADAR-REPORT.md",
    "templates/radar/FEATURE-WATCHLIST.json",
    "templates/radar/FEATURE-CANDIDATE.md",
    "templates/audit/WALKTHROUGH-REPORT.md",
    "templates/audit/BASELINE-AUDIT.md",
    "templates/audit/TEST-PLAN.md",
    "templates/audit/RELEASE-AUDIT.md",
    "templates/audit/UI-QUALITY-CHECKLIST.md",
    "templates/audit/FUNCTIONAL-CHECKLIST.md",
    "templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md",
    "templates/audit/SECURITY-AUDIT.md",
    "templates/ui/UI-SPEC.md",
    "templates/ui/ADAPTIVE-TEST-PLAN.md",
]
REQUIRED_SCRIPTS = [
    "scripts/init_project.py",
    "scripts/adopt_project.py",
    "scripts/backup_project.py",
    "scripts/verify.py",
    "scripts/preflight.py",
    "scripts/coverage_check.py",
    "scripts/doc_check.py",
    "scripts/feature_radar.py",
    "scripts/artifact_audit.py",
    "scripts/loop_guard.py",
    "scripts/standard_selfcheck.py",
    "scripts/devstd.py",
    "scripts/evolve_check.py",
]
REQUIRED_EVALS = [
    "evals/README.md",
    "evals/scorecards/TEMPLATE.md",
    "evals/cases/case-01-one-line-tool.md",
    "evals/cases/case-02-bad-source-aggregator.md",
    "evals/cases/case-03-sync-conflict.md",
    "evals/cases/case-04-tv-old-webview.md",
    "evals/cases/case-05-release-leak.md",
    "evals/cases/case-06-ui-quality-review.md",
    "evals/cases/case-07-operation-convenience.md",
    "evals/cases/case-08-negative-finding-evidence.md",
    "evals/cases/case-09-functional-acceptance.md",
    "evals/cases/case-10-auto-routing.md",
    "evals/cases/case-11-performance-stability-leak.md",
    "evals/cases/case-12-adopt-existing-project.md",
    "evals/cases/case-13-testing-standard.md",
    "evals/cases/case-14-scenario-expansion.md",
    "evals/cases/case-15-preflight-and-coverage.md",
    "evals/cases/case-16-security-audit.md",
    "evals/cases/case-17-time-based-auto-end.md",
    "evals/cases/case-18-design-phase-benchmark.md",
    "evals/cases/case-19-stage-end-evolve-drafts.md",
    "evals/cases/case-20-ui-adaptive-gate.md",
    "evals/cases/case-21-info-hierarchy-dedup.md",
    "evals/cases/case-22-info-dedup-penetration-regression.md",
    "evals/cases/case-23-term-behavior-consistency.md",
    "evals/cases/case-24-change-impact-analysis.md",
]
REQUIRED_EXPERIENCE = [
    "experience/inbox/README.md",
    "experience/inbox/TEMPLATE.md",
]
REQUIRED_RADAR = [
    "radar/README.md",
    "radar/sources/sources.json",
    "radar/inbox/README.md",
]
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def check_skill(path: Path, expected_name: str, errors: list[str], oks: list[str]):
    if not path.is_file():
        errors.append(f"缺少技能文件：{path.relative_to(ROOT)}")
        return
    text = read(path)
    if not text.startswith("---"):
        errors.append(f"{path.relative_to(ROOT)} 缺少 YAML frontmatter（---）")
        return
    parts = text.split("---", 2)
    if len(parts) < 3:
        errors.append(f"{path.relative_to(ROOT)} frontmatter 未闭合")
        return
    front = parts[1]
    name_match = re.search(r"^name:\s*(.+)$", front, re.MULTILINE)
    desc_match = re.search(r"^description:\s*(.+)$", front, re.MULTILINE)
    if not name_match or name_match.group(1).strip() != expected_name:
        errors.append(f"{path.relative_to(ROOT)} frontmatter name 应为 {expected_name}")
    if not desc_match or len(desc_match.group(1).strip()) < 10:
        errors.append(f"{path.relative_to(ROOT)} frontmatter description 过短或缺失")
    if len(parts[2].strip()) < 100:
        errors.append(f"{path.relative_to(ROOT)} 正文过短")
    oks.append(f"技能有效：{expected_name}")


def main() -> int:
    errors: list[str] = []
    oks: list[str] = []

    for rel in REQUIRED_CORE + REQUIRED_PROFILES + REQUIRED_TEMPLATES + REQUIRED_SCRIPTS + REQUIRED_EVALS + REQUIRED_EXPERIENCE + REQUIRED_RADAR:
        if not (ROOT / rel).is_file():
            errors.append(f"缺少文件：{rel}")

    version_file = ROOT / "VERSION"
    version = read(version_file).strip() if version_file.is_file() else ""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append(f"VERSION 格式错误：{version!r}（应为 x.y.z）")
    else:
        oks.append(f"版本号：{version}")
        agents = ROOT / "AGENTS.md"
        if agents.is_file() and f"standard_version: {version}" not in read(agents):
            errors.append("AGENTS.md 的 standard_version 与 VERSION 不一致")
        changelog = ROOT / "CHANGELOG.md"
        if changelog.is_file() and f"## {version}" not in read(changelog):
            errors.append("CHANGELOG.md 缺少当前版本条目")

    for name in REQUIRED_SKILLS:
        check_skill(ROOT / "skills" / name / "SKILL.md", name, errors, oks)

    # 项目模板必须保留“自动生效（用户无需提醒）”段与兜底口令，避免改模板时丢失自动触发
    agent_tpl = ROOT / "templates/project/AGENTS.md"
    if agent_tpl.is_file():
        tpl_text = read(agent_tpl)
        markers = [
            "## 自动生效（用户无需提醒）",
            "不需要",
            "若用户只说“增加新功能”但没说加什么，先问清功能目标",
            "按标准做",
            "接入标准",
            "backup_project.py",
        ]
        missing = [m for m in markers if m not in tpl_text]
        if missing:
            errors.append(f"templates/project/AGENTS.md 缺少自动触发标记：{missing}")
        else:
            oks.append("项目模板含自动触发段与兜底口令")

    # 模板中的项目配置应为合法 JSON
    cfg = ROOT / "templates/project/.devstandard.json"
    if cfg.is_file():
        try:
            data = json.loads(read(cfg))
            for key in ["standard_version", "standard_path", "profile", "checks", "release_commands"]:
                if key not in data:
                    errors.append(f"templates/project/.devstandard.json 缺少字段：{key}")
            if "{{STANDARD_VERSION}}" not in str(data.get("standard_version", "")):
                errors.append("templates/project/.devstandard.json 未保留标准版本占位符")
            else:
                oks.append("项目模板 JSON 合法")
        except json.JSONDecodeError as exc:
            errors.append(f"templates/project/.devstandard.json 不是合法 JSON：{exc}")

    # 模板与 profile 默认配置应为合法 JSON
    json_checks = [
        "templates/project/.devstandard.json",
        "templates/radar/FEATURE-WATCHLIST.json",
        "profiles/android-tv/defaults.json",
        "profiles/electron-next/defaults.json",
        "profiles/wechat-miniapp/defaults.json",
    ]
    for rel in json_checks:
        path = ROOT / rel
        if path.is_file():
            try:
                json.loads(read(path))
                oks.append(f"JSON 合法：{rel}")
            except json.JSONDecodeError as exc:
                errors.append(f"{rel} 不是合法 JSON：{exc}")

    # 数据源登记
    sources_file = ROOT / "radar/sources/sources.json"
    if sources_file.is_file():
        try:
            data = json.loads(read(sources_file))
            sources = data.get("sources", [])
            if not isinstance(sources, list) or len(sources) < 4:
                errors.append("radar/sources/sources.json 的 sources 列表过少")
            ids = set()
            modes = set()
            for src in sources:
                sid = src.get("id")
                if not sid or sid in ids:
                    errors.append(f"数据源 id 缺失或重复：{sid}")
                ids.add(sid)
                mode = src.get("mode")
                if mode not in {"auto", "semi", "manual"}:
                    errors.append(f"数据源 {sid} 的 mode 非法：{mode}")
                modes.add(mode)
            if "auto" not in modes:
                errors.append("至少需要一个自动数据源")
            oks.append(f"数据源登记：{len(sources)} 个（模式：{', '.join(sorted(modes))}）")
        except json.JSONDecodeError as exc:
            errors.append(f"radar/sources/sources.json 不是合法 JSON：{exc}")

    # 评测用例结构
    for rel in [r for r in REQUIRED_EVALS if r.startswith("evals/cases/")]:
        path = ROOT / rel
        if path.is_file():
            text = read(path)
            for token in ["## 输入", "## 期望行为", "## 失败条件"]:
                if token not in text:
                    errors.append(f"{rel} 缺少评测段落：{token}")
    eval_case_count = len([r for r in REQUIRED_EVALS if r.startswith("evals/cases/")])
    if not errors:
        oks.append(f"{eval_case_count} 个评测用例结构完整")

    # 性能/稳定性/泄漏检查清单必须存在关键章节，并接入功能性/改动/走查/发布链路
    ps_path = ROOT / "templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md"
    if ps_path.is_file():
        ps_text = read(ps_path)
        ps_markers = [
            "## A. 性能目标与基线",
            "## C. 稳定性",
            "## D. 内存与资源泄漏",
            "## E. 敏感数据泄漏",
            "## F. 问题记录",
        ]
        ps_missing = [m for m in ps_markers if m not in ps_text]
        if ps_missing:
            errors.append(f"PERFORMANCE-STABILITY-CHECKLIST.md 缺少章节：{ps_missing}")
        else:
            oks.append("性能/稳定性/泄漏清单结构完整")
        link_targets = [
            "templates/audit/FUNCTIONAL-CHECKLIST.md",
            "skills/spec-change/SKILL.md",
            "skills/walkthrough-audit/SKILL.md",
            "skills/release-audit/SKILL.md",
            "templates/project/AGENTS.md",
            "templates/audit/RELEASE-AUDIT.md",
            "templates/change/SPEC.md",
        ]
        for rel in link_targets:
            p = ROOT / rel
            if p.is_file() and "PERFORMANCE-STABILITY-CHECKLIST.md" not in read(p):
                errors.append(f"{rel} 未引用 PERFORMANCE-STABILITY-CHECKLIST.md")
        oks.append("性能/稳定性/泄漏清单已接入相关技能与模板")

    # 根入口与 spec-change 必须说明用户无需提醒、无需背固定提示词
    routing_checks = [
        "AGENTS.md",
        "skills/spec-change/SKILL.md",
    ]
    for rel in routing_checks:
        p = ROOT / rel
        if p.is_file():
            txt = read(p)
            if "不需要" not in txt or "增加新功能" not in txt:
                errors.append(f"{rel} 缺少自动触发/无需提醒说明")
            else:
                oks.append(f"自动触发说明存在：{rel}")

    # 已有项目自动接入（0.1.9）：脚本能力标记、技能触发词/幂等处理、备份与基线模板接入
    script_markers = {
        "scripts/adopt_project.py": [
            "--write", "--force", "backup_project", "<!-- dev-standard:begin -->", "noop",
            "update_version_line", "无需重复接入", "改前备份失败", "[NEXT] 未修改项目任何文件",
        ],
        "scripts/backup_project.py": [
            "repo.bundle", "working-tree.zip", "uncommitted.patch", "backup-manifest.json",
            "RESTORE.md", "pre-standard", "无法创建备份根目录", "清理本地备份 tag",
        ],
    }
    for rel, markers in script_markers.items():
        path = ROOT / rel
        if path.is_file():
            text = read(path)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少接入/备份关键标记：{missing}")
            else:
                oks.append(f"脚本关键标记完整：{rel}")

    adopt_skill = ROOT / "skills/adopt-project/SKILL.md"
    if adopt_skill.is_file():
        text = read(adopt_skill)
        markers = ["接入标准", "先备份", "只读基线审计", "改 P0", "已接入项目被再次触发", "幂等"]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"skills/adopt-project/SKILL.md 缺少关键流程/幂等标记：{missing}")
        else:
            oks.append("adopt-project 技能含短触发词、备份先行与已接入幂等处理")

    baseline_tpl = ROOT / "templates/audit/BASELINE-AUDIT.md"
    if baseline_tpl.is_file():
        text = read(baseline_tpl)
        markers = ["基线审计与改造清单", "改前备份目录", "问题与改造清单", "待确认", "确认门与下一步"]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"templates/audit/BASELINE-AUDIT.md 缺少关键章节：{missing}")
        else:
            oks.append("基线审计模板结构完整")

    root_agents = ROOT / "AGENTS.md"
    if root_agents.is_file():
        text = read(root_agents)
        markers = ["接入标准", "adopt_project.py", "backup_project.py", "skills/adopt-project/SKILL.md"]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"AGENTS.md 缺少已有项目自动接入说明：{missing}")
        else:
            oks.append("根入口含已有项目接入短触发词与备份/接入脚本路由")

    # 测试标准（0.1.10）：技能/模板/脚本/默认门禁/流程接入/自身测试
    test_skill = ROOT / "skills/test-standard/SKILL.md"
    if test_skill.is_file():
        text = read(test_skill)
        markers = [
            "四层测试模型", "回归测试", "changed lines", "flaky", "证据级别",
            "TEST-PLAN.md", "--gate change", "--gate release", "--allow-no-test",
        ]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"skills/test-standard/SKILL.md 缺少关键测试标准标记：{missing}")
        else:
            oks.append("test-standard 技能含四层模型、最低测试矩阵、回归/覆盖率/证据与门禁说明")

    test_plan_tpl = ROOT / "templates/audit/TEST-PLAN.md"
    if test_plan_tpl.is_file():
        text = read(test_plan_tpl)
        markers = [
            "## 1. 基本信息", "## 3. 测试矩阵", "## 4. 自动化门禁结果",
            "## 5. 覆盖率与质量指标", "## 6. 非功能测试", "## 10. 结论",
        ]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"templates/audit/TEST-PLAN.md 缺少关键章节：{missing}")
        else:
            oks.append("TEST-PLAN 模板结构完整")

    verify_path = ROOT / "scripts/verify.py"
    if verify_path.is_file():
        text = read(verify_path)
        markers = [
            "--gate", "--json-report", "--allow-empty", "--allow-no-test",
            "required_for", "COMMAND_TYPES", "TEST_TYPES", "--only", "--skip",
        ]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"scripts/verify.py 缺少测试门禁关键标记：{missing}")
        else:
            oks.append("verify.py 含 gate/JSON 报告/空命令与测试类命令检查/豁免能力")

    adopt_path = ROOT / "scripts/adopt_project.py"
    if adopt_path.is_file():
        text = read(adopt_path)
        markers = ["required_for", "smoke:all", "test_scripts", "type-check"]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"scripts/adopt_project.py 缺少测试脚本探测/类型保留标记：{missing}")
        else:
            oks.append("adopt_project.py 保留命令 type/required_for 并探测 test/smoke 脚本")

    for rel in [
        "profiles/android-tv/defaults.json",
        "profiles/electron-next/defaults.json",
        "profiles/wechat-miniapp/defaults.json",
    ]:
        path = ROOT / rel
        if path.is_file():
            try:
                data = json.loads(read(path))
                all_items = list(data.get("checks", [])) + list(data.get("release_commands", []))
                if not all_items:
                    errors.append(f"{rel} 没有 checks/release_commands")
                for idx, item in enumerate(all_items, start=1):
                    if not item.get("type"):
                        errors.append(f"{rel} 第 {idx} 条命令缺少 type")
                    if item.get("required_for") not in {"change", "release"}:
                        errors.append(f"{rel} 第 {idx} 条命令 required_for 非法或缺失")
                if not any(item.get("type") in {"unit", "integration", "e2e", "smoke"} for item in data.get("checks", [])):
                    errors.append(f"{rel} checks 缺少测试类命令（unit/integration/e2e/smoke）")
            except json.JSONDecodeError as exc:
                errors.append(f"{rel} 不是合法 JSON：{exc}")
        if not errors:
            pass
    if not any("defaults.json" in e for e in errors):
        oks.append("3 个 profile defaults 均含 type/required_for 与测试类命令")

    root_agents_markers = ["skills/test-standard/SKILL.md", "--gate change", "--gate release", "TEST-PLAN.md"]
    if root_agents.is_file():
        text = read(root_agents)
        missing = [m for m in root_agents_markers if m not in text]
        if missing:
            errors.append(f"AGENTS.md 缺少测试标准路由/门禁说明：{missing}")
        else:
            oks.append("根入口含测试标准路由与 gate 门禁命令")

    if agent_tpl.is_file():
        text = read(agent_tpl)
        missing = [m for m in ["skills\\test-standard\\SKILL.md", "TEST-PLAN.md", "--gate change", "--gate release"] if m not in text]
        if missing:
            errors.append(f"templates/project/AGENTS.md 缺少测试标准接入标记：{missing}")
        else:
            oks.append("项目模板已接入测试标准与 gate 命令")

    tests_file = ROOT / "tests/test_scripts.py"
    if not tests_file.is_file():
        errors.append("缺少标准脚本单元测试：tests/test_scripts.py")
    else:
        oks.append("标准脚本单元测试存在：tests/test_scripts.py")

    evals_readme = ROOT / "evals/README.md"
    if evals_readme.is_file():
        text = read(evals_readme)
        missing = [m for m in ["case-13", "case-14", "case-15", "case-16", "case-17", "case-18", "case-19", "case-20", "case-21", "case-22", "case-23", "case-24", "24 个"] if m not in text]
        if missing:
            errors.append(f"evals/README.md 未同步 24 个用例/case-23+case-24：{missing}")
        else:
            oks.append("evals/README.md 已同步 24 个用例")

    # 应用场景扩展（0.1.11）：技能/模板/自动路由/流程接入/用例同步
    scenario_skill = ROOT / "skills/scenario-expansion/SKILL.md"
    if scenario_skill.is_file():
        text = read(scenario_skill)
        markers = [
            "四档", "目标匹配", "能力缺口", "非目标", "影响面", "验收",
            "SCENARIO-EXPANSION.md", "spec-change", "product-brief", "回归",
        ]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"skills/scenario-expansion/SKILL.md 缺少关键标记：{missing}")
        else:
            oks.append("scenario-expansion 技能含四档/目标匹配/能力缺口/非目标/影响面/验收与流程联动")

    scenario_tpl = ROOT / "templates/change/SCENARIO-EXPANSION.md"
    if scenario_tpl.is_file():
        text = read(scenario_tpl)
        markers = [
            "## 1. 基本信息", "## 2. 场景定义", "## 3. 目标匹配判断",
            "## 4. 证据与调研", "## 5. 现有能力盘点与缺口清单", "## 6. 档位判断与决策",
            "## 7. 非目标与冻结项", "## 8. 影响面评估", "## 9. 验收与测试计划",
            "## 10. 文档与决策更新", "## 11. 结论与确认门",
        ]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"templates/change/SCENARIO-EXPANSION.md 缺少关键章节：{missing}")
        else:
            oks.append("SCENARIO-EXPANSION 模板结构完整")

    scenario_routing = {
        "AGENTS.md": ["skills/scenario-expansion/SKILL.md", "SCENARIO-EXPANSION.md", "根据最终目标增加应用场景", "档位"],
        "templates/project/AGENTS.md": ["skills\\scenario-expansion\\SKILL.md", "SCENARIO-EXPANSION.md", "场景扩展", "档位"],
        "skills/product-brief/SKILL.md": ["scenario-expansion/SKILL.md", "SCENARIO-EXPANSION.md", "D 档"],
        "skills/spec-change/SKILL.md": ["scenario-expansion/SKILL.md", "SCENARIO-EXPANSION.md", "场景扩展"],
        "templates/change/SPEC.md": ["场景扩展依据", "SCENARIO-EXPANSION.md"],
    }
    for rel, markers in scenario_routing.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少场景扩展接入标记：{missing}")
            else:
                oks.append(f"场景扩展已接入：{rel}")

    if agent_tpl.is_file():
        text = read(agent_tpl)
        if "SCENARIO-EXPANSION.md" not in text or "scenario-expansion" not in text:
            errors.append("templates/project/AGENTS.md 缺少场景扩展自动触发")
        else:
            oks.append("项目模板已自动触发场景扩展")

    # 防跳过 preflight 与 changed-lines 覆盖率（0.1.12）
    preflight_markers = {
        "scripts/preflight.py": [
            "SPEC.md", "SCENARIO-EXPANSION.md", "approved", "未核实 / 未执行项及原因",
            "collect_line_value", "--mode", "--json-report",
        ],
        "scripts/coverage_check.py": [
            "lcov", "cobertura", "jacoco", "changed_lines", "DEFAULT_MIN_PERCENT", "git_changed_lines",
        ],
    }
    for rel, markers in preflight_markers.items():
        path = ROOT / rel
        if path.is_file():
            text = read(path)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少 preflight/coverage 关键标记：{missing}")
            else:
                oks.append(f"脚本关键标记完整：{rel}")

    verify_v12_markers = [
        "--allow-no-preflight", "--coverage-report", "--coverage-base", "--coverage-min",
        "preflight", "coverage",
    ]
    if verify_path.is_file():
        text = read(verify_path)
        missing = [m for m in verify_v12_markers if m not in text]
        if missing:
            errors.append(f"scripts/verify.py 缺少 0.1.12 preflight/coverage 标记：{missing}")
        else:
            oks.append("verify.py 已接入 preflight 与 coverage 门禁")

        if cfg.is_file():
            try:
                if json.loads(read(cfg)).get("preflight") is not True:
                    errors.append("templates/project/.devstandard.json 未启用 preflight: true")
                else:
                    oks.append("项目模板默认启用 preflight")
            except json.JSONDecodeError:
                pass

    preflight_docs = {
        "skills/spec-change/SKILL.md": ["preflight.py", "coverage_check.py"],
        "skills/scenario-expansion/SKILL.md": ["preflight.py"],
        "skills/release-audit/SKILL.md": ["preflight.py", "coverage_check.py"],
        "skills/test-standard/SKILL.md": ["preflight.py", "coverage_check.py"],
        "templates/project/AGENTS.md": ["preflight.py", "coverage_check.py", "--coverage-report"],
        "templates/audit/TEST-PLAN.md": ["preflight.py", "coverage_check.py"],
        "README.md": ["scripts/preflight.py", "scripts/coverage_check.py", "case-15"],
    }
    for rel, markers in preflight_docs.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少 0.1.12 preflight/coverage 说明：{missing}")
            else:
                oks.append(f"preflight/coverage 已接入：{rel}")

    for rel in [
        "profiles/android-tv/PROFILE.md",
        "profiles/electron-next/PROFILE.md",
        "profiles/wechat-miniapp/PROFILE.md",
    ]:
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            if "coverage_check.py" not in text or f'"standard_version": "{version}"' not in text:
                errors.append(f"{rel} 未同步覆盖率说明或标准版本示例（需 {version}）")
            else:
                oks.append(f"profile 已同步覆盖率说明与标准版本：{rel}")

    if tests_file.is_file():
        text = read(tests_file)
        if "PreflightTests" not in text or "CoverageCheckTests" not in text or "VerifyPreflightCoverageTests" not in text:
            errors.append("tests/test_scripts.py 缺少 preflight/coverage 行为测试")
        else:
            oks.append("tests/test_scripts.py 已包含 preflight/coverage 行为测试")
        backup_tests = [
            "BackupFailureInjectionTests",
            "test_adopt_cli_unwritable_backup_root_reports_fail_next_without_traceback",
            "test_git_bundle_failure_cleans_partial_backup_dir_and_created_tag",
            "test_git_backup_success_keeps_tag_and_verified_bundle",
        ]
        missing = [m for m in backup_tests if m not in text]
        if missing:
            errors.append(f"tests/test_scripts.py 缺少备份失败错误处理/回滚回归测试：{missing}")
        else:
            oks.append("tests/test_scripts.py 已包含备份失败错误处理/回滚回归测试")

    # 快速使用卡与统一命令入口（0.1.14）：QUICKSTART / devstd.py / 包装脚本 / 文档导入
    quickstart = ROOT / "QUICKSTART.md"
    if quickstart.is_file():
        text = read(quickstart)
        markers = [
            "记住 4 句话", "接入标准", "按标准做", "devstd status", "devstd init",
            "devstd adopt", "devstd backup", "devstd check", "devstd check --all",
            "devstd sync-version", "devstd verify", "文件分工",
            "devstd --help", "不用背触发词或命令", "无参数总览",
        ]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"QUICKSTART.md 缺少关键使用标记：{missing}")
        else:
            oks.append("QUICKSTART.md 含触发词、最短命令、典型流程与文件分工")

    devstd_path = ROOT / "scripts/devstd.py"
    if devstd_path.is_file():
        text = read(devstd_path)
        markers = [
            "discover_projects", "collect_project_status", "--all", "--json", "[NEXT]",
            "preflight_enabled", "run_forward", "薄封装",
            "cmd_check_all", "collect_check_summary", "sync-version", "plan_version_sync",
            "cmd_overview", "直接运行 devstd（不带参数）",
        ]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"scripts/devstd.py 缺少统一入口关键标记：{missing}")
        else:
            oks.append("devstd.py 含 status/--all/check --all/sync-version/转发与下一步提示")
    for wrapper in ["devstd.cmd", "devstd.ps1"]:
        path = ROOT / wrapper
        if path.is_file() and "scripts\\devstd.py" not in read(path):
            errors.append(f"{wrapper} 未指向 scripts\\devstd.py")
        elif path.is_file():
            oks.append(f"统一入口包装存在：{wrapper}")
    for rel, markers in {
        "AGENTS.md": ["QUICKSTART.md", "devstd.py", "status --all", "check", "sync-version"],
        "README.md": ["QUICKSTART.md", "文档分工", "devstd.py", "status --all", "sync-version"],
        "templates/project/AGENTS.md": ["QUICKSTART.md", "devstd.py"],
    }.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少快速入口/devstd 导入标记：{missing}")
            else:
                oks.append(f"快速入口/devstd 已接入：{rel}")
    # 默认开发模式与无参数总览（0.1.16）：用户无需记触发词/命令，devstd 无参数给总览
    default_route_markers = {
        "AGENTS.md": ["默认开发路由", "无需记触发词", "阶段完成主动给下一步", "纯闲聊", "devstd --help"],
        "QUICKSTART.md": ["不用背触发词或命令", "无参数总览", "devstd --help"],
        "README.md": ["3.9 默认开发模式与开箱入口", "devstd --help", "用户 PATH"],
    }
    for rel, markers in default_route_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少默认开发模式说明：{missing}")
            else:
                oks.append(f"默认开发模式已接入：{rel}")

    # 首轮硬约束与新旧项目路由（0.1.17）：任何开发任务先判级；新项目先建骨架；老项目 legacy 不降级
    first_reply_markers = {
        "AGENTS.md": [
            "## 首轮硬约束", "[route] L0/L1/L2", "新项目先建骨架",
            "老项目 / legacy 不降级", "不得跳过流程直接问",
        ],
        "templates/project/AGENTS.md": [
            "## 首轮硬约束", "[route] L0/L1/L2", "新项目先建骨架",
            "老项目 / legacy 不降级", "不得跳过流程直接问",
        ],
        "QUICKSTART.md": ["首轮硬约束", "[route]", "新项目先建骨架", "老项目 / legacy"],
        "README.md": ["3.10 首轮硬约束", "新项目先建骨架", "老项目 / legacy", "demo-app"],
        "skills/spec-change/SKILL.md": [
            "老项目 / legacy 不降级", "[route] L0/L1/L2", "要不要直接改 P0/P1",
        ],
    }
    for rel, markers in first_reply_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少首轮硬约束说明：{missing}")
            else:
                oks.append(f"首轮硬约束已接入：{rel}")

    # 安全审查与阻断分级（0.1.18）：security-audit 只读审计；仅现有红线/已配置门禁失败可直接阻断
    security_markers = {
        "AGENTS.md": [
            "安全审查 / 漏洞排查", "skills/security-audit/SKILL.md",
            "templates/audit/SECURITY-AUDIT.md", "P1/P2 默认", "确认前不改代码",
        ],
        "templates/project/AGENTS.md": [
            "安全审查 / 看看有没有漏洞", "security-audit", "SECURITY-AUDIT.md", "P1/P2",
        ],
        "QUICKSTART.md": ["安全审查 / 看看有没有漏洞", "security-audit", "SECURITY-AUDIT.md"],
        "README.md": ["3.11 安全审查", "security-audit", "SECURITY-AUDIT.md", "case-16"],
        "skills/release-audit/SKILL.md": ["security-audit", "SECURITY-AUDIT.md", "P1/P2 默认"],
        "skills/spec-change/SKILL.md": ["security-audit", "SECURITY-AUDIT.md", "P1/P2 默认"],
        "skills/security-audit/SKILL.md": [
            "[route]", "Blocking", "Advisory", "A–H", "确认前", "OWASP",
        ],
        "templates/audit/SECURITY-AUDIT.md": [
            "## 1. 范围与约束", "## 8. 结论与下一步", "Blocking", "Advisory", "待确认",
        ],
        "evals/cases/case-16-security-audit.md": ["看看有没有漏洞", "L2", "Blocking", "Advisory"],
    }
    for rel, markers in security_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少安全审查/阻断分级说明：{missing}")
            else:
                oks.append(f"安全审查已接入：{rel}")

    # 只读进化巡检（0.1.19）：devstd evolve 只读、Advisory、不阻断；0.1.20 支持不采纳/归档登记
    evolve_markers = {
        "scripts/evolve_check.py": [
            "只读", "Advisory", "blocking", "collect_evolution", "experience", "evals", "不采纳",
        ],
        "scripts/devstd.py": ["evolve", "evolve_check.py", "devstd evolve"],
        "AGENTS.md": ["devstd evolve", "只读进化巡检", "不参与 `verify`/`preflight`", "不采纳"],
        "QUICKSTART.md": ["devstd evolve", "Advisory", "不阻断", "不采纳"],
        "README.md": ["3.12 只读进化巡检", "devstd evolve", "Advisory", "不阻断", "不采纳"],
        "templates/project/AGENTS.md": ["devstd evolve", "Advisory"],
    }
    for rel, markers in evolve_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少只读进化巡检说明：{missing}")
            else:
                oks.append(f"进化巡检已接入：{rel}")

    # 时间窗自动判定与实时活性兜底（0.1.20）
    time_based_markers = {
        "skills/walkthrough-audit/SKILL.md": ["自动结束", "实时活性", "时间窗", "继续观看"],
        "templates/audit/UI-QUALITY-CHECKLIST.md": ["实时活性", "时间窗只作旁证", "用户确认继续", "不阻断"],
        "templates/audit/FUNCTIONAL-CHECKLIST.md": ["实时活性", "用户确认继续"],
        "evals/cases/case-17-time-based-auto-end.md": ["自动判结束", "实时活性", "用户确认继续"],
        "AGENTS.md": ["时间窗自动判定", "实时活性"],
        "QUICKSTART.md": ["时间窗自动判定", "实时活性"],
        "README.md": ["3.13 时间窗自动判定", "实时活性", "case-17"],
    }
    for rel, markers in time_based_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少时间窗自动判定/实时活性说明：{missing}")
            else:
                oks.append(f"时间窗自动判定已接入：{rel}")

    # 设计前置：方案/初版前先对标与体验建议（0.1.21）
    design_phase_markers = {
        "skills/product-brief/SKILL.md": [
            "设计前置", "请优化", "同类参考与体验对标", "GitHub 开源", "未执行/未核实",
        ],
        "skills/spec-change/SKILL.md": [
            "初版", "MVP", "原型", "设计前置", "请优化", "是否纳入本轮",
        ],
        "templates/brief/PRODUCT-BRIEF.md": [
            "同类参考与体验对标（设计前置）", "功能性与操作体验建议（设计前置）",
            "不要等初版", "GitHub 开源", "未执行/未核实",
        ],
        "templates/project/PROJECT.md": [
            "同类参考与体验对标（设计前置）", "GitHub 开源", "设计前置",
        ],
        "templates/ui/UI-SPEC.md": [
            "## 0. 设计前置", "同类界面与交互参考对标", "不要等初版", "未核实",
        ],
        "templates/change/SPEC.md": [
            "设计前置", "是否纳入本轮", "回流", "请优化",
        ],
        "templates/project/AGENTS.md": [
            "方案 / 设计 / 初版 / MVP / 原型", "不得先出初版", "同类参考与体验对标", "设计前置",
        ],
        "AGENTS.md": [
            "设计前置对标在初版前", "先出个方案 / 初版 / MVP / 原型", "不得先写初版", "请优化",
        ],
        "QUICKSTART.md": [
            "设计前置对标", "先出方案 / 初版 / MVP / 原型", "请优化", "GitHub 开源",
        ],
        "README.md": [
            "3.14 设计前置", "case-18", "同类参考与体验对标", "请优化",
        ],
        "evals/cases/case-18-design-phase-benchmark.md": [
            "先做出来看看", "请优化", "同类参考与体验对标", "失败条件",
        ],
    }
    for rel, markers in design_phase_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少设计前置/初版前对标说明：{missing}")
            else:
                oks.append(f"设计前置已接入：{rel}")
    preflight_path = ROOT / "scripts/preflight.py"
    if preflight_path.is_file():
        text = read(preflight_path)
        markers = ["SOURCE_HINTS", "is_included_decision", "substantive_section", "可核查来源", "是否纳入本轮", "未回流"]
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"scripts/preflight.py 缺少设计前置校验：{missing}")
        else:
            oks.append("preflight.py 已检查来源可核查/纳入结论/回流")

    # 阶段收尾自动 evolve --drafts 与待确认草案（0.1.22）
    stage_evolve_markers = {
        "scripts/evolve_check.py": [
            "--drafts", "write_drafts", "render_draft", "待确认（pending-review）",
            "不改规则/门禁/VERSION/业务代码", "experience/drafts/",
        ],
        "scripts/devstd.py": ["evolve --drafts"],
        "skills/checkpoint-retro/SKILL.md": [
            "阶段收尾自动进化巡检", "evolve_check.py --drafts", "experience\\drafts\\", "待确认草案",
        ],
        "AGENTS.md": [
            "阶段收尾自动进化巡检", "devstd evolve --drafts", "experience/drafts/",
            "不改规则/门禁/VERSION", "默认工作节奏",
        ],
        "templates/project/AGENTS.md": [
            "阶段收尾自动进化巡检", "evolve --drafts", "experience\\drafts\\", "不自动改标准",
        ],
        "QUICKSTART.md": [
            "阶段收尾自动巡检", "devstd evolve --drafts", "experience/drafts/", "只读",
        ],
        "README.md": [
            "3.15 阶段收尾", "case-19", "58 项", "experience/drafts/",
        ],
        "evals/cases/case-19-stage-end-evolve-drafts.md": [
            "阶段收尾", "devstd evolve --drafts", "待确认草案", "失败条件",
        ],
    }
    for rel, markers in stage_evolve_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少阶段收尾自动 evolve --drafts 说明：{missing}")
            else:
                oks.append(f"阶段收尾自动进化巡检已接入：{rel}")

    # 界面自适应硬约束：UI-SPEC 第 3 节静态门禁与多视口测试模板（0.1.23）
    ui_adaptive_markers = {
        "scripts/doc_check.py": [
            "UI_SPEC_FILE", "UI_TARGET_KEYWORDS", "check_ui_spec", "_extract_ui_adaptive_section",
            "布局与自适应矩阵", "覆盖端", "缺少必需文件：UI-SPEC.md",
        ],
        "templates/ui/UI-SPEC.md": [
            "{{TARGET_PLATFORMS}}", "## 3. 布局与自适应矩阵", "硬约束（0.1.23+）",
            "Web / H5", "ADAPTIVE-TEST-PLAN.md",
        ],
        "templates/ui/ADAPTIVE-TEST-PLAN.md": [
            "多视口自适应测试模板", "360dp", "1.3×", "200%", "过扫描",
            "100%/125%/150% DPI", "safe-area-inset", "未执行",
        ],
        "profiles/wechat-miniapp/PROFILE.md": ["多视口自适应测试模板", "ADAPTIVE-TEST-PLAN.md"],
        "profiles/electron-next/PROFILE.md": ["多视口自适应测试模板", "ADAPTIVE-TEST-PLAN.md"],
        "profiles/android-tv/PROFILE.md": ["多视口自适应测试模板", "ADAPTIVE-TEST-PLAN.md"],
        "templates/audit/UI-QUALITY-CHECKLIST.md": ["UI-SPEC.md` 第 3 节", "ADAPTIVE-TEST-PLAN.md", "0.1.23+"],
        "skills/walkthrough-audit/SKILL.md": ["UI-SPEC.md` 第 3 节", "ADAPTIVE-TEST-PLAN.md"],
        "skills/spec-change/SKILL.md": ["UI-SPEC.md` 第 3 节", "ADAPTIVE-TEST-PLAN.md", "doc_check.py"],
        "AGENTS.md": ["界面设计/优化先过自适应硬约束", "0.1.23+", "ADAPTIVE-TEST-PLAN.md", "doc_check.py"],
        "templates/project/AGENTS.md": ["界面设计/优化先过自适应硬约束", "ADAPTIVE-TEST-PLAN.md", "doc_check.py"],
        "QUICKSTART.md": ["界面自适应硬约束（0.1.23+）", "UI-SPEC.md` 第 3 节", "ADAPTIVE-TEST-PLAN.md"],
        "README.md": ["3.16 界面自适应硬约束", "case-20", "ADAPTIVE-TEST-PLAN.md", "66 项"],
        "evals/cases/case-20-ui-adaptive-gate.md": [
            "UI-SPEC.md", "布局与自适应矩阵", "360dp", "覆盖端", "失败条件",
        ],
    }
    for rel, markers in ui_adaptive_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少界面自适应硬约束/多视口模板说明：{missing}")
            else:
                oks.append(f"界面自适应硬约束已接入：{rel}")

    # 信息层级与去重：UI-SPEC §2.1、检查清单 A2、走查第六类必查（0.1.24，不新增自动门禁）
    info_dedup_markers = {
        "templates/audit/UI-QUALITY-CHECKLIST.md": [
            "A2. 信息层级与去重", "权威展示位", "至多 1–2 个次要元素", "统计口径唯一", "0.1.24+",
        ],
        "skills/walkthrough-audit/SKILL.md": [
            "信息层级与去重", "0.1.24+", "UI-SPEC.md` §2.1", "A2 节", "七类检查项",
        ],
        "templates/ui/UI-SPEC.md": [
            "## 2.1 信息层级与去重规则", "核心信息唯一展示位", "0.1.24+",
        ],
        "AGENTS.md": [
            "界面设计/优化先过信息层级与去重", "0.1.24+", "UI-SPEC.md` §2.1", "A2 节",
        ],
        "templates/project/AGENTS.md": [
            "界面设计/优化先过信息层级与去重", "UI-SPEC.md` §2.1", "A2 节",
        ],
        "QUICKSTART.md": [
            "信息层级与去重（0.1.24+）", "UI-SPEC.md` §2.1", "A2 节",
        ],
        "README.md": [
            "3.17 信息层级与去重", "case-21", "66 项", "信息层级与去重",
        ],
        "evals/cases/case-21-info-hierarchy-dedup.md": [
            "信息层级与去重", "UI-SPEC.md` §2.1", "A2 节", "P1", "P2", "不新增自动阻断门禁", "失败条件",
        ],
    }
    for rel, markers in info_dedup_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少信息层级与去重说明：{missing}")
            else:
                oks.append(f"信息层级与去重已接入：{rel}")

    # 信息去重联动防界面穿透回归（0.1.25，不新增自动门禁）
    info_dedup_penetration_markers = {
        "templates/audit/UI-QUALITY-CHECKLIST.md": [
            "0.1.25+", "防界面穿透回归", "D 节", "不能默认", "未涉及须写明依据",
        ],
        "skills/walkthrough-audit/SKILL.md": [
            "防界面穿透回归（0.1.25+）", "D 节", "不能只查 A2", "未涉及须写明依据",
        ],
        "templates/ui/UI-SPEC.md": [
            "去重/层级调整的影响面与防界面穿透回归", "0.1.25+", "D 节", "不涉及 + 依据",
        ],
        "AGENTS.md": [
            "0.1.25+ 补防穿透回归", "防界面穿透", "不能默认", "未涉及写依据",
        ],
        "templates/project/AGENTS.md": [
            "防界面穿透", "D 节", "不能默认", "未涉及写依据",
        ],
        "QUICKSTART.md": [
            "0.1.25+ 补防穿透回归", "防界面穿透", "不能默认", "未涉及写依据",
        ],
        "README.md": [
            "3.18 信息去重联动防界面穿透回归", "case-22", "66 项", "防界面穿透回归",
        ],
        "evals/cases/case-22-info-dedup-penetration-regression.md": [
            "防界面穿透回归", "D 节", "吸底栏", "未涉及", "不能默认", "不新增自动阻断门禁", "失败条件",
        ],
    }
    for rel, markers in info_dedup_penetration_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少信息去重联动防穿透回归说明：{missing}")
            else:
                oks.append(f"信息去重防穿透回归已接入：{rel}")

    # 术语与行为一致性：UI-SPEC §2.2、检查清单 A3、走查第七类必查（0.1.26，不新增自动门禁）
    term_behavior_markers = {
        "templates/audit/UI-QUALITY-CHECKLIST.md": [
            "A3. 术语与行为一致性", "0.1.26+", "权威名称", "真实字段、动作与结果",
            "不为了名字新增数据模型", "高频主路径", "局部旧文案漂移",
        ],
        "skills/walkthrough-audit/SKILL.md": [
            "术语与行为一致性", "0.1.26+", "用户可见术语", "真实行为", "逐入口", "七类检查项",
        ],
        "templates/ui/UI-SPEC.md": [
            "## 2.2 用户可见术语表", "权威名称", "禁止使用的同义词/旧称", "0.1.26+",
        ],
        "AGENTS.md": [
            "命名与行为一致（0.1.26+）", "UI-SPEC.md` §2.2", "用户可见术语", "不为了名字新增数据模型", "不新增自动阻断门禁",
        ],
        "templates/project/AGENTS.md": [
            "命名与行为一致", "UI-SPEC.md` §2.2", "用户可见术语", "不为了名字新增数据模型",
        ],
        "QUICKSTART.md": [
            "术语与行为一致性（0.1.26+）", "UI-SPEC.md` §2.2", "真实行为",
        ],
        "README.md": [
            "3.19 术语与行为一致性", "case-23", "66 项", "用户可见术语表",
        ],
        "evals/cases/case-23-term-behavior-consistency.md": [
            "术语与行为一致性", "UI-SPEC.md` §2.2", "A3 节", "P1", "P2", "不新增自动阻断门禁", "失败条件",
        ],
    }
    for rel, markers in term_behavior_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少术语与行为一致性说明：{missing}")
            else:
                oks.append(f"术语与行为一致性已接入：{rel}")

    # 变更影响面判断：SPEC §5.1、A5、UI-SPEC §7、走查与 preflight（0.1.27，不新增独立自动阻断门禁）
    impact_analysis_markers = {
        "templates/change/SPEC.md": [
            "### 5.1 影响面判断（0.1.27+）", "已有功能 / 主路径",
            "页面 / 入口 / 导航 / 共享组件", "数据 / 接口 / 同步 / 权限 / 发布链路",
            "其他端 / 兼容 / 回滚", "旧功能 / 旧场景回归清单", "不涉及",
        ],
        "templates/audit/FUNCTIONAL-CHECKLIST.md": [
            "A5 **基线与影响面（0.1.27+）**", "SPEC.md` §5.1", "旧功能回归清单", "不涉及写依据",
        ],
        "templates/ui/UI-SPEC.md": [
            "## 7. 变更记录", "0.1.27+", "SPEC.md` §5.1",
            "影响页面 / 入口 / 共享组件", "不涉及写依据",
        ],
        "templates/audit/UI-QUALITY-CHECKLIST.md": [
            "0.1.27+", "SPEC.md` §5.1", "UI-SPEC.md` §7", "不涉及写依据",
        ],
        "skills/spec-change/SKILL.md": [
            "影响面判断（0.1.27+", "已有功能/主路径", "页面/入口/导航/共享组件",
            "旧功能回归清单", "不能留空",
        ],
        "skills/walkthrough-audit/SKILL.md": [
            "影响面判断（0.1.27+）", "SPEC.md` §5.1", "UI-SPEC.md` §7",
            "已有功能/主路径", "不涉及写依据",
        ],
        "AGENTS.md": [
            "改动前先判断影响面（0.1.27+）", "SPEC.md` §5.1", "旧场景回归清单",
            "不能留空", "旧 SPEC",
        ],
        "templates/project/AGENTS.md": [
            "改动前先判断影响面（0.1.27+）", "§5.1", "旧功能回归清单", "不涉及写依据",
        ],
        "QUICKSTART.md": [
            "变更影响面判断（0.1.27+）", "SPEC.md` §5.1", "旧功能回归清单", "不能留空",
        ],
        "README.md": [
            "3.20 变更影响面判断", "case-24", "66 项", "影响面判断",
        ],
        "evals/cases/case-24-change-impact-analysis.md": [
            "变更影响面判断", "SPEC.md` §5.1", "UI-SPEC.md` §7",
            "FUNCTIONAL-CHECKLIST.md` A5", "不涉及", "不新增独立自动阻断门禁", "失败条件",
        ],
    }
    for rel, markers in impact_analysis_markers.items():
        p = ROOT / rel
        if p.is_file():
            text = read(p)
            missing = [m for m in markers if m not in text]
            if missing:
                errors.append(f"{rel} 缺少变更影响面判断说明：{missing}")
            else:
                oks.append(f"变更影响面判断已接入：{rel}")

    if tests_file.is_file():
        text = read(tests_file)
        devstd_tests = [
            "DevStdCliTests",
            "test_status_json_for_project_and_standard_version",
            "test_check_skips_preflight_when_not_enabled_and_no_target",
            "test_check_all_aggregates_and_reports_failures",
            "test_sync_version_dry_run_then_write_updates_only_version_declarations",
            "test_sync_version_all_writes_multiple_projects_via_mock_discovery",
            "test_init_defaults_name_to_target_dir_and_forwards_profile",
            "test_no_args_shows_overview_with_next_while_help_shows_usage",
            "test_project_agents_template_contains_first_reply_and_new_old_project_gates",
            "test_security_audit_skill_and_template_enforce_advisory_and_readonly_boundaries",
            "test_evolve_check_readonly_reports_candidates_and_devstd_forwards",
            "test_time_based_auto_end_checklist_and_case17_markers",
            "test_design_phase_frontload_templates_skills_and_case18_markers",
            "test_preflight_requires_verifiable_source_decision_and_flowback",
            "test_evolve_drafts_pending_only_idempotent_and_cli",
            "test_stage_end_auto_evolve_drafts_markers_and_case19",
            "test_doc_check_ui_spec_section3_gate_and_legacy_compat",
            "test_ui_adaptive_template_profiles_and_case20_markers",
            "test_init_project_ui_spec_requires_platforms_and_doc_check_blocks_until_filled",
            "test_info_hierarchy_dedup_checklist_skill_uispec_and_case21_markers",
            "test_info_dedup_penetration_regression_markers",
            "test_term_behavior_consistency_markers",
            "test_preflight_requires_impact_analysis_not_empty_and_allows_legacy_missing",
            "test_change_impact_analysis_markers",
        ]
        missing = [m for m in devstd_tests if m not in text]
        if missing:
            errors.append(f"tests/test_scripts.py 缺少 devstd 回归测试：{missing}")
        else:
            oks.append("tests/test_scripts.py 已包含 devstd 回归测试")

    # 核心文档与技能中不应存在未替换占位符（templates 除外）
    scan_paths = [ROOT / "AGENTS.md", ROOT / "CONSTITUTION.md", ROOT / "README.md", ROOT / "QUICKSTART.md"]
    scan_paths += list((ROOT / "skills").rglob("*.md"))
    scan_paths += [ROOT / "radar/sources/sources.json", ROOT / "radar/README.md"]
    for path in scan_paths:
        if path.is_file():
            found = PLACEHOLDER_RE.findall(read(path))
            if found:
                errors.append(f"{path.relative_to(ROOT)} 存在未替换占位符：{sorted(set(found))}")

    for msg in oks:
        print(f"[OK] {msg}")
    for msg in errors:
        print(f"[FAIL] {msg}")
    print(f"结果：{len(errors)} 个错误；标准版本 {version or '未知'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())