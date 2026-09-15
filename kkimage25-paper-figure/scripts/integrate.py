#!/usr/bin/env python3
"""复制技能并幂等追加已有路由；默认仅预览，apply 前备份，禁止静默覆盖。"""
from __future__ import annotations
import argparse
import json
import shutil
from datetime import datetime,timezone
from pathlib import Path
from common import sha256
BEGIN='<!-- BEGIN KKIMAGE25_PAPER_FIGURE -->'
END='<!-- END KKIMAGE25_PAPER_FIGURE -->'
NAME='kkimage25-paper-figure'


def fingerprint(root):
    return {str(p.relative_to(root)):sha256(p) for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}


def integrate(skills_root:Path,apply=False,replace=False,source:Path|None=None):
    source=(source or Path(__file__).resolve().parents[1]).resolve();skills_root=skills_root.resolve()
    if source in skills_root.parents:raise ValueError('skills-root 不可位于技能自身内部')
    target=skills_root/NAME;router=skills_root/'kk-paper-router/SKILL.md'
    content=(source/'integration/ROUTER_PATCH.md').read_text(encoding='utf-8')
    patch=content[content.index(BEGIN):content.index(END)+len(END)]
    copy_needed=True
    if target==source:copy_needed=False
    elif target.exists():
        copy_needed=fingerprint(target)!=fingerprint(source)
        if copy_needed and not replace:raise FileExistsError('已有不同版本技能；显式 --replace 才备份替换')
    old=router.read_text(encoding='utf-8') if router.exists() else None
    changed=False;new=old
    if old is not None:
        if (BEGIN in old)!=(END in old):raise ValueError('路由标记不完整，拒绝自动修改')
        if BEGIN in old:
            lo=old.index(BEGIN);hi=old.index(END)+len(END);new=old[:lo]+patch+old[hi:]
        else:new=old.rstrip()+'\n\n'+patch+'\n'
        changed=new!=old
    plan={'mode':'apply' if apply else 'dry-run','source':str(source),'target':str(target),'copy_needed':copy_needed,
          'router_found':old is not None,'router_patch_needed':changed,'backups':[],
          'note':'无真实主路由时只安装独立技能；复制不等于全部客户端已启用'}
    if not apply:return plan
    skills_root.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    if copy_needed:
        if target.exists():
            bk=target.with_name(target.name+'.backup-'+stamp);shutil.move(str(target),str(bk));plan['backups'].append(str(bk))
        shutil.copytree(source,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    if changed:
        bk=router.with_name('SKILL.md.backup-'+stamp);shutil.copy2(router,bk);plan['backups'].append(str(bk))
        router.write_text(new,encoding='utf-8')
    return plan


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--skills-root',required=True,type=Path)
    ap.add_argument('--apply',action='store_true');ap.add_argument('--replace',action='store_true');a=ap.parse_args()
    try:r=integrate(a.skills_root,a.apply,a.replace)
    except (OSError,ValueError) as exc:ap.exit(2,str(exc)+'\n')
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
