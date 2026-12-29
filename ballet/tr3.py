import mlx_whisper
r = mlx_whisper.transcribe("s1.wav", path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="zh", word_timestamps=True, initial_prompt="王妃望着烛台 涂粉的脸妆惨白 厚重的绒绸窗帘隔出了我的表演地带", condition_on_previous_text=False)
for s in r["segments"]:
    print(" ".join(f'{w["word"]}@{w["start"]+95:.2f}' for w in s.get("words",[])))
