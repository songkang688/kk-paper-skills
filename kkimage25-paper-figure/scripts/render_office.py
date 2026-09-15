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

def render(path:Path,out_dir:Path,long_edge:int=3840):
    if path.suffix.lower() not in {'.pptx','.vsdx'}:raise ValueError('仅支持 .pptx/.vsdx')
    lo=shutil.which('libreoffice') or shutil.which('soffice');pp=shutil.which('pdftoppm');info=shutil.which('pdfinfo')
    if not lo or not pp or not info:raise RuntimeError('当前环境缺 LibreOffice/Poppler，未执行渲染；请使用实际可用原生应用路线')
    out_dir.mkdir(parents=True,exist_ok=True)
    pdf=out_dir/(path.stem+'.pdf');png=out_dir/'render.png'
    if pdf.exists() or png.exists():raise FileExistsError('渲染目录已有结果，请归档或用新目录避免读取旧结果')
    with tempfile.TemporaryDirectory(prefix='kk25-lo-') as td:
        cmd=[lo,'-env:UserInstallation='+Path(td).as_uri(),'--headless','--convert-to','pdf','--outdir',str(out_dir.resolve()),str(path.resolve())]
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
        if result.returncode!=0 or not pdf.exists():raise RuntimeError('Office 转 PDF 失败: '+result.stdout+result.stderr)
    pinfo=subprocess.run([info,str(pdf)],capture_output=True,text=True,check=True,timeout=20)
    match=re.search(r'^Pages:\s*(\d+)',pinfo.stdout,re.M)
    if not match or int(match.group(1))!=1:raise RuntimeError('单图渲染必须恰好一页；多页请逐页检查')
    subprocess.run([pp,'-singlefile','-png','-scale-to',str(long_edge),str(pdf),str(out_dir/'render')],check=True,capture_output=True,timeout=60)
    obj={'input':str(path.resolve()),'input_sha256':sha256(path),'status':'tested_third_party','engine':'LibreOffice + Poppler',
         'path':str(png.resolve()),'sha256':sha256(png),'pages':1,'native_microsoft_office_tested':False,
         'stdout':result.stdout.strip()}
    save_json(out_dir/'render_record.json',obj);return obj

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--file',required=True,type=Path);ap.add_argument('--out-dir',required=True,type=Path)
    ap.add_argument('--long-edge',type=int,default=3840);a=ap.parse_args()
    try:r=render(a.file,a.out_dir,a.long_edge)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:ap.exit(2,str(exc)+'\n')
    import json
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
