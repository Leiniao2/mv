# 为 pexels/<id>.mp4 生成审片联系表：每段素材一行 4 帧（12.5/37.5/62.5/87.5%），左上角标 id 和时长
# 用法：python thumbs.py <id列表文件(每行 id/文件路径 或 id)> <输出前缀>
import json, os, subprocess, sys
from io import BytesIO
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont

SRC = os.environ.get("SRC", "pexels")
F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)


def one(id):
    out = f"thumbs/{id}.jpg"
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{SRC}/{id}.mp4"],
                             capture_output=True, text=True).stdout)
    if not os.path.exists(out):
        row = Image.new("RGB", (1280, 180))
        for k in range(4):
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(d * (k + .5) / 4), "-i", f"{SRC}/{id}.mp4", "-frames:v", "1",
                                "-vf", "scale=320:180", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
            try:
                row.paste(Image.open(BytesIO(r.stdout)).convert("RGB").resize((320, 180)), (k * 320, 0))
            except Exception:
                pass  # 抽帧失败（极短/损坏素材）留黑
        ImageDraw.Draw(row).text((6, 4), f"{id} {d:.0f}s", font=F, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        row.save(out)
    return id, d


if __name__ == "__main__":
    os.makedirs("thumbs", exist_ok=True)
    ids = [l.split("/")[0] for l in open(sys.argv[1]).read().split()]
    with Pool(10) as p:
        res = p.map(one, ids)
    d = json.load(open("durations.json")) if os.path.exists("durations.json") else {}
    d.update(dict(res)); json.dump(d, open("durations.json", "w"))
    rows = [Image.open(f"thumbs/{i}.jpg") for i in ids]
    for s in range(0, len(rows), 10):
        sh = Image.new("RGB", (1280, 1800))
        for k, r in enumerate(rows[s:s + 10]):
            sh.paste(r, (0, k * 180))
        sh.save(f"{sys.argv[2]}_{s // 10:02d}.jpg", quality=80)
