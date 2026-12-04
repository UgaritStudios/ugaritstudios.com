# full renders of the new v3 Blender scenes -> R2 thatsnuts/003-kashagan/v3/tn3d_<s>.mp4 + track_<s>.json
set -x
mkdir -p /w/work /w/full; cd /w/work
R=https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/3b3d709d6e6a8670366ef64cf7a5598c706863f8/thatsnuts/tn3
curl -sfL "$R/kas3d_v3.py" -o kas3d_v3.py || exit 1
pip install -q --break-system-packages boto3 >/dev/null 2>&1
cat > r2up.py <<'PY'
import sys,os,boto3
from botocore.config import Config
s=boto3.client('s3',endpoint_url='https://41e0343493affbddb438324d222fb66c.r2.cloudflarestorage.com',aws_access_key_id=os.environ['AWS_ACCESS_KEY_ID'],aws_secret_access_key=os.environ['AWS_SECRET_ACCESS_KEY'],region_name='auto',config=Config(retries={'max_attempts':3}))
for p in sys.argv[2:]:
    k=sys.argv[1]+'/'+os.path.basename(p); s.upload_file(p,'ugarit-media',k); print('UP',k,os.path.getsize(p))
PY
for s in caspian shallow pores ridge membrane delay flare swap pan pressure h2s rubber bumper esb; do
  t0=$(date +%s)
  rm -rf /w/full/$s; /w/blender/blender -b -P kas3d_v3.py -- --scene $s --out /w/full --samples 16 --pct 100 --device GPU > /w/out/full_$s.log 2>&1; echo "$s exit $? $(( $(date +%s)-t0 ))s"
  ffmpeg -y -loglevel error -framerate 30 -i /w/full/$s/f_%04d.png -c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p /w/full/tn3d_$s.mp4
  python3 r2up.py thatsnuts/003-kashagan/v3 /w/full/tn3d_$s.mp4 /w/full/track_$s.json
  rm -rf /w/full/$s; echo "$s" >> /w/out/FULL_PROGRESS
done
touch /w/out/FULL_DONE
