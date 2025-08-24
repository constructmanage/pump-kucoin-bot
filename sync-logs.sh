#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob

SRC_DIR="/home/ubuntu/xrp-kucoin-bot/logs"
DEST="Whitenight@ssh.pythonanywhere.com:/home/Whitenight/bot-logs/xrp/"
KEY="/home/ubuntu/.ssh/pa_sync"

# trust PA host to avoid interactive prompts
ssh-keyscan -H ssh.pythonanywhere.com >> /home/ubuntu/.ssh/known_hosts 2>/dev/null || true

files=("$SRC_DIR"/*)
# nothing to send? exit quietly
[ ${#files[@]} -gt 0 ] || exit 0

scp -q -i "$KEY" \
  -o PreferredAuthentications=publickey -o PasswordAuthentication=no \
  "${files[@]}" "$DEST"
