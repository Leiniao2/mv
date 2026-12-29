import mlx_whisper, sys
for f, off in [("a1.wav",0),("a2.wav",124)]:
    r = mlx_whisper.transcribe(f, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="zh", word_timestamps=True,
        initial_prompt="阳光洒在佛州Wendy's快餐店，汽车取餐窗口排队到了高速边")
    for s in r["segments"]:
        print(f'{s["start"]+off:7.2f} {s["end"]+off:7.2f} {s["text"]}')
        print("   ", " ".join(f'{w["word"]}@{w["start"]+off:.2f}' for w in s["words"][:3]))
