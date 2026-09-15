#!/usr/bin/env python3
"""验证唯一三文件交付、原生对象、源图哈希及实际 QA 记录；不伪造人工审阅。"""
from __future__ import annotations
import argparse
import re
import zipfile
from pathlib import Path
from lxml import etree as ET
from PIL import Image
from common import load_json, sha256, safe_name, resolve_path, validate_manifest

PNS='http://schemas.openxmlformats.org/presentationml/2006/main'
ANS='http://schemas.openxmlformats.org/drawingml/2006/main'
VNS='http://schemas.microsoft.com/office/visio/2012/main'


def normalized(s):return re.sub(r'\s+',' ',s).strip()

def inspect_office(path:Path,master_hash:str,expected_labels:list[str]|None=None):
    errors=[];stats={};expected_labels=expected_labels or []
    try:
        with zipfile.ZipFile(path) as z:
            if z.testzip():errors.append('ZIP CRC 校验失败')
            names=set(z.namelist())
            # 安全 XML 解析；不解析外部实体。
            parser=ET.XMLParser(resolve_entities=False,no_network=True)
            for n in names:
                if n.endswith(('.xml','.rels')):ET.fromstring(z.read(n),parser)
            if path.suffix=='.pptx':
                pages=sorted(n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml',n))
                if len(pages)!=1:errors.append('PPT 必须恰好一页')
                if not pages:raise ValueError('不是有效 PPTX：缺少幻灯片')
                tree=ET.fromstring(z.read(pages[0]),parser)
                texts=tree.findall('.//{'+ANS+'}t');text='\n'.join(t.text or '' for t in texts)
                shapes=tree.findall('.//{'+PNS+'}sp');conns=tree.findall('.//{'+PNS+'}cxnSp');pictures=tree.findall('.//{'+PNS+'}pic')
                stats={'pages':len(pages),'editable_shape_count':len(shapes),'connector_count':len(conns),'picture_count':len(pictures),'text_count':len(texts)}
                if not shapes or not texts:errors.append('PPT 缺少原生可编辑结构/文字，疑似整图嵌入')
                sz=ET.fromstring(z.read('ppt/presentation.xml'),parser).find('{'+PNS+'}sldSz')
                stats['aspect_ratio']=int(sz.get('cx'))/int(sz.get('cy'))
                md=z.read('docProps/core.xml').decode('utf-8')
            else:
                required={'visio/document.xml','visio/pages/pages.xml','visio/pages/page1.xml','visio/_rels/document.xml.rels','[Content_Types].xml'}
                if not required.issubset(names):raise ValueError('不是原生 VSDX 包；禁止 SVG/VDX 改名')
                pages=ET.fromstring(z.read('visio/pages/pages.xml'),parser).findall('{'+VNS+'}Page')
                if len(pages)!=1:errors.append('Visio 必须恰好一个画布')
                tree=ET.fromstring(z.read('visio/pages/page1.xml'),parser)
                shapes=tree.findall('.//{'+VNS+'}Shape');texts=tree.findall('.//{'+VNS+'}Text');conns=tree.findall('.//{'+VNS+'}Connect')
                text='\n'.join(''.join(t.itertext()) for t in texts)
                pics=[s for s in shapes if s.get('Type')=='Foreign']
                stats={'pages':len(pages),'editable_shape_count':len(shapes)-len(pics),'connection_records':len(conns),'picture_count':len(pics),'text_count':len(texts)}
                if not stats['editable_shape_count'] or not texts:errors.append('VSDX 缺少原生形状/文字，疑似整图嵌入')
                cells={c.get('N'):c.get('V') for c in pages[0].findall('./{'+VNS+'}PageSheet/{'+VNS+'}Cell')}
                stats['aspect_ratio']=float(cells['PageWidth'])/float(cells['PageHeight'])
                md=z.read('docProps/core.xml').decode('utf-8')
            if master_hash not in md:errors.append('Office 文件未绑定当前主图 SHA256')
            norm=normalized(text)
            for lab in expected_labels:
                if normalized(lab) not in norm:errors.append('标签未找到: '+lab)
    except (OSError,zipfile.BadZipFile,KeyError,ValueError,ET.XMLSyntaxError,TypeError) as exc:
        errors.append(str(exc))
    return {'errors':errors,'stats':stats}


def validate(job:Path,name:str,require_qa=True):
    name=safe_name(name);delivery=job/'delivery'
    expected=[f'{name}_Final_4K.png',f'{name}_Final.pptx',f'{name}_Final.vsdx']
    errors=[];stats={}
    if not delivery.is_dir():return {'passed':False,'errors':['delivery 目录不存在'],'stats':{}}
    present={p.name for p in delivery.iterdir()}
    if present!=set(expected):errors.append('delivery 必须且只能包含: '+', '.join(expected))
    paths=[delivery/n for n in expected]
    if any(not p.is_file() for p in paths):return {'passed':False,'errors':errors+['缺少交付文件'],'stats':{}}
    with Image.open(paths[0]) as im:
        dims=im.size;fmt=im.format
    if fmt!='PNG' or max(dims)<3840:errors.append('主图不是真实 4K PNG')
    master=sha256(paths[0]);stats['png_size']=list(dims)
    mpath=job/'internal/reconstruction.json'
    labels=[]
    if mpath.exists():
        manifest=load_json(mpath);errors+=validate_manifest(manifest,mpath.parent)
        labels=[e['text'] for e in manifest['elements'] if e.get('text')]
        if manifest.get('source_sha256')!=master:errors.append('reconstruction 不是当前唯一主图版本')
    elif require_qa:errors.append('缺少清单 reconstruction.json')
    for p in paths[1:]:
        info=inspect_office(p,master,labels);stats[p.suffix]=info['stats'];errors += [p.suffix+': '+s for s in info['errors']]
        ratio=info['stats'].get('aspect_ratio')
        if ratio is not None and abs(ratio/(dims[0]/dims[1])-1)>.002:errors.append(p.suffix+': 宽高比不等于主图')
    qa_path=job/'internal/qa_report.json'
    if require_qa:
        if not qa_path.exists():errors.append('缺少真实 QA 记录')
        else:
            q=load_json(qa_path)
            if q.get('synthetic_test'):errors.append('合成测试记录不得作为真实生图交付')
            if q.get('status')!='passed':errors.append('QA 尚未通过')
            if q.get('source_image_sha256')!=master:errors.append('QA 主图 SHA256 不一致')
            gen=q.get('generation',{})
            if gen.get('performed') is not True or not gen.get('tool') or not gen.get('call_evidence'):
                errors.append('缺少真实图像生成调用记录')
            if not gen.get('model_verified') and not q.get('limitations'):
                errors.append('实际模型未核验但没有限制说明')
            gates=['source_grounding','scientific_correctness','visual_master','print_legibility','editability','same_version']
            for gate in gates:
                if q.get('gates',{}).get(gate)!='passed':errors.append('未通过质量门: '+gate)
            if q.get('unresolved_errors'):errors.append('仍有未解决错误')
            if q.get('resolution',{}).get('final_size')!=list(dims):errors.append('QA 分辨率记录不一致')
            for p in paths:
                if q.get('artifact_sha256',{}).get(p.name)!=sha256(p):errors.append('QA 三文件哈希未同步: '+p.name)
            for kind in ['pptx','vsdx']:
                r=q.get('renders',{}).get(kind,{})
                if r.get('status') not in {'tested_native','tested_third_party'}:errors.append(kind+': 未实际渲染验证')
                if not r.get('engine'):errors.append(kind+': 未记录渲染引擎')
                try:
                    rp=resolve_path(job,r['path'])
                    if sha256(rp)!=r['sha256']:errors.append(kind+': 渲染文件 hash 不一致')
                except (KeyError,TypeError,OSError):errors.append(kind+': 缺少实际渲染图')
                score=r.get('ssim')
                if not isinstance(score,(int,float)) or not .90<=score<=1:errors.append(kind+': SSIM 未达到内部阈值或未计算')
    return {'passed':not errors,'errors':errors,'stats':stats,'files':{p.name:sha256(p) for p in paths},'note':'自动检查不证明科学正确性；人工审阅需真实完成'}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--job',required=True,type=Path);ap.add_argument('--name',default='Figure01_Overall')
    ap.add_argument('--structure-only',action='store_true',help='仅供诊断，不能据此标完整交付');a=ap.parse_args()
    try:r=validate(a.job.resolve(),a.name,not a.structure_only)
    except (OSError,ValueError) as exc:ap.exit(2,str(exc)+'\n')
    import json
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
