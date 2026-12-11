"""Regression checks for conservative vertex-paint badging."""
from build_vertex_paint_audit import classify

def row(family='', alpha=False, options=()):
    return dict(name='test', id='test', preview_alpha=alpha,
        native=dict(path='test.Material.Gbx', details=dict(shader=family,
            chunks=[dict(fields=dict(U04=[dict(U01=k,U02=v) for k,v in options]))])))

assert not classify(row(),True)['badge']  # A Color0 declaration alone proves no paint channel.
assert not classify(row(alpha=True),False)['badge']  # Preview wiring is not an export contract.
assert not classify(row(alpha=True,options=[('VertexAlpha',0)]),True)['badge']
assert classify(row(options=[('VertexAlpha',1)]),True)['channel']=='Alpha'
assert classify(row('Tech3 Block TAddModCV.Material.gbx'),True)['channel']=='RGB'
assert not classify(row('Tech3 Block TAdd.Material.gbx'),True)['badge']
assert not classify(row('Tech3 Block PyPxz_Ids.Material.gbx',options=[('cIndexPerVertex',1)]),True)['badge']
assert not classify(row('Tech3 Block PyPxz_Ids.Material.gbx',options=[('VertexAlpha',1)]),True)['badge']
assert classify(row('Water_MultiH.Material.gbx',alpha=True),True)['status']=='water_alpha'
print('VERTEX_PAINT_CLASSIFICATION_REGRESSIONS_PASSED')
