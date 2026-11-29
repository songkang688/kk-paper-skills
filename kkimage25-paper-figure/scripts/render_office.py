#!/usr/bin/env python3
"""以当前真实可用 LibreOffice/Poppler 渲染；不会声称测试过 Microsoft Office。"""
from __future__ import annotations
import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from common import sha256, save_json

def render(path:Path,out_dir:Path,long_edge:int=3840,expect_pages:int|None=None):
    if path.suffix.lower() not in {'.pptx','.vsdx'}:raise ValueError('仅支持 .pptx/.vsdx')
    lo=shutil.which('libreoffice') or shutil.which('soffice');pp=shutil.which('pdftoppm');info=shutil.which('pdfinfo')
    if not lo or not pp or not info:raise RuntimeError('当前环境缺 LibreOffice/Poppler，未执行渲染；请使用实际可用原生应用路线')
    out_dir.mkdir(parents=True,exist_ok=True)
    pdf=out_dir/(path.stem+'.pdf')
    if any(out_dir.glob('render*.png')) or pdf.exists():raise FileExistsError('渲染目录已有结果，请归档或用新目录避免读取旧结果')
    with tempfile.TemporaryDirectory(prefix='kk25-lo-') as td:
        cmd=[lo,'-env:UserInstallation='+Path(td).as_uri(),'--headless','--convert-to','pdf','--outdir',str(out_dir.resolve()),str(path.resolve())]
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        if result.returncode!=0 or not pdf.exists():raise RuntimeError('Office 转 PDF 失败: '+result.stdout+result.stderr)
    pinfo=subprocess.run([info,str(pdf)],capture_output=True,text=True,check=True,timeout=20)
    match=re.search(r'^Pages:\s*(\d+)',pinfo.stdout,re.M)
    if not match:raise RuntimeError('无法读取渲染页数')
    pages=int(match.group(1))
    if expect_pages is not None and pages!=expect_pages:
        raise RuntimeError(f'渲染页数应为 {expect_pages}，实际 {pages}')
    if pages<1:raise RuntimeError('渲染结果没有页面')
    if pages==1:
        subprocess.run([pp,'-singlefile','-png','-scale-to',str(long_edge),str(pdf),str(out_dir/'render')],check=True,capture_output=True,timeout=60)
        pngs=[out_dir/'render.png']
    else:
        subprocess.run([pp,'-png','-scale-to',str(long_edge),str(pdf),str(out_dir/'render')],check=True,capture_output=True,timeout=120)
        pngs=sorted(out_dir.glob('render-*.png'))
        if len(pngs)!=pages:raise RuntimeError(f'逐页 PNG 数量 {len(pngs)} 不等于 PDF 页数 {pages}')
    obj={'input':str(path.resolve()),'input_sha256':sha256(path),'status':'tested_third_party','engine':'LibreOffice + Poppler',
         'path':str(pngs[0].resolve()),'paths':[str(p.resolve()) for p in pngs],
         'sha256':sha256(pngs[0]),'page_sha256':[sha256(p) for p in pngs],
         'pages':pages,'native_microsoft_office_tested':False,
         'stdout':result.stdout.strip()}
    save_json(out_dir/'render_record.json',obj);return obj

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--file',required=True,type=Path);ap.add_argument('--out-dir',required=True,type=Path)
    ap.add_argument('--long-edge',type=int,default=3840);ap.add_argument('--expect-pages',type=int)
    a=ap.parse_args()
    try:r=render(a.file,a.out_dir,a.long_edge,a.expect_pages)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:ap.exit(2,str(exc)+'\n')
    import json
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
