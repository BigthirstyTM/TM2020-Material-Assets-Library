"""Add the canonical filter terms next to every installation-page badge example."""
import html, json, re
from pathlib import Path
from asset_search_metadata import BADGES, BADGE_TAGS

TOOLTIP_EXAMPLE = '''Physics: Grass
HasBasematerial: Yes
HasLightMap: Yes
Supports: Vertex paint (Alpha), World projection
Mapping: World projection'''
TOOLTIP_GUIDE = 'Physics, HasBasematerial and HasLightMap are always shown. Other properties appear only when applicable: Decal: Yes, an assigned Gameplay ID, supported features and relevant mapping or animation setup. Search <code>Illuminated</code> for documented emissive/additive materials (including TriggerFX), or <code>Two-sided</code> for materials with confirmed native double-sided rendering. Emissive surfaces do not imply a separate scene light. Two-sided is not inferred from Blender backface-culling defaults. Badges describe features; a flipbook badge requires a configured moving-group animation.'


def decorate(page, counts=None):
    if 'id="badge-search-tags"' in page:
        page = re.sub(r'<pre class="tooltip-example">.*?</pre>', '<pre class="tooltip-example">' + TOOLTIP_EXAMPLE + '</pre>', page, flags=re.S)
        page = re.sub(r'<p>Hover a material for compact Physics,.*?</p>', '<p>' + TOOLTIP_GUIDE + '</p>', page, flags=re.S)
        return page
    def card(match):
        fragment = match.group()
        symbol = re.search(r'class="badge-symbol"[^>]*src="badge-examples/([a-z_]+)\.png"', fragment)
        if not symbol or symbol[1] not in BADGE_TAGS:
            return fragment
        key = symbol[1]
        terms = [BADGE_TAGS[key]]
        if key == 'vertex_paint':
            terms += ['Vertex paint Alpha', 'Vertex paint RGB']
        search = '<p class="badge-search">Filter: ' + ' · '.join('<code>' + html.escape(t) + '</code>' for t in terms) + '</p>'
        return fragment.replace('</figcaption>', search + '</figcaption>')
    page = re.sub(r'<figure\b[^>]*>.*?</figure>', card, page, flags=re.S)
    rows = []
    for row in BADGES['badges']:
        scope = 'Preview only; not included in the online library' if row['badge'] == 'cloth' else ''
        if counts is not None and row['badge'] != 'cloth':
            scope = str(counts.get(row['badge'], 0)) + ' assets with this badge'
        rows.append('<tr><td>' + html.escape(row['title']) + '</td><td><code>' + html.escape(row['tag']) + '</code></td><td>' + scope + '</td></tr>')
    section = '''<section id="badge-search-tags" aria-labelledby="badge-search-heading"><h2 id="badge-search-heading">Find materials by badge</h2><p>Type a filter below into the Asset Browser search field. Filters work within the selected library and catalog; clear the catalog filter to search the whole online library. Counts describe badge assignments, not every possible text-search match.</p><table class="badge-filter-table"><thead><tr><th>Badge</th><th>Search filter</th><th>Online library</th></tr></thead><tbody>''' + ''.join(rows) + '''</tbody></table><p>Use <code>Vertex paint Alpha</code> or <code>Vertex paint RGB</code> to narrow the palette badge to a channel. Alpha can blend layers; RGB can tint authored regions or control a technical effect. The exact behavior depends on the material.</p><p>Hover a material for compact Physics, Gameplay, Decal and Supports information, plus relevant mapping or animation setup. Badges describe features; a flipbook badge requires a configured moving-group animation.</p><pre class="tooltip-example">Physics: Grass
Gameplay: None
Decal: No
Supports: Vertex paint (Alpha), World projection
Mapping: World projection</pre><p class="meta">Update the extension and Refresh Remote Listing for the new search tags and tooltips. Download fresh material copies to update their saved metadata. Existing scene copies retain their previous metadata. Offline packages are unchanged.</p></section>'''
    anchor = '</section>'
    start = page.index('<section aria-labelledby="badges-heading">')
    end = page.index(anchor, start) + len(anchor)
    section = re.sub(r'<pre class="tooltip-example">.*?</pre>', '<pre class="tooltip-example">' + TOOLTIP_EXAMPLE + '</pre>', section, flags=re.S)
    section = re.sub(r'<p>Hover a material for compact Physics,.*?</p>', '<p>' + TOOLTIP_GUIDE + '</p>', section, flags=re.S)
    page = page[:end] + section + page[end:]
    css = '<style id="badge-search-style">.badge-search{margin-top:12px!important}.badge-search code{font-size:.78rem;overflow-wrap:anywhere}.badge-filter-table{width:100%;border-collapse:collapse;font-size:.9rem}.badge-filter-table th,.badge-filter-table td{text-align:left;vertical-align:top;border-bottom:1px solid #35434f;padding:10px 8px;overflow-wrap:anywhere}.badge-filter-table code{white-space:normal}.tooltip-example{background:#202a33;border:1px solid #35434f;border-radius:8px;padding:18px;white-space:pre-wrap;font-size:.9rem}</style>'
    return page.replace('</head>', css + '</head>', 1)
