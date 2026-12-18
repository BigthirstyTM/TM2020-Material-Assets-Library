"""Independent material tools, with individually registered feature modules."""
from . import foliage, animation, settings, updater, ui, workflow, vertex_alpha, vertex_alpha_tools, vertex_rgb_tools, alpha_target_paint, sidedness, texture_quality, panel_focus

TOOLS = (ui, updater, foliage, animation, settings, workflow, vertex_alpha, vertex_alpha_tools, vertex_rgb_tools, alpha_target_paint, sidedness, texture_quality, panel_focus)
_registered = []


def register():
    try:
        panel_focus.wrap_panels(TOOLS[:-1])
        for tool in TOOLS:
            tool.register()
            _registered.append(tool)
    except Exception:
        unregister()
        raise


def unregister():
    while _registered:
        _registered.pop().unregister()
    panel_focus.restore_panels()
