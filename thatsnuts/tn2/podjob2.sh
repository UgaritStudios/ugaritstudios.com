# job: 2D render of non-Blender shots for TN #2
set -x
cd /w/work
curl -sfL "https://d2ol7oe51mr4n9.cloudfront.net/user_3MUMP68IGLQtxb2iaHlyGf8Qjla/40d2d2b0-3403-4e44-83d7-f4af03267149.zip" -o b2d.zip; ls -la b2d.zip
mkdir -p /home/user && unzip -oq b2d.zip -d /home/user
mkdir -p /usr/share/fonts/truetype/higgsfield && cp /home/user/tn2/fontx/*.ttf /usr/share/fonts/truetype/higgsfield/
python3 -c 'import PIL,numpy' || pip install -q --break-system-packages pillow numpy
pip install -q --break-system-packages pillow numpy 2>&1 | tail -1
Q=$(cut -d' ' -f1 /sys/fs/cgroup/cpu.max 2>/dev/null); P=$(cut -d' ' -f2 /sys/fs/cgroup/cpu.max 2>/dev/null)
if [ -n "$Q" ] && [ "$Q" != max ]; then NW=$((Q/P)); else NW=$(nproc); fi; [ $NW -gt 32 ] && NW=32; echo WORKERS $NW
cd /home/user/tn2 && mkdir -p segs
IDS=$(python3 -c "import json;print(' '.join(str(p['i']) for p in json.load(open('plan.json')) if p['type']!='vlab'))")
T0=$(date +%s)
python3 render.py $NW $IDS > /w/out/render.log 2>&1
echo RENDER_SECONDS $(( $(date +%s)-T0 )); grep -c "'ok'" /w/out/render.log; grep ERR /w/out/render.log | head
python3 drift.py > /w/out/drift.log 2>&1; tail -2 /w/out/drift.log
cd /home/user/tn2 && zip -q -0 -r /w/out/segs.zip segs && ls -la /w/out/segs.zip
