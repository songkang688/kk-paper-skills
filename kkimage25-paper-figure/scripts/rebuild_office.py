#!/usr/bin/env python3
"""从锁定图像清单重建 PPTX 与原生 VSDX。一张图一页/一画布；多张图合成一个文件。不执行图像理解/生图。"""
from __future__ import annotations
import argparse
import copy
import io
import math
import os
import tempfile
import zipfile
from pathlib import Path
from lxml import etree as ET
from PIL import Image
from common import load_json, save_json, sha256, safe_name, resolve_path, validate_manifest
from office_package import finalize_pptx, finalize_vsdx, inspect_pptx, inspect_vsdx

VNS='http://schemas.microsoft.com/office/visio/2012/main'
RNS='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
VR='http://schemas.microsoft.com/visio/2010/relationships/'


def element(tag: str, parent=None, ns: str=VNS, **attrs):
    node=ET.Element(f'{{{ns}}}{tag}',**{k:str(v) for k,v in attrs.items()})
    if parent is not None: parent.append(node)
    return node


def cell(parent, name, val, formula=None, unit=None):
    attrs={'N':name,'V':format(val,'.10g') if isinstance(val,(float,int)) else str(val)}
    if formula is not None:attrs['F']=formula
    if unit is not None:attrs['U']=unit
    return element('Cell',parent,**attrs)


def xml_bytes(root):
    return ET.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)


def style_of(e):
    s={'fill':None,'stroke':'#526679','stroke_width_px':2,'font_family':'Arial',
       'font_size_px':42,'font_color':'#17273E','bold':False,'italic':False,
       'align':'center','valign':'middle','opacity':1,'dash':False,
       'arrow_start':False,'arrow_end':e.get('type')=='connector','margin_px':8}
    
    if e.get('type')=='raster':s['stroke']=None
    s.update(e.get('style',{}));return s


def skeletonize(obj):
    d=copy.deepcopy(obj)
    for e in d['elements']:
        if e['type']=='connector':
            e['style']={'stroke':'#9C9C9C','stroke_width_px':3,'arrow_end':True}
        else:
            e['type']='rect';e['bucket']='editable'
            e.pop('crop_path',None);e.pop('runs',None)
            e['text']=e['id']
            e['style']={'fill':'#EFEFEF','stroke':'#AAAAAA','font_color':'#333333','font_size_px':32}
    return d


def set_ppt_style(shp, s, px_to_pt, is_line=False):
    from pptx.dml.color import RGBColor
    from pptx.util import Pt
    from pptx.enum.dml import MSO_LINE_DASH_STYLE
    from pptx.oxml.xmlchemy import OxmlElement
    shp._element.spPr.append(OxmlElement('a:effectLst'))
    for ef in shp._element.xpath('./p:style/a:effectRef'):ef.set('idx','0')
    if not is_line:
        if s['fill'] is None:
            shp.fill.background()
        else:
            shp.fill.solid();shp.fill.fore_color.rgb=RGBColor.from_string(s['fill'][1:])
            alpha=round(float(s.get('opacity',1))*100000)
            if alpha<100000:
                rgb=shp._element.find('.//{http://schemas.openxmlformats.org/drawingml/2006/main}solidFill/{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr')
                if rgb is not None:
                    a=OxmlElement('a:alpha');a.set('val',str(alpha));rgb.append(a)
    if s['stroke'] is None or s['stroke_width_px']==0:
        shp.line.fill.background()
    else:
        shp.line.color.rgb=RGBColor.from_string(s['stroke'][1:])
        shp.line.width=Pt(float(s['stroke_width_px'])*px_to_pt)
        if s.get('dash'):shp.line.dash_style=MSO_LINE_DASH_STYLE.DASH
    if is_line:
        ln=shp._element.spPr.get_or_add_ln()
        for key,tag in [('arrow_start','headEnd'),('arrow_end','tailEnd')]:
            if s.get(key):
                ar=OxmlElement('a:'+tag);ar.set('type','triangle');ar.set('w','med');ar.set('len','med');ln.append(ar)


def set_ppt_text(shp,e,s,k):
    from pptx.dml.color import RGBColor
    from pptx.util import Pt
    from pptx.enum.text import PP_ALIGN,MSO_ANCHOR,MSO_AUTO_SIZE
    tf=shp.text_frame;tf.clear();tf.word_wrap=True;tf.auto_size=MSO_AUTO_SIZE.NONE
    for side in ['left','right','top','bottom']:setattr(tf,'margin_'+side,Pt(s['margin_px']*k))
    tf.vertical_anchor={'top':MSO_ANCHOR.TOP,'middle':MSO_ANCHOR.MIDDLE,'bottom':MSO_ANCHOR.BOTTOM}[s['valign']]
    default_run={'font_family':s['font_family'],'font_size_px':s['font_size_px'],'font_color':s['font_color'],'bold':s['bold'],'italic':s['italic']}
    runs=e.get('runs') or [{'text':e.get('text','')}]
    p=tf.paragraphs[0]
    def setup_para(p):
        p.alignment={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}[s['align']]
        p.space_before=Pt(0);p.space_after=Pt(0);p.line_spacing=1.05
    setup_para(p)
    for run in runs:
        fmt={**default_run,**run}
        for i,seg in enumerate(run.get('text','').split('\n')):
            if i:
                p=tf.add_paragraph();setup_para(p)
            if not seg:continue
            r=p.add_run();r.text=seg
            r.font.name=fmt['font_family'];r.font.size=Pt(float(fmt['font_size_px'])*k)
            r.font.bold=bool(fmt['bold']);r.font.italic=bool(fmt['italic'])
            r.font.color.rgb=RGBColor.from_string(fmt['font_color'][1:])
            pos=fmt.get('position','normal')
            if pos!='normal':r._r.get_or_add_rPr().set('baseline',{'superscript':'30000','subscript':'-25000'}[pos])


def set_custom_ppt_line(conn, pts, k_emu):
    """一个可编辑 connector 保留明确转折点，不用多条独立线假装一条连接。"""
    from pptx.oxml.xmlchemy import OxmlElement
    xs=[p[0] for p in pts];ys=[p[1] for p in pts]
    x0,y0=min(xs),min(ys);w=max(max(xs)-x0,0.1);h=max(max(ys)-y0,0.1)
    sp=conn._element.spPr
    xf=sp.get_or_add_xfrm();xf.attrib.pop('flipH',None);xf.attrib.pop('flipV',None)
    xf.off.x=round(x0*k_emu);xf.off.y=round(y0*k_emu)
    xf.ext.cx=round(w*k_emu);xf.ext.cy=round(h*k_emu)
    for tag in ['prstGeom','custGeom']:
        old=sp.find(f'{{http://schemas.openxmlformats.org/drawingml/2006/main}}{tag}')
        if old is not None:sp.remove(old)
    cg=OxmlElement('a:custGeom')
    for t in ['avLst','gdLst','ahLst','cxnLst']:cg.append(OxmlElement('a:'+t))
    rect=OxmlElement('a:rect');rect.attrib.update({'l':'0','t':'0','r':'r','b':'b'});cg.append(rect)
    pl=OxmlElement('a:pathLst');path=OxmlElement('a:path')
    path.attrib.update({'w':str(round(w*k_emu)),'h':str(round(h*k_emu)),'fill':'none','stroke':'1'})
    for i,p in enumerate(pts):
        row=OxmlElement('a:moveTo' if i==0 else 'a:lnTo');pt=OxmlElement('a:pt')
        pt.set('x',str(round((p[0]-x0)*k_emu)));pt.set('y',str(round((p[1]-y0)*k_emu)));row.append(pt);path.append(row)
    pl.append(path);cg.append(pl);sp.insert(1,cg)


def add_pptx_slide(prs, obj, base, first=False):
    from pptx.util import Pt
    from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
    from pptx.oxml.xmlchemy import OxmlElement
    from pptx.dml.color import RGBColor
    W,H=obj['canvas']['width_px'],obj['canvas']['height_px']
    native_k=float(obj['canvas'].get('long_edge_pt',960))/max(W,H)
    if first:
        prs.slide_width=Pt(W*native_k);prs.slide_height=Pt(H*native_k)
    sw,sh=prs.slide_width.pt,prs.slide_height.pt
    k=min(sw/W,sh/H);ox=(sw-W*k)/2;oy=(sh-H*k)/2;kem=k*12700
    def left_top(x,y):
        return Pt(ox+x*k),Pt(oy+y*k)
    def shift_pts(pts):
        return [(p[0]+ox/k,p[1]+oy/k) for p in pts]
    slide=prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb=RGBColor.from_string(obj['canvas'].get('background','#FFFFFF')[1:])
    shapes={};ordered=sorted(obj['elements'],key=lambda e:e.get('z_order',0))
    # 先建立所有节点以便连接引用，再按 z_order 调整层级。
    for e in ordered:
        if e['type']=='connector':continue
        x,y,w,h=e['bbox_px'];s=style_of(e);typ=e['type']
        lx,ty=left_top(x,y)
        if typ=='raster':
            path=resolve_path(base,e['crop_path'])
            with Image.open(path) as im:iw,ih=im.size
            fit=min(w/iw,h/ih);fw,fh=iw*fit,ih*fit
            px,py=left_top(x+(w-fw)/2,y+(h-fh)/2)
            shp=slide.shapes.add_picture(str(path),px,py,width=Pt(fw*k),height=Pt(fh*k))
        elif typ=='text':
            shp=slide.shapes.add_textbox(lx,ty,Pt(w*k),Pt(h*k))
            set_ppt_style(shp,s,k)
        elif typ=='polygon':
            pts=shift_pts(e['points_px']);ff=slide.shapes.build_freeform(pts[0][0],pts[0][1],scale=kem)
            ff.add_line_segments(pts[1:],close=True);shp=ff.convert_to_shape();set_ppt_style(shp,s,k)
        else:
            enum={'rect':MSO_SHAPE.RECTANGLE,'rounded_rect':MSO_SHAPE.ROUNDED_RECTANGLE,'ellipse':MSO_SHAPE.OVAL}[typ]
            shp=slide.shapes.add_shape(enum,lx,ty,Pt(w*k),Pt(h*k))
            if typ=='rounded_rect' and len(shp.adjustments):
                radius=s.get('corner_radius_px',min(w,h)*.1)
                shp.adjustments[0]=min(.5,max(0,radius/min(w,h)))
            set_ppt_style(shp,s,k)
        shp.name='KK25_'+e['id'];shapes[e['id']]=shp
        if typ!='raster' and e.get('text') is not None:set_ppt_text(shp,e,s,k)
    # 椭圆和矩形标准连接点次序相同：上、左、下、右。
    site={'top':0,'left':1,'bottom':2,'right':3}
    for e in ordered:
        if e['type']!='connector':continue
        pts=e['points_px'];a,b=pts[0],pts[-1]
        ax,ay=left_top(a[0],a[1]);bx,by=left_top(b[0],b[1])
        shp=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,ax,ay,bx,by)
        for fld,tag in [('start','stCxn'),('end','endCxn')]:
            endpoint=e.get(fld)
            if isinstance(endpoint,dict):
                target=shapes[endpoint['id']]
                # 原生引用；center 连接以对应节点中心为当前坐标，编辑器可重新路由。
                cx=OxmlElement('a:'+tag);cx.set('id',str(target.shape_id));cx.set('idx',str(site.get(endpoint['side'],0)))
                shp._element.nvCxnSpPr.cNvCxnSpPr.append(cx)
        if len(pts)>2:set_custom_ppt_line(shp,shift_pts(pts),kem)
        set_ppt_style(shp,style_of(e),k,True);shp.name='KK25_'+e['id'];shapes[e['id']]=shp
    tree=slide.shapes._spTree
    for e in ordered:
        el=shapes[e['id']]._element;tree.remove(el);tree.append(el)
    return slide


def export_pptx(objs, bases, output):
    from pptx import Presentation
    if not objs:
        raise ValueError('没有可写入 PPTX 的清单')
    prs=Presentation()
    titles=[]
    hashes=[]
    for i,(obj,base) in enumerate(zip(objs,bases)):
        add_pptx_slide(prs,obj,base,first=(i==0))
        titles.append(obj.get('figure_id') or f'Slide{i+1}')
        hashes.append(obj.get('source_sha256',''))
    prs.core_properties.title=titles[0] if len(titles)==1 else ' + '.join(titles)
    prs.core_properties.subject='master_sha256='+('|'.join(hashes))
    prs.core_properties.comments='Editable reconstruction; compatibility rewrite required before delivery.'
    prs.save(str(output))
    finalize_pptx(Path(output), titles)
    check=inspect_pptx(Path(output), len(objs))
    if not check['ok']:
        raise ValueError('PPTX 终检未通过:\n'+'\n'.join(check['errors']))


def add_visio_geometry(shape,typ,w,h,points=None,rounding=0):
    sec=element('Section',shape,N='Geometry',IX='0')
    cell(sec,'NoFill',1 if typ=='connector' else 0);cell(sec,'NoLine',0)
    if typ=='ellipse':
        row=element('Row',sec,IX='1',T='Ellipse')
        for n,v,f in [('X',w/2,'Width*0.5'),('Y',h/2,'Height*0.5'),('A',w,'Width'),('B',h/2,'Height*0.5'),('C',w/2,'Width*0.5'),('D',h,'Height')]:cell(row,n,v,f)
        return
    if points is None and typ=='rounded_rect':
        r=min(rounding or min(w,h)*.1,min(w,h)/2)
        points=[]
        for cx,cy,a0 in [(w-r,r,-90),(w-r,h-r,0),(r,h-r,90),(r,r,180)]:
            for j in range(13):
                a=math.radians(a0+j*90/12)
                points.append((cx+r*math.cos(a),cy+r*math.sin(a)))
        points.append(points[0])
    if points is None:points=[(0,0),(w,0),(w,h),(0,h),(0,0)]
    for i,(x,y) in enumerate(points):
        row=element('Row',sec,IX=str(i+1),T='MoveTo' if i==0 else 'LineTo')
        cell(row,'X',x, f'Width*{x/w:.10g}' if w>0 else '0')
        cell(row,'Y',y, f'Height*{y/h:.10g}' if h>0 else '0')


def visio_text(shape,e,s,k_in,fonts):
    # ShapeSheet 字号按内部英寸存储，不把 point 数误当英寸。
    sec=element('Section',shape,N='Character')
    runs=e.get('runs') or [{'text':e.get('text','')}]
    for i,run in enumerate(runs):
        rs={**s,**run};row=element('Row',sec,IX=str(i))
        cell(row,'Font',rs.get('font_family','Arial'));cell(row,'ComplexScriptFont',rs.get('font_family','Arial'));cell(row,'Size',float(rs['font_size_px'])*k_in,unit='PT')
        cell(row,'Color',rs['font_color']);cell(row,'Style',int(bool(rs['bold']))+2*int(bool(rs['italic'])))
        cell(row,'Pos',{'normal':0,'superscript':1,'subscript':2}.get(rs.get('position','normal'),0))
    p=element('Section',shape,N='Paragraph');row=element('Row',p,IX='0')
    cell(row,'HorzAlign',{'left':0,'center':1,'right':2}[s['align']]);cell(row,'SpLine',-1.05);cell(row,'SpBefore',0);cell(row,'SpAfter',0)
    txt=element('Text',shape)
    for i,run in enumerate(runs):
        cp=element('cp',txt,IX=str(i));cp.tail=run.get('text','')


def build_visio_page(obj, base, fonts, k, W, H, id_offset=0):
    content=ET.Element(f'{{{VNS}}}PageContents',nsmap={None:VNS,'r':RNS})
    shapes=element('Shapes',content);connects=[];media={};image_rels=[]
    ordered=sorted(obj['elements'],key=lambda e:e.get('z_order',0))
    ids={e['id']:i+1+id_offset for i,e in enumerate(ordered)}
    elements_by_id={e['id']:e for e in ordered}
    for e in ordered:
        typ=e['type'];s=style_of(e);sid=ids[e['id']]
        if typ=='connector':
            pts=e['points_px'];xs=[p[0] for p in pts];ys=[p[1] for p in pts]
            x,y=min(xs),min(ys);w,h=max(max(xs)-x,.1),max(max(ys)-y,.1)
        else:x,y,w,h=e['bbox_px']
        x0=x*k;y0=(H-y-h)*k;wi=w*k;hi=h*k
        sh=element('Shape',shapes,ID=str(sid),NameU='KK25_'+e['id'],Name='KK25_'+e['id'],Type='Foreign' if typ=='raster' else 'Shape',LineStyle='0',FillStyle='0',TextStyle='0')
        for key,val,form in [('PinX',x0+wi/2,None),('PinY',y0+hi/2,None),('Width',wi,None),('Height',hi,None),('LocPinX',wi/2,'Width*0.5'),('LocPinY',hi/2,'Height*0.5')]:cell(sh,key,val,form,unit='IN')
        cell(sh,'Angle',0);cell(sh,'FlipX',0);cell(sh,'FlipY',0)
        cell(sh,'LineColor',s['stroke'] or '#FFFFFF');cell(sh,'LineWeight',s['stroke_width_px']*k,unit='IN')
        cell(sh,'LinePattern',0 if s['stroke'] is None or s['stroke_width_px']==0 else (2 if s['dash'] else 1))
        cell(sh,'FillPattern',0 if s['fill'] is None or typ=='connector' else 1)
        cell(sh,'FillForegnd',s['fill'] or '#FFFFFF');cell(sh,'FillBkgnd',s['fill'] or '#FFFFFF')
        cell(sh,'FillForegndTrans',1-s.get('opacity',1));cell(sh,'FillBkgndTrans',1-s.get('opacity',1))
        cell(sh,'VerticalAlign',{'top':0,'middle':1,'bottom':2}[s['valign']])
        for m in ['LeftMargin','RightMargin','TopMargin','BottomMargin']:cell(sh,m,s['margin_px']*k,unit='IN')
        if typ=='rounded_rect':cell(sh,'Rounding',s.get('corner_radius_px',min(w,h)*.1)*k,unit='IN')
        if typ!='connector':
            csec=element('Section',sh,N='Connection')
            for ci,(sx,sy) in enumerate([(0,.5),(1,.5),(.5,1),(.5,0),(.5,.5)]):
                row=element('Row',csec,IX=str(ci))
                cell(row,'X',wi*sx,f'Width*{sx}');cell(row,'Y',hi*sy,f'Height*{sy}')
                cell(row,'DirX',0);cell(row,'DirY',0);cell(row,'Type',0)
        if typ=='connector':
            # ShapeSheet 为真实 1D 连接，并记录胶接关系。初始折线路径严格使用清单。
            cell(sh,'ObjType',2)
            sideidx={'left':0,'right':1,'top':2,'bottom':3,'center':4}
            for fld,prefix,pnt in [('start','Begin',pts[0]),('end','End',pts[-1])]:
                a=e.get(fld);fx=fy=None
                if isinstance(a,dict):
                    target=elements_by_id[a['id']];tid=ids[a['id']];side=a['side']
                    dx={'left':-.5,'right':.5}.get(side,0);dy={'top':.5,'bottom':-.5}.get(side,0)
                    fx=f'Sheet.{tid}!PinX+Sheet.{tid}!Width*{dx}'
                    fy=f'Sheet.{tid}!PinY+Sheet.{tid}!Height*{dy}'
                    connects.append({'FromSheet':str(sid),'FromCell':prefix+'X','FromPart':'9' if prefix=='Begin' else '12','ToSheet':str(tid),'ToCell':f'Connections.X{sideidx[side]+1}','ToPart':str(100+sideidx[side])})
                cell(sh,prefix+'X',pnt[0]*k,fx,unit='IN');cell(sh,prefix+'Y',(H-pnt[1])*k,fy,unit='IN')
            cell(sh,'BeginArrow',4 if s.get('arrow_start') else 0);cell(sh,'EndArrow',4 if s.get('arrow_end') else 0)
            cell(sh,'BeginArrowSize',0);cell(sh,'EndArrowSize',0)
            local=[((p[0]-x)*k,(y+h-p[1])*k) for p in pts]
            add_visio_geometry(sh,typ,wi,hi,local)
        elif typ=='polygon':
            pts=e['points_px'];local=[((p[0]-x)*k,(y+h-p[1])*k) for p in pts]
            if local[0]!=local[-1]:local.append(local[0])
            add_visio_geometry(sh,typ,wi,hi,local)
        elif typ=='raster':
            crop=resolve_path(base,e['crop_path'])
            with Image.open(crop) as im:
                buf=io.BytesIO();im.save(buf,format='PNG')
            mid=f'image{len(media)+1}.png';rid=f'rIdImg{len(media)+1}';media[mid]=buf.getvalue()
            for n,v in [('ImgOffsetX',0),('ImgOffsetY',0),('ImgWidth',wi),('ImgHeight',hi)]:cell(sh,n,v,unit='IN')
            fd=element('ForeignData',sh,ForeignType='Bitmap',CompressionType='PNG')
            element('Rel',fd,**{f'{{{RNS}}}id':rid})
            image_rels.append((rid,RNS+'/image','../media/'+mid))
        else:add_visio_geometry(sh,typ,wi,hi,rounding=s.get('corner_radius_px',min(w,h)*.1)*k)
        if typ!='raster' and e.get('text') is not None:visio_text(sh,e,s,k,fonts)
    if connects:
        cs=element('Connects',content)
        for c in connects:element('Connect',cs,**c)
    return content, media, image_rels


def export_vsdx(objs, bases, output):
    if not objs:
        raise ValueError('没有可写入 VSDX 的清单')
    font_names={'Arial'}
    for obj in objs:
        font_names |= {style_of(e)['font_family'] for e in obj['elements']}
        font_names |= {r.get('font_family','Arial') for e in obj['elements'] for r in e.get('runs',[])}
    font_names=sorted(font_names)
    fonts={f:i for i,f in enumerate(font_names)}
    doc=ET.Element(f'{{{VNS}}}VisioDocument',nsmap={None:VNS,'r':RNS})
    element('DocumentSettings',doc,TopPage='0',DefaultTextStyle='0',DefaultLineStyle='0',DefaultFillStyle='0')
    fn=element('FaceNames',doc)
    for name,ix in fonts.items():element('FaceName',fn,ID=str(ix),Name=name)
    ss=element('StyleSheets',doc);st=element('StyleSheet',ss,ID='0',NameU='No Style',Name='No Style')
    for key,val in [('EnableFillProps',1),('EnableLineProps',1),('EnableTextProps',1),('LinePattern',1),('FillPattern',1)]:cell(st,key,val)
    element('DocumentSheet',doc,NameU='TheDoc',Name='TheDoc')
    pages=ET.Element(f'{{{VNS}}}Pages',nsmap={None:VNS,'r':RNS})
    types=ET.Element(f'{{{CT}}}Types',nsmap={None:CT})
    for ext,mime in [('rels','application/vnd.openxmlformats-package.relationships+xml'),('xml','application/xml'),('png','image/png')]:element('Default',types,ns=CT,Extension=ext,ContentType=mime)
    overrides=[('/visio/document.xml','application/vnd.ms-visio.drawing.main+xml'),
               ('/visio/pages/pages.xml','application/vnd.ms-visio.pages+xml'),
               ('/visio/windows.xml','application/vnd.ms-visio.windows+xml'),
               ('/docProps/core.xml','application/vnd.openxmlformats-package.core-properties+xml'),
               ('/docProps/app.xml','application/vnd.openxmlformats-officedocument.extended-properties+xml'),
               ('/docProps/custom.xml','application/vnd.openxmlformats-officedocument.custom-properties+xml')]
    def rels(items):
        r=ET.Element(f'{{{PKG}}}Relationships',nsmap={None:PKG})
        for rid,typ,target in items:element('Relationship',r,ns=PKG,Id=rid,Type=typ,Target=target)
        return xml_bytes(r)
    CP='http://schemas.openxmlformats.org/package/2006/metadata/core-properties';DC='http://purl.org/dc/elements/1.1/'
    core=ET.Element(f'{{{CP}}}coreProperties',nsmap={'cp':CP,'dc':DC})
    titles=[];hashes=[];page_sizes=[];package={};page_rel_items=[]
    shape_offset=0
    for i,(obj,base) in enumerate(zip(objs,bases)):
        W,H=obj['canvas']['width_px'],obj['canvas']['height_px']
        k=float(obj['canvas'].get('long_edge_pt',960))/72/max(W,H)
        pw,ph=W*k,H*k
        name=obj.get('figure_id') or f'Page{i+1}'
        titles.append(name);hashes.append(obj.get('source_sha256',''));page_sizes.append((pw,ph))
        pg=element('Page',pages,ID=str(i),NameU=name,Name=name,IsCustomNameU='1',IsCustomName='1')
        ps=element('PageSheet',pg)
        for key,val in [('PageWidth',pw),('PageHeight',ph),('PageScale',1),('DrawingScale',1)]:cell(ps,key,val,unit='IN')
        cell(ps,'DrawingSizeType',0);cell(ps,'DrawingScaleType',0)
        rid=f'rId{i+1}'
        element('Rel',pg,**{f'{{{RNS}}}id':rid})
        page_rel_items.append((rid,VR+'page',f'page{i+1}.xml'))
        content,media,image_rels=build_visio_page(obj,base,fonts,k,W,H,id_offset=shape_offset)
        shape_offset += len(obj['elements'])
        package[f'visio/pages/page{i+1}.xml']=xml_bytes(content)
        if image_rels:
            package[f'visio/pages/_rels/page{i+1}.xml.rels']=rels(image_rels)
        for filename,data in media.items():
            # 多页时加前缀，避免 media 文件名冲突。
            newname=f'p{i+1}_{filename}'
            package['visio/media/'+newname]=data
        if image_rels and media:
            remapped=[]
            for rid_img,typ,target in image_rels:
                old=target.rsplit('/',1)[-1]
                remapped.append((rid_img,typ,'../media/'+f'p{i+1}_{old}'))
            package[f'visio/pages/_rels/page{i+1}.xml.rels']=rels(remapped)
        overrides.append((f'/visio/pages/page{i+1}.xml','application/vnd.ms-visio.page+xml'))
    for part,mime in overrides:element('Override',types,ns=CT,PartName=part,ContentType=mime)
    element('title',core,ns=DC).text=titles[0] if len(titles)==1 else ' + '.join(titles)
    element('description',core,ns=DC).text='master_sha256='+('|'.join(hashes))
    package.update({
        '[Content_Types].xml':xml_bytes(types),
        '_rels/.rels':rels([('rId1',VR+'document','visio/document.xml'),
                            ('rId2','http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties','docProps/core.xml')]),
        'docProps/core.xml':xml_bytes(core),
        'visio/document.xml':xml_bytes(doc),
        'visio/_rels/document.xml.rels':rels([('rId1',VR+'pages','pages/pages.xml')]),
        'visio/pages/pages.xml':xml_bytes(pages),
        'visio/pages/_rels/pages.xml.rels':rels(page_rel_items),
    })
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in package.items():z.writestr(name,data)
    finalize_vsdx(Path(output), titles, page_sizes)
    check=inspect_vsdx(Path(output), len(objs))
    if not check['ok']:
        raise ValueError('VSDX 终检未通过:\n'+'\n'.join(check['errors']))


def load_manifests(paths:list[Path],skeleton=False):
    objs=[];bases=[]
    for manifest in paths:
        obj=load_json(manifest)
        errors=validate_manifest(obj,manifest.parent)
        if errors:raise ValueError(manifest.name+':\n'+'\n'.join(errors))
        if skeleton:obj=skeletonize(obj)
        objs.append(obj);bases.append(manifest.parent)
    if not objs:raise ValueError('至少需要一份 reconstruction 清单')
    return objs,bases


def write_suite(output_dir:Path,name:str,manifests:list[Path],objs:list[dict],targets:list[Path]):
    suite={
        'schema_version':'1.0','name':name,'pages':len(objs),
        'figures':[{
            'index':i+1,
            'figure_id':obj.get('figure_id') or f'Slide{i+1}',
            'manifest':str(manifests[i]),
            'source_image':obj.get('source_image'),
            'source_sha256':obj.get('source_sha256'),
            'canvas':{'width_px':obj['canvas']['width_px'],'height_px':obj['canvas']['height_px']},
        } for i,obj in enumerate(objs)],
        'pptx':str(targets[0]),'vsdx':str(targets[1]),
        'compatibility_rewrite':True,
    }
    internal=output_dir.parent/'internal'
    suite_path=(internal if internal.is_dir() else output_dir)/'suite.json'
    save_json(suite_path,suite)
    return suite_path


def rebuild(manifests,output_dir:Path,name:str,skeleton=False,overwrite=False):
    if isinstance(manifests,Path):manifests=[manifests]
    manifests=[Path(m).resolve() for m in manifests]
    objs,bases=load_manifests(manifests,skeleton)
    name=safe_name(name)
    suffix='_Skeleton' if skeleton else '_Final'
    targets=[output_dir/(name+suffix+'.pptx'),output_dir/(name+suffix+'.vsdx')]
    if not overwrite and any(t.exists() for t in targets):raise FileExistsError('输出已存在；归档后重试或明确 --overwrite')
    output_dir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='kk25-build-',dir=str(output_dir.parent)) as td:
        tmp=Path(td)
        export_pptx(objs,bases,tmp/targets[0].name)
        export_vsdx(objs,bases,tmp/targets[1].name)
        for t in targets:os.replace(tmp/t.name,t)
    suite_path=write_suite(output_dir,name,manifests,objs,targets)
    return {'backend':'manifest_native_basic_shapes','pages':len(objs),
            'source_sha256':[obj['source_sha256'] for obj in objs],
            'files':{str(t):sha256(t) for t in targets},
            'element_count':[len(obj['elements']) for obj in objs],
            'suite':str(suite_path),
            'native_application_verified':False,'render_verified':False,
            'note':'结构重建已生成；必须另外渲染与逐项核验，不能把此记录当作最终验收'}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--manifest',type=Path,nargs='+',action='append',required=True,
                    help='可重复；多份清单一并写入同一个 PPTX/VSDX')
    ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--name',default='Figure01_Overall');ap.add_argument('--skeleton',action='store_true');ap.add_argument('--overwrite',action='store_true')
    ap.add_argument('--record',type=Path);a=ap.parse_args()
    manifests=[p.resolve() for group in a.manifest for p in group]
    try:result=rebuild(manifests,a.output_dir.resolve(),a.name,a.skeleton,a.overwrite)
    except (ValueError,OSError,KeyError) as exc:ap.exit(2,str(exc)+'\n')
    if a.record:save_json(a.record,result)
    import json
    print(json.dumps(result,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
