"""Use one current native snapshot; never merge newer data with stale inventories."""
import json
import os
from pathlib import Path

DEFAULT_SNAPSHOT = Path(__file__).with_name('data') / 'native-resources-20261216.json'

def current_resource_snapshot():
    path = Path(os.environ.get('TM_NATIVE_RESOURCES', DEFAULT_SNAPSHOT)).resolve()
    snapshot = json.loads(path.read_text(encoding='utf-8-sig'))
    if snapshot.get('errors'):
        raise ValueError(f'Native resource snapshot contains parse failures: {path}')
    if not snapshot.get('rows'):
        raise ValueError(f'Native resource snapshot is empty: {path}')
    return path
