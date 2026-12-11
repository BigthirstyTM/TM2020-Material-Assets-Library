"""Resolve a reflected bitmap selector; never silently choose array layer zero."""
from pathlib import PureWindowsPath


def select_image(selector, array):
    if not selector or selector in {'first-layer-preview', '(null)'}:
        raise ValueError('A native BitmapArrayElemName is required')
    suffix = array['arraySuffix']
    expected = (selector + suffix + '.dds').casefold()
    matches = [r['file'] for r in array['namedRefs']
               if r['name'].startswith('ImageArrayFids[')
               and PureWindowsPath(r['file']).name.casefold() == expected]
    if len(matches) != 1:
        raise ValueError(f'Expected one named array image for {selector}{suffix}, got {matches}')
    return matches[0]
