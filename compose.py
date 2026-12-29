import subprocess, re, sys
from edit import LYRICS, SECTIONS
out_name = sys.argv[1]
# 1) 检查计划外切点（混进来的别的镜头）
planned = []
for s0, s1, shots in SECTIONS:
    k = (s1 - s0) / sum(b - a for _, a, b in shots); t = s0
    for _, a, b in shots:
        planned.append(round(t * 30) / 30); t += (b - a) * k
log = subprocess.run(["ffmpeg", "-i", "video_raw.mp4", "-vf", "scale=480:-1,select='gt(scene,0.25)',showinfo", "-an", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
det = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", log)]
print("unplanned cuts:", [round(d, 2) for d in det if min(abs(d - p) for p in planned) > 0.08])
# 2) 叠字幕和标题，混音频
items = [("text/title.png", 2.4, 9.6, 0, 0.5)] + \
        [(f"text/lyric_{i:02d}.png", a - 0.1, b, 948, 0.12) for i, (a, b) in enumerate(LYRICS)] + \
        [("text/endtitle.png", 186.4, 192.6, 0, 0.6)]
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", "video_raw.mp4", "-i", "song.wav"]
fc, prev = [], "0:v"
for n, (png, a, b, y, fd) in enumerate(items):
    cmd += ["-loop", "1", "-framerate", "30", "-t", f"{b - a:.3f}", "-i", png]
    fc.append(f"[{n + 2}:v]format=rgba,fade=in:st=0:d={fd}:alpha=1,fade=out:st={b - a - fd:.3f}:d={fd}:alpha=1,setpts=PTS+{a:.3f}/TB[t{n}]")
    fc.append(f"[{prev}][t{n}]overlay=0:{y}:eof_action=pass[v{n}]")
    prev = f"v{n}"
fc.append(f"[{prev}]fade=out:st=196.2:d=3.0[vout]")
cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", out_name]
subprocess.run(cmd, check=True)
