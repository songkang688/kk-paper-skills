#!/usr/bin/env python3
"""只打包通过验收的交付文件（N 张 PNG + 1 PPTX + 1 VSDX）；没有跳过 QA 的公开选项。"""
from __future__ import annotations
import argparse
import os
import tempfile
import zipfile
from pathlib import Path
from common import safe_name,save_json,sha256
from validate_delivery import validate


def archive_files(paths:list[Path],destination:Path):
    if destination.exists():raise FileExistsError('ZIP 已存在；请先归档旧版')
    with tempfile.NamedTemporaryFile(suffix='.zip',dir=destination.parent,delete=False) as tf:temp=Path(tf.name)
    try:
        with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for p in paths:z.write(p,p.name)
        with zipfile.ZipFile(temp) as z:
            if z.testzip() or set(z.namelist())!={p.name for p in paths}:raise RuntimeError('ZIP 内容或 CRC 校验失败')
        os.replace(temp,destination)
    finally:
        if temp.exists():temp.unlink()


def bundle(job:Path,name:str):
    name=safe_name(name);result=validate(job,name,True)
    save_json(job/'internal/delivery_validation.json',result)
    if not result['passed']:raise ValueError('验收未通过，拒绝生成完整最终包:\n'+'\n'.join(result['errors']))
    paths=[job/'delivery'/n for n in result['files']]
    output=job/f'{name}_Final_Package.zip';archive_files(paths,output)
    return {'zip':str(output),'sha256':sha256(output),'contains':[p.name for p in paths]}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--job',required=True,type=Path);ap.add_argument('--name',default='Figure01_Overall');a=ap.parse_args()
    try:r=bundle(a.job.resolve(),a.name)
    except (OSError,ValueError,RuntimeError) as exc:ap.exit(2,str(exc)+'\n')
    import json
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
