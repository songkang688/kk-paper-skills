#!/usr/bin/env python3
"""Office OPC 终检：VSDX 标准部件/关系必须齐全，PPTX 必须经过兼容性重写。"""
from __future__ import annotations
import argparse
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from lxml import etree as ET

CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'
CP = 'http://schemas.openxmlformats.org/package/2006/metadata/core-properties'
EP = 'http://schemas.openxmlformats.org/officeDocument/2006/extended-properties'
CUST = 'http://schemas.openxmlformats.org/officeDocument/2006/custom-properties'
VT = 'http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes'
DC = 'http://purl.org/dc/elements/1.1/'
DCTERMS = 'http://purl.org/dc/terms/'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
VNS = 'http://schemas.microsoft.com/office/visio/2012/main'
VR = 'http://schemas.microsoft.com/visio/2010/relationships/'
REL_OFFICE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument'
REL_CORE = 'http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties'
REL_APP = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties'
REL_CUSTOM = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties'
REL_WINDOWS = VR + 'windows'
REL_PAGES = VR + 'pages'
REL_PAGE = VR + 'page'
REL_DOCUMENT = VR + 'document'

MIME_RELS = 'application/vnd.openxmlformats-package.relationships+xml'
MIME_XML = 'application/xml'
MIME_CORE = 'application/vnd.openxmlformats-package.core-properties+xml'
MIME_APP = 'application/vnd.openxmlformats-officedocument.extended-properties+xml'
MIME_CUSTOM = 'application/vnd.openxmlformats-officedocument.custom-properties+xml'
MIME_WINDOWS = 'application/vnd.ms-visio.windows+xml'
MIME_DOC = 'application/vnd.ms-visio.drawing.main+xml'
MIME_PAGES = 'application/vnd.ms-visio.pages+xml'
MIME_PAGE = 'application/vnd.ms-visio.page+xml'

REWRITE_MARK = 'KK25CompatibilityRewrite'
PARSER = ET.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)


def xml_bytes(root) -> bytes:
    return ET.tostring(root, encoding='UTF-8', xml_declaration=True, standalone=True)


def el(tag: str, parent=None, ns: str | None = None, text=None, **attrs):
    node = ET.Element(f'{{{ns}}}{tag}' if ns else tag, **{k: str(v) for k, v in attrs.items()})
    if text is not None:
        node.text = str(text)
    if parent is not None:
        parent.append(node)
    return node


def read_zip(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as z:
        if z.testzip():
            raise ValueError(f'{path.name}: ZIP CRC 失败')
        return {n: z.read(n) for n in z.namelist() if not n.endswith('/')}


def write_zip(path: Path, parts: dict[str, bytes]) -> None:
    order = ['[Content_Types].xml', '_rels/.rels']
    names = order + sorted(n for n in parts if n not in order)
    tmp = path.with_suffix(path.suffix + '.rewriting')
    with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.writestr(n, parts[n])
    tmp.replace(path)


def parse_xml(data: bytes):
    return ET.fromstring(data, PARSER)


def parse_types(data: bytes) -> tuple[dict[str, str], dict[str, str]]:
    root = parse_xml(data)
    defaults = {n.get('Extension'): n.get('ContentType') for n in root.findall(f'{{{CT}}}Default')}
    overrides = {n.get('PartName'): n.get('ContentType') for n in root.findall(f'{{{CT}}}Override')}
    return defaults, overrides


def parse_rels(data: bytes) -> list[dict[str, str]]:
    root = parse_xml(data)
    return [{'Id': n.get('Id'), 'Type': n.get('Type'), 'Target': n.get('Target')}
            for n in root.findall(f'{{{PKG}}}Relationship')]


def build_types(defaults: dict[str, str], overrides: dict[str, str]) -> bytes:
    root = el('Types', ns=CT)
    root.set('xmlns', CT)
    for ext, mime in sorted(defaults.items()):
        el('Default', root, ns=CT, Extension=ext, ContentType=mime)
    for part, mime in sorted(overrides.items()):
        el('Override', root, ns=CT, PartName=part, ContentType=mime)
    return xml_bytes(root)


def build_rels(items: list[tuple[str, str, str]]) -> bytes:
    root = el('Relationships', ns=PKG)
    root.set('xmlns', PKG)
    for rid, typ, target in items:
        el('Relationship', root, ns=PKG, Id=rid, Type=typ, Target=target)
    return xml_bytes(root)


def next_rid(existing: list[dict[str, str]]) -> str:
    used = set()
    for r in existing:
        m = (r.get('Id') or '')
        if m.startswith('rId') and m[3:].isdigit():
            used.add(int(m[3:]))
    i = 1
    while i in used:
        i += 1
    return f'rId{i}'


def ensure_rel(rels: list[dict[str, str]], typ: str, target: str) -> list[dict[str, str]]:
    for r in rels:
        if r.get('Type') == typ and r.get('Target') == target:
            return rels
    out = list(rels)
    out.append({'Id': next_rid(out), 'Type': typ, 'Target': target})
    return out


def rels_bytes(rels: list[dict[str, str]]) -> bytes:
    return build_rels([(r['Id'], r['Type'], r['Target']) for r in rels])


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def build_app_xml(application: str, titles: list[str], heading: str = 'Pages') -> bytes:
    nsmap = {None: EP, 'vt': VT}
    root = ET.Element(f'{{{EP}}}Properties', nsmap=nsmap)
    el('Application', root, ns=EP, text=application)
    el('DocSecurity', root, ns=EP, text='0')
    el('ScaleCrop', root, ns=EP, text='false')
    pairs = el('HeadingPairs', root, ns=EP)
    vec = el('vector', pairs, ns=VT, size='2', baseType='variant')
    v1 = el('variant', vec, ns=VT)
    el('lpstr', v1, ns=VT, text=heading)
    v2 = el('variant', vec, ns=VT)
    el('i4', v2, ns=VT, text=str(len(titles)))
    tops = el('TitlesOfParts', root, ns=EP)
    tvec = el('vector', tops, ns=VT, size=str(len(titles)), baseType='lpstr')
    for title in titles:
        el('lpstr', tvec, ns=VT, text=title)
    if application.startswith('Microsoft PowerPoint'):
        el('Slides', root, ns=EP, text=str(len(titles)))
        el('Notes', root, ns=EP, text='0')
        el('HiddenSlides', root, ns=EP, text='0')
        el('PresentationFormat', root, ns=EP, text='Widescreen')
    el('Company', root, ns=EP, text='')
    el('LinksUpToDate', root, ns=EP, text='false')
    el('SharedDoc', root, ns=EP, text='false')
    el('HyperlinksChanged', root, ns=EP, text='false')
    el('AppVersion', root, ns=EP, text='16.0000')
    return xml_bytes(root)


def build_custom_xml(mark_value: str = 'done') -> bytes:
    nsmap = {None: CUST, 'vt': VT}
    root = ET.Element(f'{{{CUST}}}Properties', nsmap=nsmap)
    prop = el('property', root, ns=CUST, fmtid='{D5CDD505-2E9C-101B-9397-08002B2CF9AE}',
              pid='2', name=REWRITE_MARK)
    el('lpwstr', prop, ns=VT, text=mark_value)
    return xml_bytes(root)


def build_windows_xml(page_sizes: list[tuple[float, float]]) -> bytes:
    if not page_sizes:
        page_sizes = [(11.0, 8.5)]
    root = ET.Element(f'{{{VNS}}}Windows', nsmap={None: VNS})
    root.set('ClientWidth', '1600')
    root.set('ClientHeight', '900')
    for i, (width_in, height_in) in enumerate(page_sizes):
        el('Window', root, ns=VNS, ID=str(i), WindowType='Drawing', WindowState='1073741824',
           WindowLeft='0', WindowTop='0', WindowWidth='1600', WindowHeight='900',
           ContainerType='Page', Container=str(i), Page=str(i), Document='0',
           ReadOnly='0', ShowRulers='1', ShowGrid='1', ShowPageBreaks='0',
           ShowGuides='1', ShowConnectionPoints='1',
           ViewScale='1', ViewCenterX=f'{width_in/2:.4f}', ViewCenterY=f'{height_in/2:.4f}')
    return xml_bytes(root)


def slide_names(parts: dict[str, bytes]) -> list[str]:
    import re
    return sorted(n for n in parts if re.fullmatch(r'ppt/slides/slide\d+\.xml', n))


def visio_page_names(parts: dict[str, bytes]) -> list[str]:
    import re
    return sorted(n for n in parts if re.fullmatch(r'visio/pages/page\d+\.xml', n))


def finalize_pptx(path: Path, titles: list[str] | None = None) -> dict:
    parts = read_zip(path)
    slides = slide_names(parts)
    if not slides:
        raise ValueError(f'{path.name}: 缺少幻灯片，无法做兼容性重写')
    if titles is None:
        titles = [f'Slide {i+1}' for i in range(len(slides))]
    if len(titles) != len(slides):
        raise ValueError(f'{path.name}: 标题数 {len(titles)} 与页数 {len(slides)} 不一致')

    defaults, overrides = parse_types(parts['[Content_Types].xml'])
    defaults.setdefault('rels', MIME_RELS)
    defaults.setdefault('xml', MIME_XML)
    overrides['/docProps/core.xml'] = MIME_CORE
    overrides['/docProps/app.xml'] = MIME_APP
    overrides['/docProps/custom.xml'] = MIME_CUSTOM
    if 'docProps/core.xml' not in parts:
        raise ValueError(f'{path.name}: 缺少 docProps/core.xml，拒绝重写残包')

    root_rels = parse_rels(parts['_rels/.rels'])
    root_rels = ensure_rel(root_rels, REL_OFFICE, 'ppt/presentation.xml')
    root_rels = ensure_rel(root_rels, REL_CORE, 'docProps/core.xml')
    root_rels = ensure_rel(root_rels, REL_APP, 'docProps/app.xml')
    root_rels = ensure_rel(root_rels, REL_CUSTOM, 'docProps/custom.xml')

    parts['docProps/app.xml'] = build_app_xml('Microsoft PowerPoint', titles, 'Slides')
    parts['docProps/custom.xml'] = build_custom_xml(f'done {utc_now()} {len(slides)}slides')
    parts['_rels/.rels'] = rels_bytes(root_rels)
    parts['[Content_Types].xml'] = build_types(defaults, overrides)
    write_zip(path, parts)
    return {'rewritten': True, 'pages': len(slides), 'mark': REWRITE_MARK}


def finalize_vsdx(path: Path, titles: list[str] | None = None,
                  page_sizes: list[tuple[float, float]] | None = None) -> dict:
    parts = read_zip(path)
    pages = visio_page_names(parts)
    if not pages:
        raise ValueError(f'{path.name}: 缺少 visio/pages/pageN.xml')
    if titles is None:
        titles = [f'Page-{i+1}' for i in range(len(pages))]
    if len(titles) != len(pages):
        raise ValueError(f'{path.name}: 画布标题数与页数不一致')
    if page_sizes is None:
        page_sizes = [(11.0, 8.5)] * len(pages)

    defaults, overrides = parse_types(parts['[Content_Types].xml'])
    defaults.setdefault('rels', MIME_RELS)
    defaults.setdefault('xml', MIME_XML)
    defaults.setdefault('png', 'image/png')
    overrides['/visio/document.xml'] = MIME_DOC
    overrides['/visio/pages/pages.xml'] = MIME_PAGES
    overrides['/visio/windows.xml'] = MIME_WINDOWS
    overrides['/docProps/core.xml'] = MIME_CORE
    overrides['/docProps/app.xml'] = MIME_APP
    overrides['/docProps/custom.xml'] = MIME_CUSTOM
    for i, _ in enumerate(pages, start=1):
        overrides[f'/visio/pages/page{i}.xml'] = MIME_PAGE

    if 'docProps/core.xml' not in parts:
        raise ValueError(f'{path.name}: 缺少 docProps/core.xml')
    if 'visio/document.xml' not in parts or 'visio/pages/pages.xml' not in parts:
        raise ValueError(f'{path.name}: 不是原生 VSDX 主文档')

    root_rels = parse_rels(parts.get('_rels/.rels', build_rels([])))
    root_rels = ensure_rel(root_rels, REL_DOCUMENT, 'visio/document.xml')
    root_rels = ensure_rel(root_rels, REL_CORE, 'docProps/core.xml')
    root_rels = ensure_rel(root_rels, REL_APP, 'docProps/app.xml')
    root_rels = ensure_rel(root_rels, REL_CUSTOM, 'docProps/custom.xml')

    doc_rels = parse_rels(parts.get('visio/_rels/document.xml.rels', build_rels([])))
    doc_rels = ensure_rel(doc_rels, REL_PAGES, 'pages/pages.xml')
    doc_rels = ensure_rel(doc_rels, REL_WINDOWS, 'windows.xml')

    parts['visio/windows.xml'] = build_windows_xml(page_sizes)
    parts['docProps/app.xml'] = build_app_xml('Microsoft Visio', titles, 'Pages')
    parts['docProps/custom.xml'] = build_custom_xml(f'done {utc_now()} {len(pages)}pages')
    parts['_rels/.rels'] = rels_bytes(root_rels)
    parts['visio/_rels/document.xml.rels'] = rels_bytes(doc_rels)
    parts['[Content_Types].xml'] = build_types(defaults, overrides)
    write_zip(path, parts)
    return {'rewritten': True, 'pages': len(pages), 'mark': REWRITE_MARK}


def _has_rel(rels: list[dict[str, str]], typ: str, target_suffix: str) -> bool:
    return any(r.get('Type') == typ and str(r.get('Target', '')).endswith(target_suffix) for r in rels)


def _has_rewrite_mark(parts: dict[str, bytes]) -> bool:
    raw = parts.get('docProps/custom.xml', b'')
    return REWRITE_MARK.encode('utf-8') in raw and b'done' in raw


def inspect_pptx(path: Path, expect_pages: int | None = None) -> dict:
    errors: list[str] = []
    stats: dict = {}
    try:
        parts = read_zip(path)
        names = set(parts)
        for n in names:
            if n.endswith(('.xml', '.rels')):
                parse_xml(parts[n])
        slides = slide_names(parts)
        stats['pages'] = len(slides)
        if expect_pages is not None and len(slides) != expect_pages:
            errors.append(f'PPTX 页数应为 {expect_pages}，实际 {len(slides)}')
        if not slides:
            errors.append('PPTX 没有幻灯片')
        required = {'[Content_Types].xml', '_rels/.rels', 'ppt/presentation.xml',
                    'docProps/core.xml', 'docProps/app.xml', 'docProps/custom.xml'}
        missing = sorted(required - names)
        if missing:
            errors.append('PPTX 缺少标准部件: ' + ', '.join(missing))
        defaults, overrides = parse_types(parts['[Content_Types].xml'])
        for part, mime in [('/docProps/core.xml', MIME_CORE), ('/docProps/app.xml', MIME_APP),
                           ('/docProps/custom.xml', MIME_CUSTOM)]:
            if overrides.get(part) != mime:
                errors.append(f'PPTX Content_Types 缺少或错误: {part}')
        root_rels = parse_rels(parts['_rels/.rels'])
        if not _has_rel(root_rels, REL_OFFICE, 'ppt/presentation.xml'):
            errors.append('PPTX 根关系缺少 officeDocument → presentation.xml')
        if not _has_rel(root_rels, REL_CORE, 'docProps/core.xml'):
            errors.append('PPTX 根关系缺少 core-properties')
        if not _has_rel(root_rels, REL_APP, 'docProps/app.xml'):
            errors.append('PPTX 根关系缺少 extended-properties（app.xml）')
        if not _has_rel(root_rels, REL_CUSTOM, 'docProps/custom.xml'):
            errors.append('PPTX 根关系缺少 custom-properties')
        if not _has_rewrite_mark(parts):
            errors.append('PPTX 未经过最终兼容性重写（缺少 KK25CompatibilityRewrite）')
        app = parts.get('docProps/app.xml', b'')
        if b'Microsoft PowerPoint' not in app:
            errors.append('PPTX app.xml 未声明 Microsoft PowerPoint')
        if expect_pages is not None and f'<Slides>{expect_pages}</Slides>'.encode() not in app \
                and f'<vt:i4>{expect_pages}</vt:i4>'.encode() not in app:
            errors.append('PPTX app.xml 页数与实际幻灯片不一致')
        stats['rewritten'] = _has_rewrite_mark(parts)
    except (OSError, zipfile.BadZipFile, KeyError, ValueError, ET.XMLSyntaxError) as exc:
        errors.append(str(exc))
    return {'errors': errors, 'stats': stats, 'ok': not errors}


def inspect_vsdx(path: Path, expect_pages: int | None = None) -> dict:
    errors: list[str] = []
    stats: dict = {}
    try:
        parts = read_zip(path)
        names = set(parts)
        for n in names:
            if n.endswith(('.xml', '.rels')):
                parse_xml(parts[n])
        pages = visio_page_names(parts)
        stats['pages'] = len(pages)
        if expect_pages is not None and len(pages) != expect_pages:
            errors.append(f'VSDX 画布数应为 {expect_pages}，实际 {len(pages)}')
        required = {
            '[Content_Types].xml', '_rels/.rels',
            'visio/document.xml', 'visio/pages/pages.xml',
            'visio/_rels/document.xml.rels',
            'visio/windows.xml',
            'visio/pages/_rels/pages.xml.rels',
            'docProps/core.xml', 'docProps/app.xml', 'docProps/custom.xml',
        }
        missing = sorted(required - names)
        if missing:
            errors.append('VSDX 缺少标准部件: ' + ', '.join(missing))
        for i in range(1, (expect_pages or len(pages) or 1) + 1):
            if f'visio/pages/page{i}.xml' not in names:
                errors.append(f'VSDX 缺少 visio/pages/page{i}.xml')
        defaults, overrides = parse_types(parts['[Content_Types].xml'])
        for part, mime in [
            ('/visio/document.xml', MIME_DOC),
            ('/visio/pages/pages.xml', MIME_PAGES),
            ('/visio/windows.xml', MIME_WINDOWS),
            ('/docProps/core.xml', MIME_CORE),
            ('/docProps/app.xml', MIME_APP),
            ('/docProps/custom.xml', MIME_CUSTOM),
        ]:
            if overrides.get(part) != mime:
                errors.append(f'VSDX Content_Types 缺少或错误: {part}')
        for i in range(1, len(pages) + 1):
            if overrides.get(f'/visio/pages/page{i}.xml') != MIME_PAGE:
                errors.append(f'VSDX Content_Types 缺少 page{i}.xml')
        root_rels = parse_rels(parts['_rels/.rels'])
        if not _has_rel(root_rels, REL_DOCUMENT, 'visio/document.xml'):
            errors.append('VSDX 根关系缺少 document')
        if not _has_rel(root_rels, REL_CORE, 'docProps/core.xml'):
            errors.append('VSDX 根关系缺少 core-properties')
        if not _has_rel(root_rels, REL_APP, 'docProps/app.xml'):
            errors.append('VSDX 根关系缺少 extended-properties（app.xml / 文档属性）')
        if not _has_rel(root_rels, REL_CUSTOM, 'docProps/custom.xml'):
            errors.append('VSDX 根关系缺少 custom-properties')
        doc_rels = parse_rels(parts['visio/_rels/document.xml.rels'])
        if not _has_rel(doc_rels, REL_PAGES, 'pages/pages.xml'):
            errors.append('VSDX document 关系缺少 pages')
        if not _has_rel(doc_rels, REL_WINDOWS, 'windows.xml'):
            errors.append('VSDX document 关系缺少 windows（窗口部件）')
        page_rels = parse_rels(parts['visio/pages/_rels/pages.xml.rels'])
        for i in range(1, len(pages) + 1):
            if not any(r.get('Type') == REL_PAGE and r.get('Target') == f'page{i}.xml' for r in page_rels):
                errors.append(f'VSDX pages 关系缺少 page{i}.xml')
        win = parse_xml(parts['visio/windows.xml'])
        windows = win.findall(f'{{{VNS}}}Window')
        stats['windows'] = len(windows)
        if len(windows) < 1:
            errors.append('VSDX windows.xml 没有 Window')
        if expect_pages is not None and len(windows) != expect_pages:
            errors.append(f'VSDX 窗口部件数应为 {expect_pages}，实际 {len(windows)}')
        listed = parse_xml(parts['visio/pages/pages.xml']).findall(f'{{{VNS}}}Page')
        if len(listed) != len(pages):
            errors.append(f'VSDX pages.xml 登记 {len(listed)} 页，包内 {len(pages)} 个 pageN.xml')
        if not _has_rewrite_mark(parts):
            errors.append('VSDX 未经过最终兼容性重写（缺少 KK25CompatibilityRewrite）')
        app = parts.get('docProps/app.xml', b'')
        if b'Microsoft Visio' not in app:
            errors.append('VSDX app.xml 未声明 Microsoft Visio')
        stats['rewritten'] = _has_rewrite_mark(parts)
    except (OSError, zipfile.BadZipFile, KeyError, ValueError, ET.XMLSyntaxError) as exc:
        errors.append(str(exc))
    return {'errors': errors, 'stats': stats, 'ok': not errors}


def inspect_path(path: Path, expect_pages: int | None = None) -> dict:
    path = path.resolve()
    if path.suffix.lower() == '.pptx':
        return inspect_pptx(path, expect_pages)
    if path.suffix.lower() == '.vsdx':
        return inspect_vsdx(path, expect_pages)
    return {'errors': [f'不支持的后缀: {path.suffix}'], 'stats': {}, 'ok': False}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('files', nargs='+', type=Path)
    ap.add_argument('--expect-pages', type=int)
    ap.add_argument('--rewrite', action='store_true', help='先做兼容性重写再终检')
    a = ap.parse_args()
    import json
    reports = []
    failed = False
    for f in a.files:
        if a.rewrite:
            suf = f.suffix.lower()
            if suf == '.pptx':
                finalize_pptx(f)
            elif suf == '.vsdx':
                finalize_vsdx(f)
            else:
                raise SystemExit(f'不支持重写: {f}')
        r = inspect_path(f, a.expect_pages)
        r['file'] = str(f)
        reports.append(r)
        if not r['ok']:
            failed = True
    print(json.dumps(reports if len(reports) > 1 else reports[0], ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
