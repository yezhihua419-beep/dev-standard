#!/usr/bin/env python3
"""dev-standard 项目统一验证入口。

默认只做静态检查；加 --run 才会执行项目 .devstandard.json 中配置的 checks。
加 --gate change|release 会按阶段筛选必须执行的命令（--gate 隐含 --run）：
- gate=change：只执行 checks 中 required_for=change（默认）的命令；
- gate=release：执行全部 checks（change + release）+ release_commands。
--only / --skip 可按 name 过滤；gate 下若没有任何测试类命令（unit/integration/e2e/smoke）
会失败，除非显式 --allow-no-test（视为豁免并记录）。--run 下没有可执行命令会失败，
除非显式 --allow-empty。--json-report 输出结构化测试报告。

用法：
    python verify.py --project $HOME\\dev\\my-app
    python verify.py --project $HOME\\dev\\my-app --run
    python verify.py --project $HOME\\dev\\my-app --run --gate change
    python verify.py --project $HOME\\dev\\my-app --run --gate release
    python verify.py --project $HOME\\dev\\my-app --run --include-release
    python verify.py --project $HOME\\dev\\my-app --run --gate change --coverage-report coverage\\lcov.info --coverage-base v0.2.0
    python verify.py --project $HOME\\dev\\my-app --run --gate change --json-report test-report.json

防跳过 / 覆盖率（可选）：
- 项目 .devstandard.json 配 "preflight": true 时，gate 先运行 preflight.py 的 feature 检查（需已确认 SPEC）；
  显式 --allow-no-preflight 可豁免并写入报告。
- --coverage-report <lcov/Cobertura/JaCoCo> + --coverage-base/--coverage-min 核对 changed lines 覆盖率并写入报告。

退出码：0 表示通过；1 表示静态错误、gate 不满足或命令失败/超时/被跳过。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
STANDARD_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import coverage_check  # noqa: E402
import doc_check  # noqa: E402
import preflight  # noqa: E402

COMMAND_TYPES = {
    "unit", "integration", "e2e", "smoke",
    "lint", "typecheck", "build", "security", "perf", "package", "other",
}
TEST_TYPES = {"unit", "integration", "e2e", "smoke"}
REQUIRED_FOR_VALUES = {"change", "release"}


def load_config(project: Path):
    config_path = project / ".devstandard.json"
    if not config_path.is_file():
        return None, "缺少 .devstandard.json（用于声明 standard_version / checks / release_commands）"
    try:
        data = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        return None, f".devstandard.json 不是合法 JSON：{exc}"
    if not isinstance(data, dict):
        return None, ".devstandard.json 顶层必须是对象"
    return data, None


def normalize_commands(raw, field_name: str):
    """校验命令列表，返回 (items, errors)。

    item 字段：name, command, timeout_sec, type, required_for。
    checks 的 required_for 默认 change；release_commands 的默认 release。
    """
    errors = []
    if raw is None:
        return [], errors
    if not isinstance(raw, list):
        return [], [f".devstandard.json 的 {field_name} 必须是数组"]
    default_required_for = "change" if field_name == "checks" else "release"
    items = []
    for idx, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            errors.append(f"{field_name}[{idx}] 必须是包含 name 和 command 的对象")
            continue
        name = str(item.get("name") or "").strip()
        command = str(item.get("command") or "").strip()
        if not name or not command:
            errors.append(f"{field_name}[{idx}] 缺少 name 或 command")
            continue
        timeout = item.get("timeout_sec", 600)
        try:
            timeout = int(timeout)
        except (TypeError, ValueError):
            errors.append(f"{field_name}[{idx}] ({name}) 的 timeout_sec 必须是整数")
            timeout = 600
        cmd_type = str(item.get("type") or "other").strip().lower()
        if cmd_type not in COMMAND_TYPES:
            errors.append(
                f"{field_name}[{idx}] ({name}) 的 type 非法：{cmd_type}；"
                f"可选：{', '.join(sorted(COMMAND_TYPES))}"
            )
            cmd_type = "other"
        required_for = str(item.get("required_for") or default_required_for).strip().lower()
        if required_for not in REQUIRED_FOR_VALUES:
            errors.append(
                f"{field_name}[{idx}] ({name}) 的 required_for 非法：{required_for}；"
                "可选：change / release"
            )
            required_for = default_required_for
        if field_name == "release_commands":
            # release_commands 只在发布阶段执行，不允许标成 change。
            if required_for != "release":
                errors.append(f"{field_name}[{idx}] ({name}) 属于 release_commands，required_for 只能是 release")
                required_for = "release"
        items.append({
            "name": name,
            "command": command,
            "timeout_sec": max(1, timeout),
            "type": cmd_type,
            "required_for": required_for,
            "source": field_name,
        })
    return items, errors


def run_command(item: dict, cwd: Path, default_timeout: int) -> dict:
    command = item["command"]
    timeout = item.get("timeout_sec") or default_timeout
    print(f"\n[RUN] {item['name']}（type={item.get('type', 'other')}, required_for={item.get('required_for', 'change')}）: {command}")
    print(f"[INFO] 超时上限：{timeout}s；工作目录：{cwd}")
    started = time.time()
    result = {
        "name": item["name"],
        "command": command,
        "type": item.get("type", "other"),
        "required_for": item.get("required_for", "change"),
        "source": item.get("source", "checks"),
        "status": "fail",
        "exit_code": None,
        "elapsed_sec": 0.0,
        "detail": "",
    }
    try:
        popen_kwargs = {}
        if sys.platform == "win32":
            popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            popen_kwargs["start_new_session"] = True
        proc = subprocess.Popen(command, cwd=str(cwd), shell=True, **popen_kwargs)
        try:
            exit_code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            # shell=True 在 Windows 上会多一层 cmd；只 kill shell 会留下占用目录/资源的子进程，因此按进程树终止。
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            else:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    proc.kill()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            elapsed = time.time() - started
            result["elapsed_sec"] = round(elapsed, 2)
            result["status"] = "timeout"
            result["detail"] = f"超时（>{timeout}s）——请检查日志、进程、锁或依赖；不要盲目重试"
            return result
        elapsed = time.time() - started
        result["elapsed_sec"] = round(elapsed, 2)
        result["exit_code"] = exit_code
    except OSError as exc:
        elapsed = time.time() - started
        result["elapsed_sec"] = round(elapsed, 2)
        result["status"] = "error"
        result["detail"] = f"无法启动命令：{exc}"
        return result
    if result["exit_code"] == 0:
        result["status"] = "pass"
        result["detail"] = f"通过（{elapsed:.1f}s）"
    else:
        result["status"] = "fail"
        result["detail"] = f"失败，退出码 {result['exit_code']}（{elapsed:.1f}s）"
    return result


def parse_name_filter(value: str | None) -> set[str]:
    if not value:
        return set()
    return {part.strip() for part in value.split(",") if part.strip()}


def write_json_report(path: Path, report: dict) -> str | None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    except OSError as exc:
        return str(exc)
    return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="dev-standard 项目统一验证入口")
    parser.add_argument("--project", default=".", help="项目目录（默认当前目录）")
    parser.add_argument("--run", action="store_true", help="执行 .devstandard.json 中的 checks")
    parser.add_argument("--include-release", action="store_true", help="配合 --run 额外执行 release_commands")
    parser.add_argument("--gate", choices=["change", "release"], default=None,
                        help="按阶段门禁筛选命令（隐含 --run）：change=checks[required_for=change]；release=全部 checks+release_commands")
    parser.add_argument("--only", default=None, help="只执行这些 name（逗号分隔）")
    parser.add_argument("--skip", default=None, help="跳过这些 name（逗号分隔）")
    parser.add_argument("--allow-empty", action="store_true", help="允许 --run/gate 下没有任何可执行命令（默认视为失败）")
    parser.add_argument("--allow-no-test", action="store_true", help="允许 gate 下没有测试类命令（unit/integration/e2e/smoke）；视为显式豁免")
    parser.add_argument("--allow-no-preflight", action="store_true",
                        help="项目启用 preflight 时显式豁免本次 SPEC/场景前提检查（会写入报告与 warnings）")
    parser.add_argument("--coverage-report", default=None,
                        help="配合 --run/gate：lcov / Cobertura XML / JaCoCo XML 覆盖率报告，用于 changed-lines 覆盖率门禁")
    parser.add_argument("--coverage-base", default="HEAD",
                        help="覆盖率 changed lines 的 git 对比基准（默认 HEAD=未提交改动；已提交改动填改动前 commit/tag）")
    parser.add_argument("--coverage-min", type=float, default=70.0, help="changed-lines 覆盖率最低百分比（默认 70）")
    parser.add_argument("--json-report", default=None, help="输出结构化 JSON 测试报告到指定路径")
    parser.add_argument("--run-anyway", action="store_true", help="静态检查有错误时仍执行命令")
    parser.add_argument("--fail-fast", action="store_true", help="某个命令失败后立即停止")
    parser.add_argument("--timeout", type=int, default=600, help="默认单条命令超时秒数（默认 600）")
    args = parser.parse_args(argv)

    run_requested = args.run or args.gate is not None
    project = Path(args.project).resolve()
    static_errors: list[str] = []
    warnings: list[str] = []
    notes: list[str] = []
    results: list[dict] = []
    selected: list[dict] = []
    preflight_result: dict | None = None
    coverage_result: dict | None = None
    started_at = datetime.now().astimezone().isoformat(timespec="seconds")
    started_clock = time.time()
    report_path = Path(args.json_report).expanduser().resolve() if args.json_report else None

    print(f"[INFO] dev-standard 根目录：{STANDARD_ROOT}")
    print(f"[INFO] 项目目录：{project}")

    standard_version_file = STANDARD_ROOT / "VERSION"
    standard_version = standard_version_file.read_text(encoding="utf-8-sig").strip() if standard_version_file.is_file() else ""

    def finalize(code: int) -> int:
        if report_path is not None:
            passed = sum(1 for r in results if r["status"] == "pass")
            failed = sum(1 for r in results if r["status"] == "fail")
            timed_out = sum(1 for r in results if r["status"] == "timeout")
            errored = sum(1 for r in results if r["status"] == "error")
            report = {
                "tool": "dev-standard/verify.py",
                "standard_version": standard_version,
                "project": str(project),
                "started_at": started_at,
                "finished_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                "elapsed_sec": round(time.time() - started_clock, 2),
                "mode": "run" if run_requested else "static",
                "gate": args.gate or "none",
                "allow_empty": bool(args.allow_empty),
                "allow_no_test": bool(args.allow_no_test),
                "static": {"errors": static_errors, "warnings": warnings},
                "preflight": preflight_result,
                "coverage": coverage_result,
                "selected": [
                    {k: c[k] for k in ("name", "type", "required_for", "source")}
                    for c in selected
                ],
                "commands": results,
                "notes": notes,
                "summary": {
                    "selected": len(selected),
                    "executed": len(results),
                    "passed": passed,
                    "failed": failed,
                    "timeout": timed_out,
                    "error": errored,
                    "static_errors": len(static_errors),
                    "exit_code": code,
                },
            }
            err = write_json_report(report_path, report)
            if err:
                print(f"[FAIL] 无法写入 JSON 测试报告 {report_path}：{err}")
                return 1
            print(f"[REPORT] JSON 测试报告：{report_path}")
        return code

    if not project.is_dir():
        print(f"[FAIL] 项目目录不存在：{project}")
        static_errors.append(f"项目目录不存在：{project}")
        return finalize(1)

    config, config_error = load_config(project)
    checks: list[dict] = []
    release_commands: list[dict] = []
    if config_error:
        static_errors.append(config_error)
    else:
        config_version = str(config.get("standard_version") or "").strip()
        if not config_version:
            static_errors.append(".devstandard.json 缺少 standard_version")
        elif standard_version and config_version != standard_version:
            static_errors.append(
                f"项目锁定标准版本 {config_version} 与 dev-standard 当前版本 {standard_version} 不一致；"
                "请查看 CHANGELOG 后决定升级项目，而不是静默忽略"
            )
        else:
            print(f"[OK] 标准版本一致：{config_version}")

        checks, errors = normalize_commands(config.get("checks"), "checks")
        static_errors.extend(errors)
        release_commands, errors = normalize_commands(config.get("release_commands"), "release_commands")
        static_errors.extend(errors)

        # 测试标准提醒：仅警告不阻断普通静态检查；gate 下缺少测试类命令会直接失败。
        if checks and not any(c["type"] in TEST_TYPES for c in checks):
            warnings.append(
                "checks 中没有测试类命令（unit/integration/e2e/smoke）；请按 skills/test-standard/SKILL.md 补齐测试命令"
            )
        if not checks:
            profile = str(config.get("profile") or "none").strip()
            if profile and profile != "none":
                warnings.append(f"profile={profile} 但 checks 为空；请按项目实际补充测试/构建命令")
        if (checks or release_commands) and not any(c["type"] in TEST_TYPES for c in checks + release_commands):
            warnings.append(
                "checks/release_commands 中没有任何测试类命令（unit/integration/e2e/smoke）；gate 将要求显式 --allow-no-test"
            )

    # 文档检查
    doc_config = None
    if isinstance(config, dict) and "doc_check" in config:
        doc_config = config.get("doc_check")
        if not isinstance(doc_config, dict):
            static_errors.append(".devstandard.json 的 doc_check 必须是对象")
            doc_config = None
    doc_errors, doc_warnings, doc_ok = doc_check.check_project(project, doc_config)
    for msg in doc_ok:
        print(f"[OK] {msg}")
    static_errors.extend(doc_errors)
    warnings.extend(doc_warnings)

    # 防跳过 preflight（可选启用；仅在项目 .devstandard.json 配 "preflight": true 或对象时对 gate 生效）
    preflight_cfg = config.get("preflight") if isinstance(config, dict) else None
    preflight_enabled = preflight_cfg is True or (
        isinstance(preflight_cfg, dict) and bool(preflight_cfg.get("enabled", True))
    )
    if args.gate in {"change", "release"} and preflight_enabled:
        if args.allow_no_preflight:
            preflight_result = {
                "ok": True,
                "mode": "feature",
                "exempted": True,
                "exemption": "--allow-no-preflight",
                "errors": [],
                "warnings": [],
                "info": ["preflight 已用 --allow-no-preflight 显式豁免"],
            }
            msg = "preflight 已用 --allow-no-preflight 显式豁免（会记录在报告中）"
            warnings.append(msg)
            notes.append(msg)
            print(f"[WARN] {msg}")
        else:
            preflight_result = preflight.check_project(project, mode="feature")
            print(f"[PREFLIGHT] mode=feature 目标={preflight_result.get('target') or '未找到'}；"
                  f"错误 {len(preflight_result['errors'])}；警告 {len(preflight_result['warnings'])}")
            for msg in preflight_result["info"]:
                print(f"[OK] preflight：{msg}")
            warnings.extend(f"preflight：{msg}" for msg in preflight_result["warnings"])
            for msg in preflight_result["errors"]:
                static_errors.append(f"preflight：{msg}")

    if args.coverage_report and not run_requested:
        static_errors.append("--coverage-report 需要配合 --run 或 --gate 使用（静态模式不计算覆盖率）")

    for msg in warnings:
        print(f"[WARN] {msg}")
    for msg in static_errors:
        print(f"[FAIL] {msg}")

    print(f"[INFO] 静态检查：{len(static_errors)} 个错误，{len(warnings)} 个警告")

    if not run_requested:
        print("[SKIP] 未加 --run/--gate，命令级验证未执行（请如实标注“未执行”）")
        return finalize(1 if static_errors else 0)

    if static_errors and not args.run_anyway:
        print("[SKIP] 静态检查存在错误，已跳过命令级验证；修复后重试，或加 --run-anyway 强制执行")
        return finalize(1)

    # 按 gate / --include-release 选择命令
    if args.gate == "change":
        selected = [c for c in checks if c["required_for"] == "change"]
    elif args.gate == "release":
        selected = list(checks) + release_commands
    elif args.include_release:
        selected = list(checks) + list(release_commands)
    else:
        selected = list(checks)

    only = parse_name_filter(args.only)
    skip = parse_name_filter(args.skip)
    if only:
        known = {c["name"] for c in selected}
        unknown = sorted(only - known)
        if unknown:
            warnings.append(f"--only 指定了未选中/不存在的命令：{', '.join(unknown)}")
            print(f"[WARN] --only 指定了未选中/不存在的命令：{', '.join(unknown)}")
        selected = [c for c in selected if c["name"] in only]
    if skip:
        selected = [c for c in selected if c["name"] not in skip]

    if args.gate in {"change", "release"}:
        test_cmds = [c for c in selected if c["type"] in TEST_TYPES]
        if not test_cmds:
            msg = (
                f"gate={args.gate} 缺少测试类命令（unit/integration/e2e/smoke）；"
                "请按 skills/test-standard/SKILL.md 补齐 checks，或用 --allow-no-test 显式豁免（会记录在报告中）"
            )
            if args.allow_no_test:
                warnings.append(msg + "（已用 --allow-no-test 显式豁免）")
                notes.append(msg + "（已用 --allow-no-test 显式豁免）")
                print(f"[WARN] {msg}（已用 --allow-no-test 显式豁免）")
            else:
                static_errors.append(msg)
                print(f"[FAIL] {msg}")
                return finalize(1)
        else:
            print(f"[INFO] gate={args.gate} 测试类命令：{', '.join(c['name'] for c in test_cmds)}")

    if not selected:
        if args.allow_empty:
            notes.append("没有可执行命令，--allow-empty 放行")
            print("[SKIP] 没有可执行命令（--allow-empty 显式放行）")
            return finalize(1 if static_errors else 0)
        print("[FAIL] 没有可执行的验证命令：请在 .devstandard.json 配置 checks/release_commands，"
              "或显式加 --allow-empty（仅适用于明确无需命令验证的改动）")
        return finalize(1)

    passed = 0
    failed = 0
    for item in selected:
        result = run_command(item, project, args.timeout)
        results.append(result)
        if result["status"] == "pass":
            passed += 1
            print(f"[PASS] {item['name']}: {result['detail']}")
        else:
            failed += 1
            print(f"[FAIL] {item['name']}: {result['detail']}")
            if args.fail_fast:
                print("[STOP] 已按 --fail-fast 停止后续命令")
                break

    coverage_failed = False
    if args.coverage_report:
        cov_arg = Path(args.coverage_report).expanduser()
        if not cov_arg.is_absolute():
            candidate = project / cov_arg
            cov_arg = candidate if candidate.exists() else cov_arg.resolve()
        coverage_result = coverage_check.coverage_check(
            project, cov_arg, args.coverage_base, args.coverage_min
        )
        for err in coverage_result["errors"]:
            print(f"[FAIL] coverage：{err}")
        summary_cov = coverage_result.get("summary") or {}
        if summary_cov:
            pct = summary_cov.get("coverage_percent")
            pct_text = "无可统计改动行" if pct is None else f"{pct:.1f}%"
            print(
                f"[COVERAGE] {summary_cov.get('files', 0)} 个文件，改动 {summary_cov.get('changed_lines', 0)} 行，"
                f"覆盖 {summary_cov.get('covered_lines', 0)} 行 → {pct_text}（阈值 {coverage_result['min_percent']:.1f}%）"
            )
        for item in coverage_result.get("files", []):
            if item["coverage_percent"] < coverage_result["min_percent"]:
                print(
                    f"[FAIL] coverage：{item['path']} {item['covered_lines']}/{item['changed_lines']} 行 = "
                    f"{item['coverage_percent']:.1f}%"
                )
        coverage_failed = not coverage_result["ok"]

    print(f"\n[SUMMARY] 静态错误 {len(static_errors)}；命令通过 {passed}，失败 {failed}（已执行 {len(results)}/{len(selected)}）")
    if failed:
        print("[NEXT] 先查看失败命令的日志定位根因；同一错误修复 2 次仍失败时停止重试，用 loop_guard.py 记录并汇报")
    if coverage_failed:
        print("[NEXT] changed-lines 覆盖率未达标：补真实断言，或确认排除项后重跑；不得伪造报告")
    return finalize(1 if (failed or static_errors or coverage_failed) else 0)


if __name__ == "__main__":
    sys.exit(main())