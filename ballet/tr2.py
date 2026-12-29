import mlx_whisper
for f, off, p in [("s1.wav",95,"王妃望着烛台 涂粉的脸妆惨白 厚重的绒绸窗帘隔出了我的表演地带 慢慢慢油画的肖像开始有了动感 我了解那是相对运动因为我在侧转 起始脚步丁字站好头昂三十度角"),("s2.wav",160,"我独自起舞 最后的下午 舒展的深呼 像某种谢幕")]:
    r = mlx_whisper.transcribe(f, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="zh", word_timestamps=True, initial_prompt=p, condition_on_previous_text=False)
    for s in r["segments"]:
        print(f'{s["start"]+off:7.2f} {s["end"]+off:7.2f} {s["text"]}')
