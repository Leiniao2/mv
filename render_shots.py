import subprocess, os, sys
from edit import SRC, SECTIONS

FPS = 30
os.makedirs("shots", exist_ok=True)
jobs, idx = [], 0
for s0, s1, shots in SECTIONS:
    src_total = sum(b - a for _, a, b in shots)
    k = (s1 - s0) / src_total  # >1 = 放慢
    flag = "  <-- 变速偏大" if not 0.65 <= k <= 1.6 else ""
    print(f"{s0:7.2f}-{s1:7.2f}  {len(shots)} 镜头  时长系数 {k:.2f}{flag}")
    t = s0
    for name, a, b in shots:
        t_end = t + (b - a) * k
        n = round(t_end * FPS) - round(t * FPS)
        out = f"shots/{idx:03d}.mp4"
        vf = f"crop=1920:816:0:132,setpts=(PTS-STARTPTS)*{k:.5f},fps={FPS},pad=1920:1080:0:132:black,format=yuv420p"
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a + 0.5:.3f}", "-i", SRC[name],
               "-vf", vf, "-frames:v", str(n), "-an", "-c:v", "libx264", "-crf", "14", "-preset", "fast", out]
        jobs.append(cmd)
        t, idx = t_end, idx + 1

if "--dry" in sys.argv:
    sys.exit()
procs = []
for cmd in jobs:
    procs.append(subprocess.Popen(cmd))
    if len(procs) >= 8:
        procs.pop(0).wait()
for p in procs:
    p.wait()
with open("shots/list.txt", "w") as f:
    for i in range(idx):
        f.write(f"file '{i:03d}.mp4'\n")
print(idx, "shots rendered")
