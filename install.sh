#!/usr/bin/env sh
set -eu

REPO_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if ! command -v python3 >/dev/null 2>&1 && ! command -v python >/dev/null 2>&1; then
  echo "[FAIL] 未找到 python3/python，请先安装 Python 3。" >&2
  exit 1
fi
if ! command -v git >/dev/null 2>&1; then
  echo "[WARN] 未找到 git；部分接入/备份功能需要 Git。" >&2
fi

PROFILE_FILE=""
case "${SHELL:-}" in
  *zsh) PROFILE_FILE="$HOME/.zshrc" ;;
  *bash) PROFILE_FILE="$HOME/.bashrc" ;;
esac

echo "[OK] 标准目录：$REPO_DIR"
echo "请将以下内容加入你的 shell 配置文件（如 ~/.bashrc 或 ~/.zshrc）："
echo "export PATH=\"$REPO_DIR:\$PATH\""
if [ -n "$PROFILE_FILE" ]; then
  echo "未自动修改 $PROFILE_FILE；确认后可手动追加。"
fi
echo "或直接运行：python3 \"$REPO_DIR/scripts/devstd.py\" --help"
