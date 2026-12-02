# Materials Toolbox

Standalone Blender 5.3 extension, version 0.1.0.

Install the ZIP through Preferences > Get Extensions > menu > Install from Disk,
then enable Materials Toolbox. Open the 3D View sidebar with N and select
Materials Toolbox > Foliage Preview. Enable Automatic foliage preview, or use
Refresh Foliage Preview. Use Material Preview or Rendered to see textures.

The toolbox does not require Blendermania to generate previews. Existing
material assets and material-library settings are unchanged.

Supported terrain materials generate vegetation from bundled original atlas
images and native placement records. Projection uses crossed sprite cards and
remains an approximation: it does not reproduce all game rendering or wind.
Surface orientation and, for UV routes, the BaseMaterial or active UV map affect
placement. Each object is limited to 12,000 sprites and 160,000 candidates.

Generated objects are placed in _ignore_Trackmania Foliage Preview, are marked
for exclusion where Blendermania's ignore properties exist, and are removed
when the toolbox is disabled. They are preview helpers, not export vegetation.
No game exporter compatibility claim is made for other exporters.

The foliage module is registered independently from the toolbox entry point,
so more tools can be added and the module can later be integrated into
Blendermania without installing a second foliage updater.

Python code: GPL-3.0-or-later. Bundled Trackmania data and texture assets remain
the property of their respective rights holders; the code license does not
relicense game assets.
