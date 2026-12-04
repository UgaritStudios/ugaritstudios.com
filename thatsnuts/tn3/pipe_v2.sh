# pipeline for TN003 v2: verify the uploaded kit against the hash committed here, unpack, fetch the 7 Blender scenes from R2, run render/assemble/QA/upload (run_all.sh inside the kit)
set -x
EXP=fe482024715462554e4f39d6c5db5daf93514f46142e68bd3a31e4d891bff6ea
cd /w/in && cat kit_part_* > kit.tar.gz && echo "$EXP  kit.tar.gz" | sha256sum -c - || { echo HASH_MISMATCH; exit 1; }
tar xzf kit.tar.gz -C / && fc-cache -f
python3 -c 'import PIL,numpy,scipy' 2>/dev/null || pip install -q --break-system-packages pillow numpy scipy
pip install -q --break-system-packages boto3 faster-whisper >/dev/null 2>&1
cat > /w/work/r2up.py <<'PY'
import sys,os,boto3
from botocore.config import Config
s=boto3.client('s3',endpoint_url='https://41e0343493affbddb438324d222fb66c.r2.cloudflarestorage.com',aws_access_key_id=os.environ['AWS_ACCESS_KEY_ID'],aws_secret_access_key=os.environ['AWS_SECRET_ACCESS_KEY'],region_name='auto',config=Config(retries={'max_attempts':3}))
for p in sys.argv[2:]:
    k=sys.argv[1]+'/'+os.path.basename(p); s.upload_file(p,'ugarit-media',k); print('UP',k,os.path.getsize(p))
PY
PUB=https://pub-139353c0e2e24b309d3457db2e02e0c0.r2.dev/thatsnuts/003-kashagan
mkdir -p /home/user/tn3/b3d
for s in reef islandx complex ssc weld clad lines; do
  curl -sfL "$PUB/tn3d_$s.mp4" -o /home/user/tn3/b3d/tn3d_$s.mp4 && curl -sfL "$PUB/track_$s.json" -o /home/user/tn3/b3d/track_$s.json || echo "B3D_FAIL $s"
done
ls -la /home/user/tn3/b3d
N=$(python3 -c "
import os
n=os.cpu_count()
try:
    q,pd=open('/sys/fs/cgroup/cpu.max').read().split()
    if q!='max': n=min(n,max(1,int(int(q)/int(pd))))
except Exception: pass
print(min(n,30))")
echo WORKERS $N
sed -i "s/render.py \$(nproc)/render.py $N/" /home/user/tn3/run_all.sh
grep -n "render.py" /home/user/tn3/run_all.sh
bash /home/user/tn3/run_all.sh
