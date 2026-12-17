"""Public library policy; research and lighting have separate libraries."""

def public_catalog(path):
    return not any(part.startswith(('06 HDRI', '07 Experimental')) for part in path.split('/'))

def public_material(row):
    return not row['preview_only'] and not row['name'].startswith('TM_Experimental_')
