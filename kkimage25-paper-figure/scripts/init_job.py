#!/usr/bin/env python3
"""创建内外分离工作目录；不覆盖已存在任务。"""
from __future__ import annotations
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from common import safe_name, load_json, save_json

def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--name', default='Figure01_Overall')
    ap.add_argument('--root', type=Path, required=True)
    a=ap.parse_args()
    name=safe_name(a.name)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    job=a.root.resolve()/f'{name}_{stamp}'
    for folder in ['internal','internal/assets','internal/renders','internal/history','delivery']:
        (job/folder).mkdir(parents=True, exist_ok=False)
    skill=Path(__file__).resolve().parents[1]
    for fn in ['brief.json','architecture_contract.json','qa_report.json']:
        obj=load_json(skill/'templates'/fn)
        if 'figure_id' in obj: obj['figure_id']=name
        if 'name' in obj: obj['name']=name
        save_json(job/'internal'/fn,obj)
    print(json.dumps({'job':str(job),'scope':'overall','delivery_files':[f'{name}_Final_4K.png',f'{name}_Final.pptx',f'{name}_Final.vsdx']},ensure_ascii=False,indent=2))
    return 0
if __name__ == '__main__': raise SystemExit(main())
