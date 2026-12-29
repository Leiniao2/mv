# 《虞美人》MV v2：Google Flow 生成的古风画作做幻灯片，慢推/慢拉/平移 + 叠化 + 歌词
import numpy as np, subprocess, sys, os
from multiprocessing import Pool
from PIL import Image
from render import W, H, FPS, DUR, LYRICS, LINES, make_lyric, make_title, over, fade

D = "flow/img/"
IMG = {
    "city_a": "Ancient_palace_city_under_moon_dad7b606", "city_b": "Ancient_palace_under_bright_moon_873f55a4",
    "rail_a": "Carved_jade_balustrades_in_moonl_c7d6b829", "rail_b": "Jade_marble_balustrades_in_moonl_7749447f",
    "cliff_a": "Ink_painting_of_towering_cliffs_7247e5a1", "cliff_b": "Ink_painting_of_towering_cliffs_af3ad912",
    "pav_a": "Lantern_glows_in_wooden_pavilion_e3c3abcc", "pav_b": "Wooden_pavilion_with_glowing_lan_8e3c6037",
    "lantern": "Lantern_swaying_in_rain_drizzle_85ff41b3", "eaves": "Rain_dripping_from_palace_eaves_5e48a113",
    "lotus_a": "Lotus_pond_with_stone_bridge_3c77bb85", "lotus_b": "Lotus_pond_with_stone_bridge_c3d231fc",
    "mtn_a": "Misty_mountains_under_full_moon_2e771b5f", "mtn_b": "Mist_mountains_under_full_moon_e8a4421e",
    "hall_a": "Moonlight_illuminates_abandoned__71e0ffd4", "hall_b": "Moonlight_illuminates_abandoned__553ca007",
    "mriver_a": "Moonlit_river_in_ancient_China_6b66153b", "mriver_b": "Moonlit_river_in_ancient_China_bb949840",
    "peach_a": "Peach_blossoms_falling_in_spring_a7d01ba9", "peach_b": "Peach_blossom_branches_in_wind_10fe29f1",
    "plum_a": "Plum_blossom_silhouette_moon_211f17e2", "plum_b": "Plum_blossom_branch_full_moon_8828f41f",
    "maple_a": "Red_maple_leaves_over_lake_172be8bd", "maple_b": "Red_maple_leaves_drifting_over_692a422c",
    "flow_a": "River_flowing_through_misty_moun_31b3daef", "flow_b": "River_flowing_through_misty_moun_545b34eb",
    "dawn_a": "River_flowing_toward_misty_horizon_3267926f", "dawn_b": "River_flowing_toward_misty_horizon_6803ff93",
    # 第二批：贴合李煜亡国、幽禁、思故国的叙事
    "tower": "../img2/Figure_gazing_at_full_moon_0e5cd838|flip", "desk": "../img2/Scholars_desk_at_night_48c23906",
    "banquet": "../img2/Banquet_hall_of_imperial_palace_8cbd20f1", "qinhuai": "../img2/Boats_drifting_on_Qinhuai_River_c3da6fc0",
    "gate": "../img2/Closed_gate_at_ancient_palace_866be3be", "ship": "../img2/Wooden_ship_crossing_Yangtze_River_07039fcb",
    "court": "../img2/Locked_courtyard_at_night_b8c68cc7", "toast": "../img2/Figure_raising_wine_to_moon_1196d193",
    "lantern_river": "../img2/Paper_lantern_floating_on_river_92a44a1c",
}
# 每一遍歌词 8 句各配一张图（只唱后半段的第 3 遍从第 5 句开始）
VERSES = [
    ["peach_a", "maple_a", "pav_a", "city_a", "rail_a", "hall_a", "mriver_a", "flow_a"],
    ["plum_a", "maple_b", "pav_b", "city_b", "rail_b", "hall_b", "mriver_b", "flow_b"],
    ["toast", "court", "tower", "city_a", "eaves", "lantern", "lotus_a", "dawn_a"],
    ["peach_b", "plum_b", "pav_a", "city_b", "rail_b", "hall_a", "mriver_a", "flow_a"],
    ["peach_a", "maple_b", "pav_b", "city_a", "rail_a", "hall_b", "mriver_b", "flow_b"],
]
MOVES = ["in", "right", "out", "left", "in", "up", "out", "right", "left", "in"]

SHOTS = [(0.0, 9.4, "desk", "out"), (9.4, 16.74, "tower", "in")]  # 前奏 + 片头
v, k = 0, 0
line_starts = []
for i, (a, b, ln) in enumerate(LYRICS):
    if i > 0 and ln <= LYRICS[i - 1][2]:
        v += 1
    line_starts.append((a, VERSES[v][ln]))
INTERLUDE = [(79.0, "banquet"), (86.9, "qinhuai"), (94.8, "gate"), (102.7, "ship")]
ENDING = [(211.0, "lantern_river"), (219.0, "dawn_b")]
starts = sorted(line_starts + INTERLUDE + ENDING)
for j, (a, name) in enumerate(starts):
    b = starts[j + 1][0] if j + 1 < len(starts) else DUR
    if a < 79 <= b:  # 第 2 遍最后一句延伸到间奏开始
        b = 79.0
    SHOTS.append((a, b, name, MOVES[j % len(MOVES)]))
XF = 0.5  # 叠化半宽（秒）

_cache = {}


def img(name):
    if name not in _cache:
        path, _, flag = IMG[name].partition("|")
        im = Image.open(D + path + ".jpg").convert("RGB")
        _cache[name] = im.transpose(Image.FLIP_LEFT_RIGHT) if flag == "flip" else im
    return _cache[name]


def view(name, move, u):
    """u: 0..1 在镜头内的进度，返回 1920x1080 画面"""
    im = img(name); sw, sh = im.size
    u = u * u * (3 - 2 * u) * .6 + u * .4  # 略缓动
    z0, z1 = {"in": (1.0, 1.14), "out": (1.14, 1.0)}.get(move, (1.10, 1.10))
    z = z0 + (z1 - z0) * u
    cw, ch = sw / z, sh / z
    cx, cy = sw / 2, sh / 2
    span_x, span_y = (sw - cw) / 2, (sh - ch) / 2
    if move == "right": cx += span_x * (2 * u - 1) * .9
    if move == "left": cx -= span_x * (2 * u - 1) * .9
    if move == "up": cy -= span_y * (2 * u - 1) * .9
    x0, y0 = cx - cw / 2, cy - ch / 2
    s = cw / W
    out = im.transform((W, H), Image.AFFINE, (s, 0, x0, 0, s, y0), resample=Image.BICUBIC)
    return np.asarray(out, np.float32) / 255


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGN = (1 - .45 * (((xx / W - .5) * 1.1) ** 2 + ((yy / H - .5) * 1.3) ** 2))[..., None].clip(0, 1)
CREDITS = ["演唱  AI王菲", "作曲  太雷鸟", "作词  李煜"]
TITLE = make_title("虞美人", CREDITS)
END = make_title("虞美人", ["一江春水向东流"])
LYR = [make_lyric(s) for s in LINES]


def frame(i):
    t = i / FPS
    acc, wsum = 0, 0
    for a, b, name, move in SHOTS:
        w = float(np.clip(min((t - (a - XF)) / (2 * XF), ((b + XF) - t) / (2 * XF)), 0, 1))
        if a == 0: w = 1.0 if t < b - XF else w
        if b >= DUR: w = 1.0 if t > a + XF else w
        if w > 0:
            u = np.clip((t - a + XF) / (b - a + 2 * XF), 0, 1)
            acc = acc + w * view(name, move, u); wsum += w
    fr = acc / wsum
    fr = fr * VIGN
    # 歌词下方压暗一条，保证可读
    over(fr, TITLE, fade(t, 1.5, 9.0, 1.2))
    over(fr, END, fade(t, 214, 229.5, 2.0))
    for a, b, k in LYRICS:
        al = fade(t, a - .15, b, .35)
        if al > 0:
            over(fr, LYR[k], al, 900)
    fr *= min(1, t / 2.0, (DUR - t) / 2.5)
    return (np.clip(fr, 0, 1) * 255).astype(np.uint8)


def render_chunk(args):
    ci, f0, f1 = args
    out = f"chunks2/{ci:02d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(f0, f1):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--plan"]:
        for s in SHOTS: print(f"{s[0]:7.2f} {s[1]:7.2f}  {s[2]:9s} {s[3]}")
        sys.exit()
    if sys.argv[1:2] == ["--still"]:
        for t in map(float, sys.argv[2:]):
            Image.fromarray(frame(int(t * FPS))).save(f"still2_{t:06.1f}.jpg", quality=88)
        sys.exit()
    os.makedirs("chunks2", exist_ok=True)
    N = round(DUR * FPS); K = 12
    with Pool(K) as pool:
        outs = pool.map(render_chunk, [(c, N * c // K, N * (c + 1) // K) for c in range(K)])
    with open("chunks2/list.txt", "w") as f:
        f.writelines(f"file '{os.path.basename(o)}'\n" for o in outs)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", "chunks2/list.txt", "-i", "song.wav",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", "虞美人_MV_v4.mp4"], check=True)
    print("done")
