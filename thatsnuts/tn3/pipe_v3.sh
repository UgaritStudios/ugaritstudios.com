# TN003 v3: kit2 from R2 (hash-checked) + overlay ov3 (plan v3, new nut, shots_e/f, run_all v3) + all Blender clips from R2
set -x
EXP=fe482024715462554e4f39d6c5db5daf93514f46142e68bd3a31e4d891bff6ea
OV=51a2e4f3b328d702996f9864d9e0ed319533da5bd5d1c63fb7263b0d156c4596
PUB=https://pub-139353c0e2e24b309d3457db2e02e0c0.r2.dev/thatsnuts/003-kashagan
cd /w/in && curl -sfL $PUB/kit.tar.gz -o kit.tar.gz && echo "$EXP  kit.tar.gz" | sha256sum -c - || { echo KIT_HASH_MISMATCH; exit 1; }
echo "$OV  ov3.tar.gz" | sha256sum -c - || { echo OV_HASH_MISMATCH; exit 1; }
tar xzf kit.tar.gz -C / && tar xzf ov3.tar.gz -C / && fc-cache -f
python3 -c 'import PIL,numpy,scipy' 2>/dev/null || pip install -q --break-system-packages pillow numpy scipy
pip install -q --break-system-packages boto3 faster-whisper >/dev/null 2>&1
cat > /w/work/r2up.py <<'PY'
import sys,os,boto3
from botocore.config import Config
s=boto3.client('s3',endpoint_url='https://41e0343493affbddb438324d222fb66c.r2.cloudflarestorage.com',aws_access_key_id=os.environ['AWS_ACCESS_KEY_ID'],aws_secret_access_key=os.environ['AWS_SECRET_ACCESS_KEY'],region_name='auto',config=Config(retries={'max_attempts':3}))
for p in sys.argv[2:]:
    k=sys.argv[1]+'/'+os.path.basename(p); s.upload_file(p,'ugarit-media',k); print('UP',k,os.path.getsize(p))
PY
mkdir -p /home/user/tn3/b3d
for s in reef islandx complex ssc weld clad lines; do
  curl -sfL "$PUB/tn3d_$s.mp4" -o /home/user/tn3/b3d/tn3d_$s.mp4 && curl -sfL "$PUB/track_$s.json" -o /home/user/tn3/b3d/track_$s.json || echo "B3D_FAIL $s"
done
for s in caspian shallow pores ridge membrane delay flare swap pan pressure h2s rubber bumper esb; do
  curl -sfL "$PUB/v3/tn3d_$s.mp4" -o /home/user/tn3/b3d/tn3d_$s.mp4 && curl -sfL "$PUB/v3/track_$s.json" -o /home/user/tn3/b3d/track_$s.json || echo "B3D_FAIL $s"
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

