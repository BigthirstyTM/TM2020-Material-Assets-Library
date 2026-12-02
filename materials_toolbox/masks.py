"""Native Block_TDSN_COut alpha/chroma preview; not Blender HSV hue mixing."""
import bpy

NAME = 'MTB native alpha-chroma mask'


def repair(material):
    """Repair the known legacy branch on an editable material instance only.

    Block_TDSN_COut_p disassembly: chroma=max(G-.5*(R+B),0), grey=G-chroma;
    replacement=saturate(chroma*target + grey*mean(target)); lerp by mask alpha.
    Source texture samplers and their UVs/color spaces remain in use.
    """
    tree = material.node_tree
    if NAME in tree.nodes:
        return True
    shader = str(material.get('tm_exact_shader_resource', '')).replace('\\','/').lower()
    if shader != 'techno3/media/shader/tech3_block_tdsn_cubeout.shader.gbx':
        return False
    nodes = tree.nodes
    base,mask,old,target,enable = [nodes.get(n) for n in
        ('tex_D','tex_D_HueMask','Apply _D Val','hue_color','use_hue_color')]
    if not all((base,mask,old,target,enable)) or not old.outputs[2].is_linked:
        return False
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
    group['mtb_mask_revision']=1
    adapter=nodes.new('ShaderNodeGroup');adapter.name=NAME;adapter.node_tree=group
    adapter.label='Native alpha mask + target chroma';adapter.location=old.location
    for src,dst in [(base.outputs['Color'],adapter.inputs['Base']),
                    (mask.outputs['Color'],adapter.inputs['Mask']),
                    (mask.outputs['Alpha'],adapter.inputs['Mask alpha']),
                    (target.outputs[0],adapter.inputs['Target']),
                    (enable.outputs[0],adapter.inputs['Enabled'])]:
        tree.links.new(src,dst)
    for link in list(old.outputs[2].links):
        tree.links.new(adapter.outputs[0],link.to_socket)
    return True
