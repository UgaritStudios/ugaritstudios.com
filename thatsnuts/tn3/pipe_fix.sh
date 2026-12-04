set -x
EXP=180847b70be8430ff82188b2ed0b19159276e045915d8a8ae087ab9b6ba3c2b4
cd /w/in && echo "$EXP  kit_extra.tar.gz" | sha256sum -c - || { echo HASH_MISMATCH; exit 1; }
tar xzf kit_extra.tar.gz -C /
bash /home/user/tn3/run_all.sh
