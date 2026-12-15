"""Shared compiled capability registry, with no Blender dependency at import."""
import json
import re
from pathlib import Path

_data = None
_names = {}
_links = {}


def data():
    global _data
    if _data is None:
        _data=json.loads((Path(__file__).parent/'data/material-registry.json').read_text(encoding='utf-8'))
        for r in _data['materials'].values():
            _names[r['name']]=r
            link=r['binding'].get('link')
            if link:
                _links.setdefault(link,r)
    return _data


def by_name(name):
    data()
    return _names.get(name)


def record(material):
    if material is None:
        return None
    d=data()
    found=d['materials'].get(material.get('tm_asset_id')) or _names.get(re.sub(r'\.\d+$','',material.name))
    try:
        legacy=json.loads(material.get('MAT_PROPS_AS_JSON','{}'))
    except (ValueError,TypeError):
        legacy={}
    link=getattr(material,'link',legacy.get('link',''))
    if found:
        expected=found['binding'].get('link')
        if expected and (hasattr(material,'link') or 'link' in legacy) and link!=expected:
            return _links.get(link)
        return found
    return _links.get(link)
