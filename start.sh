#!/usr/bin/env bash
# Jalankan seluruh lab IDOR v2. Ctrl+C untuk berhenti.
set -e
cd "$(dirname "$0")"
mkdir -p logs data
IP=$(hostname -I | awk '{print $1}')
IP=${IP:-127.0.0.1}

if ss -lnt 2>/dev/null | grep -qE ':(5000|9000) '; then
  echo "[i] Lab sepertinya sudah berjalan (port 5000/9000 terpakai)."
  echo "    Portal: http://$IP:5000   Target: http://$IP:9000"
  echo "    Hentikan dulu: fuser -k 5000/tcp 9000/tcp"
  exit 0
fi

python3 platform/app.py --initdb

python3 target/app.py > logs/target.log 2>&1 &
TPID=$!
PORT=5000 python3 platform/app.py > logs/platform.log 2>&1 &
PPID_=$!
PIDS="$TPID $PPID_"

if [ "${1:-}" != "--no-proxy" ]; then
  if [ -n "$DISPLAY" ]; then
    python3 tools/mini_repeater/mini_repeater.py > logs/mini_repeater.log 2>&1 &
    PIDS="$PIDS $!"
  else
    echo "[*] DISPLAY kosong: Mini Repeater berjalan dalam mode Web Console & Headless (:8081)."
    python3 tools/mini_repeater/mini_repeater.py --headless > logs/mini_repeater.log 2>&1 &
    PIDS="$PIDS $!"
  fi
fi

cleanup() { kill $PIDS 2>/dev/null || true; }
trap cleanup INT TERM EXIT

sleep 2
echo "------------------------------------------------------------"
echo " Portal peserta : http://$IP:5000"
echo " Target NusaMart: http://$IP:9000"
echo " Mini Repeater  : http://$IP:8081  (GUI Mini Repeater di desktop)"
echo " Login target   : budi / nusa2026"
echo "------------------------------------------------------------"
wait