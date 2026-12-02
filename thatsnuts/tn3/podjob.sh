# job 1: render the 7 Blender scenes for TN003 (720p, 12 spp, OptiX)
set -x
R=https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/render-jobs/thatsnuts/tn3
cd /w/work && curl -sfL "$R/kas3d.py?$(date +%s)" -o kas3d.py && wc -l kas3d.py
B=/w/blender/blender
mkdir -p /w/out/b3d /w/r3
echo "start $(date -u +%T)" > /w/out/progress.txt
for s in ssc reef islandx complex weld clad lines; do
  $B -b -P kas3d.py -- --scene $s --out /w/r3 --samples 12 --w 1280 --device GPU > /w/out/bl_$s.log 2>&1
  ffmpeg -v error -y -framerate 30 -i /w/r3/$s/f_%04d.png -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p /w/out/b3d/tn3d_$s.mp4
  cp /w/r3/track_$s.json /w/out/b3d/
  echo "$s done $(date -u +%T) $(ls /w/r3/$s | wc -l)" >> /w/out/progress.txt
done
cd /w/out && rm -f b3d.zip && zip -qr b3d.zip b3d && touch /w/out/B3D_DONE
