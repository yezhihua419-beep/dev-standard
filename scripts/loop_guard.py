#!/usr/bin/env python3
"""防死循环重试保护：同一动作 + 同一错误签名达到上限后拒绝继续尝试。

用法：
    # 执行某动作前记录一次尝试（允许最多 3 次）
    python loop_guard.py --action "gradlew test" --signature "test_login_failed" --max 3

    # 动作成功后清零该记录
    python loop_guard.py --action "gradlew test" --signature "test_login_failed" --reset

    # 清空整个状态文件
    python loop_guard.py --reset-all

退出码：0 允许继续（或清零成功）；2 已达上限，应停止并诊断。
注意：signature 应是稳定的错误摘要（如测试名 + 异常类型），不要带时间戳/随机数。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


def load_state(path: Path):
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[FAIL] 状态文件无法解析：{path}（{exc}）")
        print("[NEXT] 请先查看该文件内容或手动备份后修复，不要静默重置计数")
        sys.exit(1)
    if not isinstance(data, dict):
        print(f"[FAIL] 状态文件顶层必须是对象：{path}")
        sys.exit(1)
    return data


def save_state(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="防死循环重试保护")
    parser.add_argument("--state", default=".agent-loop.json", help="状态文件（默认 .agent-loop.json）")
    parser.add_argument("--action", help="正在执行的动作，例如 pytest / gradlew test")
    parser.add_argument("--signature", help="稳定的错误签名，例如 test_login_failed")
    parser.add_argument("--max", type=int, default=3, help="最多允许尝试次数（默认 3）")
    parser.add_argument("--reset", action="store_true", help="清零当前 action+signature 的计数")
    parser.add_argument("--reset-all", action="store_true", help="清空整个状态文件")
    args = parser.parse_args(argv)

    state_path = Path(args.state).expanduser().resolve()
    state = load_state(state_path)

    if args.reset_all:
        save_state(state_path, {})
        print(f"[OK] 已清空重试状态：{state_path}")
        return 0

    if args.max < 1:
        print("[FAIL] --max 必须 >= 1")
        return 1
    if not args.action or not args.signature:
        print("[FAIL] 需要提供 --action 和 --signature（或使用 --reset-all）")
        return 1

    key = f"{args.action}::{args.signature}"
    if args.reset:
        state.pop(key, None)
        save_state(state_path, state)
        print(f"[OK] 已清零：{key}")
        return 0

    now = datetime.now().isoformat(timespec="seconds")
    entry = state.get(key) if isinstance(state.get(key), dict) else {}
    try:
        count = int(entry.get("count", 0))
    except (TypeError, ValueError):
        count = 0

    if count >= args.max:
        print(f"[STOP] 同一动作与错误已记录 {count} 次，达到上限 {args.max}：{key}")
        print("[NEXT] 不要继续盲目重试。先检查日志、进程状态、线程/内存/锁、依赖与假设，")
        print("       向用户说明诊断结果；改变思路后再用 --reset 清零计数重试。")
        return 2

    count += 1
    entry.update({
        "action": args.action,
        "signature": args.signature,
        "count": count,
        "first_at": entry.get("first_at") or now,
        "last_at": now,
    })
    state[key] = entry
    save_state(state_path, state)

    print(f"[ALLOW] 第 {count}/{args.max} 次尝试：{key}")
    if count >= args.max:
        print("[WARN] 这是最后一次允许尝试；若仍失败，下一步必须停止重试并做根因诊断。")
    return 0


if __name__ == "__main__":
    sys.exit(main())