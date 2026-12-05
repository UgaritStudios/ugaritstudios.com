# TN003 v3 round 2: overlay ov3c on the already-unpacked kit, re-render (content-hash cache), assemble, QA, upload
set -x
OV=067dd028ba1ea1e62fa13897ea473e89a25cf2d83698b11ad5b7eba255bfec26
cd /w/in && echo "$OV  ov3c.tar.gz" | sha256sum -c - || { echo OV_HASH_MISMATCH; exit 1; }
tar xzf ov3c.tar.gz -C / && rm -f /home/user/review/sheet_*.jpg
cd /home/user/tn3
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
