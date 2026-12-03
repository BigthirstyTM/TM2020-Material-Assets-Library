"""Keep a compact installation hub and dedicated tool instruction pages."""
from pathlib import Path
import re

BASE = 'https://bigthirstytm.github.io/TM2020-Material-Assets-Library/'
NAV = '<nav aria-label="Installation pages" style="display:flex;gap:12px;flex-wrap:wrap;margin:0 0 36px"><a class="button" href="' + BASE + '">Materials Library</a><a class="button" href="' + BASE + 'studio-lights/">Studio Lights</a><a class="button" href="' + BASE + 'materials-toolbox/">TM Materials Toolbox</a></nav>'
DRAG = "document.querySelectorAll('a[draggable=\"true\"]').forEach(function(button){button.addEventListener('dragstart',function(e){const u=this.href;e.dataTransfer.setData('text/uri-list',u);e.dataTransfer.setData('text/plain',u);e.dataTransfer.effectAllowed='copy';});});"
STYLE = '''<style id="installation-navigation-style">nav[aria-label="Installation pages"] .button{background:#304c68;color:#e5f1ff;border:1px solid #54779b;box-shadow:none;cursor:pointer;padding:12px 20px}nav[aria-label="Installation pages"] .button:hover{background:#3c6083}nav[aria-label="Installation pages"] .button:focus-visible{outline:3px solid #a7ceff;outline-offset:3px}.library-title{max-width:none;white-space:nowrap;font-size:clamp(1.1rem,4.2vw,3.7rem);margin-bottom:12px}.library-subtitle{margin:0 0 24px;color:#aebac6;font-size:.9rem;font-weight:400;letter-spacing:normal;text-transform:none}section[data-tool-summary][hidden]{display:none!important}@media(max-width:620px){.library-title{white-space:normal}}</style>'''


def organize(directory):
    directory = Path(directory)
    path = directory / 'index.html'
    text = path.read_text(encoding='utf-8')
    text = re.sub(r'<style id="installation-navigation-style">.*?</style>', '', text, flags=re.S)
    text = text.replace('</head>', STYLE + '</head>', 1)
    text = re.sub(r'<p class="kicker">Asset library extension.*?</p>', '', text, count=1)
    text = re.sub(r'<p class="library-subtitle">.*?</p>', '', text, count=1)
    text = re.sub(r'<h1(?: class="library-title")?>Trackmania 2020 - Materials Library</h1>', '<h1 class="library-title">Trackmania 2020 - Materials Library</h1><p class="library-subtitle">Asset library extension · Blender 5.3+</p>', text, count=1)
    text = re.sub(r'<nav aria-label="Installation pages".*?</nav>', '', text, flags=re.S)
    assert '<main>' in text
    text = text.replace('<main>', '<main>' + NAV, 1)
    for ident, folder, title, description in [
        ('viewport-hdris', 'studio-lights', 'Studio Lights', '20 original Trackmania HDRIs for Blender’s Material Preview lighting.'),
        ('materials-toolbox', 'materials-toolbox', 'TM Materials Toolbox', 'Optional material tools, starting with vegetation sprite previews.')]:
        pattern = r'<section id="' + ident + r'".*?</section>'
        match = re.search(pattern, text, flags=re.S)
        assert match, ident
        full = match.group()
        target = directory / folder / 'index.html'
        if 'data-tool-summary="true"' in full:
            assert target.exists(), target
            full = re.search(pattern, target.read_text(encoding='utf-8'), flags=re.S).group()
        head = text.split('</head>', 1)[0] + '</head>'
        head = re.sub(r'<title>.*?</title>', '<title>' + title + ' — Trackmania Blender Tools</title>', head)
        head = re.sub(r'<meta (?:property|name)="(?:og:|twitter:)[^"]*"[^>]*>', '', head)
        head = head.replace('<head>', '<head><base href="' + BASE + '">', 1)
        head = re.sub(r'<base href="[^"]*">(?=.*<base)', '', head)
        page = head + '<body><main>' + NAV + '<p class="kicker">Trackmania Blender tools · Blender 5.3+</p><h1>' + title + '</h1>' + full + '<footer><a href="' + BASE + '">Back to Materials Library and installation overview</a></footer></main><script>' + DRAG + '</script></body></html>'
        target.parent.mkdir(exist_ok=True)
        target.write_text(page, encoding='utf-8')
        actions = re.search(r'<div class="actions">.*?</div>', full, flags=re.S)
        # Keep the publishers' internal section anchors while showing tools only
        # on their own pages. Hidden sections are excluded from the browser UI.
        summary = '<section id="' + ident + '" class="panel" data-tool-summary="true" hidden><h2>' + title + '</h2><p>' + description + '</p><p><a href="' + BASE + folder + '/">View instructions and preview →</a></p>' + (actions.group() if actions else '') + '</section>'
        text = re.sub(pattern, lambda _: summary, text, count=1, flags=re.S)
    path.write_text(text, encoding='utf-8')


if __name__ == '__main__':
    import sys
    for item in sys.argv[1:]:
        organize(item)
