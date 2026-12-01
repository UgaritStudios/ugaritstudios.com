# job: QA round-1 fixes -> re-render changed shots, re-assemble, shorts, review sheets (v1 rev)
set -x
cd /home/user/tn2 && curl -sfL https://d2ol7oe51mr4n9.cloudfront.net/user_3MUMP68IGLQtxb2iaHlyGf8Qjla/7b6efe7f-994a-4ab8-8658-1a4e3dbec261.zip -o /w/work/r2.zip && unzip -oq /w/work/r2.zip -d /home/user/tn2 && ls -la plan.json shots_g.py
rm -f /w/out/FINAL_DONE /w/out/R2_DONE
for i in 31 34 39 46 48 55 56 60 61 72 82 86 90; do rm -f segs/s0$i.mp4 segs/s0$i.mp4.key segs/s0$i.mp4.drift; done
NW=$(nproc); [ $NW -gt 16 ] && NW=16
python3 render.py $NW 31 34 39 46 48 55 56 60 61 72 82 86 90 > /w/out/render3.log 2>&1; grep -E "ERR|Trace" /w/out/render3.log | head
python3 drift.py > /w/out/drift3.log 2>&1; tail -1 /w/out/drift3.log
ffmpeg -v error -y -f concat -safe 0 -i concat.txt -c copy master_v.mp4
ffmpeg -v error -y -i master_v.mp4 -i mix.wav -c:v copy -c:a aac -b:a 192k -shortest master_nocap.mp4
ffmpeg -v error -y -i master_v.mp4 -i mix.wav -vf "ass=captions.ass:fontsdir=/usr/share/fonts/truetype/higgsfield" -c:v libx264 -preset veryfast -crf 22 -maxrate 2.3M -bufsize 4.6M -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest -threads 0 /w/out/TN002_Eupalinos_v1_1080p.mp4
ffmpeg -v error -y -i /w/out/TN002_Eupalinos_v1_1080p.mp4 -vf scale=1280:720 -c:v libx264 -preset veryfast -crf 23 -c:a copy -movflags +faststart /w/out/TN002_Eupalinos_v1_720p.mp4
python3 sh.py > /w/out/shorts.log 2>&1; cp TN002_S*_v1.mp4 TN002_S*_cover.jpg /w/out/ ; cat /w/out/shorts.log
rm -rf rv && mkdir -p rv
ffmpeg -v error -i /w/out/TN002_Eupalinos_v1_720p.mp4 -vf "fps=1,scale=320:180,drawtext=fontfile=/usr/share/fonts/truetype/higgsfield/Montserrat-ExtraBold.ttf:text='%{pts\:hms}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=8x8" rv/sheet_%02d.jpg
rm -f /w/out/review_sheets.zip; cd rv && zip -q /w/out/review_sheets.zip *.jpg
touch /w/out/R2_DONE
