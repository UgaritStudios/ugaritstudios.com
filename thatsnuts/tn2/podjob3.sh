# job: wait for inputs, render vlab+chapters, drift, assemble, burn captions, 720p, shorts, review sheets
set -x
# re-render fixed catch scene first
cd /w/work && curl -sfL https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/c215e58d9c7acca1f9c6efa6b448ce58583e9eed/thatsnuts/tn2/eup3d.py -o eup3d.py && rm -rf /w/work/b3d/catch && /w/blender/blender -b -P eup3d.py -- --scene catch --out /w/work/b3d --samples 12 --pct 67 --device GPU > /w/out/bl_catch2.log 2>&1 && ffmpeg -y -loglevel error -framerate 30 -i /w/work/b3d/catch/f_%04d.png -vf scale=1920:1080:flags=lanczos -c:v libx264 -pix_fmt yuv420p -crf 17 -preset fast /w/out/b3d/tn3d_catch.mp4 && cp /w/work/b3d/track_catch.json /w/out/b3d/ && echo CATCH2_OK
U=https://d2ol7oe51mr4n9.cloudfront.net/user_3MUMP68IGLQtxb2iaHlyGf8Qjla/3fea8803-c2c7-4a82-9178-48a562e17ccb.zip
for k in $(seq 1 150); do c=$(curl -s -o /dev/null -w "%{http_code}" -r 0-10 $U); [ "$c" = "206" ] || [ "$c" = "200" ] && break; sleep 30; done
cd /w/work && curl -sfL "https://d2ol7oe51mr4n9.cloudfront.net/user_3MUMP68IGLQtxb2iaHlyGf8Qjla/40d2d2b0-3403-4e44-83d7-f4af03267149.zip" -o b2d.zip && curl -sfL $U -o fin.zip; ls -la *.zip
mkdir -p /home/user && unzip -oq b2d.zip -d /home/user && unzip -oq fin.zip -d /home/user/tn2
mkdir -p /usr/share/fonts/truetype/higgsfield && cp /home/user/tn2/fontx/*.ttf /usr/share/fonts/truetype/higgsfield/ && fc-cache -f >/dev/null 2>&1
pip install -q --break-system-packages pillow numpy 2>&1 | tail -1
mkdir -p /home/user/tn2/b3d && cp /w/out/b3d/* /home/user/tn2/b3d/
cd /home/user/tn2 && python3 -c "import json;p=json.load(open('plan.json'));p[38]['ev']['l0']=9.46;p[53]['speed']=0.55;p[61]['labels'][0][0]='meet';p[73]['ev']['o0']=5.3;json.dump(p,open('plan.json','w'),indent=0)"
cd /home/user/tn2 && ffmpeg -v error -y -i mix.flac mix.wav
NW=$(nproc); [ $NW -gt 16 ] && NW=16
IDS=$(python3 -c "import json,os;print(' '.join(str(p['i']) for p in json.load(open('plan.json')) if p['type'] in ('vlab','chapter') or not os.path.exists('segs/s%03d.mp4'%p['i'])))")
echo RENDER_IDS $IDS
python3 render.py $NW $IDS > /w/out/render2.log 2>&1; grep -E "ERR|Trace" /w/out/render2.log | head
sed -i "s/Pool(4)/Pool($NW)/" drift.py; python3 drift.py > /w/out/drift.log 2>&1; tail -1 /w/out/drift.log
python3 -c "
import json;p=json.load(open('plan.json'))
open('concat.txt','w').write(''.join(\"file 'segs/s%03d.mp4'\n\"%x['i'] for x in p))"
ffmpeg -v error -y -f concat -safe 0 -i concat.txt -c copy master_v.mp4
ffmpeg -v error -y -i master_v.mp4 -i mix.wav -c:v copy -c:a aac -b:a 192k -shortest master_nocap.mp4
ffmpeg -v error -y -i master_v.mp4 -i mix.wav -vf "ass=captions.ass:fontsdir=/usr/share/fonts/truetype/higgsfield" -c:v libx264 -preset veryfast -crf 22 -maxrate 2.3M -bufsize 4.6M -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest -threads 0 /w/out/TN002_Eupalinos_v1_1080p.mp4
ffmpeg -v error -y -i /w/out/TN002_Eupalinos_v1_1080p.mp4 -vf scale=1280:720 -c:v libx264 -preset veryfast -crf 23 -c:a copy -movflags +faststart /w/out/TN002_Eupalinos_v1_720p.mp4
python3 sh.py > /w/out/shorts.log 2>&1; cp TN002_S*_v1.mp4 TN002_S*_cover.jpg /w/out/ ; cat /w/out/shorts.log
mkdir -p rv && rm -f rv/*.jpg
ffmpeg -v error -i /w/out/TN002_Eupalinos_v1_720p.mp4 -vf "fps=1,scale=320:180,drawtext=fontfile=/usr/share/fonts/truetype/higgsfield/Montserrat-ExtraBold.ttf:text='%{pts\:hms}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=8x8" rv/sheet_%02d.jpg
cd rv && zip -q /w/out/review_sheets.zip *.jpg; ls | wc -l
ffprobe -v error -show_entries format=duration,size -of csv=p=0 /w/out/TN002_Eupalinos_v1_1080p.mp4
touch /w/out/FINAL_DONE
