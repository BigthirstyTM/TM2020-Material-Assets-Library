"""Install the bundled TM2020 environment lights when this extension is enabled."""
from pathlib import Path
import bpy
from .install_hdri import install


class TM2020_OT_install_studio_lights(bpy.types.Operator):
    bl_idname = 'tm2020.install_studio_lights'
    bl_label = 'Install or repair the 20 TM2020 HDRIs'
    bl_description = 'Copy the bundled EXRs into Blender Studio Lights and refresh changed lights'

    def execute(self, context):
        rows = install(Path(__file__).parent)
        self.report({'INFO'}, f'Installed {len(rows)} Trackmania Studio Lights')
        return {'FINISHED'}


class TM2020_StudioLightsPreferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    def draw(self, context):
        layout = self.layout
        layout.label(text='20 original HDRIs are installed when this extension is enabled.')
        layout.label(text='Material Preview: disable Scene World, then choose a TM2020 light.')
        layout.label(text='Extension updates replace changed TM2020 EXRs automatically.')
        layout.operator(TM2020_OT_install_studio_lights.bl_idname)


CLASSES = (TM2020_OT_install_studio_lights, TM2020_StudioLightsPreferences)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    try:
        install(Path(__file__).parent)
    except Exception:
        for cls in reversed(CLASSES):
            bpy.utils.unregister_class(cls)
        raise


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    # Retain installed lights when disabled: existing viewport settings can
    # still reference them. Users can remove them in Preferences > Lights.
