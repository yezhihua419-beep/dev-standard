#!/usr/bin/env python3
"""dev-standard 脚本单元测试（0.1.10 测试标准）。

运行：
    python -m unittest tests.test_scripts -v
    python tests/test_scripts.py
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import adopt_project  # noqa: E402
import artifact_audit  # noqa: E402
import backup_project  # noqa: E402
import coverage_check  # noqa: E402
import devstd  # noqa: E402
import doc_check  # noqa: E402
import evolve_check  # noqa: E402
import feature_radar  # noqa: E402
import init_project  # noqa: E402
import loop_guard  # noqa: E402
import preflight  # noqa: E402
import verify  # noqa: E402

VERSION = (ROOT / "VERSION").read_text(encoding="utf-8-sig").strip()
PY = f'"{sys.executable}"'


def make_project(root: Path, checks=None, release_commands=None) -> Path:
    project = root / "proj"
    project.mkdir(parents=True, exist_ok=True)
    (project / "AGENTS.md").write_text(
        "# fixture\n\nstandard_version: " + VERSION + "\n", encoding="utf-8", newline="\n"
    )
    (project / "README.md").write_text("# fixture\n", encoding="utf-8", newline="\n")
    config = {
        "standard_version": VERSION,
        "standard_path": str(ROOT),
        "profile": "none",
        "doc_check": {
            "mode": "legacy",
            "required_files": ["AGENTS.md"],
            "required_dirs": [],
            "scan_roots": ["AGENTS.md", ".devstandard.json"],
        },
        "checks": checks or [],
        "release_commands": release_commands or [],
    }
    (project / ".devstandard.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return project


def run_verify(argv: list[str]) -> int:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return verify.main(argv)


def run_adopt(argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = adopt_project.main(argv)
    return code, buf.getvalue()


def pass_cmd(name: str, cmd_type: str = "unit", required_for: str = "change", timeout: int = 30) -> dict:
    return {
        "name": name,
        "command": f'{PY} -c "print(1)"',
        "timeout_sec": timeout,
        "type": cmd_type,
        "required_for": required_for,
    }


def run_capture(func, argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = func(argv)
    return code, buf.getvalue()


FILLED_SPEC = """# SPEC — fixture-change

- 状态：{status}（用户 2026-12-29 确认）
- 日期：2026-12-29
- 关联：fixture 测试
- profile：wechat-miniapp

## 1. 背景与证据

用户需要批量删除。

## 2. 前置调研与集体讨论（P 节）

### 2.1 同类项目调研

| 名称 / 类型 | 来源链接或可核查来源 | 检索日期 / 版本 | 功能做法 | 操作体验做法 | 可借鉴 / 不采用及原因 |
|---|---|---|---|---|---|
| DemoApp（GitHub 开源） | https://example.com/demo | 2026-12-29 | 批量删除 | 多选后确认 | 借鉴：多选；不采用：云同步 |

- 未核实 / 未执行项及原因：未安装实测

### 2.2 集体讨论

| 视角 | 关注点与意见 |
|---|---|
| 产品 / 功能 | 增加批量删除 |
| 架构 / 数据 | 复用现有 store |
| 体验 / 操作 | 长按进入多选 |
| QA / 发布 | 补单测与 smoke |

- 共识：做最小改动

### 2.3 功能性与操作体验优化建议

| 类别（功能性 / 操作体验） | 建议 | 理由 / 证据 | 优先级 P0/P1/P2 | 可观察验收标准 | 是否纳入本轮 |
|---|---|---|---|---|---|
| 功能性 | 批量删除 | 用户需求 | P0 | 删除后列表更新 | 是 |
| 操作体验 | 长按多选 | 竞品做法 | P1 | 显示已选数量 | 是 |

## 3. 目标与非目标

目标：支持批量删除。非目标：不做回收站。

## 4. 用户故事与可观察验收标准

用户可多选并删除。

## 5. 方案

复用现有 store。

### 5.1 影响面判断（0.1.27+）

| 维度 | 是否受影响 | 受影响对象 / “不涉及”依据 | 旧功能回归项 / 验证方式 |
|---|---|---|---|
| 已有功能 / 主路径 | 是 | 列表页批量删除入口与现有单条删除共存 | 回归多选、取消、删除后刷新 |
| 页面 / 入口 / 导航 / 共享组件 | 否 | 只改列表页操作条，不改导航与共享组件 | 不涉及（已核对入口与共享组件） |
| 数据 / 接口 / 同步 / 权限 / 发布链路 | 否 | 复用现有 store 与权限，不改接口与发布链路 | 不涉及（复用现有 store） |
| 其他端 / 兼容 / 回滚 | 否 | 仅当前目标端，无旧数据迁移，提交可回滚 | 回滚提交 |

- 旧功能 / 旧场景回归清单（至少列受影响主路径；不涉及写“不涉及 + 依据”）：
  - [ ] 列表多选、取消与删除后刷新

## 6. 风险与回滚

可回滚提交。

## 7. 验证计划

单测 + smoke。

## 8. 任务拆分

实现、验证。
"""


FILLED_SCENARIO = """# 场景扩展检查表 — fixture

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 项目 / 版本 / commit | fixture |
| 本次处理档位 | C 新功能 |

## 2. 场景定义

批量删除。

## 3. 目标匹配判断

- 结论：主线场景

## 4. 证据与调研

| 证据类型 | 内容 / 来源（链接或可核查位置） | 日期 / 版本 | 可信度 / 未核实项 |
|---|---|---|---|
| 真实用户/使用证据 | 用户明确提出需要批量删除 | 2026-12-29 | 需求输入 |
| 竞品 / GitHub 开源做法 | DemoApp 公开页面 | 2026-12-29 | 公开页面 |

- 未执行/未核实项及原因：无

## 5. 现有能力盘点与缺口清单

暂无批量删除。

## 6. 档位判断与决策

| 问题 | 结论 |
|---|---|
| 判档 | C 档 |
| 本轮决策 | 拆一条 SPEC |

## 7. 非目标与冻结项

不做云同步。

## 8. 影响面评估

影响列表页。

## 9. 验收与测试计划

单测覆盖。

## 10. 文档与决策更新

更新 SPEC。

## 11. 结论与确认门

- 结论摘要：与最终目标一致，拆一条 SPEC。
- 是否改代码：是（用户确认 SPEC 后实施）
- 本轮实际执行动作与未执行项（如实记录）：
  - 已执行：完成场景检查表
  - 未执行：未改业务代码
- 下一步：等用户确认
"""


def write_fixture_spec(project: Path, status: str = "approved") -> Path:
    spec = project / "specs" / "20261229-fixture" / "SPEC.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text(FILLED_SPEC.format(status=status), encoding="utf-8", newline="\n")
    return spec


def write_fixture_scenario(project: Path) -> Path:
    scenario = project / "specs" / "20261229-fixture" / "SCENARIO-EXPANSION.md"
    scenario.parent.mkdir(parents=True, exist_ok=True)
    scenario.write_text(FILLED_SCENARIO, encoding="utf-8", newline="\n")
    return scenario


class VerifyGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="devstandard-verify-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_checks_run_fails_without_allow_empty(self):
        project = make_project(self.root)
        self.assertEqual(run_verify(["--project", str(project), "--run"]), 1)
        report = self.root / "empty.json"
        self.assertEqual(
            run_verify(["--project", str(project), "--run", "--allow-empty", "--json-report", str(report)]),
            0,
        )
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["mode"], "run")
        self.assertEqual(data["summary"]["selected"], 0)
        self.assertTrue(any("--allow-empty" in n for n in data["notes"]))

    def test_pass_fail_timeout_and_json_report_fields(self):
        checks = [
            pass_cmd("ok"),
            {"name": "bad", "command": f'{PY} -c "import sys; sys.exit(3)"', "timeout_sec": 30, "type": "unit", "required_for": "change"},
            {"name": "slow", "command": f'{PY} -c "import time; time.sleep(10)"', "timeout_sec": 1, "type": "smoke", "required_for": "change"},
        ]
        project = make_project(self.root, checks=checks)
        report = self.root / "report.json"
        code = run_verify(["--project", str(project), "--run", "--json-report", str(report)])
        self.assertEqual(code, 1)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["tool"], "dev-standard/verify.py")
        self.assertEqual(data["standard_version"], VERSION)
        self.assertEqual(data["summary"]["passed"], 1)
        self.assertEqual(data["summary"]["failed"], 1)
        self.assertEqual(data["summary"]["timeout"], 1)
        self.assertEqual(data["summary"]["exit_code"], 1)
        states = {c["name"]: c["status"] for c in data["commands"]}
        self.assertEqual(states, {"ok": "pass", "bad": "fail", "slow": "timeout"})
        for key in ["started_at", "finished_at", "elapsed_sec", "selected", "commands", "static", "notes"]:
            self.assertIn(key, data)

    def test_gate_change_excludes_release_only_and_gate_release_includes_all(self):
        checks = [
            pass_cmd("unit-change", "unit", "change"),
            pass_cmd("unit-release", "unit", "release"),
        ]
        release = [pass_cmd("e2e-release", "e2e", "release")]
        project = make_project(self.root, checks=checks, release_commands=release)

        change_report = self.root / "change.json"
        self.assertEqual(
            run_verify(["--project", str(project), "--gate", "change", "--json-report", str(change_report)]),
            0,
        )
        change = json.loads(change_report.read_text(encoding="utf-8"))
        self.assertEqual([c["name"] for c in change["selected"]], ["unit-change"])
        self.assertEqual(change["gate"], "change")

        release_report = self.root / "release.json"
        self.assertEqual(
            run_verify(["--project", str(project), "--gate", "release", "--json-report", str(release_report)]),
            0,
        )
        rel = json.loads(release_report.read_text(encoding="utf-8"))
        names = [c["name"] for c in rel["selected"]]
        self.assertEqual(names, ["unit-change", "unit-release", "e2e-release"])
        self.assertEqual(rel["gate"], "release")
        self.assertEqual(rel["summary"]["passed"], 3)

    def test_gate_requires_test_type_unless_allow_no_test(self):
        checks = [pass_cmd("lint-only", "lint", "change")]
        project = make_project(self.root, checks=checks)
        self.assertEqual(run_verify(["--project", str(project), "--gate", "change"]), 1)

        report = self.root / "exempt.json"
        code = run_verify([
            "--project", str(project), "--gate", "change",
            "--allow-no-test", "--json-report", str(report),
        ])
        self.assertEqual(code, 0)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertTrue(data["allow_no_test"])
        self.assertEqual(data["summary"]["passed"], 1)
        self.assertTrue(any("allow-no-test" in w for w in data["static"]["warnings"]))
        self.assertTrue(any("allow-no-test" in n for n in data["notes"]))

    def test_only_and_skip_filter_selected_commands(self):
        checks = [pass_cmd("a"), pass_cmd("b")]
        project = make_project(self.root, checks=checks)
        only_report = self.root / "only.json"
        self.assertEqual(
            run_verify(["--project", str(project), "--gate", "change", "--only", "a", "--json-report", str(only_report)]),
            0,
        )
        self.assertEqual([c["name"] for c in json.loads(only_report.read_text(encoding="utf-8"))["selected"]], ["a"])

        skip_report = self.root / "skip.json"
        self.assertEqual(
            run_verify(["--project", str(project), "--gate", "change", "--skip", "b", "--json-report", str(skip_report)]),
            0,
        )
        self.assertEqual([c["name"] for c in json.loads(skip_report.read_text(encoding="utf-8"))["selected"]], ["a"])

    def test_release_commands_reject_required_for_change(self):
        project = make_project(self.root, checks=[pass_cmd("u")], release_commands=[pass_cmd("rel", "e2e", "change")])
        report = self.root / "invalid.json"
        code = run_verify(["--project", str(project), "--json-report", str(report)])
        self.assertEqual(code, 1)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertTrue(any("required_for 只能是 release" in e for e in data["static"]["errors"]))

    def test_missing_test_type_adds_static_warning_in_static_mode(self):
        checks = [pass_cmd("build-only", "build", "change")]
        project = make_project(self.root, checks=checks)
        report = self.root / "static.json"
        self.assertEqual(run_verify(["--project", str(project), "--json-report", str(report)]), 0)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["mode"], "static")
        self.assertTrue(any("没有测试类命令" in w for w in data["static"]["warnings"]))


class AdoptAndBackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="devstandard-scripts-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _make_existing(self, samples: dict[str, object]) -> Path:
        project = self.root / "existing"
        project.mkdir(parents=True, exist_ok=True)
        (project / "README.md").write_text("# existing\n", encoding="utf-8", newline="\n")
        (project / "package.json").write_text(
            json.dumps({"name": "existing", "scripts": samples}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        return project

    def test_adopt_detects_test_and_smoke_scripts_with_types(self):
        project = self._make_existing({
            "type-check": "vue-tsc --noEmit",
            "test:unit": "vitest run",
            "smoke:all": "node scripts/smoke.js",
            "build:mp-weixin": "uni build",
        })
        checks, releases, notes = adopt_project.detect_commands(project, "wechat-miniapp")
        by_name = {c["name"]: c for c in checks}
        self.assertIn("typecheck", by_name)
        self.assertEqual(by_name["typecheck"]["command"], "npm run type-check")
        self.assertEqual(by_name["typecheck"]["type"], "typecheck")
        self.assertEqual(by_name["typecheck"]["required_for"], "change")
        self.assertIn("unit-test", by_name)
        self.assertEqual(by_name["unit-test"]["command"], "npm run test:unit")
        self.assertEqual(by_name["unit-test"]["type"], "unit")
        self.assertIn("smoke-test", by_name)
        self.assertEqual(by_name["smoke-test"]["command"], "npm run smoke:all")
        self.assertEqual(by_name["smoke-test"]["type"], "smoke")
        self.assertIn("build-weixin", by_name)
        self.assertEqual(by_name["build-weixin"]["type"], "build")
        self.assertTrue(releases == [] or all(r.get("required_for") == "release" for r in releases))
        self.assertTrue(all("type" in c and "required_for" in c for c in checks + releases))
        self.assertIsInstance(notes, list)

    def test_adopt_electron_maps_npm_test_and_skips_missing_scripts(self):
        project = self._make_existing({"test": "node --test", "lint": "eslint ."})
        checks, releases, notes = adopt_project.detect_commands(project, "electron-next")
        by_name = {c["name"]: c for c in checks}
        self.assertEqual(by_name["unit-test"]["command"], "npm test")
        self.assertEqual(by_name["unit-test"]["type"], "unit")
        self.assertEqual(by_name["lint"]["type"], "lint")
        self.assertNotIn("typecheck", by_name)
        self.assertNotIn("build", by_name)
        self.assertEqual(releases, [])

    def test_adopt_write_then_repeat_is_idempotent(self):
        project = self._make_existing({
            "type-check": "vue-tsc --noEmit",
            "smoke:all": "node scripts/smoke.js",
            "build:mp-weixin": "uni build",
        })
        backup_root = self.root / "backups"
        code, out = run_adopt([
            "--project", str(project), "--profile", "wechat-miniapp",
            "--write", "--backup-root", str(backup_root),
        ])
        self.assertEqual(code, 0, out)
        config = json.loads((project / ".devstandard.json").read_text(encoding="utf-8"))
        self.assertEqual(config["standard_version"], VERSION)
        names = {c["name"]: c for c in config["checks"]}
        self.assertEqual(names["typecheck"]["command"], "npm run type-check")
        self.assertEqual(names["smoke-test"]["type"], "smoke")
        self.assertTrue(all("type" in c and "required_for" in c for c in config["checks"] + config["release_commands"]))
        agents = (project / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(agents.count("<!-- dev-standard:begin -->"), 1)
        self.assertIn("test-standard", agents)
        self.assertIn("--gate change", agents)
        backups_before = [p for p in backup_root.rglob("*") if p.is_dir() and (p / "backup-manifest.json").exists()]

        code2, out2 = run_adopt([
            "--project", str(project), "--profile", "wechat-miniapp",
            "--write", "--backup-root", str(backup_root),
        ])
        self.assertEqual(code2, 0, out2)
        self.assertIn("无需重复接入", out2)
        backups_after = [p for p in backup_root.rglob("*") if p.is_dir() and (p / "backup-manifest.json").exists()]
        self.assertEqual(len(backups_before), len(backups_after))
        self.assertEqual((project / "AGENTS.md").read_text(encoding="utf-8").count("<!-- dev-standard:begin -->"), 1)

    def test_backup_creates_zip_manifest_restore_and_rejects_inside_project(self):
        project = self.root / "plain"
        project.mkdir()
        (project / "README.md").write_text("# plain\n", encoding="utf-8", newline="\n")
        (project / "data.txt").write_text("hello\n", encoding="utf-8", newline="\n")

        backup_root = self.root / "outside-backups"
        manifest = backup_project.backup_project(project, backup_root)
        backup_dir = Path(manifest["backup_dir"])
        self.assertTrue((backup_dir / "working-tree.zip").is_file())
        self.assertTrue((backup_dir / "backup-manifest.json").is_file())
        self.assertTrue((backup_dir / "RESTORE.md").is_file())
        saved_manifest = json.loads((backup_dir / "backup-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(Path(saved_manifest["backup_dir"]), backup_dir)

        inner_root = project / "inner-backup"
        with self.assertRaises(backup_project.BackupError):
            backup_project.backup_project(project, inner_root)
        self.assertFalse(inner_root.exists())


class BackupFailureInjectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="devstandard-backup-failure-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _make_existing_project(self) -> Path:
        project = self.root / "existing"
        project.mkdir(parents=True, exist_ok=True)
        (project / "README.md").write_text("# existing\n", encoding="utf-8", newline="\n")
        return project

    def _make_git_project(self) -> Path:
        project = self.root / "git-project"
        project.mkdir()
        (project / "README.md").write_text("# git\n", encoding="utf-8", newline="\n")
        for args in (["init"], ["config", "user.email", "test@example.com"], ["config", "user.name", "Tester"], ["add", "README.md"], ["commit", "-m", "init"]):
            proc = subprocess.run(["git", *args], cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        return project

    def test_zip_failure_cleans_partial_backup_dir(self):
        project = self._make_existing_project()
        backup_root = self.root / "backups"
        with mock.patch.object(backup_project, "_make_working_zip", side_effect=backup_project.BackupError("模拟压缩中断")):
            with self.assertRaises(backup_project.BackupError):
                backup_project.backup_project(project, backup_root)
        self.assertEqual(list(backup_root.glob("**/working-tree.zip")), [])
        self.assertEqual(list(backup_root.glob("**/backup-manifest.json")), [])
        self.assertEqual(list(backup_root.glob("**/RESTORE.md")), [])

    def test_git_bundle_failure_cleans_partial_backup_dir_and_created_tag(self):
        project = self._make_git_project()
        subprocess.run(["git", "tag", "keep-me"], cwd=project, check=True, capture_output=True)
        backup_root = self.root / "backups"
        real_run_git = backup_project._run_git

        def fail_bundle(proj, args, check=False):
            if args[:2] == ["bundle", "create"]:
                return subprocess.CompletedProcess(args, 1, "", "模拟 bundle 创建失败")
            return real_run_git(proj, args, check)

        with mock.patch.object(backup_project, "_run_git", side_effect=fail_bundle):
            with self.assertRaises(backup_project.BackupError) as ctx:
                backup_project.backup_project(project, backup_root)
        self.assertIn("生成 Git bundle 失败", str(ctx.exception))
        self.assertEqual(list(backup_root.glob("**/working-tree.zip")), [])
        self.assertEqual(list(backup_root.glob("**/backup-manifest.json")), [])
        self.assertEqual(list(backup_root.glob("**/RESTORE.md")), [])
        tags = subprocess.run(
            ["git", "tag", "-l"], cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace"
        ).stdout.strip().splitlines()
        self.assertEqual(tags, ["keep-me"])

    def test_git_diff_failure_cleans_created_tag_after_bundle(self):
        project = self._make_git_project()
        backup_root = self.root / "backups"
        real_run_git = backup_project._run_git

        def fail_diff(proj, args, check=False):
            if args[:1] == ["diff"]:
                return subprocess.CompletedProcess(args, 1, "", "模拟补丁生成失败")
            return real_run_git(proj, args, check)

        with mock.patch.object(backup_project, "_run_git", side_effect=fail_diff):
            with self.assertRaises(backup_project.BackupError) as ctx:
                backup_project.backup_project(project, backup_root)
        self.assertIn("生成未提交补丁失败", str(ctx.exception))
        tags = subprocess.run(
            ["git", "tag", "-l"], cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace"
        ).stdout.strip()
        self.assertEqual(tags, "")
        self.assertEqual(list(backup_root.glob("**/backup-manifest.json")), [])
        self.assertEqual(list(backup_root.glob("**/RESTORE.md")), [])

    def test_git_backup_success_keeps_tag_and_verified_bundle(self):
        project = self._make_git_project()
        backup_root = self.root / "backups"
        manifest = backup_project.backup_project(project, backup_root)
        self.assertTrue(manifest.get("is_git"))
        self.assertTrue((manifest.get("bundle") or {}).get("verified"))
        tag = (manifest.get("git") or {}).get("backup_tag")
        self.assertTrue(tag and tag.startswith("backup/pre-standard-"))
        tags = subprocess.run(
            ["git", "tag", "-l"], cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace"
        ).stdout.strip().splitlines()
        self.assertIn(tag, tags)
        backup_dir = Path(manifest["backup_dir"])
        self.assertTrue((backup_dir / "repo.bundle").is_file())
        self.assertTrue((backup_dir / "backup-manifest.json").is_file())

    def test_adopt_backup_error_aborts_without_partial_writes(self):
        project = self._make_existing_project()
        backup_root = self.root / "backups"
        with mock.patch.object(backup_project, "backup_project", side_effect=backup_project.BackupError("模拟备份失败")):
            code, out = run_adopt([
                "--project", str(project), "--profile", "none",
                "--write", "--backup-root", str(backup_root),
            ])
        self.assertEqual(code, 1, out)
        self.assertIn("改前备份失败", out)
        self.assertIn("[FAIL]", out)
        self.assertIn("[NEXT]", out)
        self.assertIn("请先修复备份问题", out)
        self.assertFalse((project / ".devstandard.json").exists())
        self.assertFalse((project / "AGENTS.md").exists())
        self.assertFalse(backup_root.exists())

    def test_adopt_rejects_backup_root_inside_project_without_writes(self):
        project = self._make_existing_project()
        inner_root = project / "inner-backup"
        code, out = run_adopt([
            "--project", str(project), "--profile", "none",
            "--write", "--backup-root", str(inner_root),
        ])
        self.assertEqual(code, 1, out)
        self.assertIn("改前备份失败", out)
        self.assertIn("不能位于项目内部", out)
        self.assertIn("[NEXT]", out)
        self.assertFalse((project / ".devstandard.json").exists())
        self.assertFalse((project / "AGENTS.md").exists())
        self.assertFalse(inner_root.exists())

    def test_backup_unwritable_root_wraps_file_exists_error(self):
        project = self._make_existing_project()
        not_a_dir = self.root / "backup-root-file"
        not_a_dir.write_text("occupied\n", encoding="utf-8", newline="\n")
        with self.assertRaises(backup_project.BackupError) as ctx:
            backup_project.backup_project(project, not_a_dir)
        self.assertIn("无法创建备份根目录", str(ctx.exception))
        self.assertEqual(not_a_dir.read_text(encoding="utf-8"), "occupied\n")

    def test_backup_root_mkdir_oserror_wraps_as_backup_error(self):
        project = self._make_existing_project()
        backup_root = self.root / "backups"
        with mock.patch.object(Path, "mkdir", side_effect=PermissionError("模拟权限拒绝")):
            with self.assertRaises(backup_project.BackupError) as ctx:
                backup_project.backup_project(project, backup_root)
        self.assertIn("无法创建备份根目录", str(ctx.exception))
        self.assertIn("模拟权限拒绝", str(ctx.exception))

    def test_backup_dir_creation_oserror_wraps_as_backup_error(self):
        project = self._make_existing_project()
        backup_root = self.root / "backups"
        with mock.patch.object(backup_project, "_unique_backup_dir", side_effect=PermissionError("模拟创建目录失败")):
            with self.assertRaises(backup_project.BackupError) as ctx:
                backup_project.backup_project(project, backup_root)
        self.assertIn("无法创建备份目录", str(ctx.exception))

    def test_backup_write_oserror_wraps_as_backup_error_and_cleans(self):
        project = self._make_existing_project()
        backup_root = self.root / "backups"
        with mock.patch.object(backup_project, "_make_working_zip", side_effect=PermissionError("模拟写入拒绝")):
            with self.assertRaises(backup_project.BackupError) as ctx:
                backup_project.backup_project(project, backup_root)
        self.assertIn("写入备份失败", str(ctx.exception))
        self.assertEqual(list(backup_root.glob("**/backup-manifest.json")), [])
        self.assertEqual(list(backup_root.glob("**/working-tree.zip")), [])

    def test_adopt_cli_unwritable_backup_root_reports_fail_next_without_traceback(self):
        project = self._make_existing_project()
        not_a_dir = self.root / "backup-root-file"
        not_a_dir.write_text("occupied\n", encoding="utf-8", newline="\n")
        proc = subprocess.run(
            [
                sys.executable, str(SCRIPTS / "adopt_project.py"),
                "--project", str(project), "--profile", "none",
                "--write", "--backup-root", str(not_a_dir),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("[FAIL]", proc.stdout)
        self.assertIn("改前备份失败", proc.stdout)
        self.assertIn("[NEXT]", proc.stdout)
        self.assertIn("请先修复备份问题", proc.stdout)
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        self.assertEqual((proc.stderr or "").strip(), "")
        self.assertFalse((project / ".devstandard.json").exists())
        self.assertFalse((project / "AGENTS.md").exists())
        self.assertEqual(not_a_dir.read_text(encoding="utf-8"), "occupied\n")


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="devstandard-preflight-")
        self.root = Path(self.tmp.name)
        self.project = make_project(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_filled_spec_and_scenario_pass(self):
        write_fixture_spec(self.project)
        write_fixture_scenario(self.project)
        spec_result = preflight.check_project(self.project, mode="feature")
        self.assertTrue(spec_result["ok"], spec_result["errors"])
        self.assertEqual(spec_result["target"], "specs/20261229-fixture/SPEC.md")
        scenario_result = preflight.check_project(self.project, mode="scenario")
        self.assertTrue(scenario_result["ok"], scenario_result["errors"])

    def test_template_spec_and_scenario_fail(self):
        spec = self.project / "specs" / "20261229-draft" / "SPEC.md"
        spec.parent.mkdir(parents=True)
        spec.write_text((ROOT / "templates" / "change" / "SPEC.md").read_text(encoding="utf-8"), encoding="utf-8")
        scenario = self.project / "specs" / "20261229-draft" / "SCENARIO-EXPANSION.md"
        scenario.write_text((ROOT / "templates" / "change" / "SCENARIO-EXPANSION.md").read_text(encoding="utf-8"), encoding="utf-8")
        spec_result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(spec_result["ok"])
        combined = "\n".join(spec_result["errors"])
        self.assertIn("状态", combined)
        self.assertIn("模板占位", combined)
        scenario_result = preflight.check_project(self.project, mode="scenario")
        self.assertFalse(scenario_result["ok"])
        self.assertTrue(any("判档" in e or "档位" in e for e in scenario_result["errors"]), scenario_result["errors"])

    def test_draft_or_missing_spec_fails_and_version_mismatch_fails(self):
        spec = write_fixture_spec(self.project, status="draft")
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("draft" in e or "状态" in e for e in result["errors"]))

        spec.unlink()
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("未找到 SPEC.md" in e for e in result["errors"]))

        write_fixture_spec(self.project)
        cfg_path = self.project / ".devstandard.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["standard_version"] = "0.0.1"
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("版本" in e and "不一致" in e for e in result["errors"]))

    def test_cli_writes_json_report(self):
        write_fixture_spec(self.project)
        report = self.root / "preflight.json"
        code, out = run_capture(preflight.main, [
            "--project", str(self.project), "--mode", "feature", "--json-report", str(report),
        ])
        self.assertEqual(code, 0, out)
        self.assertIn("[RESULT] PASS", out)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(data["mode"], "feature")

    def test_preflight_requires_verifiable_source_decision_and_flowback(self):
        spec = write_fixture_spec(self.project)
        original = spec.read_text(encoding="utf-8")

        # 来源不可核查且未执行原因敷衍 → 拦截
        no_source = original.replace("https://example.com/demo", "无来源").replace("未安装实测", "无")
        spec.write_text(no_source, encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("可核查来源" in e for e in result["errors"]), result["errors"])

        # “是否纳入本轮”仍为模板枚举 → 拦截
        placeholder_decision = original.replace("| 是 |", "| 是 / 否 |")
        spec.write_text(placeholder_decision, encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("是否纳入本轮" in e for e in result["errors"]), result["errors"])

        # 全部不采纳且 §2.2 没写原因 → 拦截；写了本轮不采纳/非目标/冻结项 → 通过
        none_included = original.replace("| 是 |", "| 否（非目标） |")
        spec.write_text(none_included, encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("没有任何建议被纳入本轮" in e for e in result["errors"]), result["errors"])
        explained = none_included.replace(
            "- 共识：做最小改动",
            "- 共识：做最小改动\n- 本轮不采纳 / 非目标 / 冻结项：本轮只做方案验证",
        )
        spec.write_text(explained, encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertTrue(result["ok"], result["errors"])

        # §3 目标为空 → 视为建议未回流目标/验收/方案
        no_goal = original.replace("目标：支持批量删除。非目标：不做回收站。", "- ")
        spec.write_text(no_goal, encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("未填写实质内容" in e or "未回流" in e for e in result["errors"]), result["errors"])

    def test_preflight_requires_impact_analysis_not_empty_and_allows_legacy_missing(self):
        spec = write_fixture_spec(self.project)
        original = spec.read_text(encoding="utf-8")
        start = original.index("### 5.1 影响面判断")
        end = original.index("## 6. 风险与回滚", start)

        # 旧 SPEC 未包含 §5.1：仅 warning，不阻断
        legacy_missing = original[:start] + original[end:]
        spec.write_text(legacy_missing, encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertTrue(result["ok"], result["errors"])
        self.assertTrue(any("影响面判断" in w for w in result["warnings"]), result["warnings"])

        # 存在 §5.1 但表格单元格留空：报错
        blank_template = """### 5.1 影响面判断（0.1.27+）

| 维度 | 是否受影响 | 受影响对象 / “不涉及”依据 | 旧功能回归项 / 验证方式 |
|---|---|---|---|
| 已有功能 / 主路径 |  |  |  |
| 页面 / 入口 / 导航 / 共享组件 |  |  |  |

- 旧功能 / 旧场景回归清单：
  - [ ]

"""
        spec.write_text(original[:start] + blank_template + original[end:], encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("§5.1 影响面判断不能留空" in e for e in result["errors"]), result["errors"])

        # 表格已填但旧功能回归清单为空：报错
        impact_section = original[start:end]
        no_regression = impact_section.split("- 旧功能 / 旧场景回归清单")[0] + (
            "- 旧功能 / 旧场景回归清单（至少列受影响主路径）：\n  - [ ] \n\n"
        )
        spec.write_text(original[:start] + no_regression + original[end:], encoding="utf-8")
        result = preflight.check_project(self.project, mode="feature")
        self.assertFalse(result["ok"])
        self.assertTrue(any("回归清单为空" in e for e in result["errors"]), result["errors"])


class CoverageCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="devstandard-coverage-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_diff_lcov_cobertura_jacoco(self):
        diff = """diff --git a/src/a.ts b/src/a.ts
--- a/src/a.ts
+++ b/src/a.ts
@@ -1,2 +1,3 @@
+added1
+added2
+added3
--- a/src/deleted.ts
+++ /dev/null
@@ -1,2 +0,0 @@
-gone
"""
        parsed = coverage_check.parse_diff(diff)
        self.assertEqual(parsed, {"src/a.ts": {1, 2, 3}})

        lcov = self.root / "lcov.info"
        lcov.write_text("SF:src/a.ts\nDA:1,1\nDA:2,0\nDA:3,2\nend_of_record\n", encoding="utf-8")
        fmt, data = coverage_check.load_coverage(lcov)
        self.assertEqual(fmt, "lcov")
        self.assertEqual(data, {"src/a.ts": {1, 3}})

        cobertura = self.root / "coverage.xml"
        cobertura.write_text(
            '<coverage><packages><package name="p"><classes><class name="A" filename="src/a.ts">'
            '<lines><line number="1" hits="1"/><line number="2" hits="0"/></lines>'
            "</class></classes></package></packages></coverage>",
            encoding="utf-8",
        )
        fmt, data = coverage_check.load_coverage(cobertura)
        self.assertEqual(fmt, "cobertura")
        self.assertEqual(data, {"src/a.ts": {1}})

        jacoco = self.root / "jacoco.xml"
        jacoco.write_text(
            '<report name="r"><package name="com/example"><sourcefile name="A.java">'
            '<line nr="5" mi="0" ci="2"/><line nr="6" mi="1" ci="0"/></sourcefile>'
            "</package></report>",
            encoding="utf-8",
        )
        fmt, data = coverage_check.load_coverage(jacoco)
        self.assertEqual(fmt, "jacoco")
        self.assertEqual(data, {"com/example/A.java": {5}})

    def test_git_changed_lines_and_threshold(self):
        git = coverage_check.find_git()
        if not git:
            self.skipTest("git 不可用")
        project = make_project(self.root, checks=[pass_cmd("ok")])
        (project / "src").mkdir()
        (project / "src/a.ts").write_text("export const a = 1;\nexport const b = 2;\n", encoding="utf-8")

        def git_run(*args):
            subprocess.run([git, "-C", str(project), *args], check=True, capture_output=True, text=True)

        git_run("init", "-q")
        git_run("config", "user.email", "test@example.com")
        git_run("config", "user.name", "test")
        git_run("add", "-A")
        git_run("commit", "-q", "-m", "base")
        git_run("tag", "v0")

        (project / "src/a.ts").write_text(
            "export const a = 1;\nexport const b = 2;\n"
            "export const c = 3;\nexport const d = 4;\nexport const e = 5;\nexport const f = 6;\n",
            encoding="utf-8",
        )
        # 混入未跟踪测试文件不应计入；未跟踪生产文件应计入且按 0 覆盖
        (project / "tests").mkdir()
        (project / "tests/a.test.ts").write_text("// test\n" * 3, encoding="utf-8")
        report = self.root / "lcov.info"
        report.write_text(
            "SF:src/a.ts\nDA:3,1\nDA:4,1\nDA:5,1\nDA:6,0\nend_of_record\n",
            encoding="utf-8",
        )

        ok_result = coverage_check.coverage_check(project, report, base="v0", min_percent=70)
        self.assertTrue(ok_result["ok"], ok_result)
        self.assertEqual(ok_result["summary"]["changed_lines"], 4)
        self.assertEqual(ok_result["summary"]["covered_lines"], 3)
        self.assertEqual(ok_result["summary"]["coverage_percent"], 75.0)

        low_result = coverage_check.coverage_check(project, report, base="v0", min_percent=90)
        self.assertFalse(low_result["ok"])

        (project / "src/new.ts").write_text("export const n = 1;\nexport const m = 2;\n", encoding="utf-8")
        untracked_result = coverage_check.coverage_check(project, report, base="v0", min_percent=40)
        self.assertTrue(untracked_result["ok"], untracked_result)
        self.assertEqual(untracked_result["summary"]["changed_lines"], 6)
        self.assertEqual(untracked_result["summary"]["covered_lines"], 3)
        self.assertEqual(untracked_result["summary"]["coverage_percent"], 50.0)
        paths = [item["path"] for item in untracked_result["files"]]
        self.assertNotIn("tests/a.test.ts", paths)
        self.assertIn("src/new.ts", paths)
        new_file = next(item for item in untracked_result["files"] if item["path"] == "src/new.ts")
        self.assertFalse(new_file["coverage_available"])


class VerifyPreflightCoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="devstandard-verify-p1-")
        self.root = Path(self.tmp.name)
        self.project = make_project(self.root, checks=[pass_cmd("ok")])

    def tearDown(self):
        self.tmp.cleanup()

    def _enable_preflight(self):
        cfg_path = self.project / ".devstandard.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["preflight"] = True
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    def test_preflight_blocks_gate_without_spec_and_exemption_is_recorded(self):
        self._enable_preflight()
        report = self.root / "blocked.json"
        code = run_verify(["--project", str(self.project), "--gate", "change", "--json-report", str(report)])
        self.assertEqual(code, 1)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertFalse(data["preflight"]["ok"])
        self.assertEqual(data["commands"], [])
        self.assertTrue(any("preflight" in e for e in data["static"]["errors"]))

        exempt_report = self.root / "exempt.json"
        code2 = run_verify([
            "--project", str(self.project), "--gate", "change",
            "--allow-no-preflight", "--json-report", str(exempt_report),
        ])
        self.assertEqual(code2, 0)
        data2 = json.loads(exempt_report.read_text(encoding="utf-8"))
        self.assertTrue(data2["preflight"]["exempted"])
        self.assertEqual(data2["summary"]["passed"], 1)
        self.assertTrue(any("allow-no-preflight" in w for w in data2["static"]["warnings"]))
        self.assertTrue(any("allow-no-preflight" in n for n in data2["notes"]))

    def test_preflight_passes_with_approved_spec(self):
        self._enable_preflight()
        write_fixture_spec(self.project)
        report = self.root / "passed.json"
        code = run_verify(["--project", str(self.project), "--gate", "change", "--json-report", str(report)])
        self.assertEqual(code, 0)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertTrue(data["preflight"]["ok"])
        self.assertIn("SPEC.md", data["preflight"]["target"])
        self.assertEqual(data["summary"]["passed"], 1)

    def test_verify_coverage_gate_blocks_below_threshold(self):
        git = coverage_check.find_git()
        if not git:
            self.skipTest("git 不可用")
        (self.project / "src").mkdir()
        (self.project / "src/a.ts").write_text("export const a = 1;\nexport const b = 2;\n", encoding="utf-8")

        def git_run(*args):
            subprocess.run([git, "-C", str(self.project), *args], check=True, capture_output=True, text=True)

        git_run("init", "-q")
        git_run("config", "user.email", "test@example.com")
        git_run("config", "user.name", "test")
        git_run("add", "-A")
        git_run("commit", "-q", "-m", "base")
        git_run("tag", "v0")
        (self.project / "src/a.ts").write_text(
            "export const a = 1;\nexport const b = 2;\n"
            "export const c = 3;\nexport const d = 4;\nexport const e = 5;\nexport const f = 6;\n",
            encoding="utf-8",
        )
        report_cov = self.root / "lcov.info"
        report_cov.write_text("SF:src/a.ts\nDA:3,1\nDA:4,1\nDA:5,1\nDA:6,0\nend_of_record\n", encoding="utf-8")

        low_report = self.root / "low.json"
        code = run_verify([
            "--project", str(self.project), "--gate", "change",
            "--coverage-report", str(report_cov), "--coverage-base", "v0", "--coverage-min", "90",
            "--json-report", str(low_report),
        ])
        self.assertEqual(code, 1)
        low = json.loads(low_report.read_text(encoding="utf-8"))
        self.assertFalse(low["coverage"]["ok"])
        self.assertEqual(low["coverage"]["summary"]["coverage_percent"], 75.0)
        self.assertEqual(low["summary"]["passed"], 1)

        ok_report = self.root / "cov-ok.json"
        code2 = run_verify([
            "--project", str(self.project), "--gate", "change",
            "--coverage-report", str(report_cov), "--coverage-base", "v0", "--coverage-min", "70",
            "--json-report", str(ok_report),
        ])
        self.assertEqual(code2, 0)
        ok = json.loads(ok_report.read_text(encoding="utf-8"))
        self.assertTrue(ok["coverage"]["ok"])
        self.assertEqual(ok["summary"]["exit_code"], 0)


class DevStdCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="devstandard-devstd-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _run_cli(self, args: list[str]) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env.setdefault("PATH", "")
        git_cmd = r"C:\Program Files\Git\cmd"
        if os.name == "nt" and Path(git_cmd).is_dir() and git_cmd.lower() not in env["PATH"].lower():
            env["PATH"] = git_cmd + os.pathsep + env["PATH"]
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "devstd.py"), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=env,
        )

    def test_status_json_for_project_and_standard_version(self):
        project = make_project(self.root)
        proc = self._run_cli(["status", str(project), "--json"])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["mode"], "project")
        self.assertEqual(data["standard"]["version"], VERSION)
        self.assertTrue(data["project"]["ok"])
        self.assertTrue(data["project"]["version_match"])
        self.assertEqual(data["project"]["static_exit"], 0)
        self.assertIn("--gate change", data["project"]["next"])

    def test_status_version_mismatch_gives_upgrade_next_action(self):
        project = make_project(self.root)
        cfg_path = project / ".devstandard.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["standard_version"] = "0.0.1"
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        info = devstd.collect_project_status(project, run_static=False)
        self.assertFalse(info["ok"])
        self.assertFalse(info["version_match"])
        self.assertIn("CHANGELOG", info["next"])
        self.assertIn("--write --force", info["next"])

    def test_discover_projects_finds_only_direct_children_with_config(self):
        scan = self.root / "github"
        (scan / "alpha").mkdir(parents=True)
        (scan / "beta").mkdir(parents=True)
        (scan / "plain").mkdir(parents=True)
        (scan / "alpha" / ".devstandard.json").write_text("{}", encoding="utf-8")
        (scan / "beta" / ".devstandard.json").write_text("{}", encoding="utf-8")
        found = devstd.discover_projects(scan)
        self.assertEqual([p.name for p in found], ["alpha", "beta"])

    def test_check_skips_preflight_when_not_enabled_and_no_target(self):
        project = make_project(self.root)
        proc = self._run_cli(["check", str(project)])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("[SKIP] preflight", proc.stdout)
        self.assertIn("[OK] devstd check 通过", proc.stdout)
        self.assertIn("preflight 已跳过", proc.stdout)

    def test_check_skips_root_spec_not_in_specs_dir_when_preflight_disabled(self):
        project = make_project(self.root)
        (project / "SPEC.md").write_text("# legacy spec\n", encoding="utf-8")
        proc = self._run_cli(["check", str(project)])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("[SKIP] preflight", proc.stdout)
        self.assertIn("[OK] devstd check 通过", proc.stdout)

    def test_check_runs_preflight_when_enabled_and_fails_without_spec(self):
        project = make_project(self.root)
        cfg_path = project / ".devstandard.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["preflight"] = True
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        proc = self._run_cli(["check", str(project)])
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("[INFO] 运行 preflight（mode=feature）", proc.stdout)
        self.assertIn("[FAIL] devstd check 未通过", proc.stdout)

    def test_init_defaults_name_to_target_dir_and_forwards_profile(self):
        target = self.root / "demo-app"
        proc = self._run_cli(["init", str(target), "--profile", "wechat-miniapp"])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        cfg = json.loads((target / ".devstandard.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["standard_version"], VERSION)
        self.assertTrue(cfg["preflight"])
        self.assertIn("# demo-app — Agent 入口", (target / "AGENTS.md").read_text(encoding="utf-8"))

    def test_split_project_arg_maps_positional_and_preserves_explicit_flag(self):
        args, project = devstd._split_project_arg(["$HOME\\dev\\x", "--backup-root", "$HOME\\Backups"])
        self.assertEqual(project, "$HOME\\dev\\x")
        self.assertEqual(args[:3], ["--project", "$HOME\\dev\\x", "--backup-root"])
        args2, project2 = devstd._split_project_arg(["--project", "$HOME\\dev\\y", "--gate", "change"])
        self.assertEqual(project2, "$HOME\\dev\\y")
        self.assertEqual(args2[0], "--project")

    def test_sync_version_dry_run_then_write_updates_only_version_declarations(self):
        project = make_project(self.root)
        cfg_path = project / ".devstandard.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["standard_version"] = "0.0.1"
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        agents_path = project / "AGENTS.md"
        agents_path.write_text(
            "# fixture\n\nstandard_version: 0.0.1\n\n自定义说明保留\n",
            encoding="utf-8", newline="\n",
        )

        dry = self._run_cli(["sync-version", str(project)])
        self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
        self.assertIn("[DRY-RUN]", dry.stdout)
        self.assertIn("0.0.1 ->", dry.stdout)
        self.assertEqual(json.loads(cfg_path.read_text(encoding="utf-8"))["standard_version"], "0.0.1")
        self.assertIn("standard_version: 0.0.1", agents_path.read_text(encoding="utf-8"))

        written = self._run_cli(["sync-version", str(project), "--write"])
        self.assertEqual(written.returncode, 0, written.stdout + written.stderr)
        self.assertIn("已同步到", written.stdout)
        self.assertIn("静态/文档检查", written.stdout)
        self.assertEqual(json.loads(cfg_path.read_text(encoding="utf-8"))["standard_version"], VERSION)
        agents_text = agents_path.read_text(encoding="utf-8")
        self.assertIn(f"standard_version: {VERSION}", agents_text)
        self.assertIn("自定义说明保留", agents_text)

        again = self._run_cli(["sync-version", str(project), "--write"])
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertIn("无需修改", again.stdout)

    def test_sync_version_missing_agents_reports_error_and_writes_nothing(self):
        project = make_project(self.root)
        cfg_path = project / ".devstandard.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["standard_version"] = "0.0.1"
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        (project / "AGENTS.md").unlink()
        proc = self._run_cli(["sync-version", str(project), "--write"])
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("[FAIL]", proc.stdout)
        self.assertIn("缺少 AGENTS.md", proc.stdout)
        self.assertEqual(json.loads(cfg_path.read_text(encoding="utf-8"))["standard_version"], "0.0.1")

    def test_sync_version_all_writes_multiple_projects_via_mock_discovery(self):
        alpha = make_project(self.root / "a").rename(self.root / "alpha")
        beta = make_project(self.root / "b").rename(self.root / "beta")
        for project in (alpha, beta):
            cfg_path = project / ".devstandard.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["standard_version"] = "0.0.1"
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
            (project / "AGENTS.md").write_text(
                "# fixture\n\nstandard_version: 0.0.1\n", encoding="utf-8", newline="\n"
            )
        buf = io.StringIO()
        with mock.patch.object(devstd, "discover_projects", return_value=[alpha, beta]), \
                contextlib.redirect_stdout(buf):
            rc = devstd.cmd_sync_version(["--all", "--write"])
        out = buf.getvalue()
        self.assertEqual(rc, 0, out)
        self.assertIn("[OK] alpha：已同步到", out)
        self.assertIn("[OK] beta：已同步到", out)
        self.assertIn("2 个项目已处理", out)
        for project in (alpha, beta):
            self.assertEqual(json.loads((project / ".devstandard.json").read_text(encoding="utf-8"))["standard_version"], VERSION)
            self.assertIn(f"standard_version: {VERSION}", (project / "AGENTS.md").read_text(encoding="utf-8"))

        buf2 = io.StringIO()
        with mock.patch.object(devstd, "discover_projects", return_value=[alpha, beta]), \
                contextlib.redirect_stdout(buf2):
            rc_conflict = devstd.cmd_sync_version(["--all", str(alpha)])
        self.assertEqual(rc_conflict, 2)
        self.assertIn("不能同时指定", buf2.getvalue())

    def test_check_all_aggregates_and_reports_failures(self):
        alpha = make_project(self.root / "a").rename(self.root / "alpha")
        beta = make_project(self.root / "b").rename(self.root / "beta")
        buf = io.StringIO()
        with mock.patch.object(devstd, "discover_projects", return_value=[alpha, beta]), \
                contextlib.redirect_stdout(buf):
            rc = devstd.cmd_check(["--all"])
        out = buf.getvalue()
        self.assertEqual(rc, 0, out)
        self.assertIn("[OK] alpha：", out)
        self.assertIn("[OK] beta：", out)
        self.assertIn("preflight 已跳过", out)
        self.assertIn("共 2 个接入项目检查通过", out)

        cfg_path = beta / ".devstandard.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["preflight"] = True
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        buf2 = io.StringIO()
        with mock.patch.object(devstd, "discover_projects", return_value=[alpha, beta]), \
                contextlib.redirect_stdout(buf2):
            rc_fail = devstd.cmd_check(["--all"])
        out2 = buf2.getvalue()
        self.assertEqual(rc_fail, 1, out2)
        self.assertIn("[FAIL] beta：", out2)
        self.assertIn("preflight 失败", out2)
        self.assertIn("1/2 个接入项目未通过", out2)

        buf3 = io.StringIO()
        with contextlib.redirect_stdout(buf3):
            rc_conflict = devstd.cmd_check(["--all", str(alpha)])
        self.assertEqual(rc_conflict, 2)
        self.assertIn("不能同时指定", buf3.getvalue())

    def test_no_args_shows_overview_with_next_while_help_shows_usage(self):
        project = make_project(self.root)
        buf = io.StringIO()
        with mock.patch.object(devstd, "discover_projects", return_value=[project]), \
                contextlib.redirect_stdout(buf):
            rc = devstd.main([])
        out = buf.getvalue()
        self.assertEqual(rc, 0, out)
        self.assertIn("[INFO] dev-standard 标准版本", out)
        self.assertIn("[OK] proj：", out)
        self.assertIn("[NEXT] 可继续开发", out)
        self.assertIn("完整命令：devstd --help", out)
        self.assertNotIn("常用命令：", out)

        buf_help = io.StringIO()
        with contextlib.redirect_stdout(buf_help):
            rc_help = devstd.main(["--help"])
        self.assertEqual(rc_help, 0)
        help_out = buf_help.getvalue()
        self.assertIn("常用命令：", help_out)
        self.assertIn("直接运行 devstd（不带参数）", help_out)

        buf_version = io.StringIO()
        with contextlib.redirect_stdout(buf_version):
            rc_version = devstd.main(["--version"])
        self.assertEqual(rc_version, 0)
        self.assertIn(f"dev-standard {VERSION}", buf_version.getvalue())

    def test_wrapper_files_exist(self):
        cmd = (ROOT / "devstd.cmd").read_text(encoding="utf-8")
        ps1 = (ROOT / "devstd.ps1").read_text(encoding="utf-8")
        self.assertIn("scripts\\devstd.py", cmd)
        self.assertIn("scripts\\devstd.py", ps1)


class OtherScriptsBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="devstandard-other-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_doc_check_missing_files_and_placeholders(self):
        bare = self.root / "bare"
        bare.mkdir()
        errors, warnings, ok = doc_check.check_project(bare)
        self.assertTrue(any("缺少必需文件：PROJECT.md" in e for e in errors))

        project = make_project(self.root)
        errors, warnings, ok = doc_check.check_project(project, {
            "mode": "legacy", "required_files": ["AGENTS.md"], "required_dirs": [],
            "scan_roots": ["AGENTS.md", ".devstandard.json"],
        })
        self.assertEqual(errors, [])
        (project / "AGENTS.md").write_text(f"# fixture\n\nstandard_version: {VERSION}\n\n{{{{PROJECT_NAME}}}}\n", encoding="utf-8")
        errors, warnings, ok = doc_check.check_project(project, {
            "mode": "legacy", "required_files": ["AGENTS.md"], "required_dirs": [],
            "scan_roots": ["AGENTS.md", ".devstandard.json"],
        })
        self.assertTrue(any("未替换占位符" in e for e in errors))

    def test_doc_check_ui_spec_section3_gate_and_legacy_compat(self):
        cfg = {
            "mode": "legacy", "required_files": ["AGENTS.md"], "required_dirs": [],
            "scan_roots": ["AGENTS.md"],
        }
        project = make_project(self.root)
        # legacy 项目没有 UI-SPEC.md：不回溯强制
        errors, warnings, ok = doc_check.check_project(project, cfg)
        self.assertEqual(errors, [])

        # standard 模式缺 UI-SPEC.md：报错
        errors, warnings, ok = doc_check.check_project(project)
        self.assertTrue(any("缺少必需文件：UI-SPEC.md" in e for e in errors))

        valid = (
            "# UI-SPEC\n\n- 项目：fixture\n- 覆盖端：微信小程序 / Electron 桌面\n\n"
            "## 3. 布局与自适应矩阵\n\n"
            "| 端 / 视口 | 必须验证 | 关键约束 |\n|---|---|---|\n"
            "| 微信小程序 | 360px/393px、字体 1.8× | 安全区与键盘弹起不遮挡 |\n"
            "| Electron 桌面 | 最小窗口、150% DPI | 侧栏收起且按钮可达 |\n"
        )
        ui_path = project / "UI-SPEC.md"
        ui_path.write_text(valid, encoding="utf-8")
        errors, warnings, ok = doc_check.check_project(project, cfg)
        self.assertEqual(errors, [])
        self.assertTrue(any("UI-SPEC.md 第 3 节布局与自适应矩阵已填写" in m for m in ok))

        # 覆盖端占位/待定
        ui_path.write_text(valid.replace("微信小程序 / Electron 桌面", "{{TARGET_PLATFORMS}}"), encoding="utf-8")
        errors, _, _ = doc_check.check_project(project, cfg)
        self.assertTrue(any("未填写实际目标端" in e for e in errors))
        ui_path.write_text(valid.replace("微信小程序 / Electron 桌面", "待定"), encoding="utf-8")
        errors, _, _ = doc_check.check_project(project, cfg)
        self.assertTrue(any("未填写实际目标端" in e for e in errors))

        # 缺第 3 节 / 矩阵行不完整 / 目标端缺对应行
        ui_path.write_text(valid.split("## 3.")[0], encoding="utf-8")
        errors, _, _ = doc_check.check_project(project, cfg)
        self.assertTrue(any("缺少第 3 节" in e for e in errors))
        ui_path.write_text(valid.replace("| Electron 桌面 | 最小窗口、150% DPI | 侧栏收起且按钮可达 |", "| Electron 桌面 | 最小窗口、150% DPI |  |"), encoding="utf-8")
        errors, _, _ = doc_check.check_project(project, cfg)
        self.assertTrue(any("未填写完整" in e for e in errors))
        ui_path.write_text(valid.replace("- 覆盖端：微信小程序 / Electron 桌面", "- 覆盖端：Android TV"), encoding="utf-8")
        errors, _, _ = doc_check.check_project(project, cfg)
        self.assertTrue(any("Android TV 行" in e for e in errors))

        # 无界面声明必须有“不适用”有效行
        no_ui = (
            "# UI-SPEC\n\n- 覆盖端：无界面（纯后端/CLI）\n\n## 3. 布局与自适应矩阵\n\n"
            "| 端 / 视口 | 必须验证 | 关键约束 |\n|---|---|---|\n"
            "| 服务端 / CLI | 不适用：无界面 | 不涉及布局 |\n"
        )
        ui_path.write_text(no_ui, encoding="utf-8")
        errors, _, _ = doc_check.check_project(project, cfg)
        self.assertEqual(errors, [])

    def test_ui_adaptive_template_profiles_and_case20_markers(self):
        for rel, markers in {
            "templates/ui/UI-SPEC.md": [
                "{{TARGET_PLATFORMS}}", "## 3. 布局与自适应矩阵", "硬约束（0.1.23+）",
                "Web / H5", "ADAPTIVE-TEST-PLAN.md",
            ],
            "templates/ui/ADAPTIVE-TEST-PLAN.md": [
                "多视口自适应测试模板", "360dp", "1.3×", "200%", "过扫描",
                "100%/125%/150% DPI", "safe-area-inset", "未执行",
            ],
            "profiles/wechat-miniapp/PROFILE.md": ["多视口自适应测试模板", "ADAPTIVE-TEST-PLAN.md", f'"standard_version": "{VERSION}"'],
            "profiles/electron-next/PROFILE.md": ["多视口自适应测试模板", "ADAPTIVE-TEST-PLAN.md", f'"standard_version": "{VERSION}"'],
            "profiles/android-tv/PROFILE.md": ["多视口自适应测试模板", "ADAPTIVE-TEST-PLAN.md", f'"standard_version": "{VERSION}"'],
            "templates/audit/UI-QUALITY-CHECKLIST.md": ["UI-SPEC.md` 第 3 节", "ADAPTIVE-TEST-PLAN.md", "0.1.23+"],
            "skills/walkthrough-audit/SKILL.md": ["UI-SPEC.md` 第 3 节", "ADAPTIVE-TEST-PLAN.md"],
            "skills/spec-change/SKILL.md": ["UI-SPEC.md` 第 3 节", "ADAPTIVE-TEST-PLAN.md", "doc_check.py"],
            "AGENTS.md": ["界面设计/优化先过自适应硬约束", "0.1.23+", "ADAPTIVE-TEST-PLAN.md", "doc_check.py"],
            "templates/project/AGENTS.md": ["界面设计/优化先过自适应硬约束", "ADAPTIVE-TEST-PLAN.md", "doc_check.py"],
            "QUICKSTART.md": ["界面自适应硬约束（0.1.23+）", "UI-SPEC.md` 第 3 节", "ADAPTIVE-TEST-PLAN.md"],
            "README.md": ["3.16 界面自适应硬约束", "case-20", "ADAPTIVE-TEST-PLAN.md", "66 项"],
            "evals/cases/case-20-ui-adaptive-gate.md": ["UI-SPEC.md", "布局与自适应矩阵", "360dp", "覆盖端", "失败条件"],
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")

    def test_init_project_ui_spec_requires_platforms_and_doc_check_blocks_until_filled(self):
        target = self.root / "adaptive-newapp"
        code, out = run_capture(init_project.main, [
            "--target", str(target), "--name", "Adaptive Demo", "--profile", "wechat-miniapp",
        ])
        self.assertEqual(code, 0, out)
        ui_path = target / "UI-SPEC.md"
        text = ui_path.read_text(encoding="utf-8")
        self.assertIn("{{TARGET_PLATFORMS}}", text)
        self.assertIn("## 3. 布局与自适应矩阵", text)
        self.assertIn("ADAPTIVE-TEST-PLAN.md", text)
        self.assertIn("Web / H5", text)
        errors, warnings, ok = doc_check.check_project(target)
        self.assertTrue(any("未替换占位符" in e or "未填写实际目标端" in e for e in errors), errors)
        ui_path.write_text(text.replace("{{TARGET_PLATFORMS}}", "微信小程序"), encoding="utf-8")
        errors, warnings, ok = doc_check.check_project(target)
        self.assertFalse(any("UI-SPEC.md" in e for e in errors), errors)
        self.assertTrue(any("UI-SPEC.md 第 3 节布局与自适应矩阵已填写" in m for m in ok))

    def test_info_hierarchy_dedup_checklist_skill_uispec_and_case21_markers(self):
        for rel, markers in {
            "templates/audit/UI-QUALITY-CHECKLIST.md": [
                "A2. 信息层级与去重", "权威展示位", "至多 1–2 个次要元素", "统计口径唯一",
                "信息层级与去重/术语与行为一致性）", "0.1.24+", "P1", "P2",
            ],
            "skills/walkthrough-audit/SKILL.md": [
                "信息层级与去重", "0.1.24+", "UI-SPEC.md` §2.1", "A2 节", "七类检查项",
            ],
            "templates/ui/UI-SPEC.md": [
                "## 2.1 信息层级与去重规则", "核心信息唯一展示位", "允许重复提示的场景与统一口径", "0.1.24+",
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
                "3.17 信息层级与去重", "case-21", "66 项", "信息层级与去重", "24 个基准用例",
            ],
            "evals/cases/case-21-info-hierarchy-dedup.md": [
                "信息层级与去重", "UI-SPEC.md` §2.1", "A2 节", "P1", "P2",
                "不新增自动阻断门禁", "失败条件",
            ],
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")

    def test_info_dedup_penetration_regression_markers(self):
        for rel, markers in {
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
                "防界面穿透回归", "D 节", "吸底栏", "未涉及", "不能默认",
                "不新增自动阻断门禁", "失败条件",
            ],
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")

    def test_term_behavior_consistency_markers(self):
        for rel, markers in {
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
                "命名与行为一致（0.1.26+）", "UI-SPEC.md` §2.2", "用户可见术语",
                "不为了名字新增数据模型", "不新增自动阻断门禁",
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
                "术语与行为一致性", "UI-SPEC.md` §2.2", "A3 节", "P1", "P2",
                "不新增自动阻断门禁", "失败条件",
            ],
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")

    def test_change_impact_analysis_markers(self):
        for rel, markers in {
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
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")

    def test_init_project_generates_preflight_config_and_refuses_nonempty(self):
        target = self.root / "newapp"
        code, out = run_capture(init_project.main, [
            "--target", str(target), "--name", "Demo App", "--profile", "wechat-miniapp",
        ])
        self.assertEqual(code, 0, out)
        cfg = json.loads((target / ".devstandard.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["standard_version"], VERSION)
        self.assertTrue(cfg["preflight"])
        names = [c["name"] for c in cfg["checks"]]
        self.assertIn("unit-test", names)
        self.assertIn("smoke-test", names)
        self.assertTrue((target / "UI-SPEC.md").is_file())
        ui_spec_text = (target / "UI-SPEC.md").read_text(encoding="utf-8")
        self.assertIn("## 0. 设计前置", ui_spec_text)
        self.assertIn("不要等初版", ui_spec_text)
        project_text = (target / "PROJECT.md").read_text(encoding="utf-8")
        self.assertIn("同类参考与体验对标（设计前置）", project_text)
        self.assertIn("GitHub 开源", project_text)
        agents_text = (target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(f"standard_version: {VERSION}", agents_text)
        self.assertIn("## 首轮硬约束", agents_text)
        self.assertIn("[route] L0/L1/L2", agents_text)
        self.assertIn("新项目先建骨架", agents_text)
        self.assertIn("老项目 / legacy 不降级", agents_text)
        self.assertIn("方案 / 设计 / 初版 / MVP / 原型", agents_text)
        self.assertIn("不得先出初版", agents_text)
        self.assertIn("设计前置对标", out)

        code2, out2 = run_capture(init_project.main, [
            "--target", str(target), "--name", "Demo App", "--profile", "wechat-miniapp",
        ])
        self.assertEqual(code2, 1)
        self.assertIn("非空", out2)

    def test_project_agents_template_contains_first_reply_and_new_old_project_gates(self):
        text = (ROOT / "templates" / "project" / "AGENTS.md").read_text(encoding="utf-8")
        for marker in [
            "## 首轮硬约束",
            "[route] L0/L1/L2",
            "新项目先建骨架",
            "老项目 / legacy 不降级",
            "不得跳过流程直接问",
        ]:
            self.assertIn(marker, text)

    def test_security_audit_skill_and_template_enforce_advisory_and_readonly_boundaries(self):
        skill_text = (ROOT / "skills" / "security-audit" / "SKILL.md").read_text(encoding="utf-8")
        for marker in [
            "只读", "Blocking", "Advisory", "P1/P2", "现有硬红线", "已配置门禁失败",
            "发布红线不提供豁免", "确认前不改代码", "OWASP", "CWE", "A–H",
        ]:
            self.assertIn(marker, skill_text)
        tpl_text = (ROOT / "templates" / "audit" / "SECURITY-AUDIT.md").read_text(encoding="utf-8")
        for marker in [
            "## 1. 范围与约束", "## 4. 待确认线索", "## 6. 阻断判定与发布影响",
            "## 8. 结论与下一步", "Blocking", "Advisory", "不自动阻断发布",
        ]:
            self.assertIn(marker, tpl_text)
        case_text = (ROOT / "evals" / "cases" / "case-16-security-audit.md").read_text(encoding="utf-8")
        for marker in ["看看有没有漏洞", "[route] L2", "Blocking", "Advisory", "不直接改业务代码"]:
            self.assertIn(marker, case_text)
        for rel, markers in {
            "AGENTS.md": ["安全审查 / 漏洞排查", "skills/security-audit/SKILL.md", "确认前不改代码"],
            "templates/project/AGENTS.md": ["安全审查 / 看看有没有漏洞", "SECURITY-AUDIT.md", "P1/P2"],
            "skills/release-audit/SKILL.md": ["security-audit", "SECURITY-AUDIT.md", "P1/P2 默认"],
            "skills/spec-change/SKILL.md": ["security-audit", "SECURITY-AUDIT.md", "P1/P2 默认"],
            "QUICKSTART.md": ["安全审查 / 看看有没有漏洞", "security-audit", "SECURITY-AUDIT.md"],
            "README.md": ["3.11 安全审查", "security-audit", "case-16"],
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")

    def test_evolve_check_readonly_reports_candidates_and_devstd_forwards(self):
        standard = self.root / "standard"
        (standard / "experience" / "inbox").mkdir(parents=True)
        (standard / "evals" / "cases").mkdir(parents=True)
        (standard / "evals" / "scorecards").mkdir(parents=True)
        (standard / "VERSION").write_text("9.9.9", encoding="utf-8")
        (standard / "AGENTS.md").write_text("standard_version: 9.9.9\n", encoding="utf-8")
        (standard / "CHANGELOG.md").write_text("## 9.9.9\n", encoding="utf-8")
        (standard / "README.md").write_text(
            "# Demo（v9.9.9）\n\n- 2 个基准用例\n", encoding="utf-8"
        )
        (standard / "evals" / "README.md").write_text("2 个基准任务\n", encoding="utf-8")
        inbox = standard / "experience" / "inbox"
        inbox_text = (
            "# inbox\n\n"
            "- 已采纳：`2026-12-29-accepted.md`（已通过）\n"
            "- 待评估：`2026-12-29-pending.md`（待验证）\n"
            "- 不采纳（仅证据归档）：`2026-12-30-rejected.md`（不提升为规则）\n"
        )
        (inbox / "README.md").write_text(inbox_text, encoding="utf-8")
        (inbox / "2026-12-29-accepted.md").write_text("# accepted\n", encoding="utf-8")
        (inbox / "2026-12-29-pending.md").write_text("# pending\n", encoding="utf-8")
        (inbox / "2026-12-30-rejected.md").write_text("# rejected\n", encoding="utf-8")
        (inbox / "2026-12-30-unregistered.md").write_text("# unregistered\n", encoding="utf-8")
        (standard / "evals" / "cases" / "case-01-a.md").write_text("# c1\n", encoding="utf-8")
        (standard / "evals" / "cases" / "case-02-b.md").write_text("# c2\n", encoding="utf-8")
        (standard / "evals" / "scorecards" / "2026-12-29-case-01.md").write_text("# s1\n", encoding="utf-8")

        scan_root = self.root / "projects"
        p_old = scan_root / "oldproj"
        p_old.mkdir(parents=True)
        (p_old / "AGENTS.md").write_text("standard_version: 9.9.8\n", encoding="utf-8")
        (p_old / ".devstandard.json").write_text(
            json.dumps({"standard_version": "9.9.8", "preflight": False}), encoding="utf-8"
        )

        before = {
            str(p): p.read_bytes() for p in standard.rglob("*") if p.is_file()
        }
        report = evolve_check.collect_evolution(standard, scan_root=scan_root, run_static=False)
        after = {
            str(p): p.read_bytes() for p in standard.rglob("*") if p.is_file()
        }
        self.assertEqual(before, after, "evolve 只读巡检不得写入或新增任何文件")
        self.assertTrue(report["readonly"])
        self.assertFalse(report["blocking"])
        self.assertEqual(report["experience"]["pending"], ["2026-12-29-pending.md"])
        self.assertEqual(report["experience"]["rejected"], ["2026-12-30-rejected.md"])
        self.assertEqual(report["experience"]["unregistered"], ["2026-12-30-unregistered.md"])
        self.assertEqual(report["summary"]["rejected_experience"], 1)
        self.assertFalse(any(
            c["title"] == "未登记经验卡：2026-12-30-rejected.md" for c in report["candidates"]
        ))
        self.assertEqual(report["evals"]["cases_without_evidence"], ["case-02"])
        self.assertEqual(len(report["projects"]), 1)
        self.assertFalse(report["projects"][0]["version_match"])
        self.assertTrue(any("待评估经验" in c["title"] for c in report["candidates"]))
        self.assertTrue(any("未登记经验卡" in c["title"] for c in report["candidates"]))
        self.assertTrue(any("用例缺少评测记录" in c["title"] for c in report["candidates"]))
        self.assertTrue(any("项目版本声明不一致" in c["title"] for c in report["candidates"]))
        self.assertTrue(all(c["severity"] == "Advisory" and c["blocking"] is False for c in report["candidates"]))
        text = evolve_check.render_text(report)
        self.assertIn("进化巡检（只读）", text)
        self.assertIn("不阻断、不改文件", text)
        self.assertIn("[NEXT]", text)
        self.assertIn("不采纳/归档 1", text)

        with mock.patch.object(evolve_check, "STANDARD_ROOT", standard):
            code, out = run_capture(evolve_check.main, ["--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertTrue(payload["readonly"])
        self.assertIn("evolve", devstd.USAGE)
        self.assertEqual(devstd.FORWARD_SCRIPTS["evolve"], "evolve_check.py")

    def test_evolve_drafts_pending_only_idempotent_and_cli(self):
        standard = self.root / "draft-standard"
        (standard / "experience" / "inbox").mkdir(parents=True)
        (standard / "evals" / "cases").mkdir(parents=True)
        (standard / "evals" / "scorecards").mkdir(parents=True)
        (standard / "VERSION").write_text("9.9.9", encoding="utf-8")
        (standard / "AGENTS.md").write_text("standard_version: 9.9.9\n", encoding="utf-8")
        (standard / "CHANGELOG.md").write_text("## 9.9.9\n", encoding="utf-8")
        (standard / "README.md").write_text("# Demo（v9.9.9）\n\n- 1 个基准用例\n", encoding="utf-8")
        (standard / "evals" / "README.md").write_text("1 个基准任务\n", encoding="utf-8")
        inbox = standard / "experience" / "inbox"
        (inbox / "README.md").write_text("# inbox\n", encoding="utf-8")
        (inbox / "2026-12-30-unregistered.md").write_text("# unregistered\n", encoding="utf-8")
        (standard / "evals" / "cases" / "case-01-a.md").write_text("# c1\n", encoding="utf-8")

        report = evolve_check.collect_evolution(standard, scan_root=self.root, run_static=False)
        self.assertTrue(report["readonly"])
        self.assertTrue(report["candidates"])
        rule_snapshot = {
            rel: (standard / rel).read_bytes()
            for rel in ("VERSION", "AGENTS.md", "CHANGELOG.md", "README.md", "evals/README.md")
        }
        inbox_before = (inbox / "2026-12-30-unregistered.md").read_bytes()

        drafts_dir = standard / "experience" / "drafts"
        drafts = evolve_check.write_drafts(report, drafts_dir=drafts_dir, today="2026-12-30")
        self.assertEqual(len(drafts), len(report["candidates"]))
        self.assertTrue(all(item["created"] for item in drafts))
        self.assertTrue(all(Path(item["path"]).is_file() for item in drafts))
        self.assertIn("待确认", evolve_check.render_text({**report, "drafts": drafts}))
        first_text = Path(drafts[0]["path"]).read_text(encoding="utf-8")
        for marker in [
            "状态：待确认（pending-review）",
            "生成方式：`devstd evolve --drafts`",
            "候选编号：CAND-",
            "经验卡 → 评测用例/回归记录 → 用户批准 → 新版本",
            "不改规则/门禁/VERSION/业务代码",
            "不是生效规则",
        ]:
            self.assertIn(marker, first_text)
        self.assertIn("CAND-001", Path(drafts[0]["path"]).name)

        # 同日同候选幂等：不重写、不覆盖已有草案
        snapshot = {item["path"]: Path(item["path"]).read_bytes() for item in drafts}
        again = evolve_check.write_drafts(report, drafts_dir=drafts_dir, today="2026-12-30")
        self.assertTrue(all(not item["created"] for item in again))
        self.assertEqual(snapshot, {item["path"]: Path(item["path"]).read_bytes() for item in again})

        # 无候选时不创建目录/文件
        empty_dir = self.root / "no-drafts"
        self.assertEqual(evolve_check.write_drafts({**report, "candidates": []}, drafts_dir=empty_dir), [])
        self.assertFalse(empty_dir.exists())

        # 规则与经验卡内容不变
        self.assertEqual(rule_snapshot, {rel: (standard / rel).read_bytes() for rel in rule_snapshot})
        self.assertEqual(inbox_before, (inbox / "2026-12-30-unregistered.md").read_bytes())

        # CLI --drafts：只写 experience/drafts/，输出待确认草案与路径；规则/经验卡不变
        shutil.rmtree(drafts_dir)
        with mock.patch.object(evolve_check, "STANDARD_ROOT", standard):
            code, out = run_capture(evolve_check.main, ["--drafts"])
            code_json, out_json = run_capture(evolve_check.main, ["--drafts", "--json"])
        self.assertEqual(code, 0, out)
        self.assertEqual(code_json, 0, out_json)
        self.assertIn("待确认草案模式", out)
        self.assertIn("待确认草案", out)
        self.assertIn("[待确认草案] 新建", out)
        self.assertIn("不改规则/门禁/VERSION/业务代码", out)
        payload = json.loads(out_json)
        self.assertIn("drafts", payload)
        self.assertTrue(payload["drafts"])
        self.assertTrue(all(Path(item["path"]).is_file() for item in payload["drafts"]))
        self.assertEqual(rule_snapshot, {rel: (standard / rel).read_bytes() for rel in rule_snapshot})
        self.assertEqual(inbox_before, (inbox / "2026-12-30-unregistered.md").read_bytes())
        self.assertIn("evolve --drafts", devstd.USAGE)

    def test_stage_end_auto_evolve_drafts_markers_and_case19(self):
        for rel, markers in {
            "AGENTS.md": ["阶段收尾自动进化巡检", "devstd evolve --drafts", "experience/drafts/", "不改规则/门禁/VERSION"],
            "templates/project/AGENTS.md": ["阶段收尾自动进化巡检", "evolve --drafts", "experience\\drafts\\"],
            "skills/checkpoint-retro/SKILL.md": ["阶段收尾自动进化巡检", "evolve_check.py --drafts", "experience\\drafts\\", "待确认草案"],
            "QUICKSTART.md": ["阶段收尾自动巡检", "devstd evolve --drafts", "experience/drafts/"],
            "README.md": ["3.15 阶段收尾", "case-19", "58 项"],
            "scripts/evolve_check.py": ["--drafts", "write_drafts", "待确认（pending-review）", "不改规则/门禁/VERSION/业务代码"],
            "scripts/devstd.py": ["evolve --drafts"],
            "evals/cases/case-19-stage-end-evolve-drafts.md": ["阶段收尾", "devstd evolve --drafts", "待确认草案", "失败条件"],
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")

    def test_time_based_auto_end_checklist_and_case17_markers(self):
        ui = (ROOT / "templates" / "audit" / "UI-QUALITY-CHECKLIST.md").read_text(encoding="utf-8")
        for marker in ["实时活性", "时间窗只作旁证", "用户确认继续", "不阻断"]:
            self.assertIn(marker, ui)
        walkthrough = (ROOT / "skills" / "walkthrough-audit" / "SKILL.md").read_text(encoding="utf-8")
        for marker in ["自动结束", "实时活性", "时间窗", "继续观看"]:
            self.assertIn(marker, walkthrough)
        functional = (ROOT / "templates" / "audit" / "FUNCTIONAL-CHECKLIST.md").read_text(encoding="utf-8")
        for marker in ["实时活性", "用户确认继续"]:
            self.assertIn(marker, functional)
        case_text = (ROOT / "evals" / "cases" / "case-17-time-based-auto-end.md").read_text(encoding="utf-8")
        for marker in ["自动判结束", "[route] L2", "实时活性", "用户确认继续", "确认前不改代码"]:
            self.assertIn(marker, case_text)
        for rel, markers in {
            "README.md": ["3.13 时间窗自动判定", "case-17", "58 项"],
            "QUICKSTART.md": ["时间窗自动判定", "实时活性"],
            "AGENTS.md": ["时间窗自动判定", "实时活性"],
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")

    def test_design_phase_frontload_templates_skills_and_case18_markers(self):
        for rel, markers in {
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
            "templates/change/SPEC.md": ["设计前置", "是否纳入本轮", "回流", "请优化"],
            "templates/project/AGENTS.md": [
                "方案 / 设计 / 初版 / MVP / 原型", "不得先出初版", "同类参考与体验对标", "设计前置",
            ],
            "AGENTS.md": [
                "设计前置对标在初版前", "先出个方案 / 初版 / MVP / 原型", "不得先写初版", "请优化",
            ],
            "QUICKSTART.md": [
                "设计前置对标", "先出方案 / 初版 / MVP / 原型", "请优化", "GitHub 开源",
            ],
            "README.md": ["3.14 设计前置", "case-18", "同类参考与体验对标", "请优化", "58 项"],
            "evals/cases/case-18-design-phase-benchmark.md": [
                "先做出来看看", "请优化", "同类参考与体验对标", "失败条件",
            ],
        }.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in markers:
                self.assertIn(marker, text, f"{rel} missing {marker}")
        preflight_text = (ROOT / "scripts" / "preflight.py").read_text(encoding="utf-8")
        for marker in ["SOURCE_HINTS", "is_included_decision", "substantive_section", "可核查来源", "是否纳入本轮"]:
            self.assertIn(marker, preflight_text)

    def test_artifact_audit_classification_and_archive_error(self):
        errors, warnings = artifact_audit.classify_path("src/.env")
        self.assertTrue(errors)
        errors, warnings = artifact_audit.classify_path("src/cookies.js")
        self.assertEqual(errors, [])
        errors, warnings = artifact_audit.classify_path("Cookies")
        self.assertTrue(errors)
        errors, warnings = artifact_audit.classify_path(".next/server/app/api/v1/downloads/route.js")
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

        bad_zip = self.root / "bad.zip"
        with zipfile.ZipFile(bad_zip, "w") as zf:
            zf.writestr("app/.env", "SECRET=1\n")
        code, warns = run_capture_audit(bad_zip)
        self.assertEqual(code, 1)

        clean = self.root / "ok.txt"
        clean.write_text("hello\n", encoding="utf-8")
        code2, warns2 = run_capture_audit(clean)
        self.assertEqual(code2, 0)

    def test_feature_radar_parsers_diff_and_config_validation(self):
        releases = feature_radar.parse_github_releases([
            {"tag_name": "v1.0.0", "name": "One", "body": "<b>hi</b>", "html_url": "https://e/r1", "published_at": "2026-12-29"},
            {"tag_name": "v2.0.0", "prerelease": True},
            {"tag_name": "v3.0.0", "draft": True},
        ])
        self.assertEqual([item["id"] for item in releases], ["v1.0.0"])
        self.assertEqual(releases[0]["summary"], "hi")

        rss = """<rss version="2.0"><channel><item><title>A</title><link>https://e/x</link>
        <guid>g1</guid><description>desc</description><pubDate>2026-12-29</pubDate></item></channel></rss>"""
        items = feature_radar.parse_feed(rss)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], "g1")
        self.assertEqual(items[0]["link"], "https://e/x")

        atom = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>urn:1</id><title>T</title>
        <link rel="alternate" href="https://e/y"/><updated>2026-12-29</updated><summary>S</summary></entry></feed>"""
        atom_items = feature_radar.parse_feed(atom)
        self.assertEqual(atom_items[0]["id"], "urn:1")
        self.assertEqual(atom_items[0]["link"], "https://e/y")

        candidates, seen, baseline = feature_radar.diff_items(None, items)
        self.assertTrue(baseline)
        self.assertEqual(candidates, [])
        new_items = items + [{**items[0], "id": "g2", "title": "B"}]
        candidates2, seen2, baseline2 = feature_radar.diff_items(seen, new_items)
        self.assertFalse(baseline2)
        self.assertEqual([c["change_type"] for c in candidates2], ["新增"])
        changed = [{**items[0], "summary": "changed"}]
        candidates3, _, _ = feature_radar.diff_items(seen2, changed)
        self.assertEqual([c["change_type"] for c in candidates3], ["更新"])

        with self.assertRaises(ValueError):
            feature_radar.validate_config({"sources": [{"id": "x", "type": "unknown"}]})

    def test_loop_guard_blocks_at_limit_and_reset_allows_again(self):
        state = self.root / "loop.json"
        argv = ["--state", str(state), "--action", "pytest", "--signature", "test_login", "--max", "2"]
        code1, out1 = run_capture(loop_guard.main, argv)
        code2, out2 = run_capture(loop_guard.main, argv)
        code3, out3 = run_capture(loop_guard.main, argv)
        self.assertEqual((code1, code2, code3), (0, 0, 2))
        self.assertIn("第 1/2 次", out1)
        self.assertIn("第 2/2 次", out2)
        self.assertIn("STOP", out3)
        code_reset, _ = run_capture(loop_guard.main, argv + ["--reset"])
        self.assertEqual(code_reset, 0)
        code4, out4 = run_capture(loop_guard.main, argv)
        self.assertEqual(code4, 0)
        self.assertIn("第 1/2 次", out4)


def run_capture_audit(path: Path) -> tuple[int, int]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return artifact_audit.audit_one(path, None, False, False)


if __name__ == "__main__":
    unittest.main(verbosity=2)