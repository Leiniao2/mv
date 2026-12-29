import json, sys
from multiprocessing import Pool
from PIL import Image
from thumbs import one
if __name__ == "__main__":
    ids=[l.split('/')[0] for l in open(sys.argv[1]).read().split()]
    with Pool(10) as p: res=p.map(one,[i+'.mp4' for i in ids])
    d=json.load(open('durations.json')); d.update(dict(res)); json.dump(d,open('durations.json','w'))
    rows=[Image.open(f"thumbs/{i}.jpg") for i in ids]
    for s in range(0,len(rows),10):
        sh=Image.new("RGB",(1280,1800))
        for k,r in enumerate(rows[s:s+10]): sh.paste(r,(0,k*180))
        sh.save(f"{sys.argv[2]}_{s//10:02d}.jpg",quality=80)
