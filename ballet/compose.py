# 《独自芭蕾》MV 第 2 步：在 video_raw.mp4 上叠加歌词、片头片尾署名、闪白转场与暗角，混入原曲
import os, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1920, 1080, 30, 237.36
FONT = "/System/Library/Fonts/Supplemental/Songti.ttc"
TITLE, CREDITS = "独自芭蕾", "作词  太雷鸟　　作曲  太雷鸟　　演唱  AI许嵩"

# (起, 止, 歌词) —— 时间来自 whisper 逐字时间戳
LYR = [
    (10.50, 13.40, "挂钟在暮光中把十七点敲响"), (13.42, 16.10, "灰尘还静静躺在这间练功房"),
    (16.12, 18.78, "而我背起手踏上舞鞋准备好了音乐"), (18.80, 21.52, "高贵的旋律充斥一切再听不到外界"),
    (21.54, 24.30, "不要笑我不挂妆彩独自练舞来"), (24.32, 26.96, "没有了寂寞作陪  脚步很难轻快"),
    (26.98, 29.66, "打卷的磁带恰好停到最高潮的前拍"), (29.68, 32.70, "我只能让我的幻想在这灰毯上张开"),
    (33.10, 35.42, "镜厅的木板地我点脚轻呼气"), (35.44, 38.56, "白裙飘起挺直的单臂  告诉我怎样小心用力"),
    (38.58, 41.28, "蕾丝边的发饰描绘我忐忑打乱的舞技"), (41.30, 43.66, "而贵族们浅笑着行宫廷礼"),
    (43.68, 46.60, "拉肩带跳接一段皮罗埃特旋转"), (46.62, 48.96, "继续旋转  到晚宴的另一半"),
    (48.98, 51.48, "戴假发的公爵眼神轻慢  脸色昏暗"), (51.50, 54.56, "我心绪早已怠倦  只盯着那艘糖船"),
    (54.58, 57.62, "我独自起舞"), (57.64, 60.74, "在这间旧屋"), (60.76, 63.28, "压拍的脚步"), (63.30, 65.66, "像某种庆祝"),
    (65.68, 68.48, "我独自起舞"), (68.50, 71.36, "在每个下午"), (71.38, 74.04, "急促的深呼"), (74.06, 77.00, "像某种臣服"),
    (100.86, 103.56, "王妃望着烛台  涂粉的脸妆惨白"), (103.58, 106.12, "厚重的绒绸窗帘隔出了我的表演地带"),
    (106.14, 108.56, "慢慢慢油画的肖像开始有了动感"), (108.58, 111.34, "我了解那是相对运动因为我在侧转"),
    (111.36, 114.00, "起始脚步丁字站好头昂三十度角"), (114.02, 116.78, "我的微笑似无缥缈回应你的高傲"),
    (116.80, 119.66, "虽然不甘敬畏却留连那种滋味"), (119.68, 122.50, "当水晶的高脚杯碰撞在我周围"),
    (122.60, 125.18, "芭蕾  芭蕾"), (125.20, 127.62, "多想跳它在它诞生的社会"),
    (127.64, 130.34, "在黎塞留的主教剧场一跳成名"), (130.36, 132.94, "让假面遮挡我享受的那种心情"),
    (132.96, 135.78, "彻底沉下的夕阳黑夜帮我打退想象"), (135.80, 138.48, "最后忧伤的晚上我跳下那五楼的窗"),
    (138.50, 141.20, "这座老形体馆将在明晨死亡"), (141.22, 144.40, "我想这种祭奠应该不算失常"),
    (145.00, 147.26, "我独自起舞"), (147.28, 150.20, "最后的旧屋"), (150.22, 152.88, "凌乱的脚步"), (152.90, 155.34, "像某种痛哭"),
    (155.36, 158.10, "我独自起舞"), (158.12, 160.86, "最后的下午"), (160.88, 163.52, "舒展的深呼"), (163.54, 166.60, "像某种谢幕"),
    (188.10, 191.00, "我独自起舞"), (191.02, 194.00, "最后的旧屋"), (194.02, 196.30, "凌乱的脚步"), (196.32, 198.56, "像某种痛哭"),
    (198.58, 201.38, "我独自起舞"), (201.40, 204.14, "最后的下午"), (204.16, 207.36, "舒展的深呼"), (207.38, 210.60, "像某种谢幕"),
]
FLASH = [(33.00, .9), (100.77, .9), (122.50, .6), (170.40, .5), (182.70, .5)]  # 闪白转场（中心时刻, 总时长）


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
    over(img, TITLE_IMG, fade(t, 4.6, 10.25, 1.0))
    over(img, END_IMG, fade(t, 228.6, DUR - .2, 1.6))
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
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", "独自芭蕾_MV.mp4"], check=True)
    print("done")
