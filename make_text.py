from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
from edit import LYRICS

FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
os.makedirs("text", exist_ok=True)
lines = [l.strip() for l in open("lyrics.txt", encoding="utf-8") if l.strip()]
assert len(lines) == len(LYRICS), (len(lines), len(LYRICS))

# 歌词：白字黑描边，放在下方黑边 (y 948-1080) 里
f = ImageFont.truetype(FONT, 54, index=2)
for i, text in enumerate(lines):
    img = Image.new("RGBA", (1920, 132), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((960, 64), text, font=f, anchor="mm", fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    img.save(f"text/lyric_{i:02d}.png")


def title(path, main, sub, size):
    W, H = 1920, 1080
    fm = ImageFont.truetype(FONT, size, index=2)
    fs = ImageFont.truetype(FONT, size // 4, index=2)
    cy = 500
    # 渐变填充：粉 -> 橙
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text((W // 2, cy), main, font=fm, anchor="mm", fill=255)
    grad = Image.new("RGBA", (W, H))
    box = mask.getbbox()
    gd = ImageDraw.Draw(grad)
    for y in range(box[1], box[3] + 1):
        t = (y - box[1]) / max(1, box[3] - box[1])
        c = (int(255), int(70 + 120 * t), int(190 - 150 * t), 255)
        gd.line([(0, y), (W, y)], fill=c)
    # 外描边 + 光晕
    stroke = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(stroke).text((W // 2, cy), main, font=fm, anchor="mm", fill=(40, 0, 60, 255),
                                stroke_width=10, stroke_fill=(40, 0, 60, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).text((W // 2, cy), main, font=fm, anchor="mm", fill=(255, 60, 200, 200),
                              stroke_width=18, stroke_fill=(255, 60, 200, 200))
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(stroke)
    out.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(out)
    d.text((W // 2, cy + size * 0.85), sub, font=fs, anchor="mm", fill=(255, 255, 255, 255),
           stroke_width=3, stroke_fill=(0, 0, 0, 255))
    out.save(path)


title("text/title.png", "佛罗里达不养闲人", "F L O R I D A   M A N   M V", 150)
title("text/endtitle.png", "佛罗里达不养闲人", "再奇葩的故事都不算新闻", 120)
print(len(lines), "lyrics + 2 titles")
