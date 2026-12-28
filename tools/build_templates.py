#!/usr/bin/env python3
"""Build editable office templates from the v2.0 rules and tokens."""
from __future__ import annotations
import hashlib, json, os, shutil, struct, sys, tempfile, zipfile, zlib, uuid
from lxml import etree
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Inches, Mm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.dml.color import RGBColor as PptRGB
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches as PptInches, Pt as PptPt

ROOT=Path(__file__).resolve().parents[1]
TOKENS=ROOT/'design-system/v2.0/template-tokens.json'
RULES=ROOT/'design-system/v2.0/디자인규칙_확정안.md'
OUT=Path(os.environ.get('HBRLRG_TEMPLATE_OUT', ROOT/'templates'))
ASSETS=ROOT/'assets'
TOK=json.loads(TOKENS.read_text())
S=TOK['slide']; D=TOK['document']
VERSION=TOK['version']
BLUE=D['blue']; DARK=D['dark']; SLIDE_DARK=S['dark']; PARCH=D['parch']; INK='111111'; BODY='333333'; MUTED='666666'; HAIR='E3E3E3'; HEADER_RULE=D['header_rule_color']; WHITE='FFFFFF'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def normalize_office_archive(path):
    """Write OOXML entries in a stable order with fixed ZIP metadata."""
    path=Path(path)
    tmp=path.with_suffix(path.suffix+'.normalized')
    with zipfile.ZipFile(path, 'r') as src:
        entries=[(name,src.read(name)) for name in sorted(src.namelist())]
    with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as dst:
        dst.comment=b''
        for name,data in entries:
            info=zipfile.ZipInfo(name, date_time=(1980,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.create_system=3
            info.external_attr=(0o100644 << 16)
            info.internal_attr=0
            info.extra=b''
            info.comment=b''
            dst.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    tmp.replace(path)

def harden_word_fonts(path, lang):
    """Patch only styles.xml and theme1.xml, preserving every other OOXML part byte-for-byte."""
    W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    A='http://schemas.openxmlformats.org/drawingml/2006/main'
    east='Pretendard'
    latin='Inter'
    tmp=Path(path).with_suffix('.fontfix.tmp')
    with zipfile.ZipFile(path,'r') as zin, zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data=zin.read(info.filename)
            if info.filename=='word/styles.xml':
                root=etree.fromstring(data)
                ns={'w':W}
                for st in root.xpath('.//w:style',namespaces=ns):
                    rpr=st.find('{%s}rPr'%W)
                    if rpr is None: rpr=etree.SubElement(st,'{%s}rPr'%W)
                    rf=rpr.find('{%s}rFonts'%W)
                    if rf is None: rf=etree.Element('{%s}rFonts'%W); rpr.insert(0,rf)
                for rf in root.xpath('.//w:rFonts',namespaces=ns):
                    for key,val in [('ascii',latin),('hAnsi',latin),('eastAsia',east),('cs',east)]: rf.set('{%s}%s'%(W,key),val)
                    rf.attrib.pop('{%s}hint'%W,None)
                    for attr in list(rf.attrib):
                        if attr.rsplit('}',1)[-1].lower().endswith('theme'): del rf.attrib[attr]
                for rpr in root.xpath('.//w:rPr',namespaces=ns):
                    lang_node=rpr.find('{%s}lang'%W)
                    if lang_node is not None: rpr.remove(lang_node)
                data=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
            elif info.filename=='word/theme/theme1.xml':
                root=etree.fromstring(data)
                ns={'a':A}
                for branch in ('majorFont','minorFont'):
                    node=root.find('.//{%s}%s'%(A,branch))
                    if node is None: continue
                    for tag,val in (('latin',latin),('ea',east),('cs',latin)):
                        n=node.find('{%s}%s'%(A,tag))
                        if n is None: n=etree.SubElement(node,'{%s}%s'%(A,tag))
                        n.set('typeface',val)
                    hang=node.xpath('./a:font[@script="Hang"]',namespaces=ns)
                    if not hang:
                        hang=[etree.SubElement(node,'{%s}font'%A)]; hang[0].set('script','Hang')
                    for n in hang: n.set('typeface',east)
                data=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
            zout.writestr(info,data)
    tmp.replace(path)

def embed_word_fonts(path):
    """Embed the repository's OFL fonts using the OOXML obfuscated-font parts."""
    W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    P='http://schemas.openxmlformats.org/package/2006/relationships'
    CT='http://schemas.openxmlformats.org/package/2006/content-types'
    # Regular and SemiBold are mapped to Word's regular and bold slots.
    faces=[('Pretendard','regular','fonts/Pretendard-Regular.ttf'),
           ('Pretendard','bold','fonts/Pretendard-SemiBold.ttf'),
           ('Inter','regular','fonts/Inter-Regular.ttf'),
           ('Inter','bold','fonts/Inter-SemiBold.ttf')]
    src=[]
    for family,weight,rel in faces:
        p=ROOT/rel
        if not p.exists(): raise FileNotFoundError(p)
        src.append((family,weight,rel,p.read_bytes()))
    tmp=Path(path).with_suffix('.embed.tmp')
    with zipfile.ZipFile(path,'r') as zin:
        members={i.filename:(i,zin.read(i.filename)) for i in zin.infolist()}
    font_root=etree.fromstring(members['word/fontTable.xml'][1])
    settings=etree.fromstring(members['word/settings.xml'][1])
    content=etree.fromstring(members['[Content_Types].xml'][1])
    relname='word/_rels/fontTable.xml.rels'
    if relname in members: relroot=etree.fromstring(members[relname][1])
    else: relroot=etree.Element('{%s}Relationships'%P,nsmap={None:P})
    # Remove only our prior font entries/relationships so builds are repeatable.
    for node in list(font_root):
        if node.tag=='{%s}font'%W and node.get('{%s}name'%W) in ('Inter','Pretendard'):
            font_root.remove(node)
    for node in list(relroot):
        if node.get('Type','').endswith('/font'): relroot.remove(node)
    for node in list(content):
        if node.tag=='{%s}Default'%CT and node.get('Extension','').lower()=='odttf': content.remove(node)
    embedded=[]; font_nodes={}
    for index,(family,weight,rel,data) in enumerate(src,1):
        # Stable GUIDs keep regenerated templates byte-identical. OOXML's
        # obfuscated-font key applies the reversed 16-byte GUID to bytes 0..31.
        key_uuid=uuid.uuid5(uuid.NAMESPACE_URL,'hbrleelab/design/v'+VERSION+'/'+family+'/'+weight)
        key='{'+str(key_uuid).upper()+'}'
        key_bytes=key_uuid.bytes[::-1]
        obfuscated=bytearray(data)
        for i in range(32): obfuscated[i]^=key_bytes[i%16]
        target=f'fonts/font{index}.odttf'; part='word/'+target
        rid=f'rIdF{index}'
        rel=etree.SubElement(relroot,'{%s}Relationship'%P)
        rel.set('Id',rid); rel.set('Type','http://schemas.openxmlformats.org/officeDocument/2006/relationships/font'); rel.set('Target',target)
        font=font_nodes.get(family)
        if font is None:
            font=etree.SubElement(font_root,'{%s}font'%W); font.set('{%s}name'%W,family); font_nodes[family]=font
            charset=etree.SubElement(font,'{%s}charset'%W); charset.set('{%s}val'%W,'00')
            family_node=etree.SubElement(font,'{%s}family'%W); family_node.set('{%s}val'%W,'swiss')
            pitch=etree.SubElement(font,'{%s}pitch'%W); pitch.set('{%s}val'%W,'variable')
        tag='embedRegular' if weight=='regular' else 'embedBold'
        embed=etree.SubElement(font,'{%s}%s'%(W,tag)); embed.set('{%s}id'%R,rid); embed.set('{%s}fontKey'%W,key)
        embedded.append((part,bytes(obfuscated)))
    # Word requires these settings in CT_Settings schema order: after
    # printFormsData, or after zoom when the intervening optional settings are absent.
    for local in ('embedTrueTypeFonts','saveSubsetFonts'):
        for old in settings.findall('{%s}%s'%(W,local)): settings.remove(old)
    embed_setting=etree.Element('{%s}embedTrueTypeFonts'%W); embed_setting.set('{%s}val'%W,'true')
    subset_setting=etree.Element('{%s}saveSubsetFonts'%W); subset_setting.set('{%s}val'%W,'false')
    children=list(settings); insert_at=next((i+1 for i,n in enumerate(children) if n.tag=='{%s}printFormsData'%W),None)
    if insert_at is None: insert_at=next((i+1 for i,n in enumerate(children) if n.tag=='{%s}zoom'%W),0)
    settings.insert(insert_at,embed_setting); settings.insert(insert_at+1,subset_setting)
    default=etree.Element('{%s}Default'%CT); default.set('Extension','odttf'); default.set('ContentType','application/vnd.openxmlformats-officedocument.obfuscatedFont'); content.insert(0,default)
    members['word/fontTable.xml']=(members['word/fontTable.xml'][0],etree.tostring(font_root,encoding='UTF-8',xml_declaration=True,standalone=True))
    members['word/settings.xml']=(members['word/settings.xml'][0],etree.tostring(settings,encoding='UTF-8',xml_declaration=True,standalone=True))
    members['[Content_Types].xml']=(members['[Content_Types].xml'][0],etree.tostring(content,encoding='UTF-8',xml_declaration=True,standalone=True))
    if relname in members: info=members[relname][0]
    else: info=zipfile.ZipInfo(relname)
    members[relname]=(info,etree.tostring(relroot,encoding='UTF-8',xml_declaration=True,standalone=True))
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zout:
        for name,(info,data) in members.items(): zout.writestr(info,data)
        for name,data in embedded: zout.writestr(name,data)
    tmp.replace(path)

def set_font(run, name, size, color=INK, bold=False, italic=False):
    run.font.name=name; run.font.size=Pt(size); run.font.bold=bold; run.font.italic=italic
    run.font.color.rgb=RGBColor.from_string(color)
    rpr=run._element.get_or_add_rPr(); rfonts=rpr.rFonts
    if rfonts is None: rfonts=OxmlElement('w:rFonts'); rpr.insert(0,rfonts)
    for key,val in (('ascii','Inter'),('hAnsi','Inter'),('eastAsia','Pretendard'),('cs','Pretendard')): rfonts.set(qn('w:'+key),val)

def set_cell_margins(cell, top=0, start=0, bottom=0, end=0):
    tc=cell._tc; tcPr=tc.get_or_add_tcPr(); mar=tcPr.first_child_found_in('w:tcMar')
    if mar is None: mar=OxmlElement('w:tcMar'); tcPr.append(mar)
    for side,val in [('top',top),('start',start),('bottom',bottom),('end',end)]:
        node=mar.find(qn('w:'+side))
        if node is None: node=OxmlElement('w:'+side); mar.append(node)
        node.set(qn('w:w'),str(val)); node.set(qn('w:type'),'dxa')

def border(p, side='bottom', color=HAIR, sz='6', space='0'):
    pPr=p._p.get_or_add_pPr(); pBdr=pPr.find(qn('w:pBdr'))
    if pBdr is None: pBdr=OxmlElement('w:pBdr'); pPr.append(pBdr)
    el=OxmlElement('w:'+side); el.set(qn('w:val'),'single'); el.set(qn('w:sz'),sz); el.set(qn('w:space'),space); el.set(qn('w:color'),color); pBdr.append(el)

def no_table_borders(table):
    tblPr=table._tbl.tblPr; borders=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement('w:'+edge); e.set(qn('w:val'),'nil'); borders.append(e)
    tblPr.append(borders)

def make_rule_png(letterhead):
    """Rasterize the same 0.5 pt full-width gray separator for both document types."""
    dpi=1200; scale=dpi/25.4
    width_mm=174
    height_mm=D['header_rule_pt']*25.4/72
    w=round(width_mm*scale); h=round(height_mm*scale)
    rgba=bytes((*bytes.fromhex(HEADER_RULE),255))
    pixels=bytearray(rgba*w*h)
    def chunk(kind,data): return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    raw=b''.join(b'\0'+pixels[y*w*4:(y+1)*w*4] for y in range(h))
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')
    path=Path(tempfile.gettempdir())/'hbrlrg-document-header-rule.png'
    path.write_bytes(png); return path

def anchor_picture(run, x_mm, y_mm, width_mm, height_mm):
    """Turn an inline picture into a transparent page-positioned header decoration."""
    inline_nodes=run._r.xpath('./w:drawing/wp:inline')
    if not inline_nodes: raise ValueError('expected inline picture to anchor')
    inline=inline_nodes[0]; anchor=OxmlElement('wp:anchor')
    for key,val in [('distT','0'),('distB','0'),('distL','0'),('distR','0'),('simplePos','0'),('relativeHeight','0'),('behindDoc','1'),('locked','0'),('layoutInCell','0'),('allowOverlap','1')]: anchor.set(key,val)
    simple=OxmlElement('wp:simplePos'); simple.set('x','0'); simple.set('y','0'); anchor.append(simple)
    ph=OxmlElement('wp:positionH'); ph.set('relativeFrom','page'); off=OxmlElement('wp:posOffset'); off.text=str(round(x_mm*36000)); ph.append(off); anchor.append(ph)
    pv=OxmlElement('wp:positionV'); pv.set('relativeFrom','page'); off=OxmlElement('wp:posOffset'); off.text=str(round(y_mm*36000)); pv.append(off); anchor.append(pv)
    extent=OxmlElement('wp:extent'); extent.set('cx',str(round(width_mm*36000))); extent.set('cy',str(round(height_mm*36000))); anchor.append(extent)
    effect=OxmlElement('wp:effectExtent')
    for side in ('l','t','r','b'): effect.set(side,'0')
    anchor.append(effect); anchor.append(OxmlElement('wp:wrapNone'))
    for tag in ('wp:docPr','wp:cNvGraphicFramePr','a:graphic'):
        node=inline.find(qn(tag))
        if node is not None: anchor.append(node)
    inline.getparent().replace(inline,anchor)

def cell_bottom_border(cell, color, sz):
    tcPr=cell._tc.get_or_add_tcPr(); borders=tcPr.first_child_found_in('w:tcBorders')
    if borders is None: borders=OxmlElement('w:tcBorders'); tcPr.append(borders)
    edge=OxmlElement('w:bottom'); edge.set(qn('w:val'),'single'); edge.set(qn('w:sz'),str(sz)); edge.set(qn('w:color'),color); borders.append(edge)

def set_repeat_off(doc):
    settings=doc.settings._element
    update=OxmlElement('w:updateFields'); update.set(qn('w:val'),'true'); settings.append(update)

def add_paragraph(container, text='', size=10.5, font='Pretendard', color=BODY, bold=False, italic=False,
                  before=0, after=0, line=17.2, align=None):
    p=container.add_paragraph(); p.paragraph_format.space_before=Pt(before); p.paragraph_format.space_after=Pt(after)
    p.paragraph_format.line_spacing=Pt(line)
    if align is not None: p.alignment=align
    if text:
        r=p.add_run(text); set_font(r,font,size,color,bold,italic)
    return p

def header_block(doc, lang, letterhead):
    sec=doc.sections[0]; sec.header_distance=Mm(18); sec.footer_distance=Mm(24.73)
    h=sec.header; h.is_linked_to_previous=False
    lead=h.paragraphs[0]
    lead.paragraph_format.space_before=Pt(0); lead.paragraph_format.space_after=Pt(0); lead.paragraph_format.line_spacing=Pt(1)
    cols=2 if letterhead else 3
    table=h.add_table(rows=1, cols=cols, width=Mm(174)); table.alignment=WD_TABLE_ALIGNMENT.CENTER; table.autofit=False
    widths=[Mm(29),Mm(145)] if letterhead else [Mm(31.5),Mm(11.5),Mm(131)]
    for col,w in zip(table.columns,widths): col.width=w
    no_table_borders(table)
    left,right=table.rows[0].cells[0],table.rows[0].cells[-1]
    for c,w in zip(table.rows[0].cells,widths): c.width=w
    left.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    right.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for c in table.rows[0].cells:
        set_cell_margins(c)
        cp=c.paragraphs[0]; cp.paragraph_format.space_before=Pt(0); cp.paragraph_format.space_after=Pt(0)
    left.text=''
    p=left.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after=Pt(0)
    p.paragraph_format.space_before=Pt((D['letterhead_emblem_y_mm']-sec.header_distance.mm)*72/25.4 if letterhead else 0)
    # Keep the paragraph's line box automatic so Word and LibreOffice can expand
    # around the inline emblem/logo; an exact-height box clips the artwork.
    p.paragraph_format.line_spacing=1.0
    if letterhead:
        p.add_run().add_picture(str(ASSETS/'unist-emblem.png'),width=Mm(D['letterhead_emblem_box_mm']),height=Mm(D['letterhead_emblem_box_mm']))
    else:
        run=p.add_run(); run.add_picture(str(ROOT/D['plain_header_logo_asset']),width=Mm(D['plain_header_logo_width_mm']))
        # Position the logo relative to the page; negative paragraph spacing did not move it in Office.
        anchor_picture(run,D['plain_header_logo_anchor_x_mm'],D['plain_header_logo_anchor_y_mm'],D['plain_header_logo_width_mm'],31*708/2400)
    right.text=''; p=right.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.RIGHT; p.paragraph_format.space_after=Pt(0); p.paragraph_format.line_spacing=Pt(9.2) if not letterhead else 1.0
    if letterhead and lang=='en': lines=[('Han-Bo-Ram Lee',24,INK,False),('Professor, Graduate School of Semiconductor Materials & Devices Engineering',9.2,DARK,False),('Ulsan National Institute of Science and Technology (UNIST)',9.2,DARK,False),('052-217-3218, hbrlee@unist.ac.kr, https://hbrl-research.group',7.4,MUTED,False),('Executive Editor, Chemistry of Materials, ACS Publications',8.2,DARK,False),('(919) 650-1459, (202) 350-3293, lee-office@cm.acs.org, http://pubs.acs.org/journal/cmatex',6.8,MUTED,False)]
    elif letterhead: lines=[('이한보람',24,INK,False),('울산과학기술원(UNIST) 반도체소재부품대학원 교수',9.2,DARK,False),('052-217-3218, hbrlee@unist.ac.kr, https://hbrl-research.group',7.4,MUTED,False),('Executive Editor, Chemistry of Materials, ACS Publications',8.2,DARK,False),('(919) 650-1459, (202) 350-3293, lee-office@cm.acs.org, http://pubs.acs.org/journal/cmatex',6.8,MUTED,False)]
    elif lang=='en': lines=[('https://hbrl-research.group',D['plain_header_contact_pt'],D['plain_header_contact_color'],False),('hbrlee@unist.ac.kr',D['plain_header_contact_pt'],D['plain_header_contact_color'],False)]
    else: lines=[('https://hbrl-research.group',D['plain_header_contact_pt'],D['plain_header_contact_color'],False),('hbrlee@unist.ac.kr',D['plain_header_contact_pt'],D['plain_header_contact_color'],False)]
    p.clear()
    for i,(txt,sz,col,bold) in enumerate(lines):
        if i: p.add_run().add_break()
        r=p.add_run(txt); set_font(r,'Inter' if not letterhead or lang=='en' or i>=3 else 'Pretendard',sz,col,bold)
    # These decorative rules are anchored to the page, not flowing table rows:
    # Word/LibreOffice otherwise add default cell line-height and move both the
    # rule and the body down by several millimetres.
    p=h.add_paragraph(); p.paragraph_format.space_before=Pt(0); p.paragraph_format.space_after=Pt(0); p.paragraph_format.line_spacing=Pt(1)
    line_path=make_rule_png(letterhead); line_w=174; line_h=D['header_rule_pt']*25.4/72
    line_center=D['letterhead_rule_y_mm'] if letterhead else D['plain_header_rule_y_mm']
    line_y=line_center-line_h/2
    run=p.add_run(); run.add_picture(str(line_path),width=Mm(line_w),height=Mm(line_h))
    anchor_picture(run,18,line_y,line_w,line_h)
    sec.top_margin=Mm(58.1); sec.bottom_margin=Mm(24.73); sec.left_margin=Mm(18); sec.right_margin=Mm(18)

def footer_block(doc, lang, letterhead):
    f=doc.sections[0].footer; f.is_linked_to_previous=False
    doc.sections[0].footer_distance=Mm(24.73)
    p=f.paragraphs[0]; p.paragraph_format.space_after=Pt(0); p.paragraph_format.space_before=Pt(0); p.paragraph_format.line_spacing=Pt(1)
    border(p,'top',HAIR,'4','0'); p.add_run(' ').font.size=Pt(1)
    p=add_paragraph(f, 'HBRL RESEARCH GROUP · GRADUATE SCHOOL OF SEMICONDUCTOR MATERIALS & DEVICES ENGINEERING',6.6,'Inter',MUTED,after=0,line=9,align=WD_ALIGN_PARAGRAPH.LEFT)
    p=add_paragraph(f, 'UNIST (ULSAN NATIONAL INSTITUTE OF SCIENCE AND TECHNOLOGY)',6.6,'Inter',MUTED,after=0,line=9,align=WD_ALIGN_PARAGRAPH.LEFT)

def build_doc(lang, letterhead):
    doc=Document(); sec=doc.sections[0]
    sec.page_width=Mm(210); sec.page_height=Mm(297)
    header_block(doc,lang,letterhead); footer_block(doc,lang,letterhead)
    style=doc.styles['Normal']; style.font.name='Inter' if lang=='en' else 'Pretendard'; style.font.size=Pt(10.5); style.font.color.rgb=RGBColor.from_string(BODY)
    style._element.rPr.rFonts.set(qn('w:eastAsia'),'Pretendard' if lang=='ko' else 'Inter')
    style.paragraph_format.line_spacing=Pt(17.2); style.paragraph_format.space_after=Pt(11.7)
    for name,size in [('Title',13),('Heading 1',13),('Heading 2',11)]:
        st=doc.styles[name]; st.font.name='Inter' if lang=='en' else 'Pretendard'; st.font.size=Pt(size); st.font.bold=True; st.font.color.rgb=RGBColor.from_string(DARK)
        st._element.rPr.rFonts.set(qn('w:eastAsia'),'Pretendard' if lang=='ko' else 'Inter')
    add_bullet_list_styles(doc,lang)
    if lang=='en':
        date='December 14, 2026'; recipient='Admissions Committee\nExample University\nProfessor Gildong Hong'; eyebrow='FICTIONAL SAMPLE · DESIGN REVIEW ONLY'; title='Letter of Recommendation'; sal='Dear Professor Hong,'
        paras=["This fictional sample recommends Minseo Kim for admission to the graduate program in semiconductor materials at Example University. It is provided only to demonstrate the editable Word template.","In this fictional example, Minseo demonstrates a strong grasp of materials science, careful experimental planning, and clear communication with collaborators. These details are placeholders and do not describe a real candidate.","Please replace this text with an evidence-based assessment of the candidate’s preparation, research contributions, and fit for the program."]
        close='Sincerely,'; signature='Han-Bo-Ram Lee, Ph.D.'; role='Professor, Graduate School of Semiconductor Materials & Devices Engineering'
    else:
        date='2026년 12월 14일'; recipient='예시대학교 반도체소재학과\n홍길동 교수님 귀하'; eyebrow='가상 예시 · 디자인 검토용'; title='추천서'; sal='홍길동 교수님께,'
        paras=['이 문서는 편집 가능한 Word 템플릿의 디자인 검토를 위한 가상 예시입니다. 가상의 지원자 김민서 씨를 예시대학교 반도체소재 대학원 과정에 추천하는 형식을 보여 줍니다.','김 씨는 소재 과학의 기초를 성실히 익히고 실험 계획과 기록을 꼼꼼히 수행하는 것으로 설정했습니다. 예상과 다른 결과가 나왔을 때 근거를 확인하고 관찰 내용을 동료와 명확하게 공유하는 사례를 넣었습니다.','실제 문서를 작성할 때에는 지원자의 구체적인 연구 경험과 평가 근거로 이 문장을 바꾸어 주십시오.']
        close='감사합니다.'; signature='이한보람'; role='울산과학기술원(UNIST) 반도체소재부품대학원 교수'
    font='Inter' if lang=='en' else 'Pretendard'
    add_paragraph(doc,date,10,font,MUTED,after=4,line=14)
    p=add_paragraph(doc,'',10.2,font,DARK,after=7,line=14)
    for i,line in enumerate(recipient.split('\n')):
        if i: p.add_run().add_break()
        set_font(p.add_run(line),font,10.2,DARK)
    add_paragraph(doc,eyebrow,8,font,BLUE,bold=True,after=2,line=11)
    p=add_paragraph(doc,title,13,font,DARK,bold=True,after=5,line=18); p.style='Title'
    add_paragraph(doc,sal,11,font,INK,bold=True,after=8,line=16)
    for text in paras: add_paragraph(doc,text,10.5,font,BODY,after=11.7,line=17.2)
    add_paragraph(doc,close,11,font,INK,after=14,line=16)
    add_paragraph(doc,signature,11,font,INK,bold=True,after=0,line=15)
    add_paragraph(doc,role,9,font,MUTED,after=0,line=13)
    doc.core_properties.title=('Letter of Recommendation Template' if lang=='en' else '추천서 템플릿') + (' · Letterhead' if letterhead else ' · Plain')
    doc.core_properties.subject=f'HBRLRG design system v{VERSION} draft; fictional editable example'
    doc.core_properties.author='HBRL Research Group'
    path=OUT/f"hbrlrg-letter-{lang}-{'letterhead' if letterhead else 'plain'}-v{VERSION}.docx"
    doc.save(path); harden_word_fonts(path,lang); embed_word_fonts(path); return path

def add_bullet_list_styles(doc,lang):
    """Embed a native, editable three-level Word bullet list in a template."""
    from docx.oxml.ns import nsmap
    W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    q=lambda name: '{%s}%s'%(W,name)
    numbering=doc.part.numbering_part.element
    existing_abs=[int(n.get(q('abstractNumId'))) for n in numbering.findall(q('abstractNum')) if n.get(q('abstractNumId')) is not None]
    existing_num=[int(n.get(q('numId'))) for n in numbering.findall(q('num')) if n.get(q('numId')) is not None]
    abstract_id=max(existing_abs,default=-1)+1
    num_id=max(existing_num,default=0)+1
    abstract=OxmlElement('w:abstractNum'); abstract.set(q('abstractNumId'),str(abstract_id))
    multi=OxmlElement('w:multiLevelType'); multi.set(q('val'),'multilevel'); abstract.append(multi)
    bullet_cfg=D['bullet_list']['levels']
    bullet_chars=[item['marker'] for item in bullet_cfg]
    colors=[item['marker_color'] for item in bullet_cfg]
    text_colors=[item['text_color'] for item in bullet_cfg]
    sizes=[round(item['font_size_pt']*2) for item in bullet_cfg]
    left_twips=[round(item['left_indent_mm']*56.6929) for item in bullet_cfg]
    hanging_twips=[round(item['hanging_mm']*56.6929) for item in bullet_cfg]
    for level in range(3):
        lvl=OxmlElement('w:lvl'); lvl.set(q('ilvl'),str(level))
        for tag,val in [('start','1'),('numFmt','bullet')]:
            child=OxmlElement('w:'+tag); child.set(q('val'),val); lvl.append(child)
        pstyle=OxmlElement('w:pStyle'); pstyle.set(q('val'),f'HBRLBullet{level+1}'); lvl.append(pstyle)
        suff=OxmlElement('w:suff'); suff.set(q('val'),'tab'); lvl.append(suff)
        text=OxmlElement('w:lvlText'); text.set(q('val'),bullet_chars[level]); lvl.append(text)
        jc=OxmlElement('w:lvlJc'); jc.set(q('val'),'left'); lvl.append(jc)
        ppr=OxmlElement('w:pPr')
        tabs=OxmlElement('w:tabs'); tab=OxmlElement('w:tab'); tab.set(q('val'),'num'); tab.set(q('pos'),str(left_twips[level])); tabs.append(tab); ppr.append(tabs)
        ind=OxmlElement('w:ind'); ind.set(q('left'),str(left_twips[level])); ind.set(q('hanging'),str(hanging_twips[level]))
        spacing=OxmlElement('w:spacing'); spacing.set(q('before'),str(round(bullet_cfg[level]['space_before_pt']*20))); spacing.set(q('after'),str(round(bullet_cfg[level]['space_after_pt']*20))); ppr.append(spacing); ppr.append(ind)
        lvl.append(ppr)
        rpr=OxmlElement('w:rPr')
        fonts=OxmlElement('w:rFonts')
        for attr,value in [('ascii','Inter'),('hAnsi','Inter'),('cs','Pretendard'),('eastAsia','Pretendard')]: fonts.set(q(attr),value)
        rpr.append(fonts)
        color=OxmlElement('w:color'); color.set(q('val'),colors[level]); rpr.append(color)
        sz=OxmlElement('w:sz'); sz.set(q('val'),str(sizes[level])); rpr.append(sz)
        # No w:position here: LibreOffice renders raised list markers as small
        # superscripts. The glyphs already sit at mid-height on the baseline.
        lvl.append(rpr); abstract.append(lvl)
    # CT_Numbering requires every abstractNum before the first num.
    # A list level can be linked to one style only, so the semibold parent style
    # gets its own copy of the list. Without that link its marker is not drawn.
    from copy import deepcopy
    parent_abstract=deepcopy(abstract)
    abstract.set(q('abstractNumId'),str(abstract_id+1))
    for i,lvl in enumerate(parent_abstract.findall(q('lvl'))):
        link=lvl.find(q('pStyle'))
        if i==0: link.set(q('val'),'HBRLBullet1Parent')
        else: lvl.remove(link)
    first_num=numbering.find(q('num'))
    for node in (parent_abstract,abstract):
        if first_num is None: numbering.append(node)
        else: first_num.addprevious(node)
    num=OxmlElement('w:num'); num.set(q('numId'),str(num_id))
    absref=OxmlElement('w:abstractNumId'); absref.set(q('val'),str(abstract_id+1)); num.append(absref); numbering.append(num)
    parent_num_id=num_id+1
    num=OxmlElement('w:num'); num.set(q('numId'),str(parent_num_id))
    absref=OxmlElement('w:abstractNumId'); absref.set(q('val'),str(abstract_id)); num.append(absref); numbering.append(num)
    # Named paragraph styles are visible in Word's style menu. Applying level 1
    # starts a native list; Tab demotes and Shift+Tab promotes at paragraph start.
    # Spacing and indents are written on each style because Normal's 11.7 pt
    # paragraph gap would otherwise win over the numbering-level values.
    def list_format(style,level,list_id=None):
        cfg=bullet_cfg[level]; pf=style.paragraph_format
        ppr=style._element.get_or_add_pPr()
        for old in ppr.findall(q('contextualSpacing')): ppr.remove(old)
        if list_id is not None:
            numpr=ppr.get_or_add_numPr()
            for old in list(numpr): numpr.remove(old)
            ilvl=OxmlElement('w:ilvl'); ilvl.set(q('val'),str(level)); numpr.append(ilvl)
            nref=OxmlElement('w:numId'); nref.set(q('val'),str(list_id)); numpr.append(nref)
        pf.space_before=Pt(cfg['space_before_pt']); pf.space_after=Pt(cfg['space_after_pt'])
        pf.line_spacing=Pt(cfg['line_pt'])
        ind=ppr.get_or_add_ind(); ind.set(q('left'),str(left_twips[level])); ind.set(q('hanging'),str(hanging_twips[level]))
    for level in range(3):
        name=f'HBRL Bullet {level+1}'
        try: style=doc.styles[name]
        except KeyError: style=doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
        style.base_style=doc.styles['Normal']
        style.font.name='Inter' if lang=='en' else 'Pretendard'
        style.font.size=Pt(sizes[level]/2)
        style.font.color.rgb=RGBColor.from_string(text_colors[level])
        style._element.rPr.rFonts.set(qn('w:eastAsia'),'Pretendard' if lang=='ko' else 'Inter')
        list_format(style,level,num_id)
    parent_name='HBRL Bullet 1 Parent'
    try: parent_style=doc.styles[parent_name]
    except KeyError: parent_style=doc.styles.add_style(parent_name,WD_STYLE_TYPE.PARAGRAPH)
    parent_style.base_style=doc.styles['Normal']
    parent_style.font.size=Pt(sizes[0]/2)
    parent_style.font.color.rgb=RGBColor.from_string(text_colors[0])
    parent_style.font.bold=True
    list_format(parent_style,0,parent_num_id)
    # Word's built-in numbered list shares level 1's left line and spacing.
    number_style=doc.styles['List Number']; list_format(number_style,0)

def add_shape(slide,typ,x,y,w,h,fill,line=None):
    sh=slide.shapes.add_shape(typ,PptInches(x/72),PptInches(y/72),PptInches(w/72),PptInches(h/72))
    sh.fill.solid(); sh.fill.fore_color.rgb=PptRGB.from_string(fill)
    sh.line.fill.background() if line is None else None
    if line: sh.line.color.rgb=PptRGB.from_string(line); sh.line.width=PptPt(0.75)
    return sh

def add_text(slide,text,x,y,w,h,size,color,font='Inter',bold=False,align=PP_ALIGN.LEFT,margin=0):
    sh=slide.shapes.add_textbox(PptInches(x/72),PptInches(y/72),PptInches(w/72),PptInches(h/72)); tf=sh.text_frame; tf.clear(); tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=PptPt(margin)
    tf.vertical_anchor=MSO_ANCHOR.MIDDLE
    for n,line in enumerate(text.split('\n')):
        p=tf.paragraphs[0] if n==0 else tf.add_paragraph(); p.alignment=align
        run=p.add_run(); run.text=line; run.font.name=font; run.font.size=PptPt(size); run.font.bold=bold; run.font.color.rgb=PptRGB.from_string(color)
        run._r.get_or_add_rPr().set('lang','ko-KR' if font=='Pretendard' else 'en-US')
    return sh

def add_slide_bullet(slide,text,x,y,level):
    """Editable slide bullet using the same three markers as document lists."""
    sizes=S['bullet_list']['font_size_pt']; indents=S['bullet_list']['indent_pt']
    marker_colors=S['bullet_list']['marker_colors']; marker_x=x+indents[level]
    size=sizes[level]; marker_size=[8,7,8][level]
    center_y=y+(size+14)/2
    if level==0:
        add_shape(slide,MSO_SHAPE.RECTANGLE,marker_x,center_y-marker_size/2,marker_size,marker_size,marker_colors[level])
    elif level==1:
        add_shape(slide,MSO_SHAPE.RECTANGLE,marker_x,center_y-1,12,2,marker_colors[level])
    else:
        add_shape(slide,MSO_SHAPE.OVAL,marker_x,center_y-marker_size/2,marker_size,marker_size,WHITE,marker_colors[level])
    return add_text(slide,text,marker_x+20,y,650,size+14,size,BODY,font=S['font_ko'])

def build_deck():
    prs=Presentation(); prs.slide_width=PptInches(13.3333333333); prs.slide_height=PptInches(7.5)
    blank=prs.slide_layouts[6]
    # Slide 1 cover: complete 960x540pt composition, all native editable objects.
    sl=prs.slides.add_slide(blank); add_shape(sl,MSO_SHAPE.RECTANGLE,0,0,960,540,SLIDE_DARK)
    sl.shapes.add_picture(str(ASSETS/'logo/hbrlrg-horizontal-reverse.png'),PptInches(50.228/72),PptInches(46.228/72),width=PptInches(117.264/72),height=PptInches(34.593/72))
    add_text(sl,'INVITED RESEARCH SEMINAR',60,108,840,18,12,'CFD8E5',bold=True)
    add_text(sl,'A sample cover title\nfor editable research slides',60,136,840,100,32,WHITE,bold=True)
    add_text(sl,'Use this 16:9 master as a starting point',60,234,840,26,17,'CFD8E5')
    for i,(x,label) in enumerate(zip([60,210,360,510],['THEORY','MATERIALS','PROCESS','DEVICES'])):
        add_shape(sl,MSO_SHAPE.RECTANGLE,x,288,118,1.5,'43C1C3' if i==0 else '1C3570')
        add_text(sl,label,x,295,130,18,12,'CFD8E5')
    add_text(sl,'Han-Bo-Ram Lee',60,390,400,22,16,WHITE,bold=True)
    sl.shapes.add_picture(str(ASSETS/'logo/unist-wordmark-onnavy.png'),PptInches(59.413/72),PptInches(427.413/72),width=PptInches(117.333/72),height=PptInches(44.939/72))
    add_text(sl,'Professor, Graduate School of\nSemiconductor Materials & Devices Engineering',192.277,428,235.723,44,11.5,'CFD8E5')
    add_shape(sl,MSO_SHAPE.RECTANGLE,452,428,1.5,44,'1C3570')
    sl.shapes.add_picture(str(ASSETS/'cm-logo-onnavy.png'),PptInches(458.784/72),PptInches(394.486/72),width=PptInches(222.054/72),height=PptInches(111.027/72))
    add_text(sl,'Executive Editor, Chemistry of Materials\nACS Publications',678.568,428,221.432,44,11.5,'CFD8E5')
    # Slide 2 body
    sl=prs.slides.add_slide(blank); add_shape(sl,MSO_SHAPE.RECTANGLE,0,0,960,540,WHITE)
    add_text(sl,'01  ·  RESEARCH QUESTION',60,42,840,22,10,BLUE,bold=True)
    add_text(sl,'Build the slide around one clear idea',60,68,840,40,26,INK,bold=True)
    add_text(sl,'State the takeaway first, then use evidence to support it.',60,112,840,25,14,BODY)
    add_slide_bullet(sl,'One clear takeaway',76,184,0)
    add_slide_bullet(sl,'Evidence that supports the claim',108,232,1)
    add_slide_bullet(sl,'Source, condition, and method',140,280,2)
    add_shape(sl,MSO_SHAPE.ROUNDED_RECTANGLE,60,390,840,62,PARCH)
    add_text(sl,'TAKEAWAY',76,404,110,22,9,BLUE,bold=True)
    add_text(sl,'Keep one conclusion visible at the end of the evidence path.',192,400,690,36,13,INK)
    add_text(sl,'HBRLRG  ·  RESEARCH GROUP',60,500,500,12,8,MUTED)
    add_text(sl,'02',858,497,42,16,8,MUTED,align=PP_ALIGN.RIGHT)
    # Slide 3 section divider
    sl=prs.slides.add_slide(blank); add_shape(sl,MSO_SHAPE.RECTANGLE,0,0,960,540,SLIDE_DARK)
    add_shape(sl,MSO_SHAPE.OVAL,60,174,7,7,'43C1C3')
    add_text(sl,'PART 02',60,204,840,22,12,'CFD8E5',bold=True)
    add_text(sl,'From measured films\nto designed interfaces',60,236,840,100,32,WHITE,bold=True)
    add_text(sl,'Section divider · replace label and title',60,344,840,24,14,'CFD8E5')
    # Slide 4 closing
    sl=prs.slides.add_slide(blank); add_shape(sl,MSO_SHAPE.RECTANGLE,0,0,960,540,SLIDE_DARK)
    sl.shapes.add_picture(str(ASSETS/'logo/hbrlrg-horizontal-reverse.png'),PptInches(50.228/72),PptInches(46.228/72),width=PptInches(117.264/72),height=PptInches(34.593/72))
    add_text(sl,'Thank you',60,162,840,60,32,WHITE,bold=True)
    add_text(sl,'Questions and discussion',60,226,840,26,17,'CFD8E5')
    sl.shapes.add_picture(str(ASSETS/'logo/unist-wordmark-onnavy.png'),PptInches(59.413/72),PptInches(427.413/72),width=PptInches(117.333/72),height=PptInches(44.939/72))
    add_text(sl,'Professor, Graduate School of\nSemiconductor Materials & Devices Engineering',192.277,428,235.723,44,11.5,'CFD8E5')
    add_shape(sl,MSO_SHAPE.RECTANGLE,452,428,1.5,44,'1C3570')
    sl.shapes.add_picture(str(ASSETS/'cm-logo-onnavy.png'),PptInches(458.784/72),PptInches(394.486/72),width=PptInches(222.054/72),height=PptInches(111.027/72))
    add_text(sl,'Executive Editor, Chemistry of Materials\nACS Publications',678.568,428,221.432,44,11.5,'CFD8E5')
    prs.core_properties.title=f'HBRLRG Editable Slide Template v{VERSION} draft'
    prs.core_properties.subject=f'Generated from v{VERSION} rules and tokens'
    prs.save(OUT/f'hbrlrg-slides-v{VERSION}.pptx')

def main():
    OUT.mkdir(exist_ok=True)
    docs=[build_doc(lang,letter) for lang in ('ko','en') for letter in (True,False)]
    build_deck()
    deck=OUT/f'hbrlrg-slides-v{VERSION}.pptx'
    for office_file in docs+[deck]:
        normalize_office_archive(office_file)
    manifest={
      'version':TOK['version'],'rules':{'path':str(RULES.relative_to(ROOT)),'sha256':sha(RULES)},
      'tokens':{'path':str(TOKENS.relative_to(ROOT)),'sha256':sha(TOKENS)},
      'builder':{'path':'tools/build_templates.py','sha256':sha(__file__)},
      'assets':{p.relative_to(ROOT).as_posix():sha(p) for p in [ASSETS/'logo/hbrlrg-horizontal.png',ASSETS/'logo/hbrlrg-horizontal-blue.png',ASSETS/'logo/hbrlrg-horizontal-reverse.png',ASSETS/'unist-emblem.png',ASSETS/'logo/unist-wordmark-onnavy.png',ASSETS/'cm-logo-onnavy.png']},
      'outputs':{p.name:sha(p) for p in docs+[deck]}}
    (OUT/'template-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print('\n'.join(str(p) for p in docs+[deck]))
if __name__=='__main__': main()
