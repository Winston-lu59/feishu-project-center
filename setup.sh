#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -c 'import sys; sys.exit("需要 Python 3.10 或更新版本") if sys.version_info < (3, 10) else None'
if ! command -v lark-cli >/dev/null; then
  command -v npm >/dev/null || { echo '请先安装 Node.js（含 npm）。'; exit 1; }
  lark_prefix="$HOME/.local/share/feishu-project-center"
  npm install --prefix "$lark_prefix" @larksuite/cli@1.0.100
  export PATH="$lark_prefix/node_modules/.bin:$PATH"
fi
python3 scripts/setup_center.py
