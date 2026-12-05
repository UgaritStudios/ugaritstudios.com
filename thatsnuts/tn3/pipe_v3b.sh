# TN003 v3 round 2: overlay ov3b on the already-unpacked kit, re-render (content-hash cache), assemble, QA, upload
set -x
OV=4079e771bacf7efcfcacf050774f10212a07a039b227a19dbfcbd90f48cd16bb
cd /w/in && echo "$OV  ov3b.tar.gz" | sha256sum -c - || { echo OV_HASH_MISMATCH; exit 1; }
tar xzf ov3b.tar.gz -C / && rm -f /home/user/review/sheet_*.jpg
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
