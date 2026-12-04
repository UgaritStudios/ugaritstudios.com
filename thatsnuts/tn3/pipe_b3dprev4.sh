# preview stills of the v3 Blender scenes -> R2 thatsnuts/003-kashagan/v3/prev3/
set -x
rm -rf /w/prev3; mkdir -p /w/work /w/prev3; cd /w/work
R=https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/3b3d709d6e6a8670366ef64cf7a5598c706863f8/thatsnuts/tn3
curl -sfL "$R/kas3d_v3.py" -o kas3d_v3.py; grep -c "hide_until(cabin, 200)" kas3d_v3.py || exit 1
pip install -q --break-system-packages boto3 >/dev/null 2>&1
cat > r2up.py <<'PY'
import sys,os,boto3
from botocore.config import Config
s=boto3.client('s3',endpoint_url='https://41e0343493affbddb438324d222fb66c.r2.cloudflarestorage.com',aws_access_key_id=os.environ['AWS_ACCESS_KEY_ID'],aws_secret_access_key=os.environ['AWS_SECRET_ACCESS_KEY'],region_name='auto',config=Config(retries={'max_attempts':3}))
for p in sys.argv[2:]:
    k=sys.argv[1]+'/'+os.path.basename(p); s.upload_file(p,'ugarit-media',k); print('UP',k,os.path.getsize(p))
PY
declare -A F=( [caspian]=60,170,330,520 [shallow]=40,150,300,400 [ridge]=40,150,250,320 [pores]=40,150,330,430 [rubber]=60,150,200,260 [h2s]=60,150,220,260 [flare]=60,150,240,320 [delay]=60,205,215,300 [membrane]=60,200,300,450 [bumper]=40,110,190,240 [swap]=40,125,215,330 [pan]=40,130,200,280 [esb]=60,120,200,235 [pressure]=40,120,200,260 )
for s in caspian shallow ridge pores rubber h2s flare delay membrane swap pan pressure; do
  /w/blender/blender -b -P kas3d_v3.py -- --scene $s --out /w/prev3 --samples 12 --pct 40 --device GPU --stills ${F[$s]} > /w/out/b3d_$s.log 2>&1; echo "$s exit $?"
  tail -3 /w/out/b3d_$s.log
done
python3 r2up.py thatsnuts/003-kashagan/v3/prev3 /w/prev3/*.png
touch /w/out/PREV_DONE4
