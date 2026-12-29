# 《声声慢》MV 第 2 步：在 video_raw.mp4 上叠加歌词、片头片尾署名、闪白转场与暗角，混入原曲
import os, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1920, 1080, 30, 206.88
FONT = "/System/Library/Fonts/Supplemental/Songti.ttc"
TITLE, CREDITS = "声声慢", "作词  李清照　　作曲  太雷鸟　　演唱  AI 张碧晨"

# (起, 止, 歌词) —— 时间来自 whisper 逐字时间戳
LYR = [
    # 第一段
    (12.85, 14.80, "寻寻觅觅  冷冷清清"), (14.84, 17.95, "凄凄惨惨戚戚"),
    (18.56, 23.40, "乍暖还寒时候  最难将息"),
    (24.24, 27.05, "三杯两盏淡酒"), (27.08, 30.20, "怎敌他  晚来风急"),
    (30.22, 32.80, "雁过也  正伤心"), (32.84, 35.70, "却是旧时相识"),
    (35.72, 38.60, "满地黄花堆积"), (38.64, 42.65, "憔悴损  如今有谁堪摘"),
    (42.68, 47.60, "守着窗儿  独自怎生得黑"),
    (48.20, 51.65, "梧桐更兼细雨"), (51.70, 55.05, "到黄昏  点点滴滴"),
    (55.10, 60.40, "这次第  怎一个愁字了得"),
    # 第二段
    (72.76, 76.40, "寻寻觅觅  冷冷清清"), (76.42, 79.50, "凄凄惨惨戚戚"),
    (79.56, 84.80, "乍暖还寒时候  最难将息"),
    (85.44, 88.70, "三杯两盏淡酒"), (88.72, 91.75, "怎敌他  晚来风急"),
    (91.76, 94.38, "雁过也  正伤心"), (94.40, 97.60, "却是旧时相识"),
    (97.64, 100.15, "满地黄花堆积"), (100.18, 104.30, "憔悴损  如今有谁堪摘"),
    (104.32, 108.85, "守着窗儿  独自怎生得黑"),
    (108.86, 113.25, "梧桐更兼细雨"), (113.28, 116.55, "到黄昏  点点滴滴"),
    (116.56, 121.50, "这次第  怎一个愁字了得"),
    # 间奏后第三遍下阕
    (146.46, 149.40, "满地黄花堆积"), (149.42, 153.30, "憔悴损  如今有谁堪摘"),
    (153.36, 158.30, "守着窗儿  独自怎生得黑"),
    (159.04, 162.45, "梧桐更兼细雨"), (162.46, 165.80, "到黄昏  点点滴滴"),
    (165.84, 170.70, "这次第  怎一个愁字了得"),
    # 第四遍下阕
    (170.70, 174.00, "满地黄花堆积"), (174.02, 178.15, "憔悴损  如今有谁堪摘"),
    (178.18, 182.90, "守着窗儿  独自怎生得黑"),
    (183.58, 186.78, "梧桐更兼细雨"), (186.80, 190.30, "到黄昏  点点滴滴"),
    (190.34, 194.80, "这次第  怎一个愁字了得"),
    # 尾声
    (194.84, 201.70, "怎一个愁字了得"),
]
FLASH = [(60.40, .6), (121.50, .6), (146.46, .6)]  # 闪白转场（中心时刻, 总时长）


def text_layer(lines, sizes, ys, spacing=0, blur=10, fill=(244, 238, 226)):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d, sd = ImageDraw.Draw(img), ImageDraw.Draw(sh)
    sps = spacing if isinstance(spacing, list) else [spacing] * len(lines)
    for s, size, y, spacing in zip(lines, sizes, ys, sps):
        f = ImageFont.truetype(FONT, size, index=0)
        if spacing:  # 字距加宽
            ws = [f.getlength(c) for c in s]; tot = sum(ws) + spacing * (len(s) - 1); x = W / 2 - tot / 2
            for c, w in zip(s, ws):
                sd.text((x, y), c, font=f, anchor="lm", fill=(0, 0, 0, 230), stroke_width=5, stroke_fill=(0, 0, 0, 230))
                d.text((x, y), c, font=f, anchor="lm", fill=fill); x += w + spacing
        else:
            sd.text((W // 2, y), s, font=f, anchor="mm", fill=(0, 0, 0, 220), stroke_width=5, stroke_fill=(0, 0, 0, 220))
            d.text((W // 2, y), s, font=f, anchor="mm", fill=fill)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); sh.alpha_composite(img)
    a = np.asarray(sh, np.float32) / 255
    ys_, xs_ = np.nonzero(a[..., 3] > 0.003)
    y0, y1 = ys_.min(), ys_.max() + 1
    return y0, a[y0:y1]


LYR_IMG = [text_layer([s], [56], [985], spacing=4, blur=9) for _, _, s in LYR]
TITLE_IMG = text_layer([TITLE, CREDITS], [150, 38], [470, 610], spacing=[40, 3], blur=14)
END_IMG = text_layer([TITLE, CREDITS], [96, 34], [500, 600], spacing=[28, 3], blur=12)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGN = (1 - .42 * (((xx / W - .5) * 1.15) ** 2 + ((yy / H - .5) * 1.4) ** 2) * 1.6).clip(0, 1)[..., None]


def fade(t, a, b, d):
    return float(np.clip(min((t - a) / d, (b - t) / d), 0, 1))


def over(img, layer, alpha):
    if alpha <= 0:
        return
    y0, rgba = layer; h = rgba.shape[0]; a = rgba[..., 3:] * alpha
    img[y0:y0 + h] = img[y0:y0 + h] * (1 - a) + rgba[..., :3] * a


def frame(img, i):
    t = i / FPS
    img = img * VIGN
    for c, dur in FLASH:  # 闪白
        w = 1 - abs(t - c) / (dur / 2)
        if w > 0:
            img = img + (1 - img) * (w ** 1.5 * .92)
    over(img, TITLE_IMG, fade(t, 2.6, 11.6, 1.0))
    over(img, END_IMG, fade(t, 199.6, DUR - .2, 1.6))
    for (a, b, _), L in zip(LYR, LYR_IMG):
        al = fade(t, a - .1, b, .25)
        if al > 0:
            over(img, L, al)
    img *= min(1.0, t / 1.5, (DUR - t) / 2.0)
    return img


def chunk(args):
    ci, f0, f1 = args; out = f"comp/{ci:02d}.mp4"
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{f0 / FPS:.4f}", "-i", "video_raw.mp4", "-frames:v", str(f1 - f0),
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = W * H * 3
    for i in range(f0, f1):
        buf = rd.stdout.read(n)
        if len(buf) < n:
            buf = last
        last = buf
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
        wr.stdin.write((np.clip(frame(img, i), 0, 1) * 255).astype(np.uint8).tobytes())
    wr.stdin.close(); wr.wait(); rd.wait()
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--still"]:
        for t in map(float, sys.argv[2:]):
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "video_raw.mp4", "-frames:v", "1", "-f", "rawvideo",
                                "-pix_fmt", "rgb24", "-"], capture_output=True)
            img = np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
            Image.fromarray((np.clip(frame(img, round(t * FPS)), 0, 1) * 255).astype(np.uint8)).save(f"still_{t:06.1f}.jpg", quality=88)
        sys.exit()
    os.makedirs("comp", exist_ok=True)
    N = round(DUR * FPS); K = 12
    with Pool(K) as pool:
        outs = pool.map(chunk, [(c, N * c // K, N * (c + 1) // K) for c in range(K)])
    with open("comp/list.txt", "w") as f:
        f.writelines(f"file '{os.path.basename(o)}'\n" for o in outs)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "comp/list.txt", "-i", "song.wav",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", "声声慢_MV.mp4"], check=True)
    print("done")
