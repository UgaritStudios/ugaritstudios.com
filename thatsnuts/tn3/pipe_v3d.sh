# TN003 v3 round 2: overlay ov3d on the already-unpacked kit, re-render (content-hash cache), assemble, QA, upload
set -x
OV=e2fef2b3cb67c1935e59dad89c38655881ee7e554b08a8c4e687878b46530402
cd /w/in && echo "$OV  ov3d.tar.gz" | sha256sum -c - || { echo OV_HASH_MISMATCH; exit 1; }
tar xzf ov3d.tar.gz -C / && rm -f /home/user/review/sheet_*.jpg
cd /home/user/tn3
python3 -c "import json;[__import__('os').remove(f'segs/s{p[\"i\"]:03d}.mp4.key') for p in json.load(open('plan.json')) if p['type']=='badges' and __import__('os').path.exists(f'segs/s{p[\"i\"]:03d}.mp4.key')]"
N=$(python3 -c "
import os
n=os.cpu_count()
try:
    q,pd=open('/sys/fs/cgroup/cpu.max').read().split()
    if q!='max': n=min(n,max(1,int(int(q)/int(pd))))
except Exception: pass
print(min(n,30))")
sed -i "s/render.py \$(nproc)/render.py $N/" run_all.sh
bash run_all.sh
