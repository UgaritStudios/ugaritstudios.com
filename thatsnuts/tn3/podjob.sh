# job 2 (tn3): data-only receiver on :8888 (token-gated PUT into /w/in), then runs pipeline scripts from the render-jobs branch when I signal /w/in/GO_<name>.
TOK=325a6dbddc5f829f
R=https://raw.githubusercontent.com/UgaritStudios/ugaritstudios.com/render-jobs/thatsnuts/tn3
mkdir -p /w/in /w/out
pkill -f "http.server 8888" 2>/dev/null; sleep 1
cat > /w/work/srv.py <<'PY'
import http.server,os,sys
TOK=sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory='/w/out',**k)
    def do_PUT(s):
        p=s.path.split('?')[0]
        if not p.startswith('/'+TOK+'/') or '..' in p: s.send_response(403); s.end_headers(); return
        dst='/w/in/'+os.path.basename(p)
        n=int(s.headers.get('Content-Length',0)); left=n
        with open(dst+'.part','wb') as f:
            while left>0:
                b=s.rfile.read(min(1<<20,left))
                if not b: break
                f.write(b); left-=len(b)
        os.replace(dst+'.part',dst); s.send_response(201); s.end_headers(); s.wfile.write(b'ok')
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(('0.0.0.0',8888),H).serve_forever()
PY
nohup python3 /w/work/srv.py $TOK > /w/out/srv.log 2>&1 &
echo "srv up $(date -u +%T)" > /w/out/srv_up.txt
for i in $(seq 1 3000); do
  for g in $(ls /w/in/GO_* 2>/dev/null | sort); do
    n=$(basename $g); [ -e /w/in/$n.done ] && continue
    touch /w/in/$n.done; name=${n#GO_}
    curl -sfL "$R/pipe_$name.sh?$(date +%s)" -o /w/work/pipe_$name.sh && (cd /w/work && bash pipe_$name.sh > /w/out/pipe_$name.log 2>&1; echo "EXIT $?" >> /w/out/pipe_$name.log)
  done
  [ -e /w/in/STOP ] && break
  sleep 5
done
