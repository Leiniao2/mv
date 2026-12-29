# 《独自芭蕾》MV 剪辑：逐句切镜，现实（旧练功房）与幻想（宫廷）交替，全部为 Pexels 实拍
# 第 1 步：按镜头表渲染统一规格的分段（1920x1080 / 30fps / 调色），再无损拼接为 video_raw.mp4
import json, os, subprocess, sys
from multiprocessing import Pool

W, H, FPS, DUR = 1920, 1080, 30, 237.36
DURS = json.load(open("durations.json"))
# 调色：warm=现实午后暖调（略褪色），gold=宫廷烛光，night=夜，stage=舞台暗场
LOOK = {
    "warm": "eq=saturation=0.82:contrast=1.04:gamma=0.98,colorbalance=rs=0.04:gs=0.01:bs=-0.05:rm=0.04:bm=-0.04:rh=0.02:bh=-0.03,curves=all='0/0.015 1/0.98'",
    "gold": "eq=saturation=0.95:contrast=1.05,colorbalance=rs=0.03:bs=-0.04:rm=0.03:bm=-0.03,curves=all='0/0.01 1/0.99'",
    "night": "eq=saturation=0.75:contrast=1.03,colorbalance=rs=-0.04:bs=0.06:rm=-0.02:bm=0.04,curves=all='0/0.015 1/0.97'",
    "stage": "eq=saturation=0.85:contrast=1.06,colorbalance=rs=0.02:bs=-0.02,curves=all='0/0.01 1/0.99'",
}

# (起始秒, Pexels 视频 id, 入点秒, 调色)
S = [
    (0.00, "10646292", 0, "warm"),                       # 前奏：旧座钟
    (4.20, "10637178", 0, "warm"),                       # 片头：空旷的练功房
    (10.43, "9160922", 8, "warm"),                        # 挂钟在暮光中把十七点敲响
    (13.33, "12251808", 0, "warm"),      # 灰尘还静静躺在这间练功房
    (16.03, "10637340", 8, "warm"),                       # 背起手踏上舞鞋
    (18.69, "10637341", 0, "warm"),                       # 高贵的旋律充斥一切
    (21.45, "8935479", 10, "warm"),                       # 不要笑我…独自练舞来
    (24.21, "8934020", 3, "warm"),                        # 没有了寂寞作陪
    (26.87, "8382683", 5, "warm"),  # 打卷的磁带
    (28.40, "12321388", 6, "warm"),                       # 恰好停到最高潮的前拍
    (29.57, "10637181", 0, "warm"),                       # 幻想在这灰毯上张开
    (33.00, "34502989", 0, "gold"),  # 镜厅的木板地
    (35.33, "8462437", 7, "stage"),                       # 白裙飘起挺直的单臂
    (38.47, "8462432", 3, "stage"),                       # 蕾丝边的发饰
    (41.19, "6718794", 0, "gold"),  # 贵族们浅笑着行宫廷礼
    (43.57, "26607116", 0, "stage"),                      # 皮罗埃特旋转
    (46.51, "8935471", 1, "warm"),                        # 继续旋转
    (47.60, "6718921", 18, "gold"),  # 到晚宴的另一半
    (48.87, "6718798", 30, "gold"),   # 戴假发的公爵
    (51.39, "9788788", 15, "gold"),               # 只盯着那艘糖船
    (54.49, "8934149", 0, "warm"),                        # 副歌一：我独自起舞
    (57.53, "4990362", 10, "warm"),                       # 在这间旧屋
    (60.65, "8934022", 2, "warm"),                        # 压拍的脚步
    (63.19, "5111183", 2, "warm"),                        # 像某种庆祝
    (65.57, "10637178", 14, "warm"),                      # 我独自起舞
    (68.39, "8934035", 10, "warm"),                       # 在每个下午
    (71.27, "8933624", 1, "warm"),                        # 急促的深呼
    (73.95, "10637337", 25, "warm"),                      # 像某种臣服
    (77.30, "10637173", 0, "warm"),                       # 间奏
    (81.40, "4990439", 2, "warm"),
    (85.50, "4997166", 0, "warm"),
    (89.60, "5897435", 4, "warm"),
    (93.70, "4990367", 0, "warm"),
    (97.20, "10646294", 0, "gold"),
    (100.77, "6842413", 18, "gold"),  # 王妃望着烛台
    (103.47, "6899905", 0, "gold"),  # 厚重的绒绸窗帘
    (106.03, "36883805", 8, "gold"),      # 油画的肖像开始有了动感
    (108.47, "8934383", 2, "warm"),                       # 相对运动 我在侧转
    (111.25, "5897379", 2, "warm"),                       # 起始脚步丁字站好
    (112.60, "10637180", 0, "warm"),                      # 头昂三十度角
    (113.91, "6718806", 30, "gold"),  # 回应你的高傲
    (116.69, "6719117", 20, "gold"),  # 不甘敬畏却留连那种滋味
    (119.57, "6718801", 0, "gold"),           # 水晶的高脚杯碰撞
    (122.50, "8462437", 0, "stage"),                      # 芭蕾 芭蕾
    (125.09, "9790403", 30, "gold"),  # 在它诞生的社会
    (127.53, "41494927", 0, "gold"),  # 黎塞留的主教剧场一跳成名
    (130.25, "9076354", 0, "gold"),  # 让假面遮挡
    (132.85, "856338", 0, "night"),                       # 彻底沉下的夕阳
    (135.69, "36989632", 2, "night"),   # 最后忧伤的晚上 五楼的窗
    (138.39, "5594429", 2, "night"),            # 老形体馆将在明晨死亡
    (141.11, "8674550", 10, "gold"),                        # 祭奠
    (144.90, "26607115", 0, "stage"),                     # 副歌二：我独自起舞
    (147.17, "4990395", 5, "warm"),                       # 最后的旧屋
    (150.11, "8934150", 0, "warm"),                       # 凌乱的脚步
    (152.79, "8462302", 8, "stage"),                      # 像某种痛哭
    (155.25, "26491576", 0, "stage"),                     # 我独自起舞
    (158.01, "8934036", 20, "warm"),                      # 最后的下午
    (160.77, "8462327", 6, "stage"),                      # 舒展的深呼
    (163.43, "8462445", 10, "stage"),                     # 像某种谢幕
    (166.30, "8462219", 4, "stage"),                      # 器乐高潮
    (170.40, "6752238", 0, "gold"),
    (174.50, "10637174", 6, "warm"),
    (178.60, "4990466", 0, "warm"),
    (182.70, "30801301", 0, "gold"),
    (185.60, "8934151", 4, "warm"),
    (188.03, "8462479", 0, "warm"),                       # 安静段：我独自起舞 最后的旧屋
    (193.95, "8934153", 0, "night"),   # 凌乱的脚步 像某种痛哭
    (198.49, "10637176", 2, "warm"),                      # 我独自起舞
    (201.29, "8934035", 25, "warm"),                      # 最后的下午
    (204.05, "10637342", 10, "warm"),                     # 舒展的深呼
    (207.27, "5897376", 8, "warm"),                       # 像某种谢幕
    (210.50, "8935735", 0, "warm"),                       # 尾声：旧舞鞋
    (215.50, "8934148", 15, "warm"),
    (221.00, "5594431", 0, "night"),           # 黎明，拆除
    (228.00, "12251808", 0, "night"),
    (233.60, "BLACK", 0, "warm"),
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
