#!/usr/bin/env python3
"""同版图像的真实 SSIM/内容区域/局部差异检查；不代替科学语义审查。"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity
from skimage.measure import label, regionprops
from common import sha256, save_json


def compare(source:Path,render:Path,long_edge=1600,out_dir:Path|None=None):
    with Image.open(source) as im:a=im.convert('RGB')
    with Image.open(render) as im:b=im.convert('RGB')
    original=[list(a.size),list(b.size)]
    ratio_error=abs((a.width/a.height)/(b.width/b.height)-1)
    if ratio_error>.002:raise ValueError(f'宽高比不同 ({ratio_error:.2%})；禁止拉伸配准提高得分')
    scale=min(1,long_edge/max(a.size)) if long_edge else 1
    size=(round(a.width*scale),round(a.height*scale))
    a=a.resize(size,Image.Resampling.LANCZOS);b=b.resize(size,Image.Resampling.LANCZOS)
    aa=np.asarray(a,dtype=np.float32)/255;bb=np.asarray(b,dtype=np.float32)/255
    if min(size)<7:raise ValueError('图像尺寸过小，无法计算 SSIM')
    score,ssim_map=structural_similarity(aa,bb,data_range=1.0,channel_axis=2,full=True)
    mask=np.min(aa,axis=2)<.96
    content_score=float(ssim_map.mean(axis=2)[mask].mean()) if np.any(mask) else None
    diff=np.mean(np.abs(aa-bb),axis=2)
    regions=sorted(regionprops(label(diff>.14)),key=lambda r:r.area,reverse=True)
    worst=[]
    for r in regions[:12]:
        y1,x1,y2,x2=r.bbox
        worst.append({'bbox_px':[round(x1/scale),round(y1/scale),round((x2-x1)/scale),round((y2-y1)/scale)],'pixel_area_ratio':float(r.area/diff.size)})
    largest=worst[0]['pixel_area_ratio'] if worst else 0
    result={'source_sha256':sha256(source),'render_sha256':sha256(render),'original_sizes':original,
            'sample_size':list(size),'ssim':float(score),'content_ssim':content_score,
            'mean_abs_difference':float(diff.mean()),'strong_diff_ratio':float((diff>.14).mean()),
            'largest_diff_area_ratio':largest,'worst_regions':worst,
            'visual_metric_pass':bool(score>=.90 and largest<=.05),'semantic_verified':False,
            'note':'必须另查全部标签、公式、箭头和论文缩印可读性；不能只凭分数交付'}
    if out_dir:
        out_dir.mkdir(parents=True,exist_ok=True)
        overlay=(.5*aa+.5*bb)*255
        Image.fromarray(np.clip(overlay,0,255).astype('uint8')).save(out_dir/'overlay.png')
        heat=np.clip(diff*4,0,1);rgb=np.stack([np.ones_like(heat),1-heat,1-heat],axis=2)
        Image.fromarray((rgb*255).astype('uint8')).save(out_dir/'difference.png')
        save_json(out_dir/'metrics.json',result)
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source',type=Path);ap.add_argument('render',type=Path)
    ap.add_argument('--long-edge',type=int,default=1600);ap.add_argument('--out-dir',type=Path);a=ap.parse_args()
    try:r=compare(a.source,a.render,a.long_edge,a.out_dir)
    except (ValueError,OSError) as exc:ap.exit(2,str(exc)+'\n')
    import json
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r['visual_metric_pass'] else 1
if __name__=='__main__':raise SystemExit(main())
