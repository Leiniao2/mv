import subprocess, json, os, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
def one(f):
    id = f[:-4]; out = f"thumbs/{id}.jpg"
    d = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f"pexels/{f}"],capture_output=True,text=True).stdout)
    if not os.path.exists(out):
        ims=[]
        for k in range(4):
            t = d*(k+.5)/4
            r = subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",f"pexels/{f}","-frames:v","1","-vf","scale=320:-2","-f","image2pipe","-c:v","png","-"],capture_output=True)
            
            from io import BytesIO
            ims.append(Image.open(BytesIO(r.stdout)).convert("RGB").resize((320,180)))
        row = Image.new("RGB",(1280,180))
        for k,im in enumerate(ims): row.paste(im,(k*320,0))
        ImageDraw.Draw(row).text((6,4),f"{id} {d:.0f}s",font=F,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
        row.save(out)
    return id, d
if __name__=="__main__":
  fs = sorted(os.listdir("pexels"))
  with Pool(10) as p: res = p.map(one, fs)
  json.dump(dict(res), open("durations.json","w"))
  rows=[Image.open(f"thumbs/{f[:-4]}.jpg") for f in fs]
  for s in range(0,len(rows),10):
      sheet=Image.new("RGB",(1280,1800))
      for k,r in enumerate(rows[s:s+10]): sheet.paste(r,(0,k*180))
      sheet.save(f"sheet_{s//10:02d}.jpg",quality=80)
  