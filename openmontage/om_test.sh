#!/bin/bash
# OpenMontage real-footage search test on a Runpod pod. Env: DROP, JOB
exec > /w/log.txt 2>&1
set -x
[ -f /w/DONE ] && { sleep infinity; }
UP(){ curl -s -m 900 -X POST -H "Content-Type: application/octet-stream" --data-binary @"$1" "$DROP?job=$JOB&name=$2"; echo; }
( n=0; while true; do sleep 90; n=$((n+1)); cp /w/log.txt /w/hb.txt; UP /w/hb.txt log_hb$(printf %02d $n).txt; done ) &
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq ffmpeg git > /dev/null
cd /w && git clone -q https://github.com/calesthio/OpenMontage.git && cd OpenMontage && git checkout -q 2e003e65fa99a0f329478a2c1cdcf26bc481933a
python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt 2>&1 | tail -2
curl -sfL "$REPO/om_search.py" -o /w/om_search.py
.venv/bin/python /w/om_search.py
cd /w/out && for f in *.jpg *.txt; do [ -f "$f" ] && UP "$f" "$f"; done
for f in /w/out/clips_*.mp4; do [ -f "$f" ] && UP "$f" "$(basename $f)"; done
UP /w/log.txt run_log.txt
touch /w/DONE; sleep infinity
