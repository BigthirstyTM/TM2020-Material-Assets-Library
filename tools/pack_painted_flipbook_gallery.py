from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw
import argparse
p=argparse.ArgumentParser();p.add_argument('--renders',type=Path,required=True);p.add_argument('--site',type=Path,required=True);a=p.parse_args()
root=a.renders.resolve();repo=Path(__file__).resolve().parents[1];site=a.site.resolve();media=repo/'docs/images/remote-gallery';manifest=json.loads((media/'manifest.json').read_text())
def brushed(im,pos):
 im=im.convert('RGBA');layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer);x,y=pos
 d.ellipse((x-25,y-25,x+25,y+25),outline=(245,229,255,210),width=2)
 # Bristles touch the painted surface; purple handle echoes the palette badge.
 d.polygon([(x-5,y+3),(x+7,y-2),(x+17,y-17),(x+7,y-23)],fill='#f2e4c9',outline='#25202c',width=2)
 d.polygon([(x+6,y-22),(x+16,y-16),(x+22,y-24),(x+12,y-30)],fill='#afbbc6',outline='#25202c',width=2)
 d.line([(x+17,y-27),(x+35,y-49)],fill='#25202c',width=11);d.line([(x+17,y-27),(x+35,y-49)],fill='#c997f5',width=7)
 return Image.alpha_composite(im,layer)
def badge(im,kind):
 im=im.convert('RGBA');symbol=Image.open(site/('badge-examples/'+kind+'.png')).convert('RGBA').resize((30,30),Image.Resampling.LANCZOS);im.alpha_composite(symbol,(220,6));return im
rows=json.loads((root/'paint-path.json').read_text());paint=[badge(brushed(Image.open(root/('paint-%02d.png'%r['frame'])),r['brush']),'vertex_paint') for r in rows]
base=badge(Image.open(root/'deco-0.png'),'vertex_paint');paint=[base]+paint+[paint[-1]]
chrono=[badge(Image.open(root/('chrono-%02d.png'%i)),'flipbook') for i in range(10)]
outputs={}
for key,name,frames,durations,source in [('TM_DecoHill_asset','vertex-paint',paint,[650]+[130]*len(rows)+[1000],'Actual DecoHill shader rendered with a spatially painted Color vertex-alpha attribute on a subdivided mesh; flat thumbnail shading; authored wood UV region; brush cursor added for presentation. Website only.'),('TM_Chrono-00-00-01_asset','flipbook-chrono',chrono,[250]*10,'Actual Chrono material rendered with its existing TM Animated MulInside atlas at manual frames 0 through 9; only the light/screen UV frame changes; flat thumbnail shading. Website only.')]:
 temp=root/(name+'.webp');frames[0].save(temp,save_all=True,append_images=frames[1:],duration=durations,loop=0,quality=88,method=4)
 data=temp.read_bytes();sha=hashlib.sha256(data).hexdigest();filename=name+'.'+sha[:12]+'.webp';shutil.copy2(temp,media/filename)
 poster_data=root/(name+'-still.webp');frames[0].save(poster_data,quality=90,method=4);pbytes=poster_data.read_bytes();psha=hashlib.sha256(pbytes).hexdigest();poster=name+'-still.'+psha[:12]+'.webp';shutil.copy2(poster_data,media/poster)
 manifest[key]=dict(file=filename,sha256=sha,poster=poster,poster_sha256=psha,source=source);outputs[name]=dict(file=filename,poster=poster,bytes=len(data))
 for f in [filename,poster]:shutil.copy2(media/f,site/'badge-examples'/f)
 assert Image.open(temp).n_frames>=10
(media/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8');(root/'media.json').write_text(json.dumps(outputs,indent=2));print(json.dumps(outputs,indent=2))
# Save a contact sheet for visual inspection.
contact=Image.new('RGB',(768,256));contact.paste(paint[0],(0,0));contact.paste(paint[12],(256,0));contact.paste(paint[-1],(512,0));contact.save(root/'paint-contact.png')
