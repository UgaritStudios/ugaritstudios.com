# 5-fps strips of every chapter-card transition -> R2 v3/strip/
set -x
cd /home/user/tn3; mkdir -p /w/strip
python3 - <<'PY'
import json,subprocess
plan=json.load(open('plan.json'))
for p in plan:
    if p['type']!='chapter': continue
    n=p['num'].split()[-1]; t=p['t']
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(max(0,t-0.2)),'-t','2.4','-i','TN003_Kashagan_v3_720p.mp4','-vf','fps=5,scale=320:-1,tile=6x2','-frames:v','1',f'/w/strip/strip_ch{n}.jpg'])
PY
pip install -q --break-system-packages boto3 >/dev/null 2>&1
python3 /w/work/r2up.py thatsnuts/003-kashagan/v3/strip /w/strip/*.jpg
