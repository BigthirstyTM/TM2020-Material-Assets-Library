"""Mapping roles from reviewed shader families; alpha is not a universal fade."""


def describe(record, inventory, features, badges):
    shaders = ' '.join((record or {}).get('native', {}).get('shaders', [])).lower()
    paint = (record or {}).get('paint') or {}
    alpha = paint.get('channel') == 'Alpha'
    if alpha and any(f in shaders for f in ('pypxztdiffspecnorm', 'pypxz_ids_tex')):
        return 'Blend between World projection (Vertex Alpha 0%) and BaseMaterial UV (Vertex Alpha 100%); weighted by the texture mask'
    if alpha and 'water_multih' in shaders:
        return 'BaseMaterial UV; Vertex Alpha controls normal strength (0% flat, 100% authored waves)'
    if alpha and 'waterwall' in shaders:
        return 'BaseMaterial UV; Vertex Alpha controls foam opacity and normal strength'
    if alpha and 'decalgeom_top_pypxzdsn' in shaders:
        return 'World projection with BaseMaterial UV mask; Vertex Alpha controls decal opacity'
    if alpha and 'deferreddecal' in shaders:
        # Native decal permutation directions have not all been decoded. Do not
        # assert 0=invisible or 100=invisible solely from the Blender preview.
        return 'BaseMaterial UV; Vertex Alpha controls decal opacity'
    projected = 'world_projection' in badges
    uv = features.get('has_basematerial', False)
    if projected:
        return 'World projection + BaseMaterial UV' if uv else 'World projection'
    if uv:
        return 'BaseMaterial UV'
    if (inventory.get('effective') or {}).get('type') == 'Custom':
        return 'Mesh UV'
    return 'Shader-generated / no BaseMaterial UV' if (record or {}).get('native', {}).get('shaders') else 'Not established'
