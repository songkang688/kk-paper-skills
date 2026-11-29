#!/usr/bin/env python3
"""回归：多图合成一份，且 PPTX/VSDX 必须通过包结构终检。"""
from __future__ import annotations
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from common import sha256  # noqa: E402
from office_package import inspect_pptx, inspect_vsdx, REWRITE_MARK  # noqa: E402
from rebuild_office import rebuild  # noqa: E402


def write_png(path: Path, size=(3840, 2160), color=(240, 244, 248)):
    from PIL import Image
    Image.new('RGB', size, color).save(path)


def write_manifest(path: Path, png: Path, figure_id: str, title: str, fill: str):
    obj = {
        'schema_version': '1.0',
        'figure_id': figure_id,
        'source_image': str(Path('..') / 'delivery' / png.name),
        'source_sha256': sha256(png),
        'canvas': {
            'width_px': 3840,
            'height_px': 2160,
            'long_edge_pt': 960,
            'background': '#FFFFFF',
        },
        'elements': [
            {
                'id': 'E01',
                'type': 'rounded_rect',
                'bucket': 'editable',
                'bbox_px': [400, 700, 1400, 600],
                'text': title,
                'style': {
                    'fill': fill,
                    'stroke': '#477593',
                    'font_size_px': 72,
                    'stroke_width_px': 4,
                },
                'z_order': 1,
            },
            {
                'id': 'E02',
                'type': 'text',
                'bucket': 'editable',
                'bbox_px': [400, 200, 3000, 200],
                'text': figure_id,
                'style': {'font_size_px': 64, 'bold': True, 'stroke': None},
                'z_order': 2,
            },
        ],
    }
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    return path


class OfficePackageTests(unittest.TestCase):
    def test_single_and_multi_pass_strict_inspect(self):
        with tempfile.TemporaryDirectory(prefix='kk25-office-') as td:
            root = Path(td)
            delivery = root / 'delivery'
            internal = root / 'internal'
            delivery.mkdir(); internal.mkdir()
            png1 = delivery / 'Figure01_Overall_Final_4K.png'
            png2 = delivery / 'Figure02_Module_Final_4K.png'
            write_png(png1, color=(191, 220, 231))
            write_png(png2, color=(245, 216, 191))
            m1 = write_manifest(internal / 'fig1.json', png1, 'Figure01_Overall', 'Encoder path', '#BFDCE7')
            m2 = write_manifest(internal / 'fig2.json', png2, 'Figure02_Module', 'Decoder path', '#F5D8BF')

            one = rebuild([m1], delivery, 'Figure01_Overall', overwrite=True)
            self.assertEqual(one['pages'], 1)
            pptx1 = delivery / 'Figure01_Overall_Final.pptx'
            vsdx1 = delivery / 'Figure01_Overall_Final.vsdx'
            r1 = inspect_pptx(pptx1, 1)
            v1 = inspect_vsdx(vsdx1, 1)
            self.assertTrue(r1['ok'], r1['errors'])
            self.assertTrue(v1['ok'], v1['errors'])
            self.assertTrue(r1['stats'].get('rewritten'))
            self.assertEqual(v1['stats'].get('windows'), 1)

            two = rebuild([m1, m2], delivery, 'FigureSet', overwrite=True)
            self.assertEqual(two['pages'], 2)
            pptx2 = delivery / 'FigureSet_Final.pptx'
            vsdx2 = delivery / 'FigureSet_Final.vsdx'
            r2 = inspect_pptx(pptx2, 2)
            v2 = inspect_vsdx(vsdx2, 2)
            self.assertTrue(r2['ok'], r2['errors'])
            self.assertTrue(v2['ok'], v2['errors'])
            self.assertEqual(r2['stats']['pages'], 2)
            self.assertEqual(v2['stats']['pages'], 2)
            self.assertEqual(v2['stats']['windows'], 2)
            self.assertTrue((internal / 'suite.json').exists())

            with zipfile.ZipFile(pptx2) as z:
                names = set(z.namelist())
                custom = z.read('docProps/custom.xml')
                rels = z.read('_rels/.rels').decode('utf-8')
            self.assertIn('ppt/slides/slide1.xml', names)
            self.assertIn('ppt/slides/slide2.xml', names)
            self.assertIn('docProps/app.xml', names)
            self.assertIn('docProps/custom.xml', names)
            self.assertIn(REWRITE_MARK.encode(), custom)
            self.assertIn('extended-properties', rels)
            self.assertIn('custom-properties', rels)

            with zipfile.ZipFile(vsdx2) as z:
                names = set(z.namelist())
                custom = z.read('docProps/custom.xml')
                root_rels = z.read('_rels/.rels').decode('utf-8')
                doc_rels = z.read('visio/_rels/document.xml.rels').decode('utf-8')
                pages_rels = z.read('visio/pages/_rels/pages.xml.rels').decode('utf-8')
                types = z.read('[Content_Types].xml').decode('utf-8')
            for part in (
                'visio/document.xml', 'visio/pages/pages.xml',
                'visio/pages/page1.xml', 'visio/pages/page2.xml',
                'visio/windows.xml', 'docProps/core.xml',
                'docProps/app.xml', 'docProps/custom.xml',
            ):
                self.assertIn(part, names)
            self.assertIn(REWRITE_MARK.encode(), custom)
            self.assertIn('extended-properties', root_rels)
            self.assertIn('custom-properties', root_rels)
            self.assertIn('windows', doc_rels)
            self.assertIn('page1.xml', pages_rels)
            self.assertIn('page2.xml', pages_rels)
            self.assertIn('visio/windows.xml', types)
            self.assertIn('docProps/app.xml', types)

            bad = inspect_pptx(pptx2, 1)
            self.assertFalse(bad['ok'])
            self.assertTrue(any('页数' in e for e in bad['errors']))

    def test_inspect_rejects_incomplete_vsdx(self):
        with tempfile.TemporaryDirectory(prefix='kk25-bad-') as td:
            path = Path(td) / 'broken.vsdx'
            with zipfile.ZipFile(path, 'w') as z:
                z.writestr('[Content_Types].xml',
                           '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>')
                z.writestr('_rels/.rels',
                           '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>')
            report = inspect_vsdx(path, 1)
            self.assertFalse(report['ok'])
            joined = '\n'.join(report['errors'])
            self.assertIn('缺少', joined)


if __name__ == '__main__':
    raise SystemExit(unittest.main())
