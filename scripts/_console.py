"""控制台编码兼容：Windows 管道/重定向时也统一输出 UTF-8，避免 UnicodeEncodeError。"""
from __future__ import annotations

import sys


def enable_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
