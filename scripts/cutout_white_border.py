#!/usr/bin/env python3
"""White-background photographs -> deterministic cream-bordered RGBA paper cutouts."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageFilter, ImageOps
from scipy import ndimage as ndi


def cutout_image(image: Image.Image, *, border: float = 12, seed: int = 1519,
                 max_size: int = 1200, holes: str = 'remove', threshold: int = 240,
                 shadow: bool = True) -> Image.Image:
    """Preserve supplied alpha; otherwise remove near-white background, then add paper."""
    if not 1 <= border <= 100 or max_size < 32 or not 0 <= threshold <= 254:
        raise ValueError('Invalid border, max_size or threshold')
    rgba = image.convert('RGBA')
    if rgba.width < 8 or rgba.height < 8:
        raise ValueError('Image must be at least 8 by 8 pixels')
    data = np.asarray(rgba)
    rgb = data[:, :, :3]
    if np.any(data[:, :, 3] < 255):
        alpha = data[:, :, 3].astype(float) / 255
    else:
        lo = rgb.min(2)
        candidate = (lo > threshold) & ((rgb.max(2) - lo) < 18)
        edge = np.concatenate([candidate[0], candidate[-1], candidate[:, 0], candidate[:, -1]])
        if edge.mean() < .75:
            raise ValueError('Expected a pure-white isolated background; provide a white-background or RGBA image')
        seeds = np.zeros(candidate.shape, bool)
        seeds[[0, -1], :] = candidate[[0, -1], :]
        seeds[:, [0, -1]] = candidate[:, [0, -1]]
        background = ndi.binary_propagation(seeds, mask=candidate)
        if holes == 'remove':
            labels, _ = ndi.label(candidate & ~background)
            remove = np.bincount(labels.ravel()) > 80
            remove[0] = False
            background |= remove[labels]
        subject = ~background
        labels, _ = ndi.label(subject)
        keep = np.bincount(labels.ravel()) > max(16, image.width * image.height * .000025)
        keep[0] = False
        subject = keep[labels]
        subject = ndi.binary_closing(subject, iterations=1)
        if not subject.any():
            raise ValueError('No subject found in this image')
        alpha = ndi.gaussian_filter(subject.astype(float), .45)
    inside = Image.fromarray(np.dstack([rgb, np.uint8(np.rint(np.clip(alpha, 0, 1) * 255))]))
    box = inside.getbbox()
    if box is None:
        raise ValueError('Image has no visible subject')
    inside = inside.crop(box)
    inside.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    blur = 7 if shadow else 0
    dx, dy = (5, 11) if shadow else (0, 0)
    padding = math.ceil(border + blur * 4 + max(abs(dx), abs(dy)) + 12)
    inside = ImageOps.expand(inside, border=padding, fill=(0, 0, 0, 0))
    alpha = np.asarray(inside.getchannel('A')).astype(float) / 255
    distance = ndi.distance_transform_edt(alpha < .4)
    noise = ndi.gaussian_filter(np.random.default_rng(seed).normal(size=alpha.shape), 3.5)
    noise /= max(float(noise.std()), 1e-6)
    # Bound the irregularity so the border cannot develop long random spikes.
    edge_alpha = np.maximum(np.clip(border + np.clip(noise, -2, 2) * .8 - distance + .6, 0, 1), alpha)
    paper = Image.new('RGBA', inside.size, (255, 247, 228, 0))
    paper.putalpha(Image.fromarray(np.uint8(edge_alpha * 255)))
    result = Image.new('RGBA', inside.size)
    if shadow:
        mask = Image.fromarray(np.uint8(edge_alpha * 80)).filter(ImageFilter.GaussianBlur(blur))
        offset = Image.new('L', inside.size)
        offset.paste(mask, (dx, dy))
        shade = Image.new('RGBA', inside.size, (19, 22, 25, 0))
        shade.putalpha(offset)
        result = Image.alpha_composite(result, shade)
    return Image.alpha_composite(Image.alpha_composite(result, paper), inside)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path, help='Directory containing isolated white-background photographs')
    parser.add_argument('--output', required=True, type=Path, help='Directory for transparent PNG files')
    parser.add_argument('--pattern', default='*', help='Input glob, e.g. raw_el_*')
    parser.add_argument('--border', type=float, default=12, help='Cream border width in output-image pixels')
    parser.add_argument('--max-size', type=int, default=1200, help='Longest SUBJECT edge before border/padding; never upscales')
    parser.add_argument('--holes', choices=['auto', 'remove', 'preserve'], default='auto', help='auto preserves internal white foam for wave/ocean/surf/海浪 filenames')
    parser.add_argument('--threshold', type=int, default=240)
    parser.add_argument('--seed', type=int, default=1519)
    parser.add_argument('--no-shadow', action='store_true')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args(argv)
    if not args.input.is_dir():
        parser.error('Input directory does not exist')
    if args.input.resolve() == args.output.resolve():
        parser.error('Input and output must be different directories; originals are preserved')
    if not 1 <= args.border <= 100 or args.max_size < 32 or not 0 <= args.threshold <= 254:
        parser.error('Use border 1..100, max-size >=32 and threshold 0..254')
    sources = sorted(p for p in args.input.glob(args.pattern) if p.is_file() and p.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp'})
    if not sources:
        parser.error('No matching images')
    outputs = [args.output / (p.stem.removeprefix('raw_') + '.png') for p in sources]
    if len(set(p.name.casefold() for p in outputs)) != len(outputs):
        parser.error('Duplicate output names; separate same-stem input images')
    if not args.overwrite and any(p.exists() for p in outputs):
        parser.error('Output exists; choose another directory or pass --overwrite')
    args.output.mkdir(parents=True, exist_ok=True)
    report = []
    for source, destination in zip(sources, outputs):
        preserve = any(x in source.stem.lower() for x in ['wave', 'ocean', 'surf', '海浪', '浪花'])
        holes = ('preserve' if preserve else 'remove') if args.holes == 'auto' else args.holes
        # Per-name seed is stable when another image is added to the batch.
        seed = (args.seed + int.from_bytes(hashlib.sha256(source.stem.encode()).digest()[:4], 'big')) % 2**32
        try:
            with Image.open(source) as image:
                result = cutout_image(image, border=args.border, seed=seed, max_size=args.max_size,
                                      holes=holes, threshold=args.threshold, shadow=not args.no_shadow)
            result.save(destination, optimize=True)
            report.append({'input': source.name, 'output': destination.name, 'size': result.size, 'holes': holes})
        except (OSError, ValueError) as exc:
            print(f'{source.name}: {exc}', file=sys.stderr)
            return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
