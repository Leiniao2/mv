# 根据 edit.py 的镜头表生成 素材来源.txt（Pexels 链接列表，Pexels License 免费商用无需署名）
import re
src = open("edit.py", encoding="utf-8").read()
body = src[src.index("S = ["):]; body = body[:body.index("\n]\n")]
ids, notes = [], {}
for line in body.splitlines():
    m = re.match(r'\s*\(([\d.]+),\s*"(\d+)",\s*(\d+),\s*"\w+"\),\s*#\s*(.*)', line)
    if m and m.group(2) not in ids:
        ids.append(m.group(2)); notes[m.group(2)] = m.group(4)
with open("素材来源.txt", "w", encoding="utf-8") as f:
    f.write("《大雾山下》MV 视频素材来源（全部来自 Pexels，Pexels License：免费使用，无需署名）\n\n")
    for i in ids:
        f.write(f"https://www.pexels.com/video/{i}/    {notes[i]}\n")
print(len(ids), "clips")
