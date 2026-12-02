"""Shared Studio Lights installation section for the public installation page."""
import html
import urllib.parse


def section(base):
    repository = base + 'studio-lights/index.json'
    archive = 'https://github.com/BigthirstyTM/TM2020-Material-Assets-Library/releases/download/studio-lights-extension-v1.0.0/trackmania_2020_studio_lights-1.0.0.zip'
    drag = archive + '?' + urllib.parse.urlencode(dict(repository=repository,blender_version_min='5.3.0'))
    return f'''<section id="viewport-hdris" class="panel"><h2>Studio Lights: viewport HDRIs</h2>
<p>Install the 20 original Trackmania environment EXRs in Blender's <strong>Material Preview lighting menu</strong>. This separate extension installs them automatically and updates changed HDRIs when you update the extension.</p>
<div class="actions"><a id="install-studio-lights" class="button" draggable="true" href="{html.escape(drag)}">Drag into Blender to install Studio Lights</a><a href="https://github.com/BigthirstyTM/TM2020-Material-Assets-Library/releases/tag/studio-lights-extension-v1.0.0">Studio Lights extension release</a></div>
<p class="meta">Blender 5.3+ · 20 EXRs · about 671 MB installed, plus the installed extension's bundled copy. The compressed download is smaller. No separate EXR extraction or PowerShell is needed.</p>
<img loading="lazy" src="studio-lights/preview.png" alt="The 20 original Trackmania sky panoramas: five environments and four moods" style="display:block;width:100%;height:auto;border-radius:8px">
<p class="meta">Preview: the actual EXR skies, tone-mapped for this page. Blender generates its own lighting thumbnails.</p>
<ol><li>Enable Online Access in Blender 5.3 or newer, then drag the Studio Lights button into Blender.</li><li>Confirm adding the separate Studio Lights repository and installing/enabling the extension. Blender may ask you to drag again after adding the repository.</li><li>Switch a 3D Viewport to <strong>Material Preview</strong>. Open its shading options, disable <strong>Scene World</strong>, then choose a light whose name starts with <strong>TM2020_</strong>.</li></ol>
<p>World assets in the material library remain available for scene lighting and rendering. This extension installs viewport Studio Lights; it does not change your scene's World or materials. Use Get Extensions to update it. Previously installed lights remain available when you disable the extension; remove them individually through Preferences &gt; Lights &gt; HDRIs if desired.</p>
<details><summary>Manual installation or repair</summary><p><a href="{archive}">Download the Studio Lights extension ZIP</a>, then use Preferences &gt; Get Extensions &gt; Install from Disk. Enable the extension. Its preferences include an Install or repair button. The repository URL is <code>{repository}</code>.</p></details></section>'''
