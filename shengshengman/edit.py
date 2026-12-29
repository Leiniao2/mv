# 《声声慢》MV 剪辑：逐句切镜，汉服女子 / 秋雨黄花 / 雁阵暮色 / 烟雨楼台 四条视觉线交替，全部为 Pexels 实拍
# 第 1 步：按镜头表渲染统一规格的分段（1920x1080 / 30fps / 调色），再无损拼接为 video_raw.mp4
import json, os, subprocess, sys
from multiprocessing import Pool

W, H, FPS, DUR = 1920, 1080, 30, 206.88
DURS = json.load(open("durations.json"))
# 调色：mist=烟雨青灰（略降饱和、阴影偏青），autumn=秋日暖黄（黄花/落叶），dusk=黄昏暖灰，night=夜/烛光偏冷暗，ink=近水墨（低饱和）
LOOK = {
    "mist": "eq=saturation=0.72:contrast=1.05:gamma=0.99,colorbalance=rs=-0.03:gs=0.00:bs=0.04:rm=-0.02:bm=0.02:rh=0.02:bh=-0.02,curves=all='0/0.012 1/0.985'",
    "autumn": "eq=saturation=0.88:contrast=1.04,colorbalance=rs=0.04:gs=0.01:bs=-0.05:rm=0.03:bm=-0.04:rh=0.02:bh=-0.03,curves=all='0/0.01 1/0.985'",
    "dusk": "eq=saturation=0.80:contrast=1.05:gamma=0.98,colorbalance=rs=0.03:bs=-0.03:rm=0.02:bm=-0.02:rh=0.03:bh=-0.04,curves=all='0/0.012 1/0.98'",
    "night": "eq=saturation=0.70:contrast=1.04:brightness=-0.02,colorbalance=rs=-0.04:bs=0.06:rm=-0.02:bm=0.04,curves=all='0/0.012 1/0.97'",
    "ink": "eq=saturation=0.45:contrast=1.06,colorbalance=rs=-0.02:bs=0.03,curves=all='0/0.012 1/0.985'",
}

# (起始秒, 素材 id, 入点秒 / 照片运镜, 调色)。"P:" 开头为 Pexels 照片，第三项为 in/out/left/right/up/down
# 全片只有一位主角：青衣斗笠女子（34759790 / 34759800 / 34759784，同一人三机位，拆成十几段复用）；其余镜头一律无人或只有手
S = [
    (0.00, "32479500", 0, "mist"),       # 前奏：雾中孤舟
    (6.50, "32076641", 2, "mist"),       # 片头：雨后云山
    # ── 上阕 第一遍 ──
    (12.85, "34759790", 0, "dusk"),      # 寻寻觅觅：A 低头抚斗笠
    (14.84, "29171873", 1, "ink"),       # 凄凄惨惨戚戚：雾锁远山（近水墨）
    (18.56, "8055213", 2, "dusk"),       # 乍暖还寒时候：白纱随风
    (20.76, "34759800", 2, "dusk"),      # 最难将息：A 侧身近景
    (24.24, "40057787", 1, "dusk"),      # 三杯两盏淡酒：红封酒坛
    (27.08, "35461442", 3, "autumn"),    # 怎敌他晚来风急：枯叶被风卷走
    (30.22, "35046644", 2, "mist"),      # 雁过也：雁群掠空
    (32.00, "34759790", 10, "dusk"),     # 正伤心：A 抬眼
    (33.60, "10436069", 3, "dusk"),      # 却是旧时相识：雁阵穿过霞云
    (35.72, "1689829", 3, "autumn"),     # 满地黄花堆积：黄菊遍地
    (38.64, "5002344", 2, "autumn"),     # 憔悴损：垂落的黄花
    (39.84, "3999400", 10, "autumn"),    # 如今有谁堪摘：雨中落花
    (42.68, "P:7046560", "in", "dusk"),  # 守着窗儿：粉墙花窗与斜阳树影
    (44.46, "36819548", 3, "night"),     # 独自怎生得黑：暮云渐暗
    (46.30, "6793092", 1, "night"),      # 手捧香炉
    (48.20, "34633234", 1, "mist"),      # 梧桐更兼细雨：雨中红叶
    (51.70, "17079051", 5, "mist"),      # 到黄昏点点滴滴：雨打瓦檐
    (53.50, "34714998", 6, "mist"),      # 雨滴涟漪
    (55.10, "34759790", 4.5, "dusk"),    # 这次第：A 垂目
    (56.70, "9478321", 0, "ink"),        # 怎一个愁字了得：蘸墨
    # ── 间奏一 ──
    (60.40, "39266964", 1, "mist"),      # 水畔楼阁
    (64.50, "P:7046557", "in", "mist"),  # 雾中水榭
    (68.60, "P:39631761", "left", "mist"),    # 园林水阁（原为北京式宫殿，明清皇家建筑与宋词不合，换掉）
    # ── 上阕 第二遍 ──
    (72.76, "34759784", 0.8, "dusk"),    # 寻寻觅觅：A 立于花前（第三机位；3.4s 后左侧有路人入画，只能用 0–3.3s）
    (75.10, "36473320", 1, "mist"),      # 冷冷清清：空室字画
    (76.42, "6017436", 2, "mist"),       # 凄凄惨惨戚戚：暗处枯花
    (79.56, "P:7073425", "left", "dusk"),# 乍暖还寒时候：木壁上的花窗光影
    (82.30, "34759800", 12, "dusk"),     # 最难将息：A 侧身
    (85.44, "P:11632879", "in", "dusk"), # 三杯两盏淡酒：铜爵
    (88.72, "31224964", 2, "mist"),      # 怎敌他晚来风急：枯枝残叶
    (91.76, "34566851", 10, "mist"),     # 雁过也 正伤心：雁阵
    (94.40, "34759790", 12, "dusk"),     # 却是旧时相识：A 望向雁阵
    (96.00, "36597738", 2, "mist"),      # 人字雁阵
    (97.64, "6965643", 2, "autumn"),     # 满地黄花堆积：堆积的黄花瓣
    (100.18, "7765376", 3, "ink"),       # 憔悴损：暗处枯花
    (101.34, "1494254", 4, "autumn"),    # 如今有谁堪摘：枯萎的花头
    (104.32, "P:35831301", "in", "mist"),# 守着窗儿：粉墙花窗
    (106.02, "39750684", 3, "night"),    # 独自怎生得黑：云遮月
    (108.86, "5658998", 3, "mist"),      # 梧桐更兼细雨：雨中黄叶
    (110.56, "35761664", 5, "mist"),     # 雨打竹叶
    (113.28, "35473324", 1, "mist"),     # 到黄昏点点滴滴：檐角滴水
    (115.20, "38998355", 2, "mist"),     # 荷叶雨滴
    (116.56, "34759790", 20, "dusk"),    # 这次第：A 抬头
    (117.94, "30128060", 1, "ink"),      # 怎一个愁字了得：笔下墨字
    # ── 间奏二（古筝）──
    (121.50, "P:6538009", "left", "mist"),    # 寒塘长廊
    (125.50, "P:39563684", "in", "autumn"),   # 银杏与江南屋檐（原为银杏与北京宫墙，换掉）
    (129.50, "13154515", 2, "mist"),     # 烟雨平湖
    (134.00, "13237112", 3, "mist"),     # 云遮远山
    (138.86, "9039679", 3, "dusk"),      # 古筝独奏：抚弦
    (142.86, "34759790", 14, "dusk"),    # A 伫立出神
    # ── 下阕 第三遍 ──
    (146.46, "9851873", 4, "autumn"),    # 满地黄花堆积：银杏纷落
    (149.42, "6475366", 3, "mist"),      # 憔悴损：一朵残菊
    (150.58, "853756", 2, "autumn"),     # 如今有谁堪摘：风中野菊
    (153.36, "P:7582617", "in", "dusk"), # 守着窗儿：长窗空堂
    (155.22, "30449771", 2, "dusk"),     # 独自怎生得黑：暮色林梢
    (159.04, "9632859", 1, "mist"),      # 梧桐更兼细雨：雨后暗叶
    (162.46, "32021261", 4, "mist"),     # 到黄昏点点滴滴：檐下雨线
    (164.30, "34633236", 1, "mist"),     # 水面浮叶
    (165.84, "34759784", 0, "dusk"),     # 这次第：A
    (167.12, "856911", 0.5, "ink"),      # 怎一个愁字了得：笔写汉字（此素材 4.35s 处硬切到老人脸，入点只能 ≤0.7；14.6–17.9 为印章段）
    # ── 下阕 第四遍 ──
    (170.70, "P:29519559", "in", "autumn"),   # 满地黄花堆积：黄菊
    (174.02, "5002343", 2, "autumn"),    # 憔悴损：垂花
    (175.18, "34759800", 24, "dusk"),    # 如今有谁堪摘：A 侧身低头
    (178.18, "38365017", 1, "night"),    # 守着窗儿：圆雕花窗
    (179.86, "5571753", 2, "night"),     # 独自怎生得黑：云中月
    (183.58, "6070842", 2, "mist"),      # 梧桐更兼细雨：红叶水珠
    (186.80, "17079051", 20, "mist"),    # 到黄昏点点滴滴：雨打瓦檐
    (188.70, "34714998", 20, "mist"),    # 涟漪
    (190.34, "34759790", 18, "dusk"),    # 这次第：A
    (191.76, "856911", 14.6, "ink"),     # 怎一个愁字了得：落下印章
    # ── 尾声 ──
    (194.84, "34759790", 24, "dusk"),    # A 静立
    (198.50, "32479500", 6, "mist"),     # 雾中孤舟远去（片尾署名）
    (205.00, "BLACK", 0, "mist"),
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
    elif src.startswith("P:"):  # 静态照片 + 缓慢推拉（Ken Burns）：arg 为运镜方式 in/out/left/right/up/down
        pid, mode = src[2:], arg
        z = {"in": f"1+0.10*on/{n}", "out": f"1.10-0.10*on/{n}"}.get(mode, "1.08")
        x = {"left": f"(iw-iw/zoom)*(1-on/{n})", "right": f"(iw-iw/zoom)*on/{n}"}.get(mode, "(iw-iw/zoom)/2")
        y = {"up": f"(ih-ih/zoom)*(1-on/{n})", "down": f"(ih-ih/zoom)*on/{n}"}.get(mode, "(ih-ih/zoom)/2")
        # 先 3 倍过采样再 zoompan，减少整数裁切带来的抖动
        pre = (f"scale={W*3}:{H*3}:force_original_aspect_ratio=increase:flags=lanczos,crop={W*3}:{H*3},"
               f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={FPS}")
        subprocess.run(enc_cmd(out, look, ["-i", f"photos/{pid}.jpg", "-frames:v", str(n)], pre), check=True)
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
