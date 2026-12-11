"""MaterialLib UV destinations are zero-based, contiguous material-local slots."""
import re

BLOCK = re.compile(r'DMaterial\(([^)]+)\).*?(?=DMaterial\(|DLibrary\(|\Z)', re.S)
UV = re.compile(r'(DUvLayer\s*\(\s*([^,()]+?)\s*,\s*)(\d+)(\s*\))')


def audit(text):
    rows = []
    for block in BLOCK.finditer(text):
        layers = [(m[2], int(m[3])) for m in UV.finditer(block[0])]
        rows.append(dict(alias=block[1], layers=layers,
                         valid=[i for _, i in layers] == list(range(len(layers)))))
    return rows


def normalize(text):
    edits = []
    def patch(block):
        layers = list(UV.finditer(block[0]))
        names = [m[2].casefold() for m in layers]
        if len(names) != len(set(names)):
            raise ValueError('Duplicate UV semantic in ' + block[1])
        indices = iter(range(len(layers)))
        before = [(m[2], int(m[3])) for m in layers]
        result = UV.sub(lambda m: m[1] + str(next(indices)) + m[4], block[0])
        if result != block[0]:
            edits.append(dict(alias=block[1], before=before,
                              after=[(m[2], i) for i, m in enumerate(layers)]))
        return result
    return BLOCK.sub(patch, text), edits
