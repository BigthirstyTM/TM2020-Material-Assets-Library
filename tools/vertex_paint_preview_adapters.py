"""Native vertex RGB modulation and water-normal alpha preview adapters."""
import bpy
from material_preview_adapters import node, wire, math, vec, combine
from shader_fidelity_adapters import split, mix

REVISION='2026.12.11-vertex-paint-preview-1'
PRESENCE='_mtb_deco_color_present'


def rgb_multiplier():
    name='TM Native Exported Vertex RGB v1'
    group=bpy.data.node_groups.get(name)
    if group:return group
    group=bpy.data.node_groups.new(name,'ShaderNodeTree')
    for name,typ,default in [('Mesh linear RGB','NodeSocketColor',(1,1,1,1)),('Color attribute present','NodeSocketFloat',0),('Native exponent','NodeSocketFloat',2.2)]:
        s=group.interface.new_socket(name=name,in_out='INPUT',socket_type=typ);s.default_value=default
    group.interface.new_socket(name='Native RGB multiplier',in_out='OUTPUT',socket_type='NodeSocketColor')
    inp=node(group,'NodeGroupInput','Exported vertex colour');out=node(group,'NodeGroupOutput','Native modulation')
    channels=split(group,inp.outputs['Mesh linear RGB']);result=[]
    for channel in channels:
        x=math(group,'MINIMUM',math(group,'MAXIMUM',channel,0),1)
        srgb=math(group,'SUBTRACT',math(group,'MULTIPLY',math(group,'POWER',x,1/2.4),1.055),.055)
        low=math(group,'MULTIPLY',x,12.92)
        use_curve=math(group,'GREATER_THAN',x,.0031308)
        encoded=math(group,'ADD',low,math(group,'MULTIPLY',use_curve,math(group,'SUBTRACT',srgb,low)))
        byte=math(group,'FLOOR',math(group,'ADD',math(group,'MULTIPLY',encoded,255),1e-5))
        # Endpoint guard against shader float roundoff making white byte 254.
        white=math(group,'GREATER_THAN',x,.9999999)
        byte=math(group,'MAXIMUM',byte,math(group,'MULTIPLY',white,255))
        result.append(math(group,'POWER',math(group,'DIVIDE',byte,255),inp.outputs['Native exponent']))
    rgb=combine(group,*result)
    wire(group,mix(group,'Absent Color = native white',inp.outputs['Color attribute present'],(1,1,1,1),rgb),out.inputs[0])
    group['tm_vertex_paint_preview_revision']=REVISION
    return group


def presence(tree):
    n=node(tree,'ShaderNodeAttribute','Vertex Color attribute present');n.attribute_type='OBJECT';n.attribute_name=PRESENCE
    return n.outputs['Fac']


def color(tree):
    n=node(tree,'ShaderNodeVertexColor','Exported mesh Color');n.layer_name='Color'
    return n


def rgb(material):
    tree=material.node_tree;n=node(tree,'ShaderNodeGroup','Native vertex RGB modulation');n.node_tree=rgb_multiplier()
    wire(tree,color(tree).outputs['Color'],n.inputs['Mesh linear RGB']);wire(tree,presence(tree),n.inputs['Color attribute present'])
    family=material['tm_vertex_paint_channels']
    assert family=='RGB'
    if 'TriggerFX' in material.name or 'CustomModAddSelfIllum' in material.name:
        n.inputs['Native exponent'].default_value=2
        source=tree.nodes['tex_I'].outputs['Color'];destination=tree.nodes['TM FX Emission'].inputs['Color']
        effect='Native additive emission colour multiplied by abs(exported vertex RGB)^2.'
    else:
        n.inputs['Native exponent'].default_value=2.2
        destination=tree.nodes['Principled BSDF'].inputs['Base Color'];assert len(destination.links)==1
        source=destination.links[0].from_socket
        effect='Native projected Hue-family base colour multiplied by abs(exported vertex RGB)^2.2 after hue reconstruction.'
    product=vec(tree,'MULTIPLY',source,n.outputs['Native RGB multiplier']);product.node.name=product.node.label='Native base x vertex RGB'
    wire(tree,product,destination)
    material['tm_vertex_paint_preview_revision']=REVISION
    material['tm_vertex_paint_preview_rgb']=True
    material['tm_vertex_paint_preview_evidence']=effect+' Linear mesh RGB is encoded through the exporter sRGB byte convention before the native exponent. Missing Color uses native white; Toolbox provides exact attribute presence.'


def water_alpha(material):
    tree=material.node_tree;source=tree.nodes['Principled BSDF'].inputs['Normal'].links[0].from_socket
    assert source.node.name=='Static / animated water normal'
    targets=[link.to_socket for link in list(source.links)]
    geometry=node(tree,'ShaderNodeNewGeometry','Water unperturbed surface normal')
    normal=geometry.outputs['Normal'];dot=vec(tree,'DOT_PRODUCT',source,normal)
    vertical=vec(tree,'SCALE',normal,dot)
    lateral=vec(tree,'SUBTRACT',source,vertical)
    attr=color(tree);factor=math(tree,'ADD',1,math(tree,'MULTIPLY',presence(tree),math(tree,'SUBTRACT',attr.outputs['Alpha'],1)),'Missing alpha = native 1')
    result=vec(tree,'NORMALIZE',vec(tree,'ADD',vertical,vec(tree,'SCALE',lateral,factor)));result.node.name=result.node.label='Native water alpha scales normal perturbation'
    for target in targets:wire(tree,result,target)
    material['tm_vertex_paint_preview_revision']=REVISION
    material['tm_vertex_paint_preview_alpha']=True
    material['tm_vertex_paint_preview_evidence']='Sea_v forwards COLOR0.w as TEXCOORD3.w. Sea_p multiplies BumpScalePC3 by vertex alpha and scales the horizontal normal components before normalization. 0 = flat water normal; 1 = authored normal. Scene refraction/depth/reflection reconstruction remains the existing Blender approximation.'
