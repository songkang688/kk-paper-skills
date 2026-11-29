#!/usr/bin/env python3
"""验证交付：N 张 PNG + 1 个 N 页 PPTX + 1 个 N 画布 VSDX；强制 Office 包终检。"""
from __future__ import annotations
import argparse
import re
import zipfile
from pathlib import Path
from lxml import etree as ET
from PIL import Image
from common import load_json, sha256, safe_name, resolve_path, validate_manifest
from office_package import inspect_pptx, inspect_vsdx, read_zip, parse_xml, slide_names, visio_page_names

PNS='http://schemas.openxmlformats.org/presentationml/2006/main'
ANS='http://schemas.openxmlformats.org/drawingml/2006/main'
VNS='http://schemas.microsoft.com/office/visio/2012/main'


def normalized(s):return re.sub(r'\s+',' ',s).strip()


def suite_spec(job:Path,name:str):
    name=safe_name(name)
    suite_path=job/'internal/suite.json'
    if suite_path.exists():
        suite=load_json(suite_path)
        figures=suite.get('figures') or []
        if not figures:
            return None
        pngs=[]
        for fig in figures:
            raw=fig.get('png') or fig.get('source_image') or f"{fig.get('figure_id') or name}_Final_4K.png"
            pngs.append(Path(str(raw)).name if str(raw).endswith('.png') else f"{fig.get('figure_id') or name}_Final_4K.png")
        pptx=Path(str(suite.get('pptx') or f'{name}_Final.pptx')).name
        vsdx=Path(str(suite.get('vsdx') or f'{name}_Final.vsdx')).name
        return {'suite':suite,'pngs':pngs,'pptx':pptx,'vsdx':vsdx,'pages':len(figures),'figures':figures}
    return {'suite':None,'pngs':[f'{name}_Final_4K.png'],'pptx':f'{name}_Final.pptx','vsdx':f'{name}_Final.vsdx','pages':1,'figures':[]}


def page_stats_pptx(path:Path)->list[dict]:
    parts=read_zip(path)
    rows=[]
    for n in slide_names(parts):
        tree=parse_xml(parts[n])
        rows.append({
            'editable_shape_count':len(tree.findall('.//{'+PNS+'}sp')),
            'connector_count':len(tree.findall('.//{'+PNS+'}cxnSp')),
            'picture_count':len(tree.findall('.//{'+PNS+'}pic')),
            'text_count':len(tree.findall('.//{'+ANS+'}t')),
            'text':'\n'.join(t.text or '' for t in tree.findall('.//{'+ANS+'}t')),
        })
    return rows


def page_stats_vsdx(path:Path)->list[dict]:
    parts=read_zip(path)
    rows=[]
    listed=parse_xml(parts['visio/pages/pages.xml']).findall('{'+VNS+'}Page')
    for i,n in enumerate(visio_page_names(parts)):
        tree=parse_xml(parts[n])
        shapes=tree.findall('.//{'+VNS+'}Shape')
        texts=tree.findall('.//{'+VNS+'}Text')
        pics=[s for s in shapes if s.get('Type')=='Foreign']
        cells={}
        if i<len(listed):
            cells={c.get('N'):c.get('V') for c in listed[i].findall('./{'+VNS+'}PageSheet/{'+VNS+'}Cell')}
        ratio=None
        if cells.get('PageWidth') and cells.get('PageHeight'):
            ratio=float(cells['PageWidth'])/float(cells['PageHeight'])
        rows.append({
            'editable_shape_count':len(shapes)-len(pics),
            'connection_records':len(tree.findall('.//{'+VNS+'}Connect')),
            'picture_count':len(pics),
            'text_count':len(texts),
            'text':'\n'.join(''.join(t.itertext()) for t in texts),
            'aspect_ratio':ratio,
        })
    return rows


def inspect_office(path:Path,master_hashes:list[str],labels_by_page:list[list[str]]|None=None,expect_pages:int|None=None):
    errors=[];stats={}
    labels_by_page=labels_by_page or []
    try:
        pkg=inspect_pptx(path,expect_pages) if path.suffix=='.pptx' else inspect_vsdx(path,expect_pages)
        errors+=pkg['errors'];stats.update(pkg.get('stats') or {})
        with zipfile.ZipFile(path) as z:
            md=z.read('docProps/core.xml').decode('utf-8')
        for h in master_hashes:
            if h and h not in md:
                errors.append('Office 文件未绑定主图 SHA256: '+h[:12])
        pages=page_stats_pptx(path) if path.suffix=='.pptx' else page_stats_vsdx(path)
        stats['page_details']=[{k:v for k,v in p.items() if k!='text'} for p in pages]
        if path.suffix=='.pptx' and pages:
            with zipfile.ZipFile(path) as z:
                sz=ET.fromstring(z.read('ppt/presentation.xml')).find('{'+PNS+'}sldSz')
                stats['aspect_ratio']=int(sz.get('cx'))/int(sz.get('cy'))
        elif pages and pages[0].get('aspect_ratio'):
            stats['aspect_ratio']=pages[0]['aspect_ratio']
        for i,page in enumerate(pages):
            if not page.get('editable_shape_count') or not page.get('text_count'):
                errors.append(f'{path.suffix} 第{i+1}页缺少原生可编辑结构/文字')
            if i<len(labels_by_page):
                norm=normalized(page.get('text',''))
                for lab in labels_by_page[i]:
                    if normalized(lab) not in norm:
                        errors.append(f'{path.suffix} 第{i+1}页标签未找到: '+lab)
        if expect_pages is not None and len(pages)!=expect_pages:
            errors.append(f'{path.suffix} 内容页数 {len(pages)} 不等于 {expect_pages}')
    except (OSError,zipfile.BadZipFile,KeyError,ValueError,ET.XMLSyntaxError,TypeError) as exc:
        errors.append(str(exc))
    return {'errors':errors,'stats':stats}


def collect_labels(job:Path,spec:dict)->tuple[list[list[str]],list[str]]:
    labels=[];notes=[]
    figures=spec.get('figures') or []
    if figures:
        for fig in figures:
            mpath=fig.get('manifest')
            page_labs=[]
            if mpath:
                p=Path(mpath)
                if not p.is_absolute():
                    p=(job/p).resolve() if (job/p).exists() else Path(mpath)
                if p.exists():
                    manifest=load_json(p)
                    notes+=[f"{p.name}: "+e for e in validate_manifest(manifest,p.parent)]
                    page_labs=[e['text'] for e in manifest['elements'] if e.get('text')]
            labels.append(page_labs)
        return labels,notes
    mpath=job/'internal/reconstruction.json'
    if mpath.exists():
        manifest=load_json(mpath)
        notes+=validate_manifest(manifest,mpath.parent)
        labels=[[e['text'] for e in manifest['elements'] if e.get('text')]]
    return labels,notes


def validate(job:Path,name:str,require_qa=True):
    name=safe_name(name);delivery=job/'delivery'
    spec=suite_spec(job,name)
    expected=spec['pngs']+[spec['pptx'],spec['vsdx']]
    errors=[];stats={'pages':spec['pages']}
    if not delivery.is_dir():return {'passed':False,'errors':['delivery 目录不存在'],'stats':{}}
    present={p.name for p in delivery.iterdir() if p.is_file()}
    if present!=set(expected):
        errors.append('delivery 必须且只能包含: '+', '.join(expected)+f'；实际: '+', '.join(sorted(present) or ['<空>']))
    paths=[delivery/n for n in expected]
    if any(not p.is_file() for p in paths):
        return {'passed':False,'errors':errors+['缺少交付文件'],'stats':stats,'files':{}}
    pngs=paths[:-2];pptx=paths[-2];vsdx=paths[-1]
    masters=[];dims_list=[]
    for png in pngs:
        with Image.open(png) as im:
            dims=im.size;fmt=im.format
        if fmt!='PNG' or max(dims)<3840:errors.append(png.name+' 不是真实 4K PNG')
        masters.append(sha256(png));dims_list.append(dims)
    stats['png_size']=[list(d) for d in dims_list]
    labels_by_page,manifest_errors=collect_labels(job,spec)
    errors+=manifest_errors
    mpath=job/'internal/reconstruction.json'
    if spec['pages']==1 and mpath.exists():
        manifest=load_json(mpath)
        if manifest.get('source_sha256')!=masters[0]:
            errors.append('reconstruction 不是当前唯一主图版本')
    elif spec['pages']==1 and require_qa and not mpath.exists():
        errors.append('缺少清单 reconstruction.json')
    if spec['pages']>1 and not (job/'internal/suite.json').exists():
        errors.append('多图交付缺少 internal/suite.json')
    for office in (pptx,vsdx):
        info=inspect_office(office,masters,labels_by_page,spec['pages'])
        stats[office.suffix]=info['stats'];errors+=[office.suffix+': '+s for s in info['errors']]
    if dims_list:
        first=dims_list[0]
        ratio=stats.get('.pptx',{}).get('aspect_ratio')
        if ratio is not None and abs(ratio/(first[0]/first[1])-1)>.002:
            errors.append('.pptx: 幻灯片宽高比不等于第一张主图')
        details=stats.get('.vsdx',{}).get('page_details') or []
        for i,d in enumerate(details):
            vr=d.get('aspect_ratio')
            if vr is not None and i<len(dims_list) and abs(vr/(dims_list[i][0]/dims_list[i][1])-1)>.002:
                errors.append(f'.vsdx: 第{i+1}画布宽高比不等于对应主图')
    qa_path=job/'internal/qa_report.json'
    if require_qa:
        if not qa_path.exists():errors.append('缺少真实 QA 记录')
        else:
            q=load_json(qa_path)
            if q.get('synthetic_test'):errors.append('合成测试记录不得作为真实生图交付')
            if q.get('status')!='passed':errors.append('QA 尚未通过')
            qhash=q.get('source_image_sha256s') or q.get('source_image_sha256')
            if isinstance(qhash,list):
                if qhash!=masters:errors.append('QA 主图 SHA256 列表不一致')
            elif isinstance(qhash,str):
                if spec['pages']==1 and qhash!=masters[0]:
                    errors.append('QA 主图 SHA256 不一致')
                elif spec['pages']>1 and qhash not in {masters[0],'|'.join(masters)}:
                    errors.append('QA 主图 SHA256 未覆盖全部图')
            gen=q.get('generation',{})
            if gen.get('performed') is not True or not gen.get('tool') or not gen.get('call_evidence'):
                errors.append('缺少真实图像生成调用记录')
            if not gen.get('model_verified') and not q.get('limitations'):
                errors.append('实际模型未核验但没有限制说明')
            gates=['source_grounding','scientific_correctness','visual_master','print_legibility','editability','same_version']
            for gate in gates:
                if q.get('gates',{}).get(gate)!='passed':errors.append('未通过质量门: '+gate)
            if q.get('unresolved_errors'):errors.append('仍有未解决错误')
            qa_size=q.get('resolution',{}).get('final_size')
            if spec['pages']==1 and qa_size!=list(dims_list[0]):
                errors.append('QA 分辨率记录不一致')
            for p in paths:
                if q.get('artifact_sha256',{}).get(p.name)!=sha256(p):errors.append('QA 文件哈希未同步: '+p.name)
            for kind in ['pptx','vsdx']:
                r=q.get('renders',{}).get(kind,{})
                if r.get('status') not in {'tested_native','tested_third_party'}:errors.append(kind+': 未实际渲染验证')
                if not r.get('engine'):errors.append(kind+': 未记录渲染引擎')
                try:
                    rp=resolve_path(job,r['path'])
                    if sha256(rp)!=r['sha256']:errors.append(kind+': 渲染文件 hash 不一致')
                except (KeyError,TypeError,OSError):errors.append(kind+': 缺少实际渲染图')
                if r.get('pages') not in (None,spec['pages']) and r.get('pages')!=spec['pages']:
                    errors.append(kind+': 渲染页数与交付页数不一致')
                score=r.get('ssim')
                if not isinstance(score,(int,float)) or not .90<=score<=1:errors.append(kind+': SSIM 未达到内部阈值或未计算')
    return {'passed':not errors,'errors':errors,'stats':stats,'files':{p.name:sha256(p) for p in paths},
            'note':'自动检查不证明科学正确性；人工审阅需真实完成'}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--job',required=True,type=Path);ap.add_argument('--name',default='Figure01_Overall')
    ap.add_argument('--structure-only',action='store_true',help='仅供诊断，不能据此标完整交付');a=ap.parse_args()
    try:r=validate(a.job.resolve(),a.name,not a.structure_only)
    except (OSError,ValueError) as exc:ap.exit(2,str(exc)+'\n')
    import json
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
