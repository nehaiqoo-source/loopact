#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")/agents" || exit 1
exec uv run --python 3.12 --with-requirements requirements.txt python -B mailbox_start.py
