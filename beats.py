import librosa, numpy as np, json
y, sr = librosa.load("song.wav", sr=22050, mono=True)
tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
bt = librosa.frames_to_time(beats, sr=sr)
print("tempo", tempo, "nbeats", len(bt), "first", bt[:8])
rms = librosa.feature.rms(y=y, hop_length=2205)[0]  # 0.1s
for i in range(0, len(rms), 20):
    seg = rms[i:i+20]
    print(f"{i/10:6.1f}s  {'#'*int(seg.mean()*200)}")
json.dump({"tempo": float(np.atleast_1d(tempo)[0]), "beats": bt.tolist()}, open("beats.json","w"))
