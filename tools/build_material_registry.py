"""Compile reviewed material capabilities and native inputs into one registry.

Native values retain their names and source paths. Missing values remain unknown;
archived raster flags are not promoted to runtime observations.
"""
import argparse
import hashlib
import json
from pathlib import Path
from audit_material_sides import canonical
from material_mapping import describe as mapping_description

ROOT = Path(__file__).resolve().parents[1]


def build(resources, metadata):
    read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
    inventory = read(ROOT/'data/source-materials.json')['materials']
    sides = read(ROOT/'materials_toolbox/data/material-sides.json')
    features = read(ROOT/'data/material-feature-tags.json')['materials']
    paint = read(ROOT/'materials_toolbox/data/vertex-paint-materials.json')
    alpha = read(ROOT/'materials_toolbox/data/vertex-alpha-materials.json')
    flipbook = {r['id']: r for r in read(ROOT/'data/flipbook-support.json')['materials']}
    foliage = read(ROOT/'materials_toolbox/foliage/data/native-effects.json')
    index = {}
    for data in resources:
        for r in data.get('rows', []) if isinstance(data, dict) else data:
            key = canonical(r['path'])
            if key not in index or len(json.dumps(r['details'])) > len(json.dumps(index[key]['details'])):
                index[key] = r
    records = {}
    for item in inventory:
        mid = item['id']; name = item['name']; side = sides['materials'][mid]
        props = metadata[name]['props']
        # Merge parent defaults first, then exact material overrides.
        slots = {}; addresses = {}; constants = {}; options = {}; states = []
        for source in reversed(side['chain']):
            r = index.get(canonical(source['path']))
            if not r:
                continue
            d = r['details']; origin = r['path']
            for slot in d.get('slots') or []:
                slots[slot['name']] = dict(resource=slot.get('file'), source=origin)
            for address in d.get('addresses') or []:
                addresses[address['name']] = dict(value=address, source=origin)
            for chunk in d.get('chunks') or []:
                values=chunk.get('fields',{}).get('U04',[])
                for option in values if isinstance(values,list) else []:
                    if isinstance(option,dict) and isinstance(option.get('U01'),str):
                        options[option['U01']]=dict(value=option.get('U02'),source=origin)
            for stage in ('vertex', 'pixel'):
                for value in d.get(stage) or []:
                    # Keep decoded constants as evidence, without invented semantics.
                    constants[stage+':'+json.dumps(value,sort_keys=True)] = dict(stage=stage,value=value,source=origin)
            if d.get('kind') == 'shader':
                states.append(dict(source=origin,values={k:d[k] for k in
                    ('IsDoubleSided','IsAlphaBlended','IsFrameAdditive','BlendSrc','BlendDst','AlphaRef') if k in d}))
        fields = dict(features.get(name, {}))
        fields['two_sided'] = side['two_sided']
        badges = json.loads(props.get('tm_asset_effect_badges','[]'))
        input_name = props.get('tm_animation_input','')
        automatic = input_name in {'RaceTime','TurboRoulette'} or bool(not input_name and
            (props.get('tm_water_animation') or metadata[name].get('authored_water_clock')))
        alias = (item.get('effective') or {}).get('link','')
        routes = foliage['links'].get(alias, foliage['assets'].get(name, []))
        if alias == 'GreenCoast_TrackWallInWorld':
            routes = []
        records[mid] = dict(id=mid,name=name,preview_only=item['preview_only'],
            binding=dict(kind=side['binding'],link=side.get('export_link'),model=side.get('model')),
            features=fields,badges=badges,paint=paint.get(mid),native_alpha=alpha.get(mid),
            paint_label=props.get('tm_vertex_paint_channels',''),
            preview_inputs=dict(color_attribute=dict(name='Color',channel=paint[mid]['channel'])
                if paint.get(mid) and paint[mid].get('channel') else None,
                uv_layers=fields.get('uv_layers',{}),
                moving_texture_role='MulInside' if flipbook.get(mid,{}).get('badge') else None),
            animation=dict(input=input_name,automatic=automatic,water=bool(props.get('tm_water_animation')),
                           flipbook=flipbook.get(mid)),
            foliage_routes=routes,preview=dict(status=props.get('tm_preview_status',''),
                limitations=props.get('tm_preview_limitations','')),
            native=dict(texture_slots=slots,uv_generators=addresses,constants=list(constants.values()),material_options=options,
                        raster_states=states,shaders=side['shaders'],missing_refs=side['missing_refs']),
            evidence=dict(capabilities='Reviewed source audits; not blanket game-runtime verification',
                          raster='Archived native shader state',preview='Authored Blender adapter'))
        records[mid]['mapping'] = mapping_description(records[mid], item, fields, badges)
    inputs = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
        (ROOT/'data/source-materials.json', ROOT/'data/material-feature-tags.json',
         ROOT/'materials_toolbox/data/vertex-paint-materials.json',ROOT/'data/flipbook-support.json',
         ROOT/'materials_toolbox/data/material-sides.json')}
    return dict(schema_version=1,revision='2026.12.15-mapping-roles-2',inputs=inputs,
                source_metadata_sha256=hashlib.sha256(json.dumps(metadata,sort_keys=True).encode()).hexdigest(),
                materials=records,sidedness=sides)


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--metadata',type=Path,required=True)
    p.add_argument('--resources',type=Path,action='append',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
    result=build([read(p) for p in a.resources],read(a.metadata))
    a.output.write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
    print('MATERIAL_REGISTRY_BUILT',len(result['materials']),a.output.stat().st_size)
