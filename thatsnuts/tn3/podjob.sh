# job: render the 7 Blender scenes for TN003 (720p, 12 spp, OptiX), then upload to R2 (lean pipeline)
set -x
R=https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/render-jobs/thatsnuts/tn3
cd /w/work && curl -sfL "$R/kas3d.py?$(date +%s)" -o kas3d.py && wc -l kas3d.py
B=/w/blender/blender
pip install -q --break-system-packages boto3 >/dev/null 2>&1
cat > /w/work/r2up.py <<'PY'
import sys,os,boto3
from botocore.config import Config
s=boto3.client('s3',endpoint_url='https://41e0343493affbddb438324d222fb66c.r2.cloudflarestorage.com',aws_access_key_id=os.environ['AWS_ACCESS_KEY_ID'],aws_secret_access_key=os.environ['AWS_SECRET_ACCESS_KEY'],region_name='auto',config=Config(retries={'max_attempts':3}))
for p in sys.argv[2:]:
    k=sys.argv[1]+'/'+os.path.basename(p); s.upload_file(p,'ugarit-media',k); print('UP',k,os.path.getsize(p))
PY
echo test > /w/work/r2test.txt; python3 /w/work/r2up.py thatsnuts/003-kashagan /w/work/r2test.txt > /w/out/r2test.log 2>&1; cat /w/out/r2test.log
mkdir -p /w/out/b3d /w/r3
echo "start $(date -u +%T)" > /w/out/progress.txt
for s in ssc reef islandx complex weld clad lines; do
  $B -b -P kas3d.py -- --scene $s --out /w/r3 --samples 12 --w 1280 --device GPU > /w/out/bl_$s.log 2>&1
  ffmpeg -v error -y -framerate 30 -i /w/r3/$s/f_%04d.png -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p /w/out/b3d/tn3d_$s.mp4
  cp /w/r3/track_$s.json /w/out/b3d/
  echo "$s done $(date -u +%T) $(ls /w/r3/$s | wc -l)" >> /w/out/progress.txt
  python3 /w/work/r2up.py thatsnuts/003-kashagan /w/out/b3d/tn3d_$s.mp4 /w/out/b3d/track_$s.json >> /w/out/r2up.log 2>&1
done
touch /w/out/B3D_DONE
python3 /w/work/r2up.py thatsnuts/003-kashagan /w/out/progress.txt >> /w/out/r2up.log 2>&1
