# Public material library scope — 1.0.26

The remote Materials Library contains 494 public materials. The 20 HDRI World
assets and 388 Experimental research materials have been withdrawn from its
listing. HDRI lighting is provided by the separate Studio Lights extension.

Experimental materials are preserved in a separate local library named
**Trackmania 2020 - Experimental (DEV)**. Its packed Blender file retains the
installed research previews, including the ShootMania preview adapters.
This is a research collection; availability in Blender does not establish
working native game rendering.

Sixteen bundles previously mixed public and Experimental assets. Those bundles
were rewritten with only public materials and their dependencies. All 207
retained material contracts in these bundles were compared against the previous
export; shader graphs, images, export links, thumbnails and metadata match.
The other retained bundles were reused byte for byte. There are now 99 public
bundles, approximately 3.69 GB in total.

Update the extension and choose **Refresh Remote Listing**. Previously downloaded
assets can remain in Blender's local cache; re-download the updated bundles when
needed. Existing materials in open scenes are not replaced by a listing refresh.
Older content-addressed release files remain available for cached clients.

MaterialLib, the Toolbox, the separate Studio Lights extension and offline
distribution packages are unchanged. The local DEV registration is independent
of the existing local library; restart Blender to load the new preference entry.

Build and publish policy lives in `tools/remote_library_scope.py`. The publisher
rejects HDRI/Experimental catalogs and research material names to prevent future
reintroduction. `tools/split_remote_research.py` performs the bounded split from
a verified export and stages the packed local DEV library without changing the
original source library.
