#!/usr/bin/env python3
"""changed-lines 覆盖率门禁：用真实覆盖报告（lcov / Cobertura XML / JaCoCo XML）核对改动行覆盖率。

原理：
1. 用 git 计算相对 --base 的新增/修改行（含未跟踪的新文件）；
2. 解析 lcov / Cobertura / JaCoCo 报告中的已覆盖行；
3. 只统计生产代码（默认源码扩展名；排除测试路径与 --exclude 正则），按 changed lines 计算覆盖率；
4. 默认阈值 70%，低于阈值退出 1。报告里没有出现的生产代码文件按 0 覆盖计算（不静默排除）。

用法：
    python coverage_check.py --project $HOME\\dev\\my-app --report coverage\\lcov.info --base v0.3.0
    python coverage_check.py --project $HOME\\dev\\my-app --report coverage.xml --base HEAD --min 70 --json-report cov.json

边界：脚本只核对已有报告，不替项目生成报告；没有报告时项目应在 TEST-PLAN 写明“未测量 + 原因”，不得伪造证书。
退出码：0 达标/无可统计改动行；1 未达标或参数/报告/git 错误。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

DEFAULT_EXTENSIONS = {
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue",
    ".py", ".java", ".kt", ".kts", ".go", ".cs", ".swift", ".dart",
}
TEST_PATH_RE = re.compile(r"(^|/)(tests?|__tests__|specs?)(/|$)|\.(test|spec)\.[^/]+$", re.IGNORECASE)
DEFAULT_MIN_PERCENT = 70.0


def read_text(path: Path, encoding: str = "utf-8-sig") -> str:
    return path.read_text(encoding=encoding)


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def parse_lcov(text: str) -> dict[str, set[int]]:
    data: dict[str, set[int]] = {}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("SF:"):
            current = line[3:].strip()
            data.setdefault(current, set())
        elif line.startswith("DA:") and current:
            parts = line[3:].split(",")
            if len(parts) < 2:
                continue
            try:
                line_no = int(parts[0])
                hits = float(parts[1])
            except ValueError:
                continue
            if hits > 0:
                data[current].add(line_no)
        elif line == "end_of_record":
            current = None
    return data


def parse_cobertura(root: ET.Element) -> dict[str, set[int]]:
    data: dict[str, set[int]] = {}
    for node in root.iter():
        if local_name(node.tag) != "class":
            continue
        filename = node.attrib.get("filename")
        if not filename:
            continue
        covered = data.setdefault(filename, set())
        for child in node.iter():
            if local_name(child.tag) != "line":
                continue
            number = child.attrib.get("number")
            hits = child.attrib.get("hits", "0")
            try:
                line_no = int(number)
                hit_count = float(hits)
            except (TypeError, ValueError):
                continue
            if hit_count > 0:
                covered.add(line_no)
    return data


def parse_jacoco(root: ET.Element) -> dict[str, set[int]]:
    data: dict[str, set[int]] = {}
    for pkg in root.iter():
        if local_name(pkg.tag) != "package":
            continue
        pkg_name = pkg.attrib.get("name", "").strip("/")
        for sf in list(pkg):
            if local_name(sf.tag) != "sourcefile":
                continue
            name = sf.attrib.get("name", "")
            if not name:
                continue
            rel = f"{pkg_name}/{name}" if pkg_name else name
            covered = data.setdefault(rel, set())
            for child in list(sf):
                if local_name(child.tag) != "line":
                    continue
                try:
                    line_no = int(child.attrib.get("nr"))
                    covered_lines = int(child.attrib.get("ci", "0"))
                except (TypeError, ValueError):
                    continue
                if covered_lines > 0:
                    covered.add(line_no)
    return data


def load_coverage(report_path: Path) -> tuple[str, dict[str, set[int]]]:
    if not report_path.is_file():
        raise ValueError(f"覆盖率报告不存在：{report_path}")
    text = read_text(report_path)
    if re.search(r"(?m)^SF:", text):
        return "lcov", parse_lcov(text)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f"覆盖率报告既不是 lcov 也不是合法 XML：{exc}") from exc
    root_name = local_name(root.tag)
    if root_name == "coverage":
        return "cobertura", parse_cobertura(root)
    if root_name == "report":
        return "jacoco", parse_jacoco(root)
    raise ValueError(f"不支持的 XML 覆盖率格式（根节点 <{root_name}>）；支持 lcov / Cobertura / JaCoCo")


def parse_diff(diff_text: str) -> dict[str, set[int]]:
    """解析 git diff --unified=0，返回 {新文件路径: 新增/修改行号集合}。"""
    changed: dict[str, set[int]] = {}
    current: str | None = None
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            raw = line[4:].strip()
            if raw == "/dev/null":
                current = None
                continue
            if raw.startswith("b/"):
                raw = raw[2:]
            current = raw.replace("\\", "/")
            changed.setdefault(current, set())
        elif line.startswith("@@") and current:
            match = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", line)
            if not match:
                continue
            start = int(match.group(1))
            count = int(match.group(2) or "1")
            if count > 0:
                changed[current].update(range(start, start + count))
    return changed


def find_git() -> str | None:
    found = shutil.which("git")
    if found:
        return found
    for candidate in (
        r"C:\Program Files\Git\cmd\git.exe",
        r"C:\Program Files\Git\bin\git.exe",
        "/usr/bin/git",
    ):
        if Path(candidate).is_file():
            return candidate
    return None


def git_changed_lines(project: Path, base: str) -> dict[str, set[int]]:
    git = find_git()
    if not git:
        raise RuntimeError("未找到 git 命令，无法计算 changed lines")
    proc = subprocess.run(
        [git, "-C", str(project), "-c", "core.quotepath=false", "diff", "--unified=0", "--no-color", base, "--"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git diff 失败（base={base}）：{proc.stderr.strip() or proc.stdout.strip()}")
    changed = parse_diff(proc.stdout)

    untracked = subprocess.run(
        [git, "-C", str(project), "-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if untracked.returncode == 0:
        for rel in untracked.stdout.splitlines():
            rel = rel.strip()
            if not rel:
                continue
            path = project / rel
            if not path.is_file():
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if "\x00" in content:
                continue
            line_count = len(content.splitlines())
            if line_count:
                changed.setdefault(rel.replace("\\", "/"), set()).update(range(1, line_count + 1))
    return changed


def normalize_cov_key(raw: str, project: Path) -> str:
    value = raw.replace("\\", "/").strip()
    while value.startswith("./"):
        value = value[2:]
    project_posix = project.resolve().as_posix().replace("\\", "/").rstrip("/")
    if value.lower().startswith(project_posix.lower() + "/"):
        value = value[len(project_posix) + 1:]
    return value.lstrip("/")


def coverage_for_path(changed_path: str, coverage: dict[str, set[int]]) -> set[int] | None:
    """按精确路径或路径后缀匹配覆盖报告中的文件；匹配不到返回 None（按 0 覆盖计）。"""
    matched: list[tuple[int, set[int]]] = []
    for raw, lines in coverage.items():
        key = raw.replace("\\", "/").strip()
        while key.startswith("./"):
            key = key[2:]
        key = key.lstrip("/")
        if key == changed_path or key.endswith("/" + changed_path) or changed_path.endswith("/" + key):
            matched.append((len(key), lines))
    if not matched:
        return None
    result: set[int] = set()
    for _, lines in matched:
        result.update(lines)
    return result


def should_include(path: str, extensions: set[str], exclude_patterns: list[re.Pattern]) -> bool:
    if Path(path).suffix.lower() not in extensions:
        return False
    if TEST_PATH_RE.search(path):
        return False
    for pattern in exclude_patterns:
        if pattern.search(path):
            return False
    return True


def coverage_check(
    project: Path,
    report_path: Path,
    base: str = "HEAD",
    min_percent: float = DEFAULT_MIN_PERCENT,
    extensions: set[str] | None = None,
    excludes: list[str] | None = None,
) -> dict:
    project = project.expanduser().resolve()
    report_path = report_path.expanduser().resolve()
    exts = {e.lower() if e.startswith(".") else "." + e.lower() for e in (extensions or DEFAULT_EXTENSIONS)}
    try:
        patterns = [re.compile(item) for item in (excludes or [])]
    except re.error as exc:
        return {"ok": False, "errors": [f"--exclude 正则非法：{exc}"], "summary": {}, "files": []}

    result: dict = {
        "ok": False,
        "project": str(project),
        "report": str(report_path),
        "base": base,
        "min_percent": float(min_percent),
        "format": None,
        "files": [],
        "errors": [],
        "summary": {},
    }
    if not project.is_dir():
        result["errors"].append(f"项目目录不存在：{project}")
        return result
    try:
        fmt, coverage = load_coverage(report_path)
        result["format"] = fmt
    except (OSError, ValueError) as exc:
        result["errors"].append(str(exc))
        return result

    try:
        changed = git_changed_lines(project, base)
    except (OSError, RuntimeError) as exc:
        result["errors"].append(str(exc))
        return result

    total_changed = 0
    total_covered = 0
    for path in sorted(changed):
        lines = changed[path]
        if not lines or not should_include(path, exts, patterns):
            continue
        cov_lines = coverage_for_path(normalize_cov_key(path, project), coverage)
        covered = sorted(ln for ln in lines if cov_lines is not None and ln in cov_lines)
        uncovered = sorted(ln for ln in lines if ln not in set(covered))
        total_changed += len(lines)
        total_covered += len(covered)
        pct = round(len(covered) * 100.0 / len(lines), 1)
        result["files"].append({
            "path": path,
            "changed_lines": len(lines),
            "covered_lines": len(covered),
            "coverage_percent": pct,
            "coverage_available": cov_lines is not None,
            "uncovered_lines": uncovered[:80],
            "uncovered_truncated": len(uncovered) > 80,
        })

    percent = round(total_covered * 100.0 / total_changed, 1) if total_changed else None
    meets = True if total_changed == 0 else (percent is not None and percent >= min_percent)
    result["summary"] = {
        "files": len(result["files"]),
        "changed_lines": total_changed,
        "covered_lines": total_covered,
        "coverage_percent": percent,
        "meets_target": meets,
    }
    result["ok"] = not result["errors"] and meets
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="dev-standard changed-lines 覆盖率门禁")
    parser.add_argument("--project", default=".", help="Git 项目目录（默认当前目录）")
    parser.add_argument("--report", required=True, help="覆盖率报告：lcov.info / Cobertura XML / JaCoCo XML")
    parser.add_argument("--base", default="HEAD", help="对比基准 git ref（默认 HEAD：未提交改动；已提交改动填改动前 commit/tag）")
    parser.add_argument("--min", type=float, default=DEFAULT_MIN_PERCENT, help="changed lines 最低覆盖率百分比（默认 70）")
    parser.add_argument("--exclude", default="", help="额外排除路径正则（逗号分隔）；测试目录/测试文件默认已排除")
    parser.add_argument("--extensions", default="", help="额外/自定义源码扩展名（逗号分隔，如 .ts,.vue）")
    parser.add_argument("--json-report", default=None, help="输出 JSON 覆盖率报告路径")
    args = parser.parse_args(argv)

    excludes = [item.strip() for item in args.exclude.split(",") if item.strip()]
    extensions = {item.strip() for item in args.extensions.split(",") if item.strip()} or None
    result = coverage_check(
        Path(args.project), Path(args.report), args.base, args.min, extensions, excludes
    )

    print(f"[COVERAGE] 项目：{result['project']}")
    print(f"[INFO] 报告：{result['report']}（{result.get('format') or '未知格式'}）；base={result['base']}；阈值 {result['min_percent']:.1f}%")
    for err in result["errors"]:
        print(f"[FAIL] {err}")
    for item in result["files"]:
        status = "OK" if item["coverage_percent"] >= result["min_percent"] else "LOW"
        note = "" if item["coverage_available"] else "（报告无该文件数据，按 0 覆盖计）"
        print(
            f"[{status}] {item['path']}: {item['covered_lines']}/{item['changed_lines']} 行 = "
            f"{item['coverage_percent']:.1f}%{note}"
        )
        if item["uncovered_lines"] and item["coverage_percent"] < result["min_percent"]:
            preview = ",".join(str(n) for n in item["uncovered_lines"][:20])
            more = "…" if len(item["uncovered_lines"]) > 20 else ""
            print(f"       未覆盖行：{preview}{more}")
    summary = result["summary"]
    if summary:
        if summary["changed_lines"] == 0:
            print("[INFO] 没有可统计的生产代码改动行（按源码扩展名与排除规则筛选后）；按通过处理")
        else:
            print(
                f"[SUMMARY] {summary['files']} 个文件，改动 {summary['changed_lines']} 行，"
                f"覆盖 {summary['covered_lines']} 行 → {summary['coverage_percent']:.1f}%（阈值 {result['min_percent']:.1f}%）"
            )
    if result["ok"]:
        print("[RESULT] PASS")
    else:
        print("[RESULT] FAIL — changed-lines 覆盖率未达标或执行出错")
        print("[NEXT] 先为未覆盖改动行补真实断言或确认该文件是否应排除；不要伪造成绩或将未测量写成通过")

    if args.json_report:
        report_path = Path(args.json_report).expanduser().resolve()
        try:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[REPORT] JSON 覆盖率报告：{report_path}")
        except OSError as exc:
            print(f"[FAIL] 无法写入覆盖率 JSON 报告：{exc}")
            return 1
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())