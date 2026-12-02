"""Source-derived alpha/chroma adapters for audited paintbrush materials.

The compositor applies colour before layer composition. Mask alpha controls
colour replacement; it is deliberately separate from diffuse/decal opacity.
"""
from pathlib import Path
import bpy

NAME = 'MTB native alpha-chroma mask'


def native_group():
    group = bpy.data.node_groups.new('MTB Block TDSN native mask', 'ShaderNodeTree')
    for name,kind in [('Base','NodeSocketColor'),('Mask','NodeSocketColor'),
                      ('Mask alpha','NodeSocketFloat'),('Target','NodeSocketColor'),('Enabled','NodeSocketFloat')]:
        group.interface.new_socket(name=name,in_out='INPUT',socket_type=kind)
    group.interface.new_socket(name='Color',in_out='OUTPUT',socket_type='NodeSocketColor')
    inp=group.nodes.new('NodeGroupInput');out=group.nodes.new('NodeGroupOutput')
    def wire(src,dst):
        if isinstance(src,(int,float)):dst.default_value=src
        else:group.links.new(src,dst)
    def math(op,a,b,clamp=False):
        n=group.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        wire(a,n.inputs[0]);wire(b,n.inputs[1]);return n.outputs[0]
    def split(src):
        n=group.nodes.new('ShaderNodeSeparateXYZ');wire(src,n.inputs[0]);return list(n.outputs)
    r,g,b=split(inp.outputs['Mask']);tr,tg,tb=split(inp.outputs['Target'])
    chroma=math('MAXIMUM',math('SUBTRACT',g,math('MULTIPLY',math('ADD',r,b),.5)),0)
    grey=math('SUBTRACT',g,chroma)
    mean=math('DIVIDE',math('ADD',math('ADD',tr,tg),tb),3)
    combine=group.nodes.new('ShaderNodeCombineXYZ')
    for i,c in enumerate((tr,tg,tb)):
        wire(math('ADD',math('MULTIPLY',chroma,c),math('MULTIPLY',grey,mean),True),combine.inputs[i])
    mix=group.nodes.new('ShaderNodeMixRGB')
    wire(math('MULTIPLY',inp.outputs['Enabled'],inp.outputs['Mask alpha']),mix.inputs[0])
    wire(inp.outputs['Base'],mix.inputs[1]);wire(combine.outputs[0],mix.inputs[2])
    wire(mix.outputs[0],out.inputs[0])
    group['native_program']='Block_TDSN_COut_p.hlsl; recovered alpha/chroma instructions'
    group['mtb_mask_revision']=2
    return group


def adapter(tree, name, base, mask, target, enabled):
    n=tree.nodes.new('ShaderNodeGroup');n.name=name;n.node_tree=native_group()
    for src,key in [(base,'Base'),(mask.outputs['Color'],'Mask'),
                    (mask.outputs['Alpha'],'Mask alpha'),(target,'Target'),(enabled,'Enabled')]:
        if isinstance(src,(float,int)):n.inputs[key].default_value=src
        else:tree.links.new(src,n.inputs[key])
    return n


def repair(material):
    """Migrate active legacy D/SI branches, retaining their original samplers.

    Formula verified in Block_TDSN_COut, DispIn, OpBlend, layered ice and
    DeferredDecalGeom compiled programs. Modern source groups already implement
    this operation and are controlled through their public instance inputs.
    """
    tree=material.node_tree;nodes=tree.nodes
    if NAME in nodes:return True
    target=nodes.get('hue_color');enabled=nodes.get('use_hue_color')
    if not target or not enabled:return False
    changed=False
    for role in ('D','L'):
        old=nodes.get('Apply _'+role+' Val') or nodes.get('Apply _'+role+' Hue')
        first=nodes.get('Apply _'+role+' Hue');mask=nodes.get('tex_'+role+'_HueMask')
        if not old or not first or not mask or not mask.image:continue
        output=next((s for s in old.outputs if s.type=='RGBA'),None)
        if not output or not output.is_linked:continue
        base=first.inputs[6]
        if not base.is_linked:continue
        n=adapter(tree,NAME if role=='D' else NAME+' SI',base.links[0].from_socket,
                  mask,target.outputs[0],enabled.outputs[0])
        n.location=old.location
        for link in list(output.links):tree.links.new(n.outputs[0],link.to_socket)
        changed=True
    return changed


def controls(material):
    """Return instance sockets, never dead RGBs or shared group internals."""
    t=material.node_tree;nodes=t.nodes;result=[]
    for n in nodes:
        if n.type!='GROUP' or not any(s.is_linked for s in n.outputs):continue
        for colour,enable in [('Explicit preview colour','Enable source colour preview'),
                              ('Explicit preview target','Enable recovered hue preview')]:
            if n.inputs.get(colour) and n.inputs.get(enable):
                result.extend([(n.inputs[colour],'color'),(n.inputs[enable],'enable')])
    if result:return result
    if nodes.get('Explicit preview colour') and nodes.get('Enable source colour preview'):
        return [(nodes['Explicit preview colour'].outputs[0],'color'),
                (nodes['Enable source colour preview'].outputs[0],'enable')]
    if nodes.get('hue_color') and nodes.get('use_hue_color'):
        return [(nodes['hue_color'].outputs[0],'color'),(nodes['use_hue_color'].outputs[0],'enable')]
    for name in ('TrackBorders default colour-table target','TrackBorders default SI colour-table target'):
        node=nodes.get(name)
        if node and node.outputs[0].is_linked:result.append((node.outputs[0],'color'))
    if result:return result
    # Vista source reconstruction embeds a literal target in the known chroma
    # network. Select only that exact connected splitter, not texture/normal XYZ.
    n=nodes.get('Components.002')
    if n and n.type=='SEPXYZ' and not n.inputs[0].is_linked and all(
            any(l.to_node.type=='MATH' for l in out.links) for out in n.outputs):
        return [(n.inputs[0],'color3')]
    return []


def prepare_projected_decal(material):
    """Restore missing Vista Py/Pxz mask roles, keeping TOpacity red separate.

    These eight source materials bind the same DecalPaint_D_HueMask bitmap.
    Package that source bitmap so a single remote asset works in isolation.
    """
    t=material.node_tree;n=t.nodes.get('Deco native layer controls')
    if not n or n.inputs.get('Explicit preview colour'):return
    from .settings import record
    row=record(material)
    name=row['name'] if row else ''
    if not ('_DecalPaintSponsor4x1D_' in name or '_DecalPaint2Sponsor4x1D_' in name):return
    original=n.node_tree
    bases=[x for x in original.nodes if x.type=='TEX_IMAGE' and
           x.name.startswith(('Native PyBaseColor','Native PxzBaseColor'))]
    if not bases:return
    image=bpy.data.images.get('MTB source DecalPaint colour mask')
    if image is None:
        image=bpy.data.images.load(str(Path(__file__).parent/'data/DecalPaint_D_HueMask.dds'),check_existing=False)
        image.name='MTB source DecalPaint colour mask';image.pack()
        image.filepath='//Textures/Stadium/DecalPaint_D_HueMask.dds'
    g=original.copy();n.node_tree=g
    for name,kind,value in [('Explicit preview colour','NodeSocketColor',(1,1,1,1)),
                            ('Enable source colour preview','NodeSocketFloat',0.)]:
        sock=g.interface.new_socket(name=name,in_out='INPUT',socket_type=kind);sock.default_value=value
        n.inputs[name].default_value=value
    inp=next(x for x in g.nodes if x.type=='GROUP_INPUT')
    for base in list(g.nodes):
        if base.name not in {x.name for x in bases}:continue
        destinations=[l.to_socket for l in base.outputs['Color'].links]
        mask=g.nodes.new('ShaderNodeTexImage');mask.name='MTB source colour mask - '+base.name;mask.image=image
        if base.inputs['Vector'].is_linked:g.links.new(base.inputs['Vector'].links[0].from_socket,mask.inputs['Vector'])
        op=adapter(g,'MTB projected native mask',base.outputs['Color'],mask,
                   inp.outputs['Explicit preview colour'],inp.outputs['Enable source colour preview'])
        for dst in destinations:g.links.new(op.outputs[0],dst)


def prepare(material):
    prepare_projected_decal(material)
    repair(material)
    return controls(material)
