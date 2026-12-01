# job: Blender scenes (background, GPU) + 2D render (CPU) for TN #2
set -x
cd /w/work
nvidia-smi --query-gpu=name,driver_version --format=csv
SHA=7b1930b97c42463206725d3ae11dd1effd84f6d7
curl -sfL https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/$SHA/thatsnuts/tn2/eup3d.py -o eup3d.py
mkdir -p /w/out/b3d
( for S in island miss line catch window channel pipe spring; do
    [ -f /w/out/b3d/tn3d_$S.mp4 ] && continue
    T0=$(date +%s)
    /w/blender/blender -b -P eup3d.py -- --scene $S --out /w/work/b3d --samples 24 --pct 100 --device GPU > /w/out/bl_$S.log 2>&1
    ffmpeg -y -loglevel error -framerate 30 -i /w/work/b3d/$S/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 -preset fast /w/out/b3d/tn3d_$S.mp4
    cp /w/work/b3d/track_$S.json /w/out/b3d/
    echo "SCENE $S seconds=$(( $(date +%s)-T0 )) frames=$(ls /w/work/b3d/$S | wc -l)" >> /w/out/blender.txt
  done; touch /w/out/BLENDER_DONE ) &
( while [ ! -f /w/out/BLENDER_DONE ]; do for d in /w/work/b3d/*/; do echo "$(date -u +%T) $d $(ls $d 2>/dev/null | wc -l)"; done > /w/out/progress.txt; sleep 30; done ) &
curl -sfL "https://d2ol7oe51mr4n9.cloudfront.net/user_3MUMP68IGLQtxb2iaHlyGf8Qjla/40d2d2b0-3403-4e44-83d7-f4af03267149.zip" -o b2d.zip; ls -la b2d.zip
mkdir -p /home/user && unzip -oq b2d.zip -d /home/user
mkdir -p /usr/share/fonts/truetype/higgsfield && cp /home/user/tn2/fontx/*.ttf /usr/share/fonts/truetype/higgsfield/
pip install -q --break-system-packages pillow numpy 2>&1 | tail -1
Q=$(cut -d' ' -f1 /sys/fs/cgroup/cpu.max 2>/dev/null); P=$(cut -d' ' -f2 /sys/fs/cgroup/cpu.max 2>/dev/null)
if [ -n "$Q" ] && [ "$Q" != max ]; then NW=$((Q/P)); else NW=$(nproc); fi; [ $NW -gt 32 ] && NW=32; NW=$((NW-2)); echo WORKERS $NW
cd /home/user/tn2 && mkdir -p segs
IDS=$(python3 -c "import json;print(' '.join(str(p['i']) for p in json.load(open('plan.json')) if p['type']!='vlab'))")
T0=$(date +%s)
python3 render.py $NW $IDS > /w/out/render.log 2>&1
echo RENDER_SECONDS $(( $(date +%s)-T0 )); grep -c "'ok'" /w/out/render.log; grep ERR /w/out/render.log | head
python3 drift.py > /w/out/drift.log 2>&1; tail -2 /w/out/drift.log
touch /w/out/R2D_DONE
wait
ls -la /w/out/b3d
