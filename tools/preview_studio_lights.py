"""Build a labeled panorama contact sheet from the original EXRs (headless Blender)."""
import argparse,sys
from pathlib import Path
import bpy
import numpy as np

p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--pillow',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);sys.path.insert(0,str(a.pillow))
from PIL import Image,ImageDraw,ImageFont
font=ImageFont.load_default(size=19)
environments=['Stadium','BlueBay','GreenCoast','RedIsland','WhiteShore'];moods=['Sunrise','Day','Sunset','Night']
image=Image.new('RGB',(1200,810),'#151b21');draw=ImageDraw.Draw(image)
draw.text((18,12),'TRACKMANIA 2020 - 20 STUDIO LIGHT HDRIs',font=font,fill='white')
for y,environment in enumerate(environments):
 for x,mood in enumerate(moods):
  path=a.source/environment/(mood+'.exr');im=bpy.data.images.load(str(path),check_existing=False)
  w,h=im.size;pixels=np.empty(w*h*4,dtype=np.float32);im.pixels.foreach_get(pixels)
  rgb=np.nan_to_num(pixels.reshape(h,w,4)[::-1,:,:3],nan=0,posinf=1,neginf=0)
  rgb=np.maximum(rgb,0);rgb=rgb/(1+rgb);rgb=np.where(rgb<=0.0031308,rgb*12.92,1.055*np.power(rgb,1/2.4)-0.055)
  sky=Image.fromarray(np.uint8(np.clip(rgb,0,1)*255)).resize((282,112),Image.Resampling.LANCZOS)
  left=18+x*296;top=52+y*148;image.paste(sky,(left,top));draw.text((left,top+116),environment+' / '+mood,font=font,fill='#d6e4eb')
  bpy.data.images.remove(im)
a.output.parent.mkdir(parents=True,exist_ok=True);image.save(a.output)
print('TWENTY_REAL_EXR_PREVIEWS_WRITTEN',flush=True)
