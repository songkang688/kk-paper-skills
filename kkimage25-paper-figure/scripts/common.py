#!/usr/bin/env python3
"""共享的路径、哈希与清单校验；不调用网络或执行用户代码。"""
from __future__ import annotations
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

SIDES = {'left', 'right', 'top', 'bottom', 'center'}
TYPES = {'rect', 'rounded_rect', 'ellipse', 'text', 'polygon', 'connector', 'raster'}
STYLE_KEYS = {'fill', 'stroke', 'stroke_width_px', 'font_family', 'font_size_px',
              'font_color', 'bold', 'italic', 'align', 'valign', 'opacity', 'dash',
              'arrow_start', 'arrow_end', 'corner_radius_px', 'margin_px'}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    obj = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj, dict):
        raise ValueError('JSON 根节点必须为对象')
    return obj


def save_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def safe_name(name: str) -> str:
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,99}', name):
        raise ValueError('名称仅允许英文/数字/下划线/连字符，长度 1–100')
    return name


def resolve_path(base: Path, raw: str) -> Path:
    p = Path(raw).expanduser()
    return p.resolve() if p.is_absolute() else (base / p).resolve()


def finite_numbers(values: Any, n: int | None = None) -> bool:
    return (isinstance(values, (list, tuple)) and (n is None or len(values) == n)
            and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                    and math.isfinite(v) for v in values))


def anchor(bbox: list[float], side: str) -> tuple[float, float]:
    x, y, w, h = bbox
    return {'left': (x, y+h/2), 'right': (x+w, y+h/2), 'top': (x+w/2, y),
            'bottom': (x+w/2, y+h), 'center': (x+w/2, y+h/2)}[side]


def validate_manifest(obj: dict, base: Path, check_source: bool = True) -> list[str]:
    from PIL import Image
    errors: list[str] = []
    try:
        canvas = obj['canvas']
        W, H = int(canvas['width_px']), int(canvas['height_px'])
        if W <= 0 or H <= 0 or max(W, H) > 40000:
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        return ['canvas.width_px/height_px 必须为合法正整数']
    if check_source:
        try:
            src = resolve_path(base, obj['source_image'])
            if sha256(src) != obj['source_sha256']:
                errors.append('源图 SHA256 不一致：请重新冻结并重建')
            with Image.open(src) as im:
                if im.size != (W, H):
                    errors.append('清单画布不等于源图真实像素尺寸')
        except (KeyError, OSError, TypeError) as exc:
            errors.append(f'源图缺失或无法读取: {exc}')
    elements = obj.get('elements', [])
    if not isinstance(elements, list) or not elements:
        return errors + ['elements 不能为空']
    ids: dict[str, dict] = {}
    for e in elements:
        if not isinstance(e, dict):
            errors.append('每个元素必须为对象'); continue
        eid = str(e.get('id', ''))
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', eid) or eid in ids:
            errors.append(f'元素 ID 非法/重复: {eid}')
        ids[eid] = e
        typ = e.get('type')
        if typ not in TYPES:
            errors.append(f'{eid}: 不支持的 type={typ}；请用基本图元显式分解')
        if e.get('bucket') not in {'editable', 'preserved', 'background'}:
            errors.append(f'{eid}: bucket 非法')
        unknown = set(e.get('style', {})) - STYLE_KEYS
        if unknown:
            errors.append(f'{eid}: 不支持样式 {sorted(unknown)}；不能静默丢弃')
        for key in ['fill', 'stroke', 'font_color']:
            color = e.get('style', {}).get(key)
            if color is not None and not re.fullmatch(r'#[0-9a-fA-F]{6}', str(color)):
                errors.append(f'{eid}: {key} 必须为 #RRGGBB 或 null')
        if typ == 'connector':
            pts = e.get('points_px', [])
            if not isinstance(pts, list) or len(pts) < 2 or not all(finite_numbers(p, 2) for p in pts):
                errors.append(f'{eid}: connector 至少两个合法 points_px')
            elif any(not (0 <= p[0] <= W and 0 <= p[1] <= H) for p in pts):
                errors.append(f'{eid}: connector 坐标越界')
        else:
            b = e.get('bbox_px')
            if not finite_numbers(b, 4) or b[2] <= 0 or b[3] <= 0:
                errors.append(f'{eid}: bbox_px 应为 [x,y,w,h] 且宽高>0'); continue
            if b[0] < -0.1 or b[1] < -0.1 or b[0]+b[2] > W+0.1 or b[1]+b[3] > H+0.1:
                errors.append(f'{eid}: bbox_px 越界')
        if e.get('runs') and ''.join(str(r.get('text', '')) for r in e['runs']) != e.get('text', ''):
            errors.append(f'{eid}: runs 合并后不等于 text')
        if typ == 'polygon':
            pts = e.get('points_px', [])
            if len(pts) < 3 or not all(finite_numbers(p, 2) for p in pts):
                errors.append(f'{eid}: polygon 至少三个坐标')
        if typ == 'raster':
            if e.get('bucket') != 'preserved' or not e.get('preserve_reason'):
                errors.append(f'{eid}: raster 必须说明 preserved 原因')
            b = e.get('bbox_px', [0, 0, 0, 0])
            if b[2]*b[3] > W*H*0.65:
                errors.append(f'{eid}: 大面积位图疑似整图嵌入，拒绝冒充可编辑结构')
            try:
                path = resolve_path(base, e['crop_path'])
                with Image.open(path) as im:
                    if abs((im.width/im.height)/(b[2]/b[3])-1) > .02:
                        errors.append(f'{eid}: 栅格图片与 bbox 宽高比差>2%')
            except (OSError, KeyError, ZeroDivisionError):
                errors.append(f'{eid}: 无法读取有效 crop_path')
        elif e.get('bucket') == 'preserved':
            errors.append(f'{eid}: preserved 必须为独立 raster 元素')
    for e in elements:
        if not isinstance(e, dict) or e.get('type') != 'connector':
            continue
        pts = e.get('points_px', [])
        for field, i in [('start', 0), ('end', -1)]:
            a = e.get(field)
            if a == 'free':
                continue
            if not isinstance(a, dict) or a.get('id') not in ids or a.get('side') not in SIDES:
                errors.append(f'{e.get("id")}: {field} 必须指定节点与连接边，或显式 free'); continue
            target = ids[a['id']]
            if target.get('type') == 'connector' or not finite_numbers(target.get('bbox_px'), 4):
                errors.append(f'{e["id"]}: 端点目标必须是有 bbox 的节点'); continue
            if pts and finite_numbers(pts[i], 2):
                ax, ay = anchor(target['bbox_px'], a['side'])
                if math.hypot(pts[i][0]-ax, pts[i][1]-ay) > max(2, min(W, H)*.005):
                    errors.append(f'{e["id"]}: {field} 坐标未连接到 {a["id"]}.{a["side"]}')
    return errors
