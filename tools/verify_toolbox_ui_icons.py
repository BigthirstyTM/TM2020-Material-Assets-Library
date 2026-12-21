"""Validate literal UI icon identifiers against the running Blender's RNA."""
import ast,json,sys
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]/'materials_toolbox'
valid={item.identifier for item in bpy.types.UILayout.bl_rna.functions['operator'].parameters['icon'].enum_items}
checked=[];invalid=[]
for path in root.rglob('*.py'):
 if '__pycache__' in path.parts:continue
 for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
  if not isinstance(node,ast.Call):continue
  for keyword in node.keywords:
   if keyword.arg=='icon' and isinstance(keyword.value,ast.Constant) and isinstance(keyword.value.value,str):
    icon=keyword.value.value;row=dict(file=path.relative_to(root).as_posix(),line=node.lineno,icon=icon)
    checked.append(row)
    if icon not in valid:invalid.append(row)
assert not invalid,invalid
if '--' in sys.argv:
 Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(dict(passed=True,icons=len(checked),checks=checked),indent=2))
print('TOOLBOX_UI_ICONS_VERIFIED',len(checked))
