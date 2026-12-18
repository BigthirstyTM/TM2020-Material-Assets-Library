# Foliage placement markers and custom instances

Materials Toolbox 0.4.42 adds two Blender preview tools under **Foliage Preview**.

- **Show foliage sprites** controls the native atlas sprite preview.
- **Show placement markers** shows small wire crosses at accepted placement points. Turn sprites off and markers on to inspect positions. Marker size controls their visibility. Markers appear only in the viewport.
- **Instance custom geometry** enables a source-object picker. Its local geometry and origin are instanced through Geometry Nodes at those same points, with the authored preview yaw. **Scale** controls instance size. **Align to surface** aligns local Z to the sampled surface normal; otherwise objects remain upright.

The source object must be in the current scene. It is excluded as a foliage host while custom instancing is enabled. Edit the source geometry to update its instances. Its object location does not offset the scatter. Use the source object's local origin to choose the base of each instance.

The preview updates automatically in Object Mode. **Refresh Foliage Preview** also rebuilds it immediately. Disabling Automatic foliage removes all generated helpers. Rebuilding, changing source and unregistering the addon remove generated meshes and node groups; original host/source geometry remains unchanged.

Sprites, markers and instances share the existing material routes, masks, vertex-alpha filtering, authored records and preview caps. Markers and instances are not a separate random distribution. When sprites are hidden, their card geometry and atlas materials are not generated.

These are approximate Blender placement points. Native game instance selection and full-mask coverage are still under investigation. Custom scatter helpers are tagged/collected as ignored previews for game export, just like existing foliage previews; this feature does not export custom geometry as native game foliage or make native item placement deterministic.

Validation: headless Blender 5.3 evaluates 281 actual instances on a real BlueBay Land material, checks marker/point/instance counts and positions, hidden sprite-card omission, source translation independence, scale, unchanged host topology, source exclusion, option updates, rebuild cleanup and unregister cleanup. The existing vertex-alpha mask regression also passes (2,126 unpainted versus 1,049 masked placements).
