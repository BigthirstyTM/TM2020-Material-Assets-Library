"""User-facing asset descriptions and exact badge-search tags; no Blender dependency."""
import json
from pathlib import Path
from material_mapping import describe as mapping_description

ROOT = Path(__file__).resolve().parents[1]
BADGES = json.loads((ROOT / 'data/badge-search-tags.json').read_text(encoding='utf-8'))
BADGE_TAGS = {r['badge']: r['tag'] for r in BADGES['badges']}
MATERIAL_INFO = json.loads((ROOT / 'data/material-feature-tags.json').read_text(encoding='utf-8'))
FEATURES = MATERIAL_INFO['materials']

def registry_features(name):
    # Loaded by path: release builders need no Blender package registration.
    global _registry, _registry_names
    if _registry is None:
        _registry=json.loads((ROOT/'materials_toolbox/data/material-registry.json').read_text(encoding='utf-8'))
        _registry_names={r['name']:r for r in _registry['materials'].values()}
    return _registry_names.get(name)

_registry=None
_registry_names={}


def metadata(name, props, inventory, kind='MATERIAL'):
    if kind == 'WORLD':
        label = name.removeprefix('TM_').removesuffix('_world').replace('_', ' ')
        return {'description': 'Type: HDRI World\nPreset: ' + label + '\nUse: Scene lighting and background',
                'tags': sorted({BADGE_TAGS['world_mood'], *label.split()})}
    resolved = registry_features(name)
    badges = resolved['badges'] if resolved else json.loads(props.get('tm_asset_effect_badges', '[]'))
    unknown = set(badges) - set(BADGE_TAGS)
    if unknown:
        raise ValueError(('Unmapped badge', name, unknown))
    tags = {BADGE_TAGS[b] for b in badges}
    collision = inventory.get('collision') or {}
    effective = inventory.get('effective') or {}
    # Effective export overrides take precedence over the original source shader.
    physics = collision.get('physics')
    gameplay = collision.get('gameplay')
    if effective.get('type') != 'Custom':
        physics = physics or props.get('tm_collision_source_physics') or props.get('tm_source_physics')
        gameplay = gameplay or props.get('tm_collision_source_gameplay') or props.get('tm_source_gameplay')
    physics = physics or 'Not specified'
    gameplay = gameplay or 'None'
    if inventory.get('name') and name not in FEATURES:
        raise ValueError(('Missing audited material fields', name))
    features = resolved['features'] if resolved else FEATURES.get(name, {})
    lines = ['Physics: ' + physics,
             'HasBasematerial: ' + ('Yes' if features.get('has_basematerial') else 'No'),
             'HasLightMap: ' + ('Yes' if features.get('has_lightmap') else 'No')]
    if physics != 'Not specified':
        tags.add('Physics: ' + physics)
    if gameplay != 'None':
        lines.append('Gameplay: ' + gameplay)
        tags.add('Gameplay: ' + gameplay)
    native = (inventory.get('native_link') or '').replace('\\', '/')
    shader = props.get('tm_exact_shader_resource', '')
    if effective.get('type') == 'Custom':
        shader = effective['model']
    native_name = native.rsplit('/', 1)[-1]
    decal = 'decal' in native_name.lower().replace('afterdecals', '') or 'decal' in shader.lower().replace('afterdecals', '')
    if decal:
        lines.append('Decal: Yes')
        tags.add('Decal')
    for key, label in [('illuminated', 'Illuminated'), ('two_sided', 'Two-sided')]:
        if features.get(key):
            lines.append(label + ': Yes')
            tags.add(label)
    supports = []
    if 'vertex_paint' in badges:
        channel = str(resolved['paint_label'] if resolved else props.get('tm_vertex_paint_channels', '')).strip()
        if not channel:
            raise ValueError(('Vertex paint badge without a documented channel', name))
        technical = 'water' in channel.lower() or 'technical' in channel.lower()
        if 'alpha' in channel.lower():
            tags.add('Vertex paint Alpha')
        if 'rgb' in channel.lower():
            tags.add('Vertex paint RGB')
        if technical:
            tags.add('Vertex paint Technical')
        supports.append('Vertex paint (' + channel + ')')
    for badge in badges:
        if badge not in {'vertex_paint', 'animation'}:
            supports.append(BADGE_TAGS[badge])
    if supports:
        lines.append('Supports: ' + ', '.join(supports))
    lines.append('Mapping: ' + mapping_description(resolved, inventory, features, badges))
    if (resolved and resolved['animation']['automatic']) or effective.get('frames'):
        lines.append('isAnimated: Yes')
    elif 'animation' in badges:
        lines.append('Animation: Requires setup')
    if effective.get('frames'):
        lines.append('Animation: ' + str(effective['frames']) + ' frames / ' + str(effective['period']) + ' s')
    if 'flipbook' in badges:
        lines.append('Flipbook: Light/screen image; configure moving-group animation')
    if effective.get('type') == 'Custom':
        lines.append('Export: Custom ' + effective['model'] + '; current Blendermania required')
        tags.add('Custom ' + effective['model'])
    if name.endswith('ParticleExhaustCenter_asset'):
        lines.append('Effect: Static glow on mesh')
    if inventory.get('preview_only'):
        lines.append('Availability: Preview only')
        tags.add('Preview only')
    if '/Shader templates' in inventory.get('catalog', ''):
        lines.append('Type: Shader template')
        tags.add('Shader template')
    if native:
        tags.add(native.split('/', 1)[0])
    return {'description': '\n'.join(lines), 'tags': sorted(tags)}
