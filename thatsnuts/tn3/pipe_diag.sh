ls -la /home/user/tnkit/music /home/user/tnkit/sfx_nut.wav
for f in /home/user/tnkit/music/*.mp3 /home/user/tnkit/sfx_nut.wav /home/user/tn3/vo/c0.mp3; do echo == $f; ffmpeg -v error -i $f -t 2 -f null - 2>&1 | head -3; done
ffmpeg -version | head -1
