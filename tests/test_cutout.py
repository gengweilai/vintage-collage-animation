"""Behavioral checks use synthetic pixels, not lesson artwork or private source files."""
import contextlib
import io
import importlib.util
from pathlib import Path
import tempfile
import unittest
from PIL import Image, ImageDraw
import numpy as np

spec = importlib.util.spec_from_file_location('cutout', Path(__file__).resolve().parents[1] / 'scripts/cutout_white_border.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CutoutTests(unittest.TestCase):
    def subject(self):
        im = Image.new('RGB', (200, 160), 'white')
        ImageDraw.Draw(im).rectangle((60, 30, 140, 130), fill=(90, 65, 40))
        return im

    def test_background_border_subject_and_repeatability(self):
        first = module.cutout_image(self.subject(), border=12, seed=7, max_size=200)
        second = module.cutout_image(self.subject(), border=12, seed=7, max_size=200)
        self.assertEqual(first.tobytes(), second.tobytes())
        self.assertEqual(first.mode, 'RGBA')
        self.assertEqual(first.getpixel((0, 0))[3], 0)
        self.assertEqual(first.getpixel((first.width - 1, first.height - 1))[3], 0)
        self.assertEqual(first.getpixel((first.width // 2, first.height // 2)), (90, 65, 40, 255))
        self.assertTrue(any(r > 245 and g > 230 and b > 210 and a == 255 for r, g, b, a in np.asarray(first).reshape(-1, 4)))

    def test_preserve_internal_white_foam(self):
        im = self.subject()
        ImageDraw.Draw(im).rectangle((85, 60, 115, 100), fill='white')
        keep = module.cutout_image(im, holes='preserve', shadow=False)
        remove = module.cutout_image(im, holes='remove', shadow=False)
        self.assertEqual(keep.getpixel((keep.width // 2, keep.height // 2))[3], 255)
        self.assertLess(remove.getpixel((remove.width // 2, remove.height // 2))[3], 255)

    def test_rejects_empty_and_nonwhite_photograph(self):
        for im in [Image.new('RGB', (100, 100), 'white'), Image.new('RGB', (100, 100), 'navy')]:
            with self.assertRaises(ValueError):
                module.cutout_image(im)

    def test_cli_does_not_overwrite_original_or_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'raw'
            source.mkdir()
            self.subject().save(source / 'raw_el_subject.png')
            original = (source / 'raw_el_subject.png').read_bytes()
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(module.main(['--input', str(source), '--output', str(root / 'png')]), 0)
            self.assertEqual((source / 'raw_el_subject.png').read_bytes(), original)
            self.assertTrue((root / 'png/el_subject.png').exists())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                module.main(['--input', str(source), '--output', str(root / 'png')])


if __name__ == '__main__':
    unittest.main()
