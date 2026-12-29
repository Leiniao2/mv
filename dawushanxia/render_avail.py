# 只渲染 pexels/ 里已下载完成的镜头分段（与下载并行），edit.py 最后再补齐剩余并拼接
import os, sys
from multiprocessing import Pool
sys.argv = ["edit.py"]
import edit

if __name__ == "__main__":  # macOS spawn 模式下子进程会重新 import 本文件，必须加守卫
    idx = [i for i, (t, sid, a, look) in enumerate(edit.S) if sid == "BLACK" or os.path.exists(f"pexels/{sid}.mp4")]
    idx = [i for i in idx if not os.path.exists(f"seg/{i:03d}.mp4")]
    os.makedirs("seg", exist_ok=True)
    with Pool(6) as p:
        outs = p.map(edit.render, idx)
    print("rendered", len(outs), "segments")
