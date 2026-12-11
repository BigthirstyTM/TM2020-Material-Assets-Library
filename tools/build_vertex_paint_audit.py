"""Classify mesh paint from native declarations, options, and reachable previews.

The input is a read-only Blender inspection joined to decoded native resources.
Never infer paint support from a COLOR output signature or DColor0 alone.
"""
import argparse, collections, csv, json
from pathlib import Path

def classify(row, declared):
    native = row.get('native', {})
    details = native.get('details', {})
    family = details.get('shader') or ''
    options = {v['U01']: v.get('U02')
        for chunk in details.get('chunks') or []
        for v in (chunk.get('fields', {}).get('U04') or [])
        if isinstance(v, dict) and isinstance(v.get('U01'), str)}
    result = dict(name=row['name'], id=row['id'], native=native.get('path'),
        shader_family=family, options=options, color0=declared,
        preview_alpha=row['preview_alpha'], preview_rgb=row.get('preview_rgb',False), channel=None, badge=False)
    if declared and options.get('VertexAlpha') == 1 and 'pypxz_ids.material.' in family.lower():
        result.update(status='alpha_option_without_layer',
            evidence='VertexAlpha=1 is stored, but this PyPxz_Ids shader has no UV T-layer samplers. The compiled alpha multiplies TBaseColorOp alpha only in the Tex permutation; no paint effect is established for this no-T-layer configuration. No badge.')
    elif declared and options.get('VertexAlpha') == 0:
        result.update(status='disabled_alpha', evidence='Native material explicitly disables VertexAlpha.')
    elif declared and 'Water_MultiH' in family:
        result.update(channel='Alpha', badge=True, status='water_alpha',
            evidence='MaterialLib Color0; Sea_v consumes COLOR0.w and forwards it as TEXCOORD3.w. Technical water control, not generic surface opacity.')
    elif declared and (row['preview_alpha'] or options.get('VertexAlpha') == 1):
        result.update(channel='Alpha', badge=True, status='alpha',
            evidence='MaterialLib Color0 plus ' + ('native VertexAlpha=1 override.'
                if options.get('VertexAlpha') == 1 else 'reachable Blender Color.Alpha preview. Exact native decal permutation remains unverified where no decoded shader is available.'))
    elif declared and ('TAddModCV' in family or 'PyPxz_Hue' in family):
        result.update(channel='RGB', badge=True, status='rgb',
            evidence='MaterialLib Color0; compiled vertex shader consumes COLOR0.xyz and the pixel shader modulates colour. The Vertex Paint Toolbox edits RGB separately from alpha.')
    elif declared:
        result.update(status='declaration_only', evidence='Color0 is declared, but no editable paint channel is established for this native configuration. No badge.')
    elif row['preview_alpha']:
        result.update(status='preview_only_alpha', evidence='Color.Alpha is connected in Blender, but the current export definition does not declare Color0. No badge; preview does not prove export support.')
    else:
        result.update(status='unresolved' if not native else 'not_established', evidence='No supported mesh-paint contract established in the current item exporter. This does not prove that every native game use ignores vertex data.')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['inspection','declarations','inventory','output']:p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();inventory={r['name']:r for r in json.loads(a.inventory.read_text())['materials']}
    decl=json.loads(a.declarations.read_text());rows=[]
    for row in json.loads(a.inspection.read_text()):
        record=classify(row,decl.get(row['id']));record['preview_only']=inventory[row['name']]['preview_only'];rows.append(record)
    assert len(rows)==len(inventory) and {r['name'] for r in rows}==set(inventory)
    result=dict(revision='2026.12.11-vertex-paint-preview-1',
        scope='All current material assets; native material/export inspection and Blender graph inspection, not a new game runtime test.',
        counts=dict(collections.Counter(r['status'] for r in rows)),
        badge_count=sum(r['badge'] for r in rows),remote_badge_count=sum(r['badge'] and not r['preview_only'] for r in rows),
        materials=rows)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    with a.output.with_suffix('.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('VERTEX_PAINT_AUDIT',result['counts'],result['badge_count'],result['remote_badge_count'])

if __name__=='__main__':main()
