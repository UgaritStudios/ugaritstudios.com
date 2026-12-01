# job: Blender scenes only (GPU), 1280x720 12spp + OptiX denoise, upscaled to 1080p
set -x
cd /w/work
nvidia-smi --query-gpu=name,driver_version,utilization.gpu --format=csv
SHA=06ae2b3eb7e1589b32edbbeb5cfed94e1596310c
curl -sfL https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/$SHA/thatsnuts/tn2/eup3d.py -o eup3d.py
mkdir -p /w/out/b3d
( while [ ! -f /w/out/BLENDER_DONE ]; do { date -u +%T; nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader; for d in /w/work/b3d/*/; do echo "$d $(ls $d 2>/dev/null | wc -l)"; done; } > /w/out/progress.txt; sleep 20; done ) &
for S in island miss line catch window channel pipe spring; do
  [ -f /w/out/b3d/tn3d_$S.mp4 ] && continue
  T0=$(date +%s)
  /w/blender/blender -b -P eup3d.py -- --scene $S --out /w/work/b3d --samples 12 --pct 67 --device GPU > /w/out/bl_$S.log 2>&1
  ffmpeg -y -loglevel error -framerate 30 -i /w/work/b3d/$S/f_%04d.png -vf scale=1920:1080:flags=lanczos -c:v libx264 -pix_fmt yuv420p -crf 17 -preset fast /w/out/b3d/tn3d_$S.mp4
  cp /w/work/b3d/track_$S.json /w/out/b3d/
  echo "SCENE $S seconds=$(( $(date +%s)-T0 )) frames=$(ls /w/work/b3d/$S | wc -l)" >> /w/out/blender.txt
done
touch /w/out/BLENDER_DONE
ls -la /w/out/b3d
