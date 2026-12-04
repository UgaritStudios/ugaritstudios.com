# upload the patched v2 videos (spliced tail) to R2, verifying hashes
set -x
cd /w/in && cat p1080_* > TN003_Kashagan_v2_1080p.mp4 && cat p720_* > TN003_Kashagan_v2_720p.mp4
echo "256f722475e2cce48d824ebfc68c41ec21ecd4c042996fbffb9a05dd4a2d81c6  TN003_Kashagan_v2_1080p.mp4
f4fdbf7d2e853ba6088ff88d7315e9bacf08aa19827757a0ab0ab24fafc39ee8  TN003_Kashagan_v2_720p.mp4" | sha256sum -c - || { echo HASH_MISMATCH; exit 1; }
pip install -q --break-system-packages boto3 >/dev/null 2>&1
cat > /w/work/r2up.py <<'PY'
import sys,os,boto3
from botocore.config import Config
s=boto3.client('s3',endpoint_url='https://41e0343493affbddb438324d222fb66c.r2.cloudflarestorage.com',aws_access_key_id=os.environ['AWS_ACCESS_KEY_ID'],aws_secret_access_key=os.environ['AWS_SECRET_ACCESS_KEY'],region_name='auto',config=Config(retries={'max_attempts':3}))
for p in sys.argv[2:]:
    k=sys.argv[1]+'/'+os.path.basename(p); s.upload_file(p,'ugarit-media',k); print('UP',k,os.path.getsize(p))
PY
python3 /w/work/r2up.py thatsnuts/003-kashagan/v2 TN003_Kashagan_v2_1080p.mp4 TN003_Kashagan_v2_720p.mp4
echo UPLOAD_DONE
