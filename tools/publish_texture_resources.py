"""Resume-safe content-addressed DDS publication, sharded into small releases."""
import argparse, concurrent.futures, hashlib, json, subprocess, time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--export',type=Path,required=True)
p.add_argument('--gh',type=Path,required=True)
a=p.parse_args()
repo='BigthirstyTM/TM2020-Material-Assets-Library'
manifest=json.loads((a.export/'texture-quality.json').read_text())
resources={t['variants']['ORIGINAL']['download']['file']:t['variants']['ORIGINAL']['download'] for t in manifest['textures'].values()}
def gh(*args):
    result=subprocess.run([str(a.gh),*map(str,args)],capture_output=True,text=True,encoding='utf8')
    if result.returncode: raise RuntimeError(result.stderr)
    return result.stdout
def assets(release):
    rows={}; page=1
    while True:
        batch=json.loads(gh('api',f'repos/{repo}/releases/{release}/assets?per_page=100&page={page}'))
        rows.update({x['name']:x for x in batch})
        if len(batch)<100: return rows
        page+=1
all_releases={r['tag_name']:r for r in json.loads(gh('api',f'repos/{repo}/releases?per_page=100'))}
proof={}
for shard in '0123456789abcdef':
    tag='texture-quality-v1-'+shard
    selected={n:r for n,r in resources.items() if n[0]==shard}
    for name,row in selected.items():
        path=a.export/'resources'/name
        assert path.stat().st_size==row['bytes']
        with path.open('rb') as handle: assert hashlib.file_digest(handle,'sha256').hexdigest()==row['sha256']
    if tag not in all_releases:
        gh('release','create',tag,'--repo',repo,'--target','main','--latest=false','--prerelease',
           '--title','Texture preview resources v1 / '+shard,
           '--notes','Optional content-addressed native preview textures. Downloaded by TM Materials Toolbox only when a requested quality is not cached. Original DDS bytes and authored mip levels; no custom export textures.')
        release=json.loads(gh('api',f'repos/{repo}/releases/tags/{tag}'))
    else: release=all_releases[tag]
    existing=assets(release['id'])
    jobs=[]
    for name,row in selected.items():
        found=existing.get(name)
        if found and found['state'] == 'starter':
            # A cancelled request leaves an empty upload placeholder.
            assert not found.get('digest')
            gh('api','--method','DELETE',f'repos/{repo}/releases/assets/{found["id"]}')
            found=None
        if found:
            assert found['size']==row['bytes'] and found.get('digest')=='sha256:'+row['sha256'],('Immutable texture collision',name)
        else: jobs.append(name)
    def upload(name):
        for attempt in range(3):
            try: gh('release','upload',tag,a.export/'resources'/name,'--repo',repo); break
            except RuntimeError:
                found=assets(release['id']).get(name)
                if found and found.get('digest')=='sha256:'+resources[name]['sha256']: break
                if attempt==2: raise
        return name
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        for name in pool.map(upload,jobs): print('TEXTURE_UPLOADED',tag,name,flush=True)
    existing=assets(release['id'])
    for name,row in selected.items():
        assert existing[name]['size']==row['bytes'] and existing[name].get('digest')=='sha256:'+row['sha256']
        proof[name]=dict(sha256=row['sha256'],bytes=row['bytes'],url=existing[name]['browser_download_url'])
    (a.export/'public-resources.json').write_text(json.dumps(proof),encoding='utf8')
    print('TEXTURE_SHARD_VERIFIED',shard,len(selected),flush=True)
assert len(proof)==len(resources)
print('ALL_TEXTURE_RESOURCES_PUBLIC',len(proof),sum(x['bytes'] for x in proof.values()),flush=True)
