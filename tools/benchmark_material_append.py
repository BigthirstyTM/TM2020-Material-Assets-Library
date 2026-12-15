"""Warm-cache append timings; deliberately not an Asset Browser UI benchmark."""
import argparse
import json
from pathlib import Path
import statistics
import sys
import time
import bpy

p=argparse.ArgumentParser()
for k in ('before','after','output'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
names=['TM_BlueBay_DecoHill_asset','TM_CustomBricks_asset','TM_Water_asset',
       'TM_Chrono-00-00-01_asset','TM_Stadium_GrassFence_asset','TM_Experimental_Vehicles_ExhaustFlame2_asset']
samples={'before':[],'after':[]};dependencies={}
for repeat in range(3):
 for label,path in ([('before',a.before),('after',a.after)] if repeat%2==0 else [('after',a.after),('before',a.before)]):
  bpy.ops.wm.read_factory_settings(use_empty=True);start=time.perf_counter()
  with bpy.data.libraries.load(str(path)) as (src,dst):dst.materials=list(names)
  for m in dst.materials:
   mesh=bpy.data.meshes.new(m.name);ob=bpy.data.objects.new(m.name,mesh)
   bpy.context.scene.collection.objects.link(ob);mesh.materials.append(m)
  samples[label].append(time.perf_counter()-start)
  dependencies[label]=dict(materials=len(dst.materials),image_datablocks=len(bpy.data.images),
      embedded_preview_pixels=sum(m.preview_ensure().image_size[0]*m.preview_ensure().image_size[1] for m in dst.materials))
report=dict(samples_seconds=samples,median_seconds={k:statistics.median(v) for k,v in samples.items()},
    dependencies=dependencies,materials=names,
    scope='Three alternating warm-cache append-and-assign measurements; excludes network, listing, UI search, GPU compilation and cold Blender startup')
a.output.write_text(json.dumps(report,indent=2));print('MATERIAL_APPEND_BENCHMARK_COMPLETE',report['median_seconds'],flush=True)
