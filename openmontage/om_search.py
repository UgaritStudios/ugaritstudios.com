import sys, os, json, time, glob, subprocess, traceback
sys.path.insert(0, "/w/OpenMontage"); os.chdir("/w/OpenMontage")
from tools.video.stock_sources import all_sources, available_sources
from tools.video.direct_clip_search import DirectClipSearch
OUT = "/w/out"; os.makedirs(OUT, exist_ok=True)
log = open(f"{OUT}/results.txt", "w")
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.write(s + "\n"); log.flush()
P("all sources:", [getattr(s, "name", str(s)) for s in all_sources()])
P("available:", [getattr(s, "name", str(s)) for s in available_sources()])
QUERIES = ["ice cream shop", "1950s factory assembly line", "stock market trading floor", "cargo ship port", "rocket launch", "old city street 1920s"]
srcs = [getattr(s, "name", str(s)) for s in available_sources()]
summary = {}
for src in srcs:
    t0 = time.time(); d = f"{OUT}/{src}"
    try:
        r = DirectClipSearch().execute({"output_dir": d, "queries": [{"query": q, "slot_id": f"q{i}"} for i, q in enumerate(QUERIES)],
                                        "sources": [src], "clips_per_query": 2, "timeout_seconds": 240,
                                        "filters": {"min_duration": 3}})
        data = r.data if hasattr(r, "data") else r
        clips = [p for p in glob.glob(f"{d}/**/*", recursive=True) if p.lower().endswith((".mp4", ".webm", ".mov", ".mkv", ".ogv"))]
        summary[src] = {"ok": getattr(r, "success", None), "clips": len(clips), "secs": round(time.time() - t0), "err": getattr(r, "error", None)}
        P("SOURCE", src, json.dumps(summary[src]))
        if isinstance(data, dict):
            for c in (data.get("clips") or data.get("results") or [])[:12]:
                if isinstance(c, dict):
                    P("   ", c.get("query") or c.get("slot_id"), "|", c.get("source"), "|", c.get("license") or c.get("license_name"), "|", c.get("title", "")[:70], "|", c.get("duration"), "|", c.get("width"), "x", c.get("height"), "|", c.get("source_url") or c.get("url") or c.get("page_url"))
    except Exception as e:
        summary[src] = {"ok": False, "err": repr(e)[:300]}; P("SOURCE", src, "EXC", repr(e)[:300]); traceback.print_exc()
    # contact sheet of thumbnails for this source
    thumbs = sorted(glob.glob(f"{d}/**/*.jpg", recursive=True) + glob.glob(f"{d}/**/*.png", recursive=True))[:12]
    if thumbs:
        lst = f"{OUT}/{src}_list.txt"
        subprocess.run(["bash", "-c", f"ffmpeg -y -loglevel error " + " ".join(f"-i '{t}'" for t in thumbs) + f" -filter_complex \"" + "".join(f"[{i}:v]scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2[t{i}];" for i in range(len(thumbs))) + "".join(f"[t{i}]" for i in range(len(thumbs))) + f"xstack=inputs={len(thumbs)}:layout=" + "|".join(f"{(i%4)*320}_{(i//4)*180}" for i in range(len(thumbs))) + f":fill=black\" -frames:v 1 {OUT}/sheet_{src}.jpg" if len(thumbs) > 1 else f"cp '{thumbs[0]}' {OUT}/sheet_{src}.jpg"])
    # one short sample reel per source
    clips = sorted(p for p in glob.glob(f"{d}/**/*", recursive=True) if p.lower().endswith((".mp4", ".webm", ".mov", ".mkv", ".ogv")))[:4]
    if clips:
        parts = []
        for i, c in enumerate(clips):
            o = f"{OUT}/_{src}_{i}.mp4"
            if subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-t", "3", "-i", c, "-vf", "scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2,fps=24", "-an", "-c:v", "libx264", "-preset", "veryfast", o]).returncode == 0: parts.append(o)
        if parts:
            open(f"{OUT}/_l.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/_l.txt", "-c", "copy", f"{OUT}/clips_{src}.mp4"])
P("SUMMARY", json.dumps(summary))
