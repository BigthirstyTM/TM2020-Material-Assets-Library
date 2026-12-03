# Optional Studio Lights extension for Blender 5.3

Version **1.1.0** is published and independently checked through the public repository: native installation, fresh restart, all 20 EXR decodes and repair passed. The existing Materials Library settings remain unchanged.

The Studio Lights extension is separate from the Materials Library extension.
Existing users can keep their current material extension and settings.

On the installation page, drag **Install Studio Lights** into Blender 5.3 or
newer. Confirm adding the separate Studio Lights repository and installing and
enabling the extension. Blender may ask you to drag again after adding its
repository. The extension installs the 20 bundled mood EXRs automatically.

In Material Preview, open the viewport shading options, disable **Scene World**,
then choose a light whose name starts with `TM2020_`. The extension preferences
include **Install or repair**. Extension updates install changed EXRs when
enabled. Disabling it retains the installed lights; they can be removed through
Preferences > Lights > HDRIs.

The compressed initial download is about 429 MB. The EXRs occupy about 671 MB
inside the installed extension and another 671 MB in Blender Studio Lights.
Only the Studio Lights package includes these EXRs; materials remain separate
remote downloads. Existing World assets still provide scene lighting and
rendering. Installing Studio Lights does not change scene Worlds, material
graphs or material-library registration.

The installation page shows actual before/after Blender scene renders with the
same camera and exposure. All 20 moods now contain native direct sun/moon lighting
measured in the running game, in addition to the retained native ambient panorama.
Use Studio Light rotation 0 degrees and strength 1, with shadows enabled, for the
measured orientation and energy. Clouds, fog, automatic exposure and tone mapping
remain different from the game renderer. See [lighting evidence and limits](MOOD-LIGHTING.md). Blender generates its own Studio Light thumbnails.
