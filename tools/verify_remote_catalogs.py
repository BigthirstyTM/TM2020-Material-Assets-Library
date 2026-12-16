"""Require the remote listing and saved asset contracts to use the same catalogs."""
import argparse,json
from pathlib import Path

def verify(export,library):
    read=lambda p:json.loads(p.read_text(encoding='utf-8'))
    build=read(export/'build-report.json');index=read(library/'_v1/asset-index.json')
    catalogs={u:c['path'] for c in index['catalogs'] for u in c['uuids']}
    native_catalogs={}
    for line in (export/'host/blender_assets.cats.txt').read_text(encoding='utf-8-sig').splitlines():
        if line and not line.startswith(('#','VERSION')):
            uuid,path,*_=line.split(':',2);native_catalogs[uuid]=path
    listing={}
    for page in index['pages']:
        for row in read(library/page['url'])['assets']:
            assert row['name'] not in listing,('Duplicate listed asset',row['name'])
            listing[row['name']]=row
    assets=build['materials']+build.get('worlds',[])
    assert set(listing)=={r['name'] for r in assets}
    for row in assets:
        saved=read(export/row['contract_path']);catalog=saved['identity']['catalog']
        assert catalog in catalogs,('Missing saved catalog',row['name'],catalog)
        assert native_catalogs.get(catalog)==catalogs[catalog],('Native catalog tree mismatch',row['name'])
        assert catalog==saved['properties']['asset_data']['catalog_id'],row['name']
        assert catalog==listing[row['name']]['meta']['catalog_id'],('Listing/catalog mismatch',row['name'])
        assert row['path'] in listing[row['name']]['files'],row['name']
    return dict(assets=len(assets),saved_and_remote_catalogs_match=True,native_catalog_file_matches=True,unassigned_assets=0)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('export','library'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();proof=verify(a.export,a.library)
    (a.export/'catalog-verification.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
    print('ALL_REMOTE_CATALOGS_VERIFIED',proof['assets'])
