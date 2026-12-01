#!/bin/bash
# That's Nuts pod runner: setup, serve /w/out on :8888, then poll render-jobs branch for podjob.sh and run each new version.
mkdir -p /w/out /w/work; exec > /w/out/runner.log 2>&1; set -x
(cd /w/out && python3 -m http.server 8888 >/dev/null 2>&1 &)
nproc; nvidia-smi --query-gpu=name,memory.total --format=csv
export DEBIAN_FRONTEND=noninteractive
timeout 200 apt-get update -qq || { sed -i 's#http://[a-z.]*ubuntu.com#http://mirrors.edge.kernel.org#g' /etc/apt/sources.list /etc/apt/sources.list.d/*.sources 2>/dev/null; timeout 200 apt-get update -qq; }
timeout 400 apt-get install -y -qq ffmpeg xz-utils zip unzip libxrender1 libxi6 libxkbcommon0 libsm6 libgl1 libxxf86vm1 libxfixes3 libegl1 fontconfig >/dev/null
which ffmpeg || pip install -q --break-system-packages imageio-ffmpeg
python3 -c 'import PIL,numpy' || pip install -q --break-system-packages pillow numpy
B=/w/blender/blender
if [ ! -x $B ]; then
  curl -sL https://download.blender.org/release/Blender5.0/ -o /tmp/idx.html
  V=$(grep -o 'blender-5\.0\.[0-9]*-linux-x64\.tar\.xz' /tmp/idx.html | sort -V | tail -1)
  URL=https://download.blender.org/release/Blender5.0/$V
  [ -z "$V" ] && URL=https://download.blender.org/release/Blender4.5/blender-4.5.3-linux-x64.tar.xz
  echo BLENDER_URL $URL
  mkdir -p /w/bl && curl -sL $URL | tar -xJ -C /w/bl && ln -sfn $(ls -d /w/bl/blender-*) /w/blender
fi
$B --version | head -1
touch /w/out/READY
API=https://api.github.com/repos/UgaritStudios/ugaritstudios.com/contents/thatsnuts/tn2/podjob.sh?ref=render-jobs
last=""; n=0
set +x
while true; do
  J=$(curl -s -m 30 -H 'Accept: application/vnd.github+json' "$API")
  sha=$(echo "$J" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("sha",""))' 2>/dev/null)
  if [ -n "$sha" ] && [ "$sha" != "$last" ]; then
    n=$((n+1)); echo "JOB $n $sha $(date -u +%T)"
    echo "$J" | python3 -c 'import json,sys,base64; print(base64.b64decode(json.load(sys.stdin)["content"]).decode())' > /w/work/job$n.sh
    last=$sha
    (cd /w/work && bash job$n.sh > /w/out/job$n.log 2>&1; echo "EXIT $?" >> /w/out/job$n.log; touch /w/out/JOB${n}_DONE)
    echo "JOB $n done $(date -u +%T)"
  fi
  sleep 75
done
