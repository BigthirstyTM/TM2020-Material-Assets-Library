# Native mood lighting in Blender

The 20 Trackmania moods use two separate sources: the native ambient environment panorama and a direct sun or moon. The earlier World and Studio Light EXRs only contained the ambient panorama. That left Blender extracting its strongest light from clouds, often producing a similar overhead shadow across different moods.

## Measured reconstruction

All five environments and all four moods were measured in the running game. `data/native-mood-lighting.json` records the native direct-light direction, colour, intensity and angular size. The Blender coordinate conversion is `(x, y, z) -> (x, -z, y)`. Stadium uses a 0.75 degree light diameter; the four Vista environments use 2.25 degrees. Night uses the native blue moon light.

`tools/build_mood_lighting.py` retains the original linear ambient pixels and adds an antialiased, energy-normalized solar or lunar HDR disk. It writes lossless 32-bit EXRs with an explicit linear colour-space label. Source hashes, unchanged pixels outside the disk, integrated RGB energy and disk direction are checked after decoding every saved file.

Actual Cycles renders compare the directional HDR disk against an explicit Sun light. A separate isolated Blender Material Preview test selects the updated Studio Lights with Scene World disabled. The before/after images use the same camera, scene and exposure.

## Using the lighting

For viewport lighting, install/update the separate Studio Lights extension. Disable Scene World in Material Preview, enable shadows and select `TM2020_<environment>_<mood>`. Use Studio Light rotation 0 degrees and strength 1 for the measured direction and energy. Rotation deliberately changes the lighting direction.

For scene lighting and rendering, append the corresponding updated World asset and enable Scene World. The World stores the native angular size and enables sun shadows. Material Preview shadow softness also depends on the scene World's Blender sun settings, even when Scene World is disabled; the EXR alone cannot override those settings without changing your scene.

## Fidelity limits

The direct light is measured rather than inferred from the brightest cloud. Static native panorama clouds remain intact. This does not reproduce Trackmania's dynamic sky, atmospheric scattering, distance fog, baked bounce lighting, automatic exposure or tone-mapping curve. Blender's Cycles and EEVEE light sampling and shadow extraction also differ. This is a measured lighting reconstruction, not pixel-identical game rendering. Original native ambient data remains separately backed up during local installation.

Offline editions remain deferred and keep their previously published content.
