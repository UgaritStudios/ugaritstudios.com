# rerun TN003 v2 render with a sane worker count (nproc reports the host, not the container quota), then the rest of run_all.sh
pkill -f run_all.sh; pkill -f render.py; sleep 3
cd /home/user/tn3 && rm -f segs/*.tmp.mp4
sed -i 's/render.py \$(nproc)/render.py 14/' run_all.sh
grep -n "render.py" run_all.sh
bash /home/user/tn3/run_all.sh
