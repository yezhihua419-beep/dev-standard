#!/usr/bin/env python3
"""发布物 / 安装包基础审计：防泄漏、体积异常与可疑目录检查。

用法：
    python artifact_audit.py --path $HOME\\dev\\my-app\\dist
    python artifact_audit.py --path $HOME\\dev\\my-app\\dist\\app.exe --max-mb 300

检查内容：
- 文件/目录/zip 类归档（.zip/.apk/.jar/.aab/.nupkg 等）中的敏感文件名与可疑目录；
- 总体积是否超过 --max-mb（默认 500MB）；解包目录（如 electron-builder 的 win-unpacked）是压缩前体积，
  未显式传 --max-mb 时超限按警告处理；
- 单个异常大文件、过多文件数、临时/日志/缓存文件告警（按类别聚合输出，每类只列少量明细）；
- 传入单个文件时打印 SHA-256。

校准规则（2026-12-29 真实安装包实测）：
- `.next` 等 Web 构建输出下的目录段是 URL 路由名（如 api/v1/downloads、read/storage），不按数据目录判错；
- `cookies` / `login data` 只按完整文件名匹配（如 Chrome 的 `Cookies`、`Login Data`），
  不误伤 `cookies.js` 等依赖源码文件；SSH 私钥仍按前缀匹配（id_rsa* / id_ed25519* / id_ecdsa*）。

注意：本脚本是规则扫描，不能替代人工复核，也不代表“绝对安全”。
退出码：0 无阻断错误；1 有阻断错误（或指定 --fail-on-warn 时有警告）。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ARCHIVE_SUFFIXES = {".zip", ".apk", ".jar", ".aab", ".nupkg", ".whl", ".xpi", ".vsix"}
ERROR_DIR_PARTS = {".git", ".ssh", ".aws", ".gnupg", "download", "downloads"}
WARN_DIR_PARTS = {
    "cache", "caches", "log", "logs", "tmp", "temp", "storage",
    "userdata", "user data", "node_modules", ".gradle", ".idea", ".vscode",
}
ERROR_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".kdbx", ".sqlite", ".sqlite3", ".db"}
WARN_SUFFIXES = {".log", ".bak", ".old", ".tmp", ".map", ".dmp", ".hprof"}
# SSH 私钥等前缀式敏感文件名
ERROR_FILE_PREFIXES = ("id_rsa", "id_ed25519", "id_ecdsa")
# 精确文件名匹配（小写）：浏览器/账号数据文件，避免把 cookies.js 之类源码文件误判为敏感文件
ERROR_EXACT_NAMES = {
    "web data", ".env", "local state",
    "cookies", "cookies-journal",
    "login data", "login data for account",
}
# Web 构建输出目录：其下的目录段对应 URL 路由（downloads / storage / cache 等），不是用户数据目录
ROUTE_TREE_DIRS = (".next",)
LARGE_FILE_WARN_BYTES = 100 * 1024 * 1024
MAX_FILES_WARN = 20000
DEFAULT_MAX_MB = 500.0
WARN_EXAMPLES_PER_GROUP = 3


def human_bytes(num: int) -> str:
    value = float(num)
    for unit in ["B", "KB", "MB", "GB"]:
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} GB"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify_path(rel_path: str):
    """返回 (errors, warnings) 列表。rel_path 使用 / 或 \\ 均可。"""
    errors: list[str] = []
    warnings: list[str] = []
    normalized = rel_path.replace("\\", "/").strip("/")
    parts = [p for p in normalized.split("/") if p and p != "."]
    lower_parts = [p.lower() for p in parts]
    if not parts:
        return errors, warnings

    # 目录段检查：进入 .next 等 Web 构建输出后跳过（其目录结构镜像 URL 路由），
    # 避免把 app/api/v1/downloads、read/storage 这类路由路径当成用户下载/数据目录。
    dir_parts = lower_parts
    for route_root in ROUTE_TREE_DIRS:
        if route_root in lower_parts:
            dir_parts = lower_parts[: lower_parts.index(route_root)]
            break
    for idx, part in enumerate(dir_parts):
        location = "/".join(dir_parts[: idx + 1])
        if part in ERROR_DIR_PARTS:
            errors.append(f"可疑目录/文件段 `{part}`：{location}")
        elif part in WARN_DIR_PARTS:
            warnings.append(f"开发/缓存/数据目录可能不应打包：{location}")

    name = lower_parts[-1]
    if name in ERROR_EXACT_NAMES or name.startswith(".env.") or name.startswith(ERROR_FILE_PREFIXES):
        errors.append(f"敏感文件：{normalized}")
    suffix = Path(name).suffix.lower()
    if suffix in ERROR_SUFFIXES:
        errors.append(f"敏感后缀 {suffix}：{normalized}")
    elif suffix in WARN_SUFFIXES:
        warnings.append(f"临时/日志/源码映射文件：{normalized}")
    return errors, warnings


def looks_like_unpacked_dir(path: Path) -> bool:
    """识别 electron-builder 类打包器的解包目录（体积为压缩前大小，不能直接和安装包比）。"""
    if not path.is_dir():
        return False
    if path.name.lower().endswith("unpacked"):
        return True
    try:
        has_exe = any(child.is_file() and child.suffix.lower() == ".exe" for child in path.iterdir())
    except OSError:
        has_exe = False
    return has_exe and (path / "resources" / "app").is_dir()


def warning_category(msg: str) -> str:
    if "源码映射文件" in msg and ".map" in msg:
        return "源码映射文件（.map）"
    if "node_modules" in msg:
        return "node_modules 依赖目录"
    if msg.startswith("开发/缓存/数据目录"):
        return "开发/缓存/数据目录"
    if msg.startswith("临时/日志"):
        return "临时/日志文件"
    if msg.startswith("总体积") or msg.startswith("解包目录总体积"):
        return "体积超限"
    if "大文件" in msg:
        return "大文件"
    if "文件总数" in msg:
        return "文件总数过多"
    if msg.startswith("无法读取"):
        return "无法读取"
    return "其他"


def inspect_archive(path: Path, errors: list[str], warnings: list[str], largest: list[tuple[int, str]]):
    try:
        with zipfile.ZipFile(path) as zf:
            infos = zf.infolist()
    except (zipfile.BadZipFile, OSError) as exc:
        warnings.append(f"无法读取归档内容（{exc}）；仅按普通文件检查")
        return 0, 0
    total = 0
    count = 0
    for info in infos:
        if info.is_dir():
            continue
        count += 1
        size = max(0, int(info.file_size))
        total += size
        e, w = classify_path(info.filename)
        errors.extend(e)
        warnings.extend(w)
        if size >= LARGE_FILE_WARN_BYTES:
            warnings.append(f"归档内大文件 {human_bytes(size)}：{info.filename}")
        largest.append((size, f"[归档内] {info.filename}"))
    return total, count


def audit_one(path: Path, max_mb: float | None, size_warn_only: bool, fail_on_warn: bool) -> tuple[int, int]:
    errors: list[str] = []
    warnings: list[str] = []
    largest: list[tuple[int, str]] = []
    print(f"\n=== 审计对象：{path} ===")

    if not path.exists():
        print(f"[FAIL] 路径不存在：{path}")
        return 1, 0

    unpacked_dir = max_mb is None and looks_like_unpacked_dir(path)
    effective_max_mb = DEFAULT_MAX_MB if max_mb is None else max_mb
    max_bytes = int(effective_max_mb * 1024 * 1024)
    total_size = 0
    file_count = 0

    if path.is_file():
        total_size = path.stat().st_size
        file_count = 1
        largest.append((total_size, path.name))
        print(f"[INFO] 单文件：{human_bytes(total_size)}")
        print(f"[INFO] SHA-256：{sha256_file(path)}")
        e, w = classify_path(path.name)
        errors.extend(e)
        warnings.extend(w)
        if path.suffix.lower() in ARCHIVE_SUFFIXES:
            arc_total, arc_count = inspect_archive(path, errors, warnings, largest)
            if arc_count:
                print(f"[INFO] 归档内解压后：{human_bytes(arc_total)}，{arc_count} 个文件")
    else:
        print(f"[INFO] 目录：{path}")
        if unpacked_dir:
            print("[INFO] 识别为解包目录：体积为压缩前大小，超限只告警；发布判定以安装包体积为准")
        for child in sorted(path.rglob("*")):
            if not child.is_file():
                continue
            try:
                size = child.stat().st_size
            except OSError as exc:
                warnings.append(f"无法读取大小：{child.relative_to(path)}（{exc}）")
                continue
            file_count += 1
            total_size += size
            rel = child.relative_to(path).as_posix()
            largest.append((size, rel))
            e, w = classify_path(rel)
            errors.extend(e)
            warnings.extend(w)
            if size >= LARGE_FILE_WARN_BYTES:
                warnings.append(f"单个大文件 {human_bytes(size)}：{rel}")
            if child.suffix.lower() in ARCHIVE_SUFFIXES:
                arc_total, arc_count = inspect_archive(child, errors, warnings, largest)
                if arc_count:
                    print(f"[INFO] 归档 {rel}：解压后 {human_bytes(arc_total)}，{arc_count} 个文件")

    # 体积与文件数
    if total_size > max_bytes:
        if size_warn_only:
            warnings.append(f"总体积 {human_bytes(total_size)} 超过上限 {effective_max_mb:.1f} MB（--size-warn-only）")
        elif unpacked_dir:
            warnings.append(
                f"解包目录总体积 {human_bytes(total_size)} 超过默认上限 {effective_max_mb:.1f} MB"
                "（压缩前体积，默认按警告处理；以安装包体积为准，需强制阻断请显式传 --max-mb）"
            )
        else:
            errors.append(f"总体积 {human_bytes(total_size)} 超过上限 {effective_max_mb:.1f} MB"
                          "（用 --max-mb 调整上限；如确属正常请说明原因）")
    if file_count > MAX_FILES_WARN:
        warnings.append(f"文件总数 {file_count} 超过 {MAX_FILES_WARN}，请确认是否夹带了缓存/依赖目录")

    # 去重并输出错误
    seen_err: list[str] = []
    for msg in errors:
        if msg not in seen_err:
            seen_err.append(msg)
    for msg in seen_err:
        print(f"[FAIL] {msg}")

    # 去重后按类别聚合警告，避免成百上千条依赖噪声淹没真正的告警
    seen_warn: list[str] = []
    for msg in warnings:
        if msg not in seen_warn:
            seen_warn.append(msg)
    if seen_warn:
        groups: dict[str, list[str]] = {}
        for msg in seen_warn:
            groups.setdefault(warning_category(msg), []).append(msg)
        print(f"\n[WARN] 共 {len(seen_warn)} 条（去重后），按类别聚合：")
        for category, msgs in groups.items():
            print(f"[WARN] - {category} ×{len(msgs)}")
            for sample in msgs[:WARN_EXAMPLES_PER_GROUP]:
                print(f"[WARN]     例：{sample}")
            if len(msgs) > WARN_EXAMPLES_PER_GROUP:
                print(f"[WARN]     其余 {len(msgs) - WARN_EXAMPLES_PER_GROUP} 条同类明细省略")

    print("\n[INFO] 最大文件 Top 10：")
    for size, label in sorted(largest, reverse=True)[:10]:
        print(f"  {human_bytes(size):>10}  {label}")

    print(f"\n[SUMMARY] 总体积 {human_bytes(total_size)}；文件数 {file_count}；"
          f"错误 {len(seen_err)}；警告 {len(seen_warn)}")
    blocked = bool(seen_err) or (fail_on_warn and bool(seen_warn))
    if blocked:
        reason = "不得发布，先修复上述错误" if seen_err else "存在警告（--fail-on-warn），先处理上述警告"
        print(f"[RESULT] FAIL — {reason}")
    else:
        print("[RESULT] PASS — 未命中阻断规则，仍需人工复核")
    return (1 if blocked else 0), len(seen_warn)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="发布物/安装包防泄漏与体积审计")
    parser.add_argument("--path", required=True, nargs="+", help="一个或多个文件/目录")
    parser.add_argument("--max-mb", type=float, default=None,
                        help="总体积上限 MB（默认 500；解包目录未显式指定时超限只告警）")
    parser.add_argument("--size-warn-only", action="store_true", help="体积超限只警告不阻断")
    parser.add_argument("--fail-on-warn", action="store_true", help="有警告也返回失败")
    args = parser.parse_args(argv)

    exit_code = 0
    for raw in args.path:
        code, _ = audit_one(Path(raw).expanduser().resolve(), args.max_mb, args.size_warn_only, args.fail_on_warn)
        exit_code = max(exit_code, code)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())