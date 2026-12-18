"""Select existing DDS mip levels without decoding or changing channels."""
import struct


def mip_variant(raw, limit):
    if raw[:4] != b'DDS ' or len(raw) < 128:
        raise ValueError('Not a DDS image')
    header = bytearray(raw[:128])
    height, width = struct.unpack_from('<II', raw, 12)
    depth, mips = struct.unpack_from('<II', raw, 24)
    fourcc = raw[84:88]
    caps2 = struct.unpack_from('<I', raw, 112)[0]
    if depth > 1 or caps2:
        raise ValueError('Volume and cubemap textures are not preview-resized')
    offset = 128
    block = None
    if fourcc in (b'DXT1', b'ATI1', b'BC4U', b'BC4S'):
        block = 8
    elif fourcc in (b'DXT2', b'DXT3', b'DXT4', b'DXT5', b'ATI2', b'BC5U', b'BC5S'):
        block = 16
    elif fourcc == b'DX10':
        if len(raw) < 148:
            raise ValueError('Missing DX10 header')
        fmt, dimension, misc, array_size, _ = struct.unpack_from('<5I', raw, 128)
        if dimension != 3 or misc & 4 or array_size != 1:
            raise ValueError('Only single 2D textures are supported')
        if fmt in (70, 71, 72, 79, 80, 81): block = 8
        elif fmt in (73, 74, 75, 76, 77, 78, 82, 83, 84, 94, 95, 96, 97, 98, 99): block = 16
        else: raise ValueError('Unsupported DXGI format')
        offset = 148
    else:
        raise ValueError('Only block-compressed DDS mip chains are supported')
    levels = []
    w, h = width, height
    for _ in range(max(1, mips)):
        size = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * block
        if offset + size > len(raw): raise ValueError('Incomplete DDS mip chain')
        levels.append((w, h, offset, size))
        offset += size
        w, h = max(1, w // 2), max(1, h // 2)
    target = next((i for i, (w, h, _, _) in enumerate(levels) if max(w, h) <= limit), None)
    if target is None: raise ValueError('No existing mip level at the requested resolution')
    if target == 0: return raw, (width, height)
    w, h, start, size = levels[target]
    struct.pack_into('<III', header, 12, h, w, size)
    struct.pack_into('<I', header, 28, len(levels) - target)
    extra = raw[128:148] if fourcc == b'DX10' else b''
    return bytes(header) + extra + raw[start:offset], (w, h)
