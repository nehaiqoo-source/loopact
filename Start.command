#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")" || exit 1
url=http://127.0.0.1:8743
if curl -fsS "$url/api/state" | grep -q '"people"'; then
  open "$url"
  exit
fi
(sleep 1; open "$url") &
exec python3 -B server.py
