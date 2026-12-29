# 《大雾山下》MV 第 2 步：在 video_raw.mp4 上叠加歌词、片头片尾署名、闪白转场与暗角，混入原曲
import os, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1920, 1080, 30, 209.52
FONT = "/System/Library/Fonts/Supplemental/Songti.ttc"
TITLE, CREDITS = "大雾山下", "作词  太雷鸟　　作曲  太雷鸟　　演唱  AI霉霉"

# (起, 止, 歌词) —— 时间来自 whisper 逐字时间戳
LYR = [
    (11.84, 16.05, "微风吹过田野〔西族牧履〕般麦浪"), (16.10, 20.93, "开着皮卡车把快乐装满了车厢"),
    (20.98, 25.79, "大雾山在远方闪烁着蓝调的光芒"), (25.84, 30.60, "自由的山雀争吵着白云尽头飞翔"),
    (32.04, 36.71, "山间的小溪像银缎般在林中留恋"), (36.76, 41.55, "木屋里的炉火正冒着淡淡的青烟"),
    (41.60, 46.35, "黑熊一家正悠闲踱步紫罗兰草甸"), (46.40, 51.30, "无忧无虑的时光就在这里随风蔓延"),
    (52.28, 57.31, "大雾山下有我最眷恋的温柔"), (57.36, 62.19, "一把老吉他弹奏着岁月的悠悠"),
    (62.24, 66.99, "伴着琴的轻声在夜色里漂流"), (67.04, 72.90, "任凭那晚风吹拂着我的衣袖"),
    (81.38, 86.37, "晚霞给群山披上了一层绚丽的外衣"), (86.42, 91.23, "草丛里的萤火虫亮起童话的奇迹"),
    (91.28, 96.11, "趁着漫天的星光我和晚风嬉戏"), (96.16, 102.20, "老木屋前的篝火在温暖着记忆"),
    (102.40, 106.97, "大雾山下有我最眷恋的温柔"), (107.02, 111.89, "一把老吉他弹奏着岁月的悠悠"),
    (111.94, 116.69, "伴着琴的轻声在夜色里漂流"), (116.74, 122.60, "任凭那晚风吹拂着我的衣袖"),
    (146.54, 150.74, "秋天的红叶把整座山林都燃起"), (151.50, 155.29, "冬日的白雪又换上纯净的羽衣"),
    (155.34, 160.25, "每一个季节都是大自然最美的洗礼"), (160.30, 166.20, "这沉醉的生命力让人充满惊喜"),
    (167.44, 172.35, "大雾山下有我最眷恋的温柔"), (172.40, 177.17, "一把老吉他弹奏着岁月的悠悠"),
    (177.22, 182.05, "伴着琴的轻声在夜色里漂流"), (182.10, 188.00, "任凭那晚风吹拂着我的衣袖"),
]
FLASH = [(52.28, .8), (122.78, .7), (146.54, .6), (167.44, .6)]  # 闪白转场（中心时刻, 总时长）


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
    over(img, TITLE_IMG, fade(t, 2.2, 10.6, 1.0))
    over(img, END_IMG, fade(t, 199.5, DUR - .2, 1.6))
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
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", "大雾山下_MV.mp4"], check=True)
    print("done")
