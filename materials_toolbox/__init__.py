"""Independent material tools, with individually registered feature modules."""
from . import foliage, animation, settings, updater, ui, workflow, vertex_alpha, vertex_alpha_tools, vertex_rgb_tools

TOOLS = (ui, updater, foliage, animation, settings, workflow, vertex_alpha, vertex_alpha_tools, vertex_rgb_tools)
_registered = []


def register():
    try:
        for tool in TOOLS:
            tool.register()
            _registered.append(tool)
    except Exception:
        unregister()
        raise


def unregister():
    while _registered:
        _registered.pop().unregister()
