"""Conservative resource-only transforms shared by staging and remote builds."""
import hashlib,json
from pathlib import Path
import bpy,numpy as np

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def value(v):
    if isinstance(v,(str,int,float,bool)) or v is None:return v
    if isinstance(v,bpy.types.ID):return [v.bl_rna.identifier,v.name]
    if hasattr(v,'items'):return {k:value(x) for k,x in v.items()}
    return [value(x) for x in v]

def deduplicate(images):
    from collections import defaultdict
    keys=('alpha_mode','use_view_as_render','use_half_precision','use_deinterlace',
          'use_multiview','views_format','stereo_3d_format','generated_type','generated_color')
    groups=defaultdict(list);skipped=[]
    for im in images:
        if im.source!='FILE' or im.library or getattr(im,'animation_data',None) or im.is_dirty:
            skipped.append(im.name);continue
        path=Path(bpy.path.abspath(im.filepath))
        if im.packed_file:
            digest=hashlib.sha256(im.packed_file.data).hexdigest()
        elif path.is_file():digest=sha(path)
        else:
            skipped.append(im.name);continue
        config={k:value(getattr(im,k)) for k in keys if hasattr(im,k) and k!='stereo_3d_format'}
        stereo=getattr(im,'stereo_3d_format',None)
        if stereo:
            config['stereo']={prop.identifier:value(getattr(stereo,prop.identifier))
                              for prop in stereo.bl_rna.properties if prop.type not in {'POINTER','COLLECTION'} and prop.identifier!='rna_type'}
        # Dimensions/bit depth are determined by the identical encoded file bytes.
        # Querying them here would decode every image and retain large pixel buffers.
        config.update(colorspace=im.colorspace_settings.name,custom=value(dict(im.items())))
        groups[(digest,json.dumps(config,sort_keys=True))].append(im)
    merged=[]
    for (digest,settings),images in groups.items():
        if len(images)<2:continue
        images.sort(key=lambda im:(not bool(im.packed_file),len(im.name),im.name))
        target=images[0]
        for image in images[1:]:
            merged.append(dict(source=image.name,target=target.name,content_sha256=digest))
            image.user_remap(target)
            bpy.data.images.remove(image)
    return merged,skipped

def resize_previews(blocks):
    previews=[]
    for block in blocks:
        if not block.asset_data:continue
        preview=block.preview_ensure();w,h=preview.image_size
        if (w,h)==(128,128):continue
        assert (w,h)==(256,256),(block.name,w,h)
        packed=np.array(preview.image_pixels[:],dtype=np.int32)
        rgba=packed.view(np.uint8).reshape(h,w,4)
        # Area downsampling retains the same artwork, lighting and badge positions.
        reduced=np.rint(rgba.reshape(128,2,128,2,4).astype(np.float32).mean(axis=(1,3))).astype(np.uint8)
        preview.image_size=(128,128)
        preview.image_pixels=np.ascontiguousarray(reduced).view(np.int32).reshape(-1).tolist()
        previews.append(block.name)
    return previews
