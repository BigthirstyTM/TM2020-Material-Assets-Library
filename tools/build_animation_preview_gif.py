"""Compose a labeled GIF from actual Blender comparison renders."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageStat
p=argparse.ArgumentParser();p.add_argument('--renders',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--font',type=Path,required=True);a=p.parse_args()
font=lambda size:ImageFont.truetype(str(a.font),size)
frames=[]
for i in range(32):
 canvas=Image.new('RGB',(1280,424),'#111c27');d=ImageDraw.Draw(canvas)
 d.text((22,12),'One Blendermania clock - two gameplay preview modes',font=font(26),fill='#f0f5fa')
 d.text((1100,19),f'{i*.16:0.2f} s',font=font(20),fill='#9cc8ef')
 for col,mode,title in [(0,'fixed','Gameplay input held at 0 s'),(1,'simulate','Simulate Gameplay Inputs: on')]:
  x=col*640
  d.text((x+20,56),title,font=font(22),fill='#a9d2f1')
  d.text((x+20,87),'Chrono: follows clock',font=font(16),fill='#e4ebf0')
  d.text((x+270,87),'Pusher: '+('fixed example' if mode=='fixed' else 'demonstration'),font=font(16),fill='#e4ebf0')
  im=Image.open(a.renders/mode/f'{i:03}.png').convert('RGB');canvas.paste(im,(x,112))
 d.line((640,50,640,368),fill='#526270',width=2)
 d.text((22,380),'Actual Blender material renders. Gameplay simulation demonstrates texture states, not verified game timing.',font=font(18),fill='#bcc9d3')
 frames.append(canvas)
a.output.parent.mkdir(parents=True,exist_ok=True)
frames[0].save(a.output,save_all=True,append_images=frames[1:],duration=160,loop=0,optimize=True,disposal=2)
# Verify visible change in the simulated pusher, while the fixed pusher stays stable.
box=(260,40,580,220)
changes={}
for mode in ['fixed','simulate']:
 first=Image.open(a.renders/mode/'000.png').convert('RGB').crop(box)
 vals=[]
 for i in range(1,32):
  other=Image.open(a.renders/mode/f'{i:03}.png').convert('RGB').crop(box)
  vals.append(sum(ImageStat.Stat(ImageChops.difference(first,other)).mean)/3)
 changes[mode]=max(vals)
assert changes['simulate']>1,changes
assert changes['fixed']<changes['simulate']*.05,changes
Image.open(a.output).seek(31)
(a.output.parent/'animation-gif-verification.json').write_text(json.dumps({'actual_render_frames':64,'gif_frames':32,'duration_ms':160,'pusher_crop_max_mean_difference':changes,'passed':True},indent=2))
print('ANIMATION_GIF_VERIFIED',changes)
