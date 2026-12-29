# 用 mlx-whisper 取逐字时间戳。用法：python transcribe.py song.wav [起秒 时长 "提示词"]
# 整首识别常漏掉间奏后的段落：对漏掉的区间单独切出来、带上该段歌词作 initial_prompt 再识别一次
import json, subprocess, sys
import mlx_whisper

src = sys.argv[1]; off = 0.0; prompt = None
if len(sys.argv) > 2:
    off, dur, prompt = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(off), "-t", str(dur), "-i", src, "-ac", "1", "-ar", "16000", "_seg.wav"], check=True)
    src = "_seg.wav"
r = mlx_whisper.transcribe(src, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="zh",
                           initial_prompt=prompt, word_timestamps=True, condition_on_previous_text=False)
if off == 0:
    json.dump(r["segments"], open("whisper.json", "w"), ensure_ascii=False, indent=1)
for s in r["segments"]:
    print(f'{s["start"] + off:7.2f} {s["end"] + off:7.2f}  {s["text"]}')
    print("    ", " ".join(f'{w["word"]}@{w["start"] + off:.2f}' for w in s.get("words", [])))
