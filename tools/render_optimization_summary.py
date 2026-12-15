"""Export a small, shareable chart from the actual optimization receipts."""
import argparse
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

p=argparse.ArgumentParser()
for key in ('stage','benchmark','before-remote','after-remote','output'):
    p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args();read=lambda p:json.loads(p.read_text())
stage=read(a.stage);benchmark=read(a.benchmark);before=read(a.before_remote);after=read(a.after_remote)
fontpath=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/segoeui.ttf'
font=lambda size:ImageFont.truetype(str(fontpath),size)
im=Image.new('RGB',(1560,620),'#111827');d=ImageDraw.Draw(im)
d.text((48,32),'Material resource optimization',font=font(38),fill='#f9fafb')
d.text((48,86),'Same source texture bytes and shader graphs; smaller embedded previews and shared image datablocks',font=font(21),fill='#cbd5e1')
panels=[('Full staging library','MB',stage['source_bytes']/1e6,stage['optimized_bytes']/1e6),
        ('Online bundles','GB',before['total_bytes']/1e9,after['total_bytes']/1e9),
        ('Warm-cache append','seconds',benchmark['median_seconds']['before'],benchmark['median_seconds']['after'])]
for i,(label,unit,old,new) in enumerate(panels):
    x=48+i*510;d.text((x,162),label,font=font(28),fill='#f9fafb')
    for j,(name,val,color) in enumerate([('Before',old,'#64748b'),('After',new,'#22c55e')]):
        y=240+j*100
        d.text((x,y-28),name,font=font(20),fill='#cbd5e1')
        length=int(325*val/old);d.rounded_rectangle((x,y,x+length,y+40),radius=5,fill=color)
        text=f'{val:.3f}' if unit=='seconds' else f'{val:.2f}'
        d.text((x+length+10,y+5),text,font=font(20),fill='#f9fafb')
    d.text((x,433),unit,font=font(20),fill='#cbd5e1')
d.text((48,514),'Append: median of 3 alternating local trials, 6 materials. Excludes network, asset search and GPU compilation.',font=font(20),fill='#cbd5e1')
d.text((48,551),'Download-size and append measurements do not establish a universal Blender UI speedup or game-rendering parity.',font=font(20),fill='#cbd5e1')
a.output.parent.mkdir(parents=True,exist_ok=True);im.save(a.output)
print('OPTIMIZATION_SUMMARY_SAVED',a.output.name)
