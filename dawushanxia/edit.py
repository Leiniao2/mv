# 《大雾山下》MV 剪辑：逐句切镜，大雾山四季风光（Pexels 实拍）
# 第 1 步：按镜头表渲染统一规格的分段（1920x1080 / 30fps / 调色），再无损拼接为 video_raw.mp4
import json, os, subprocess, sys
from multiprocessing import Pool

W, H, FPS, DUR = 1920, 1080, 30, 209.52
DURS = json.load(open("durations.json"))
# 调色：day=白天通透（轻微暖、略提对比），gold=晚霞/篝火暖金，night=星夜冷蓝，cool=晨雾/冬雪清冷
LOOK = {
    "day": "eq=saturation=1.05:contrast=1.04:gamma=1.0,colorbalance=rs=0.02:bs=-0.02:rh=0.02:bh=-0.02,curves=all='0/0.01 1/0.99'",
    "gold": "eq=saturation=1.02:contrast=1.05,colorbalance=rs=0.05:gs=0.01:bs=-0.05:rm=0.04:bm=-0.04,curves=all='0/0.01 1/0.99'",
    "night": "eq=saturation=0.9:contrast=1.04,colorbalance=rs=-0.03:bs=0.05:rm=-0.02:bm=0.04,curves=all='0/0.012 1/0.98'",
    "cool": "eq=saturation=0.95:contrast=1.03,colorbalance=rs=-0.02:bs=0.03:rm=-0.01:bm=0.02,curves=all='0/0.01 1/0.99'",
}

# (起始秒, Pexels 视频 id, 入点秒, 调色)。切点 ≈ 该句人声起点前 0.1 秒
S = [
    (0.00, "29441029", 0, "cool"),      # 前奏：层叠的蓝色山峦与云雾（大雾山）
    (4.20, "36026712", 0, "cool"),      # 云海航拍
    (8.00, "5717020", 2, "gold"),       # 日出云海（片头标题仍在）
    (11.74, "30178060", 0, "day"),      # 微风吹过田野…麦浪
    (16.00, "29210581", 0, "day"),      # 开着皮卡车（红皮卡 秋日公路）
    (18.60, "4904748", 0, "day"),       # 把快乐装满了车厢（满载的皮卡航拍）
    (20.88, "12742754", 2, "day"),      # 大雾山在远方闪烁着光芒（云隙光）
    (25.74, "31207460", 4, "day"),      # 自由的山雀
    (28.20, "14118342", 5, "day"),      # 白云尽头飞翔
    (31.94, "10870558", 2, "day"),      # 山间的小溪（大雾山溪流）
    (36.66, "29648751", 0, "day"),      # 木屋炉火冒着青烟（烟囱）
    (41.50, "855113", 28, "day"),       # 黑熊一家（母熊与幼崽）
    (44.10, "38866051", 0, "day"),      # 黑熊近景
    (46.30, "39623021", 0, "day"),      # 无忧无虑…随风蔓延（风中金色草坡与远山）
    (52.18, "34626114", 0, "day"),      # 副歌一：大雾山下有我最眷恋的温柔
    (57.26, "8975307", 2, "gold"),      # 一把老吉他
    (62.14, "16542902", 0, "night"),    # 在夜色里漂流（银河）
    (66.94, "28870911", 0, "gold"),     # 任凭那晚风吹拂着我的衣袖（夕阳剪影）
    (72.98, "13208527", 10, "day"),     # 间奏：河谷航拍
    (77.20, "4685870", 5, "day"),       # 山脚田园
    (81.28, "18307444", 5, "gold"),     # 晚霞给群山披上外衣
    (86.32, "30892739", 0, "night"),    # 草丛里的萤火虫（夜草）
    (88.60, "35461543", 2, "night"),    # 萤火虫亮起
    (91.18, "30703841", 0, "night"),    # 漫天星光
    (96.06, "36425432", 0, "night"),    # 老木屋前的篝火
    (99.00, "29379633", 2, "gold"),     # 温暖着记忆（炭火）
    (102.30, "28464646", 0, "day"),     # 副歌二：大雾山下（秋日山谷）
    (106.92, "7148254", 1, "gold"),     # 一把老吉他（篝火边弹琴）
    (111.84, "18391079", 0, "night"),   # 夜色里漂流（流星）
    (116.64, "10491726", 20, "day"),    # 晚风吹拂着我的衣袖（麦田里的风）
    (122.68, "15708481", 0, "day"),     # 吉他独奏：秋色盘山路航拍
    (126.70, "7261382", 5, "day"),      # 奔流的溪水
    (130.70, "29143105", 0, "day"),     # 橙红森林航拍
    (134.70, "40458258", 2, "day"),     # 红皮卡穿过林间路
    (138.70, "19073605", 4, "day"),     # 秋山航拍
    (142.70, "35284323", 0, "cool"),    # 云瀑翻过山脊
    (146.44, "13832595", 0, "day"),     # 秋天的红叶把整座山林都燃起
    (149.20, "28482501", 3, "day"),     # 红叶老橡树与远山
    (151.40, "11362104", 0, "cool"),    # 冬日的白雪换上纯净的羽衣（云海雪林）
    (153.50, "19493781", 2, "cool"),    # 雪落林间
    (155.24, "33223416", 0, "day"),     # 每一个季节…（春：花海航拍）
    (157.80, "6406698", 5, "day"),      # 林间黄花
    (160.20, "10870559", 5, "day"),     # 沉醉的生命力（夏：绿林溪流）
    (163.30, "7710443", 1, "day"),      # 充满惊喜（林中的鹿）
    (167.34, "4166082", 10, "day"),     # 副歌三：大雾山下（蓝岭层峦）
    (172.30, "8090962", 3, "gold"),     # 一把老吉他
    (177.12, "38182075", 15, "night"),  # 夜色里漂流（暮色山影）
    (182.00, "35920103", 1, "gold"),    # 晚风吹拂着我的衣袖（白裙旋舞）
    (188.10, "10479590", 0, "gold"),    # 尾奏：夕阳下的山脊
    (193.00, "30220795", 0, "gold"),    # 木屋门廊的灯
    (197.50, "6989020", 0, "gold"),     # 金色落日群山（片尾标题）
    (203.50, "13590682", 5, "cool"),    # 晨光中的层峦，收尾
]


def frames_of(i):
    a = round(S[i][0] * FPS)
    b = round((S[i + 1][0] if i + 1 < len(S) else DUR) * FPS)
    return b - a


def enc_cmd(out, look, src_args, pre_vf=""):
    vf = (pre_vf + "," if pre_vf else "") + LOOK[look] + ",format=yuv420p"
    return ["ffmpeg", "-v", "error", "-y", *src_args, "-vf", vf, "-r", str(FPS), "-c:v", "libx264", "-crf", "14",
            "-preset", "fast", "-pix_fmt", "yuv420p", "-an", out]


def render(i):
    t0, src, arg, look = S[i]; n = frames_of(i); out = f"seg/{i:03d}.mp4"
    if os.path.exists(out) and "--force" not in sys.argv:
        return out
    if src == "BLACK":
        subprocess.run(enc_cmd(out, look, ["-f", "lavfi", "-i", f"color=black:s={W}x{H}:r={FPS}", "-frames:v", str(n)]), check=True)
    else:
        need = n / FPS; avail = DURS[src] - arg - 0.1
        speed = min(1.0, avail / need)  # 素材不够长就放慢
        pre = (f"setpts=PTS/{speed:.4f}," if speed < 1 else "") + \
              f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},tpad=stop_mode=clone:stop=-1"
        subprocess.run(enc_cmd(out, look, ["-ss", str(arg), "-i", f"pexels/{src}.mp4", "-frames:v", str(n)], pre), check=True)
    return out


if __name__ == "__main__":
    os.makedirs("seg", exist_ok=True)
    with Pool(10) as pool:
        outs = pool.map(render, range(len(S)))
    with open("seg/list.txt", "w") as f:
        f.writelines(f"file '{os.path.basename(o)}'\n" for o in outs)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt", "-c", "copy", "video_raw.mp4"], check=True)
    print("frames", subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries",
                                    "stream=nb_read_packets", "-of", "csv=p=0", "video_raw.mp4"], capture_output=True, text=True).stdout,
          "expected", round(DUR * FPS))
