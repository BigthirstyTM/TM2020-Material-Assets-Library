"""Reconstruct direct mood lighting over unchanged native ambient panoramas.

Run with Blender. Directions/colors/diameters are measured native game data;
this does not attempt to reproduce the engine's fog, dynamic clouds or tonemapper.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def reconstruct(source, destination, row):
    original = bpy.data.images.load(str(source), check_existing=False)
    # Native cube conversion stores scene-linear HDR values. Some originals
    # carry an sRGB label; do not gamma-transform their floating-point data.
    original.colorspace_settings.name = 'Linear Rec.709'
    width, height = original.size
    assert (width, height) == (2048, 1024)
    buffer = np.empty(width * height * 4, dtype=np.float32)
    original.pixels.foreach_get(buffer)
    buffer = buffer.reshape(height, width, 4)
    u = (np.arange(width) + .5) / width
    v = (np.arange(height) + .5) / height
    # Inverse of Blender's equirectangular mapping:
    # u = -atan2(y,x)/(2*pi)+.5; v = asin(z)/pi+.5.
    azimuth = math.pi - 2 * math.pi * u
    latitude = math.pi * (v - .5)
    directions = np.stack(np.broadcast_arrays(
        np.cos(latitude)[:, None] * np.cos(azimuth)[None, :],
        np.cos(latitude)[:, None] * np.sin(azimuth)[None, :],
        np.sin(latitude)[:, None]), axis=-1)
    direction = np.array(row['direction_blender'])
    direction /= np.linalg.norm(direction)
    dot = directions @ direction
    angular_distance = np.arccos(np.clip(dot, -1, 1))
    diameter = math.radians(row['angular_size_degrees'])
    pixel_angle = math.pi / height
    coverage = np.clip((diameter / 2 - angular_distance) / pixel_angle + .5, 0, 1)
    # Exact lat-long pixel solid angle rather than a latitude-independent spot.
    edges = math.pi * (np.arange(height + 1) / height - .5)
    solid_angle = (np.sin(edges[1:]) - np.sin(edges[:-1]))[:, None] * 2 * math.pi / width
    cosine = np.maximum(dot, 0)
    integral = float((coverage * solid_angle * cosine).sum())
    assert integral > 0
    color = np.array(row['rgb_irradiance'])
    direct = coverage[:, :, None] * color[None, None, :] / integral
    result = buffer.copy()
    result[:, :, :3] += direct
    image = bpy.data.images.new('TM2020 ' + row['environment'] + ' ' + row['mood'],
                                width=width, height=height, alpha=True, float_buffer=True)
    image.colorspace_settings.name = 'Linear Rec.709'
    image.pixels.foreach_set(result.ravel())
    image.file_format = 'OPEN_EXR'
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.filepath_raw = str(destination)
    settings = bpy.context.scene.render.image_settings
    settings.file_format = 'OPEN_EXR'
    settings.color_depth = '32'
    settings.color_mode = 'RGBA'
    settings.exr_codec = 'ZIP'
    image.save_render(str(destination), scene=bpy.context.scene)
    decoded = bpy.data.images.load(str(destination), check_existing=False)
    actual = np.empty(result.size, np.float32)
    decoded.pixels.foreach_get(actual)
    actual = actual.reshape(result.shape)
    assert np.array_equal(actual[coverage == 0], buffer[coverage == 0])
    measured = ((actual[:, :, :3].astype(float) - buffer[:, :, :3]) *
                solid_angle[:, :, None] * cosine[:, :, None]).sum(axis=(0, 1))
    assert np.allclose(measured, color, atol=1e-5, rtol=1e-5)
    weighted = (directions * coverage[:, :, None] * solid_angle[:, :, None]).sum(axis=(0, 1))
    weighted /= np.linalg.norm(weighted)
    error = math.degrees(math.acos(float(np.clip(weighted @ direction, -1, 1))))
    assert error < .1
    proof = dict(environment=row['environment'], mood=row['mood'],
                 source_sha256=sha(source), sha256=sha(destination), bytes=destination.stat().st_size,
                 rgb_irradiance=color.tolist(), integrated_rgb=measured.tolist(),
                 direction_blender=direction.tolist(), direction_error_degrees=error,
                 angular_size_degrees=row['angular_size_degrees'],
                 native_runtime_direction=True, original_ambient_pixels_unchanged=True,
                 changed_pixels=int(np.count_nonzero(coverage)),
                 conversion='Native ambient plus energy-normalized antialiased solar/lunar disk; linear float32 EXR')
    for datablock in (original, image, decoded):
        bpy.data.images.remove(datablock)
    return proof


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--originals', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--measurements', type=Path,
                        default=Path(__file__).resolve().parents[1] / 'data/native-mood-lighting.json')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.output.mkdir(parents=True, exist_ok=True)
    data = json.loads(args.measurements.read_text(encoding='utf-8'))
    proofs = []
    for key, row in data['measurements'].items():
        source = args.originals / row['environment'] / (row['mood'] + '.exr')
        assert sha(source) == row['native_xml']['image_sha256'], 'Original native ambient source changed'
        result = reconstruct(source, args.output.resolve() / row['environment'] / source.name, row)
        proofs.append(result)
        print('NATIVE_MOOD_RECONSTRUCTED', key, result['direction_error_degrees'], flush=True)
    assert len(proofs) == 20
    (args.output / 'lighting-verification.json').write_text(json.dumps(
        dict(passed=True, game_build=data['game_build'], moods=proofs,
             note='Native directions/colors and converted angular size; renderer/cloud/fog/tonemapping parity is approximate'),
        indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
