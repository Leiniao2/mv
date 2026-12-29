# 《虞美人》MV：程序生成的水墨月夜意境画面 + 歌词 + 署名，直接输出 1080p 视频帧
import numpy as np, subprocess, sys, os
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1920, 1080, 30, 232.52
FONT = "/System/Library/Fonts/Supplemental/Songti.ttc"
LINES = ["春花秋月何时了", "往事知多少", "小楼昨夜又东风", "故国不堪回首月明中",
         "雕栏玉砌应犹在", "只是朱颜改", "问君能有几多愁", "恰似一江春水向东流"]
LYRICS = [  # (起, 止, 句号) —— 时间来自 whisper 逐字时间戳
    (16.74, 20.4, 0), (20.48, 23.6, 1), (24.32, 27.8, 2), (27.84, 31.4, 3),
    (32.04, 35.9, 4), (36.0, 38.8, 5), (38.9, 43.1, 6), (43.16, 47.0, 7),
    (48.8, 52.2, 0), (52.24, 55.6, 1), (56.3, 59.8, 2), (59.82, 63.0, 3),
    (63.1, 67.3, 4), (67.4, 70.9, 5), (71.2, 74.7, 6), (74.76, 79.0, 7),
    (110.5, 114.0, 0), (114.02, 117.9, 1), (118.06, 121.5, 2), (121.52, 125.4, 3),  # 第 3 遍前半（初次识别漏掉）
    (125.54, 129.8, 4), (129.84, 132.0, 5), (132.06, 136.8, 6), (136.82, 140.5, 7),
    (142.18, 146.1, 0), (146.16, 149.5, 1), (149.66, 153.0, 2), (153.04, 157.0, 3),
    (157.14, 160.5, 4), (160.6, 163.7, 5), (163.78, 168.0, 6), (168.06, 173.5, 7),
    (175.74, 179.8, 0), (179.84, 183.2, 1), (183.32, 186.8, 2), (186.82, 190.8, 3),
    (190.92, 194.4, 4), (194.48, 197.7, 5), (197.74, 203.3, 6), (203.34, 211.0, 7),
]
SCENE_OF_LINE = ["flowers", "flowers", "pavilion", "pavilion", "railing", "railing", "river", "river"]
SCENES = {  # 天顶色, 地平线色, 月亮(x, y, 半径, 亮度), 花瓣, 小楼, 栏杆, 江水
    "mountains": dict(top=(.08, .10, .17), hor=(.50, .52, .58), moon=(.30, .24, 62, .9), petals=0, pav=0, rail=0, river=0),
    "flowers":   dict(top=(.16, .11, .19), hor=(.78, .63, .60), moon=(.26, .22, 58, .8), petals=1, pav=0, rail=0, river=0),
    "pavilion":  dict(top=(.05, .07, .15), hor=(.38, .44, .58), moon=(.60, .20, 92, 1.), petals=.35, pav=1, rail=0, river=0),
    "railing":   dict(top=(.09, .09, .11), hor=(.46, .46, .48), moon=(.80, .18, 70, .55), petals=0, pav=0, rail=1, river=0),
    "river":     dict(top=(.04, .09, .14), hor=(.36, .52, .58), moon=(.50, .17, 66, 1.), petals=0, pav=0, rail=0, river=1),
}


def scene_at(t):
    for a, b, i in LYRICS:
        if a - 0.6 <= t < b + 0.6:
            return SCENE_OF_LINE[i]
    if 79 <= t < 125 or t < 16:
        return "mountains"
    return "river" if t >= 211 else "mountains"


def params(t):
    ss = np.linspace(t - 1.2, t + 1.2, 25)  # 2.4 秒交叉淡化
    wts = {}
    for s in ss:
        k = scene_at(s); wts[k] = wts.get(k, 0) + 1 / len(ss)
    p = {}
    for k, w in wts.items():
        for name, v in SCENES[k].items():
            p[name] = p.get(name, 0) + w * np.asarray(v, np.float32)
    return p


# ---------- 预生成的静态素材 ----------
rng = np.random.default_rng(7)
WW = W * 2  # 山体宽度两倍屏宽，可循环平移
yy = np.arange(H, dtype=np.float32)[:, None] / H
xx = np.arange(W, dtype=np.float32)[None, :]


def ridge(base, amp, seed, rough):
    r = np.random.default_rng(seed); x = np.arange(WW) / WW * 2 * np.pi; h = np.zeros(WW)
    for f in range(1, 60):
        h += r.normal() * amp / f ** rough * np.sin(f * x + r.uniform(0, 6.3))
    return (base + h) * H


RIDGES = [  # 高度曲线, 雾化程度, 平移速度(px/s)
    (ridge(.52, .10, 1, 1.25), .72, 4),
    (ridge(.62, .13, 2, 1.15), .45, 9),
    (ridge(.74, .12, 3, 1.05), .15, 16),
]


def smooth_noise(h, w, scale, seed):
    r = np.random.default_rng(seed).normal(size=(h, w))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
    n = np.real(np.fft.ifft2(np.fft.fft2(r) * np.exp(-(fx ** 2 + fy ** 2) * scale ** 2)))
    return ((n - n.min()) / (n.max() - n.min())).astype(np.float32)


MIST = smooth_noise(H // 2, WW // 2, 60, 11)
MIST = np.asarray(Image.fromarray((MIST * 255).astype(np.uint8)).resize((WW, H), Image.BICUBIC), np.float32) / 255
WATER = smooth_noise(64, WW // 2, 6, 12)
WATER = np.asarray(Image.fromarray((WATER * 255).astype(np.uint8)).resize((WW, 300), Image.BICUBIC), np.float32) / 255
GRAIN = (np.random.default_rng(5).normal(0, 1, (H, W)).astype(np.float32) * .018)[..., None]
VIGN = (1 - .55 * (((xx / W - .5) * 1.1) ** 2 + ((yy - .5) * 1.3) ** 2))[..., None].clip(0, 1)


def silhouette(draw_fn, blur=1.2):
    m = Image.new("L", (W, H), 0); draw_fn(ImageDraw.Draw(m))
    return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32)[..., None] / 255


def draw_pavilion(d):
    # 右侧山崖 + 一座两层小楼 + 斜伸的松枝
    d.polygon([(1250, 1080), (1330, 860), (1420, 800), (1560, 780), (1700, 820), (1920, 760), (1920, 1080)], fill=255)
    bx, by = 1560, 780
    for lvl, (w, h, roof) in enumerate([(150, 90, 230), (110, 70, 180)]):
        y0 = by - lvl * 150
        d.rectangle([bx - w // 2, y0 - h, bx + w // 2, y0], fill=255)
        d.polygon([(bx - roof // 2 - 20, y0 - h + 6), (bx - roof // 2 + 10, y0 - h - 12), (bx, y0 - h - 50),
                   (bx + roof // 2 - 10, y0 - h - 12), (bx + roof // 2 + 20, y0 - h + 6)], fill=255)
    d.line([(bx, by - 150 - 70 - 50), (bx, by - 150 - 70 - 90)], fill=255, width=5)
    for i in range(5):  # 窗格留空
        d.rectangle([bx - 60 + i * 26, by - 70, bx - 46 + i * 26, by - 30], fill=0)
    d.line([(1420, 800), (1330, 700), (1220, 660)], fill=255, width=14)
    for cx, cy in [(1230, 650), (1300, 690), (1370, 720)]:
        d.ellipse([cx - 70, cy - 22, cx + 70, cy + 22], fill=255)


def draw_railing(d):
    # 前景雕栏：扶手 + 望柱 + 镂空栏板
    d.rectangle([0, 870, W, 900], fill=255); d.rectangle([0, 1010, W, 1080], fill=255)
    for x in range(0, W + 1, 320):
        d.rectangle([x - 22, 820, x + 22, 1080], fill=255); d.ellipse([x - 30, 790, x + 30, 840], fill=255)
    for x in range(0, W, 320):
        for k in range(1, 4):
            cx = x + k * 80
            d.rectangle([cx - 6, 900, cx + 6, 1010], fill=255)
        d.rectangle([x + 22, 945, x + 298, 955], fill=255)


PAV = silhouette(draw_pavilion)
RAIL = silhouette(draw_railing, 1.5)
PETALS = rng.uniform(0, 1, (140, 5)).astype(np.float32)  # x, y, 大小, 相位, 速度


def make_lyric(text):
    img = Image.new("RGBA", (W, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 64, index=0)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((W // 2, 80), "　".join(text), font=f, anchor="mm", fill=(0, 0, 0, 220), stroke_width=6, stroke_fill=(0, 0, 0, 220))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d.text((W // 2, 80), "　".join(text), font=f, anchor="mm", fill=(240, 232, 216, 255))
    return np.asarray(img, np.float32) / 255


def make_title(main, credits):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    fm, fs = ImageFont.truetype(FONT, 150, index=0), ImageFont.truetype(FONT, 40, index=0)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    x = 1500
    for i, ch in enumerate(main):  # 竖排标题
        sd.text((x, 260 + i * 170), ch, font=fm, anchor="mm", fill=(0, 0, 0, 200), stroke_width=8, stroke_fill=(0, 0, 0, 200))
        d.text((x, 260 + i * 170), ch, font=fm, anchor="mm", fill=(236, 226, 206, 255))
    for j, line in enumerate(credits):  # 竖排署名，标题左侧
        cx = x - 170 - j * 66
        for i, ch in enumerate(line):
            if ch == " ":
                continue
            sd.text((cx, 240 + i * 52), ch, font=fs, anchor="mm", fill=(0, 0, 0, 200), stroke_width=4, stroke_fill=(0, 0, 0, 200))
            d.text((cx, 240 + i * 52), ch, font=fs, anchor="mm", fill=(226, 214, 192, 255))
    # 朱红印章
    d.rectangle([x - 40, 790, x + 40, 870], fill=(168, 38, 30, 235))
    ImageDraw.Draw(img).text((x, 830), "虞", font=ImageFont.truetype(FONT, 56, index=0), anchor="mm", fill=(240, 220, 200, 255))
    sh = sh.filter(ImageFilter.GaussianBlur(12)); sh.alpha_composite(img)
    return np.asarray(sh, np.float32) / 255


CREDITS = ["演唱  AI王菲", "作曲  太雷鸟", "作词  李煜"]
TITLE = make_title("虞美人", CREDITS)
END = make_title("虞美人", ["一江春水向东流"])
LYR = [make_lyric(s) for s in LINES]


def fade(t, a, b, d):
    return float(np.clip(min((t - a) / d, (b - t) / d), 0, 1))


def over(img, rgba, alpha, y0=0):
    if alpha <= 0:
        return
    h = rgba.shape[0]; a = rgba[..., 3:] * alpha
    img[y0:y0 + h] = img[y0:y0 + h] * (1 - a) + rgba[..., :3] * a


def frame(i):
    t = i / FPS; p = params(t)
    top, hor = p["top"], p["hor"]
    g = np.clip((yy - .05) / .70, 0, 1) ** 1.3
    img = (top * (1 - g[..., None]) + hor * g[..., None]) * np.ones((1, W, 1), np.float32)
    # 月亮与月晕（缓慢上升）
    mx, my, mr, mb = p["moon"]; mx *= W; my = my * H - t * .08
    d2 = (xx - mx) ** 2 + (yy * H - my) ** 2
    img += (np.exp(-d2 / (mr * 6) ** 2) * .28 * mb)[..., None] * np.array([1, .95, .85], np.float32)
    disk = np.clip(mr - np.sqrt(d2), 0, 1.5)[..., None] / 1.5
    img = img * (1 - disk * mb) + np.array([.98, .95, .86], np.float32) * disk * mb
    # 远中近三层山，越远越淡，山脚化入雾气
    for h_curve, haze, speed in RIDGES:
        off = int(t * speed) % WW
        hc = np.roll(h_curve, -off)[:W][None, :]
        inside = np.clip((yy * H - hc) / 2.5, 0, 1)
        depth = np.clip((yy * H - hc) / 260, 0, 1)
        ink = np.array([.06, .07, .09], np.float32) * (1 - haze) + hor * haze
        col = ink * (1 - depth[..., None] * .7) + hor * depth[..., None] * .7
        img = img * (1 - inside[..., None]) + col * inside[..., None]
    mist = np.roll(MIST, -int(t * 12) % WW, axis=1)[:, :W]
    ma = (mist * np.clip((yy - .45) / .3, 0, 1) * .55)[..., None]
    img = img * (1 - ma) + hor * 1.08 * ma
    # 江水：倒映月光，水纹向东（向右）流
    if p["river"] > 0:
        r = float(p["river"]); y0 = 780
        wv = np.roll(WATER, int(t * 70) % WW, axis=1)[:, :W][: H - y0]
        gy = np.linspace(0, 1, H - y0, dtype=np.float32)[:, None]
        water = (top * .6 + hor * .4) * (1 - gy[..., None] * .5)
        water = water + (wv[..., None] - .5) * .10
        refl = np.exp(-((xx - mx) / 70) ** 2) * np.clip((wv - .45) / .2, 0, 1) ** 2 * (1 - gy * .6)
        water = water + refl[..., None] * np.array([.9, .86, .72], np.float32) * .8
        sh = np.clip((np.arange(H - y0)[:, None] - 0) / 4, 0, 1)[..., None]
        img[y0:] = img[y0:] * (1 - r * sh) + water * r * sh
    # 小楼剪影
    if p["pav"] > 0:
        a = PAV * float(p["pav"]); img = img * (1 - a) + np.array([.04, .05, .07], np.float32) * a
        win = float(p["pav"]) * (.75 + .25 * np.sin(t * 2.3))  # 窗内烛光
        cand = (1 - PAV[712:748, 1500:1622]) * win
        img[712:748, 1500:1622] = img[712:748, 1500:1622] * (1 - cand) + np.array([.95, .70, .35], np.float32) * cand
    # 东风吹落花瓣
    if p["petals"] > 0:
        pa = float(p["petals"]); layer = Image.new("L", (W, H), 0); dl = ImageDraw.Draw(layer)
        for x0, y0, s, ph, sp in PETALS:
            sz = 5 + s * 11
            x = (x0 * (W + 200) + t * (60 + sp * 80) + 30 * np.sin(t * 1.3 + ph * 6)) % (W + 200) - 100
            y = (y0 * (H + 200) + t * (40 + sp * 50)) % (H + 200) - 100
            ang = t * (1 + sp) + ph * 6; c, sn = np.cos(ang) * sz, np.sin(ang) * sz * .5
            dl.polygon([(x - c, y - sn), (x + sn * .6, y - c * .3), (x + c, y + sn), (x - sn * .6, y + c * .3)], fill=int(210 * pa))
        a = np.asarray(layer.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
        img = img * (1 - a) + np.array([.93, .62, .66], np.float32) * a
    # 前景雕栏
    if p["rail"] > 0:
        a = RAIL * float(p["rail"]); img = img * (1 - a) + np.array([.05, .05, .06], np.float32) * a
    img = img * VIGN + GRAIN
    # 文字
    over(img, TITLE, fade(t, 2.5, 15.2, 1.5))
    over(img, END, fade(t, 214, 229.5, 2.0))
    for a, b, k in LYRICS:
        al = fade(t, a - .15, b, .35)
        if al > 0:
            over(img, LYR[k], al, 900)
    img *= min(1, t / 2.0, (DUR - t) / 2.5)  # 首尾黑场淡入淡出
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def render_chunk(args):
    ci, f0, f1 = args
    out = f"chunks/{ci:02d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(f0, f1):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--still"]:
        for t in map(float, sys.argv[2:]):
            Image.fromarray(frame(int(t * FPS))).save(f"still_{t:06.1f}.jpg", quality=88)
        sys.exit()
    os.makedirs("chunks", exist_ok=True)
    N = round(DUR * FPS); K = 12
    bounds = [(c, N * c // K, N * (c + 1) // K) for c in range(K)]
    with Pool(K) as pool:
        outs = pool.map(render_chunk, bounds)
    with open("chunks/list.txt", "w") as f:
        f.writelines(f"file '{os.path.basename(o)}'\n" for o in outs)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", "chunks/list.txt", "-i", "song.wav",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", "虞美人_MV.mp4"], check=True)
    print("done")
