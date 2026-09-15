#!/usr/bin/env python3
"""等比准备 4K PNG，显式记录增强；不会推断原生生成分辨率。"""
from __future__ import annotations
import argparse
from pathlib import Path
from PIL import Image, PngImagePlugin
from common import sha256, save_json

def prepare(src: Path, dst: Path, record: Path, long_edge: int=3840, allow_resample: bool=False) -> dict:
    if long_edge < 3840 or long_edge > 16384: raise ValueError('长边应为 3840–16384 像素')
    if src.resolve()==dst.resolve(): raise ValueError('不允许覆盖源图；请输出到唯一交付路径')
    if dst.exists() or record.exists(): raise FileExistsError('目标文件/记录已存在；先归档旧版，禁止静默覆盖')
    with Image.open(src) as raw:
        original=raw.size
        im=raw.convert('RGBA' if raw.mode in ('RGBA','LA') or 'transparency' in raw.info else 'RGB')
    upscale=max(im.size)<long_edge
    if upscale and not allow_resample: raise ValueError('源图不足 4K；需要原生重生成，或显式 --allow-resample 记录增强交付')
    if upscale:
        factor=long_edge/max(im.size)
        im=im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS)
    dst.parent.mkdir(parents=True,exist_ok=True)
    provenance={'source_image':str(src.resolve()),'source_sha256':sha256(src),'source_size':list(original),
                'final_size':list(im.size),'upscaled':upscale,
                'method':'lanczos_equal_aspect_resample' if upscale else 'no_pixel_resampling',
                'native_generation_verified':False,
                'note':'尺寸来源与模型原生输出必须另外依据真实生成记录核实；本脚本不证明模型身份或新增细节'}
    meta=PngImagePlugin.PngInfo()
    meta.add_text('KKPixelProvenance', provenance['method'])
    im.save(dst,format='PNG',pnginfo=meta)
    provenance['final_sha256']=sha256(dst)
    save_json(record,provenance)
    return provenance

def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source',required=True,type=Path);ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--record',required=True,type=Path);ap.add_argument('--long-edge',type=int,default=3840)
    ap.add_argument('--allow-resample',action='store_true');a=ap.parse_args()
    try:
        obj=prepare(a.source,a.output,a.record,a.long_edge,a.allow_resample)
    except (ValueError,OSError) as exc: ap.exit(2,str(exc)+'\n')
    import json
    print(json.dumps(obj,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
