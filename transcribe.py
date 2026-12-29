import mlx_whisper, json
lyrics = open("lyrics_prompt.txt").read()
r = mlx_whisper.transcribe("song.wav", path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
    language="zh", initial_prompt=lyrics, word_timestamps=True, condition_on_previous_text=False)
json.dump(r["segments"], open("whisper.json","w"), ensure_ascii=False, indent=1)
for s in r["segments"]:
    print(f'{s["start"]:7.2f} {s["end"]:7.2f}  {s["text"]}')
