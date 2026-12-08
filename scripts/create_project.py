#!/usr/bin/env python3
"""Assemble a local, offline lesson from a storyboard, cutouts and an existing GSAP file."""
from __future__ import annotations
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import shutil
from PIL import Image


def asset_names(config):
    for scene in config['scenes']:
        yield scene['background'], False
        for element in scene['elements']:
            yield element['src'], True
        for card in scene.get('cards', []):
            if card.get('texture'):
                yield card['texture'], False


def validate(config):
    if not isinstance(config.get('title'), str) or not config['title'].strip():
        raise ValueError('title is required')
    duration = config.get('duration', 15)
    if not isinstance(duration, (int, float)) or not 1 <= duration <= 600:
        raise ValueError('duration must be 1..600 seconds')
    config.setdefault('duration', duration)
    config.setdefault('fps', 12)
    config.setdefault('hold', .8)
    if not isinstance(config['fps'], (int, float)) or not 1 <= config['fps'] <= 60:
        raise ValueError('fps must be 1..60')
    if not 0 <= config['hold'] < duration:
        raise ValueError('hold must be shorter than duration')
    scenes = config.get('scenes', [])
    if len(scenes) != 4:
        raise ValueError('Exactly four scenes are required')
    previous = 0
    for scene in scenes:
        if abs(scene['start'] - previous) > 1e-6 or scene['end'] <= scene['start']:
            raise ValueError('Scenes must be contiguous and ordered from time zero')
        if not scene.get('caption') or not scene.get('background') or not scene.get('elements'):
            raise ValueError('Each scene needs a caption, background and photographic subject')
        previous = scene['end']
    if abs(previous - duration) > 1e-6:
        raise ValueError('Last scene must end at duration')
    if config['hold'] >= scenes[-1]['end'] - scenes[-1]['start']:
        raise ValueError('Final hold must fit inside the final scene')
    for name, _ in asset_names(config):
        if not isinstance(name, str) or '\\' in name or re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', name):
            raise ValueError('Only project-relative asset paths are supported')
        rel = PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or not name.startswith('assets/'):
            raise ValueError('Asset paths must begin assets/ and stay inside the project')
        if rel.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp'}:
            raise ValueError('Use photographic PNG/JPG/WebP assets, not SVG subject art')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--storyboard', type=Path, required=True)
    parser.add_argument('--assets', type=Path, required=True, help='Directory containing the referenced asset filenames')
    parser.add_argument('--gsap', type=Path, required=True, help='An existing, lawfully obtained local gsap.min.js')
    parser.add_argument('--output', type=Path, required=True, help='A new or empty lesson directory')
    args = parser.parse_args(argv)
    try:
        config = json.loads(args.storyboard.read_text(encoding='utf-8'))
        validate(config)
        if not args.gsap.is_file():
            raise ValueError('Local GSAP file is missing')
        if args.output.exists() and any(args.output.iterdir()):
            raise ValueError('Choose a new or empty output directory')
        assets = args.assets.resolve()
        prepared = {}
        for name, subject in asset_names(config):
            source = (assets / name.removeprefix('assets/')).resolve()
            if not source.is_relative_to(assets) or not source.is_file():
                raise ValueError(f'Missing or out-of-scope asset: {name}')
            with Image.open(source) as image:
                image.verify()
            if subject:
                with Image.open(source) as image:
                    if image.format != 'PNG' or 'A' not in image.getbands() or image.getchannel('A').getextrema()[0] == 255:
                        raise ValueError(f'Subject must be a transparent PNG: {name}')
            prepared[name] = source
        template = Path(__file__).resolve().parents[1] / 'templates/collage_stage_template.html'
        code = template.read_text(encoding='utf-8')
        begin, end = '/* COURSE_CONFIG_START */', '/* COURSE_CONFIG_END */'
        payload = json.dumps(config, ensure_ascii=False, indent=2).replace('</', '<\\/')
        code = code[:code.index(begin)+len(begin)] + '\nconst COURSE = ' + payload + ';\n' + code[code.index(end):]
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / 'lib').mkdir()
        shutil.copy2(args.gsap, args.output / 'lib/gsap.min.js')
        for name, source in prepared.items():
            destination = args.output / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        (args.output / 'index.html').write_text(code, encoding='utf-8')
        (args.output / 'storyboard.json').write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding='utf-8')
        print('Created index.html, storyboard.json, local GSAP and photographic assets.')
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    raise SystemExit(main())
