#!/usr/bin/env bash
set -Eeuo pipefail
cd /home/ubuntu/pump-kucoin-bot
# use shared venv
source /home/ubuntu/xrp-kucoin-bot/.venv/bin/activate
mkdir -p logs
# hand control to python; NO redirection to logs/<coin>.txt here
exec python main.py
