# pipeline for TN003: verify the uploaded kit against the hash committed here, unpack, run the render/assemble/upload steps (run_all.sh inside the kit)
set -x
EXP=50a6be086dee6d6e52df2d859ce150460dfc4a46140d1c51dfd7da9226eb2481
cd /w/in && cat kit_part_* > kit.tar.gz && echo "$EXP  kit.tar.gz" | sha256sum -c - || { echo HASH_MISMATCH; exit 1; }
tar xzf kit.tar.gz -C / && fc-cache -f
python3 -c 'import PIL,numpy,scipy' 2>/dev/null || pip install -q --break-system-packages pillow numpy scipy
pip install -q --break-system-packages boto3 >/dev/null 2>&1
bash /home/user/tn3/run_all.sh
