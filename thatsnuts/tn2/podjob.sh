# job: Blender scenes for TN #2 (Eupalinos)
set -x
SHA=bed84482682fc3858ec2a81c454d446dd33bc141
cd /w/work && curl -sfL https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/$SHA/thatsnuts/tn2/eup3d.py -o eup3d.py
mkdir -p /w/out/b3d
for S in island miss line catch window channel pipe spring; do
  [ -f /w/out/b3d/tn3d_$S.mp4 ] && continue
  T0=$(date +%s)
  /w/blender/blender -b -P eup3d.py -- --scene $S --out /w/work/b3d --samples 32 --pct 100 --device GPU 2>&1 | grep --line-buffered -E "GPU_DEVICE|DEVICES|gpu err|NO GPU|Error|Traceback|NFR|DONE|Fra:.*0000 " 
  ffmpeg -y -loglevel error -framerate 30 -i /w/work/b3d/$S/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 -preset medium /w/out/b3d/tn3d_$S.mp4
  cp /w/work/b3d/track_$S.json /w/out/b3d/
  echo "SCENE $S seconds=$(( $(date +%s)-T0 )) frames=$(ls /w/work/b3d/$S | wc -l)"
done
cd /w/out && zip -q -r b3d.zip b3d && ls -la /w/out/b3d
