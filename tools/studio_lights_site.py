"""Shared Studio Lights installation section for the public installation page."""
import html
import urllib.parse
import tomllib
from pathlib import Path


def section(base):
    version = tomllib.loads((Path(__file__).resolve().parents[1]/'studio_lights_extension/blender_manifest.toml').read_text(encoding='utf-8'))['version']
    tag = 'studio-lights-extension-v' + version
    repository = base + 'studio-lights/index.json'
    archive = f'https://github.com/BigthirstyTM/TM2020-Material-Assets-Library/releases/download/{tag}/trackmania_2020_studio_lights-{version}.zip'
    drag = archive + '?' + urllib.parse.urlencode(dict(repository=repository,blender_version_min='5.3.0'))
    return f'''<section id="viewport-hdris" class="panel"><h2>Studio Lights: viewport HDRIs</h2>
<p>Install 20 Trackmania mood HDRIs with reconstructed direct sunlight and moonlight in Blender's <strong>Material Preview lighting menu</strong>. This separate extension installs them automatically and updates changed HDRIs when you update the extension.</p>
<div class="actions"><a id="install-studio-lights" class="button" draggable="true" href="{html.escape(drag)}">Drag into Blender to install Studio Lights</a><a href="https://github.com/BigthirstyTM/TM2020-Material-Assets-Library/releases/tag/{tag}">Studio Lights extension release</a></div>
<p class="meta">Blender 5.3+ · 20 EXRs · about 671 MB installed, plus the installed extension's bundled copy. The compressed download is smaller. No separate EXR extraction or PowerShell is needed.</p>
<img loading="lazy" src="studio-lights/preview.png" alt="Actual Blender scene comparison: original ambient panorama versus measured sun and moon lighting" style="display:block;width:100%;height:auto;border-radius:8px">
<p class="meta">Actual Blender Cycles renders: original ambient panorama on the left, measured sun/moon lighting on the right. Same scene, camera and exposure. Sunrise, Day, Sunset and Night are shown. Blender generates its own lighting thumbnails.</p>
<p><strong>Measured lighting:</strong> all 20 sun/moon directions, light colours and angular sizes were read from the running game. Original native ambient panoramas are retained; a directional HDR disk adds the missing direct light. Clouds are a static panorama; game fog, automatic exposure and tone mapping are not reproduced exactly.</p>
<ol><li>Enable Online Access in Blender 5.3 or newer, then drag the Studio Lights button into Blender.</li><li>Confirm adding the separate Studio Lights repository and installing/enabling the extension. Blender may ask you to drag again after adding the repository.</li><li>Switch a 3D Viewport to <strong>Material Preview</strong>. Open its shading options, disable <strong>Scene World</strong>, then choose a light whose name starts with <strong>TM2020_</strong>. Set the Studio Light rotation to <strong>0 degrees</strong> and Strength to <strong>1</strong> for the measured orientation and energy. Enable shadows in the shading options. Rotating the HDRI rotates its shadows too.</li></ol>
<p>World assets in the material library remain available for scene lighting and rendering. This extension installs viewport Studio Lights; it does not change your scene's World or materials. Use Get Extensions to update it to version {version}. Updated EXRs replace older copies automatically when enabled. Studio Light shadow softness also depends on Blender's World sun settings; use the updated World asset with Scene World enabled when its native sun angle is needed. Previously installed lights remain available when you disable the extension; remove them individually through Preferences &gt; Lights &gt; HDRIs if desired.</p>
<details><summary>Manual installation or repair</summary><p><a href="{archive}">Download the Studio Lights extension ZIP</a>, then use Preferences &gt; Get Extensions &gt; Install from Disk. Enable the extension. Its preferences include an Install or repair button. The repository URL is <code>{repository}</code>.</p></details></section>'''
