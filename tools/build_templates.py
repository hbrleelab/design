#!/usr/bin/env python3
"""Build editable office templates from the current rules and tokens."""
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
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Pt as PptPt

ROOT=Path(__file__).resolve().parents[1]
RULES_DIR=ROOT/'design-system/v2.1'
TOKENS=RULES_DIR/'template-tokens.json'
RULES=RULES_DIR/'디자인규칙_확정안.md'
COMPONENTS=next(d for d in (RULES_DIR/'components',ROOT/'design-system/v2.0/components') if d.exists())
OUT=Path(os.environ.get('HBRLRG_TEMPLATE_OUT', ROOT/'templates'))
ASSETS=ROOT/'assets'
TOK=json.loads(TOKENS.read_text())
S=TOK['slide']; D=TOK['document']
VERSION=TOK['version']
BLUE=D['blue']; DARK=D['dark']; SLIDE_DARK=S['dark']; PARCH=D['parch']; INK='111111'; BODY='333333'; MUTED='666666'; HAIR='E3E3E3'; HEADER_RULE=D['header_rule_color']; WHITE='FFFFFF'

FS=D['font_sizes_pt']
# Office theme slots, all taken from the palette table in the rules.
THEME_COLORS={'dk1':INK,'lt1':WHITE,'dk2':SLIDE_DARK,'lt2':PARCH,'accent1':BLUE,'accent2':MUTED,'accent3':'4F94EC','accent4':'7DB1F2','accent5':'CFD8E5','accent6':'1C3570','hlink':BLUE,'folHlink':'1C3570'}
A_NS='http://schemas.openxmlformats.org/drawingml/2006/main'
def set_theme_colors(root):
    scheme=root.find('.//{%s}clrScheme'%A_NS); scheme.set('name','HBRLRG')
    for slot,value in THEME_COLORS.items():
        node=scheme.find('{%s}%s'%(A_NS,slot))
        for old in list(node): node.remove(old)
        etree.SubElement(node,'{%s}srgbClr'%A_NS).set('val',value)

def flatten_theme(root):
    """Flat fills, one 1.5 pt line, and no shadow or gradient for new shapes."""
    fmt=root.find('.//{%s}fmtScheme'%A_NS); fmt.set('name','HBRLRG flat')
    ph='<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    for tag,item in (('fillStyleLst',ph),('lnStyleLst','<a:ln w="19050" cap="flat" cmpd="sng" algn="ctr">%s<a:prstDash val="solid"/></a:ln>'%ph),
                     ('effectStyleLst','<a:effectStyle><a:effectLst/></a:effectStyle>'),('bgFillStyleLst',ph)):
        old=fmt.find('{%s}%s'%(A_NS,tag)); old.getparent().replace(old,etree.fromstring('<a:%s xmlns:a="%s">%s</a:%s>'%(tag,A_NS,item*3,tag)))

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
            if info.filename in ('word/styles.xml','word/stylesWithEffects.xml'):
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
                recolor_word_styles(root,W)
                for rpr in root.xpath('.//w:rPr',namespaces=ns):
                    lang_node=rpr.find('{%s}lang'%W)
                    if lang_node is not None: rpr.remove(lang_node)
                data=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
            elif info.filename=='word/theme/theme1.xml':
                root=etree.fromstring(data)
                ns={'a':A}
                set_theme_colors(root); flatten_theme(root)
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

def recolor_word_styles(root,W):
    """Store the HBRLRG theme colour next to every themeColor reference.
    Word reads the theme; LibreOffice reads the stored value, so both must agree."""
    slots={'text1':'dk1','dark1':'dk1','background1':'lt1','light1':'lt1','text2':'dk2','dark2':'dk2','background2':'lt2','light2':'lt2','hyperlink':'hlink','followedHyperlink':'folHlink'}
    q=lambda n:'{%s}%s'%(W,n)
    for el in root.iter():
        for theme,shade,tint,plain in (('themeColor','themeShade','themeTint','val' if el.tag==q('color') else 'color'),('themeFill','themeFillShade','themeFillTint','fill')):
            name=el.get(q(theme))
            if not name: continue
            rgb=[int(THEME_COLORS[slots.get(name,name)][i:i+2],16) for i in (0,2,4)]
            if el.get(q(shade)): k=int(el.get(q(shade)),16)/255; rgb=[c*k for c in rgb]
            if el.get(q(tint)): k=int(el.get(q(tint)),16)/255; rgb=[c*k+255*(1-k) for c in rgb]
            el.set(q(plain),''.join('%02X'%round(c) for c in rgb))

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
    sec=doc.sections[0]; sec.header_distance=Mm(18); sec.footer_distance=Mm(D['footer_distance_mm'])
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
    p.paragraph_format.space_before=Pt(0)
    # Keep the paragraph's line box automatic so Word and LibreOffice can expand
    # around the inline emblem/logo; an exact-height box clips the artwork.
    p.paragraph_format.line_spacing=1.0
    if letterhead:
        p.add_run().add_picture(str(ASSETS/'unist-emblem.png'),width=Mm(D['letterhead_emblem_box_mm']),height=Mm(D['letterhead_emblem_box_mm']))
        anchor_picture(p.runs[-1],D['letterhead_emblem_x_mm'],D['letterhead_emblem_y_mm'],D['letterhead_emblem_box_mm'],D['letterhead_emblem_box_mm'])
    else:
        run=p.add_run(); run.add_picture(str(ROOT/D['plain_header_logo_asset']),width=Mm(D['plain_header_logo_width_mm']))
        # Position the logo relative to the page; negative paragraph spacing did not move it in Office.
        anchor_picture(run,D['plain_header_logo_anchor_x_mm'],D['plain_header_logo_anchor_y_mm'],D['plain_header_logo_width_mm'],31*708/2400)
    right.text=''; p=right.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.RIGHT; p.paragraph_format.space_after=Pt(0); p.paragraph_format.line_spacing=Pt(9.2) if not letterhead else 1.0
    if letterhead and lang=='en': lines=[('Han-Bo-Ram Lee',24,INK,False),('Professor, Graduate School of Semiconductor Materials & Devices Engineering',FS['letterhead_affiliation'],DARK,False),('Ulsan National Institute of Science and Technology (UNIST)',FS['letterhead_affiliation'],DARK,False),('052-217-3218, hbrlee@unist.ac.kr, https://hbrl-research.group',FS['letterhead_contact_primary'],MUTED,False),('Executive Editor, Chemistry of Materials, ACS Publications',FS['letterhead_role'],DARK,False),('(919) 650-1459, (202) 350-3293, lee-office@cm.acs.org, http://pubs.acs.org/journal/cmatex',FS['letterhead_contact_secondary'],MUTED,False)]
    elif letterhead: lines=[('이한보람',24,INK,False),('울산과학기술원(UNIST) 반도체소재부품대학원 교수',FS['letterhead_affiliation'],DARK,False),('052-217-3218, hbrlee@unist.ac.kr, https://hbrl-research.group',FS['letterhead_contact_primary'],MUTED,False),('Executive Editor, Chemistry of Materials, ACS Publications',FS['letterhead_role'],DARK,False),('(919) 650-1459, (202) 350-3293, lee-office@cm.acs.org, http://pubs.acs.org/journal/cmatex',FS['letterhead_contact_secondary'],MUTED,False)]
    elif lang=='en': lines=[('https://hbrl-research.group',FS['plain_contact'],D['plain_header_contact_color'],False),('hbrlee@unist.ac.kr',FS['plain_contact'],D['plain_header_contact_color'],False)]
    else: lines=[('https://hbrl-research.group',FS['plain_contact'],D['plain_header_contact_color'],False),('hbrlee@unist.ac.kr',FS['plain_contact'],D['plain_header_contact_color'],False)]
    p.clear()
    if not letterhead: p.paragraph_format.space_before=Pt(D['plain_header_contact_before_pt'])
    if letterhead:
        # One paragraph per line with an exact pitch, so each line keeps its own height.
        right.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
        pitch=D['letterhead_line_pitch_pt'][lang]
    for i,(txt,sz,col,bold) in enumerate(lines):
        if letterhead:
            if i: p=right.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_before=p.paragraph_format.space_after=Pt(0); p.paragraph_format.line_spacing=Pt(pitch[i])
        elif i: p.add_run().add_break()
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
    sec.top_margin=Mm(D['body_margin_top_mm']); sec.bottom_margin=Mm(24.73); sec.left_margin=Mm(18); sec.right_margin=Mm(18)

def footer_block(doc, lang, letterhead):
    f=doc.sections[0].footer; f.is_linked_to_previous=False
    p=f.paragraphs[0]; p.paragraph_format.space_after=Pt(0); p.paragraph_format.space_before=Pt(0); p.paragraph_format.line_spacing=Pt(1)
    border(p,'top',HAIR,'4','0'); p.add_run(' ').font.size=Pt(1)
    p=add_paragraph(f, 'HBRL RESEARCH GROUP · GRADUATE SCHOOL OF SEMICONDUCTOR MATERIALS & DEVICES ENGINEERING',FS['footer'],'Inter',MUTED,after=0,line=9,align=WD_ALIGN_PARAGRAPH.LEFT)
    p=add_paragraph(f, 'UNIST (ULSAN NATIONAL INSTITUTE OF SCIENCE AND TECHNOLOGY)',FS['footer'],'Inter',MUTED,after=0,line=9,align=WD_ALIGN_PARAGRAPH.LEFT)

def build_doc(lang, letterhead):
    doc=Document(); sec=doc.sections[0]
    sec.page_width=Mm(210); sec.page_height=Mm(297)
    header_block(doc,lang,letterhead); footer_block(doc,lang,letterhead)
    style=doc.styles['Normal']; style.font.name='Inter' if lang=='en' else 'Pretendard'; style.font.size=Pt(10.5); style.font.color.rgb=RGBColor.from_string(BODY)
    style._element.rPr.rFonts.set(qn('w:eastAsia'),'Pretendard' if lang=='ko' else 'Inter')
    style.paragraph_format.line_spacing=Pt(17.2); style.paragraph_format.space_after=Pt(11.7)
    style.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    for name,size in [('Title',13),('Heading 1',13),('Heading 2',11)]:
        st=doc.styles[name]; st.font.name='Inter' if lang=='en' else 'Pretendard'; st.font.size=Pt(size); st.font.bold=True; st.font.color.rgb=RGBColor.from_string(DARK)
        st._element.rPr.rFonts.set(qn('w:eastAsia'),'Pretendard' if lang=='ko' else 'Inter')
    add_bullet_list_styles(doc,lang); add_document_styles(doc); set_text_flow(doc)
    if lang=='en':
        date='December 14, 2026'; recipient='Admissions Committee\nExample University\nProfessor Gildong Hong'; eyebrow='FICTIONAL SAMPLE · DESIGN REVIEW ONLY'; title='Letter of Recommendation'; sal='Dear Professor Hong,'
        paras=["This fictional sample recommends Minseo Kim for admission to the graduate program in semiconductor materials at Example University. It is provided only to demonstrate the editable Word template.","In this fictional example, Minseo demonstrates a strong grasp of materials science, careful experimental planning, and clear communication with collaborators. These details are placeholders and do not describe a real candidate.","Please replace this text with an evidence-based assessment of the candidate’s preparation, research contributions, and fit for the program."]
        close='Sincerely,'; signature='Han-Bo-Ram Lee, Ph.D.'; role='Professor, Graduate School of Semiconductor Materials & Devices Engineering'
    else:
        date='2026년 12월 14일'; recipient='예시대학교 반도체소재학과\n홍길동 교수님 귀하'; eyebrow='가상 예시 · 디자인 검토용'; title='추천서'; sal='홍길동 교수님께,'
        paras=['이 문서는 편집 가능한 Word 템플릿의 디자인 검토를 위한 가상 예시입니다. 가상의 지원자 김민서 씨를 예시대학교 반도체소재 대학원 과정에 추천하는 형식을 보여 줍니다.','김 씨는 소재 과학의 기초를 성실히 익히고 실험 계획과 기록을 꼼꼼히 수행하는 것으로 설정했습니다. 예상과 다른 결과가 나왔을 때 근거를 확인하고 관찰 내용을 동료와 명확하게 공유하는 사례를 넣었습니다.','실제 문서를 작성할 때에는 지원자의 구체적인 연구 경험과 평가 근거로 이 문장을 바꾸어 주십시오.']
        close='감사합니다.'; signature='이한보람'; role='울산과학기술원(UNIST) 반도체소재부품대학원 교수'
    font='Inter' if lang=='en' else 'Pretendard'; gap=D['sample_letter_gaps_pt']
    left=WD_ALIGN_PARAGRAPH.LEFT
    add_paragraph(doc,date,FS['date'],font,MUTED,after=gap[0],line=14,align=left)
    p=add_paragraph(doc,'',FS['recipient'],font,DARK,after=gap[1],line=14,align=left)
    for i,line in enumerate(recipient.split('\n')):
        if i: p.add_run().add_break()
        set_font(p.add_run(line),font,FS['recipient'],DARK)
    add_paragraph(doc,eyebrow,FS['kicker'],font,BLUE,bold=True,after=gap[2],line=11,align=left)
    p=add_paragraph(doc,title,FS['title'],font,DARK,bold=True,after=gap[3],line=18); p.style='Title'
    add_paragraph(doc,sal,FS['greeting'],font,INK,bold=True,after=8,line=16,align=left)
    for text in paras: add_paragraph(doc,text,10.5,font,BODY,after=11.7,line=17.2)
    add_paragraph(doc,close,FS['closing'],font,INK,after=14,line=16,align=left)
    add_paragraph(doc,signature,FS['closing'],font,INK,bold=True,after=0,line=15,align=left)
    add_paragraph(doc,role,9,font,MUTED,after=0,line=13,align=left)
    doc.core_properties.title=('Letter of Recommendation Template' if lang=='en' else '추천서 템플릿') + (' · Letterhead' if letterhead else ' · Plain')
    doc.core_properties.subject=f'HBRLRG design system v{VERSION} draft; fictional editable example'
    doc.core_properties.author='HBRL Research Group'
    path=OUT/f"hbrlrg-letter-{lang}-{'letterhead' if letterhead else 'plain'}-v{VERSION}.docx"
    doc.save(path); harden_word_fonts(path,lang); embed_word_fonts(path); return path

def set_text_flow(doc):
    """Sentences are justified through Normal. Titles, table text, headers, and footers stay
    left. English words are hyphenated so that justified lines keep even word spaces."""
    q=lambda n: qn('w:'+n)
    for name in ['Title','Subtitle','Header','Footer','HBRL Table Text','HBRL Table Head']+['Heading %d'%n for n in range(1,10)]:
        fmt=doc.styles[name].paragraph_format; fmt.alignment=WD_ALIGN_PARAGRAPH.LEFT
        ppr=doc.styles[name]._element.get_or_add_pPr(); off=OxmlElement('w:suppressAutoHyphens')
        ppr.insert_element_before(off,*['w:'+t for t in ('kinsoku','wordWrap','overflowPunct','topLinePunct','autoSpaceDE','autoSpaceDN','bidi','adjustRightInd','snapToGrid','spacing','ind','contextualSpacing','mirrorIndents','suppressOverlap','jc','textDirection','textAlignment','textboxTightWrap','outlineLvl','divId','cnfStyle','rPr','sectPr','pPrChange')])
    settings=doc.settings._element; at=settings.find(q('defaultTabStop'))
    for tag,val in (('doNotHyphenateCaps','true'),('hyphenationZone','360'),('consecutiveHyphenLimit','2'),('autoHyphenation','true')):
        node=OxmlElement('w:'+tag); node.set(q('val'),val); at.addnext(node)
    # Word would stretch a line that ends in Shift+Enter; keep such lines natural.
    compat=settings.find(q('compat')); compat.insert(0,OxmlElement('w:doNotExpandShiftReturn'))
    settings.find(q('themeFontLang')).set(q('eastAsia'),'ko-KR')
    rpr=doc.styles.element.find(q('docDefaults')).find('.//'+q('rPr')); lang=rpr.find(q('lang'))
    if lang is None: lang=OxmlElement('w:lang'); rpr.append(lang)
    lang.set(q('val'),'en-US')

def add_document_styles(doc):
    """Bring the remaining built-in styles onto the v2 rules and add a table style."""
    q=lambda n: qn('w:'+n)
    # No rule under the title: the Word default draws one in its own blue.
    ppr=doc.styles['Title']._element.pPr; old=ppr.find(q('pBdr'))
    if old is not None: ppr.remove(old)
    def recolor(name,color):
        node=doc.styles[name]._element.rPr.find(q('color'))
        for attr in list(node.attrib): del node.attrib[attr]
        node.set(q('val'),color)
    for name in ('Heading 3','Heading 4','Heading 5','Heading 6'): recolor(name,DARK)
    recolor('Caption',MUTED)
    link=doc.styles.add_style('Hyperlink',WD_STYLE_TYPE.CHARACTER); link.font.color.rgb=RGBColor.from_string(D['link_color']); link.font.underline=True
    st=doc.styles.add_style('HBRL Table',WD_STYLE_TYPE.TABLE); st.base_style=doc.styles['Normal Table']; el=st._element
    def make(xml): return etree.fromstring('<w:x xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'+xml+'</w:x>')[0]
    t=D['table']; line='w:val="single" w:sz="%d" w:space="0" w:color="%s"'%(round(t['rule_pt']*8),t['rule_color'])
    for xml in ('<w:pPr><w:spacing w:before="0" w:after="0" w:line="%d" w:lineRule="exact"/></w:pPr>'%round(t['line_pt']*20),
                '<w:rPr><w:color w:val="%s"/><w:sz w:val="%d"/></w:rPr>'%(BODY,round(t['body_pt']*2)),
                '<w:tblPr><w:tblInd w:w="100" w:type="dxa"/><w:tblBorders><w:bottom %s/><w:insideH %s/></w:tblBorders><w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>'%(line,line),
                '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/><w:color w:val="%s"/><w:sz w:val="%d"/></w:rPr><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="%s"/></w:tcPr></w:tblStylePr>'%(S['table']['header_text'],round(t['head_pt']*2),S['table']['header_fill']),
                '<w:tblStylePr w:type="firstCol"><w:rPr><w:b/><w:color w:val="%s"/></w:rPr></w:tblStylePr>'%INK): el.append(make(xml))
    # Word and LibreOffice let Normal win over a table style, so cell text has its own styles.
    for name,size,color,bold in (('HBRL Table Text',t['body_pt'],BODY,False),('HBRL Table Head',t['head_pt'],S['table']['header_text'],True)):
        ps=doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH); ps.base_style=doc.styles['Normal']; ps.font.size=Pt(size); ps.font.color.rgb=RGBColor.from_string(color); ps.font.bold=bold
        ps.paragraph_format.space_before=ps.paragraph_format.space_after=Pt(0); ps.paragraph_format.line_spacing=Pt(t['line_pt'])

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
        # The Inter dot is 0.31 em wide; marker_scale brings it to about 0.4 em and
        # lifts its centre to the middle of capitals and Hangul.
        sz=OxmlElement('w:sz'); sz.set(q('val'),str(round(sizes[level]*bullet_cfg[level]['marker_scale']))); rpr.append(sz)
        # No w:position here: LibreOffice renders raised list markers as small
        # superscripts. The glyphs already sit at mid-height on the baseline.
        lvl.append(rpr); abstract.append(lvl)
    # CT_Numbering requires every abstractNum before the first num.
    # A list level can be linked to one style only, so the semibold parent style
    # gets its own copy of the list. Without that link its marker is not drawn.
    # The semibold parent style and Word's own List Bullet styles therefore each
    # get a copy of the list. Without that link LibreOffice draws no marker.
    from copy import deepcopy
    linked=[('HBRLBullet1Parent',0),('ListBullet',0),('ListBullet2',1),('ListBullet3',2)]
    copies=[]
    for offset,(style_id,level) in enumerate(linked):
        node=deepcopy(abstract); node.set(q('abstractNumId'),str(abstract_id+offset))
        for i,lvl in enumerate(node.findall(q('lvl'))):
            link=lvl.find(q('pStyle'))
            if i==level: link.set(q('val'),style_id)
            else: lvl.remove(link)
        copies.append(node)
    abstract.set(q('abstractNumId'),str(abstract_id+len(linked)))
    first_num=numbering.find(q('num'))
    for node in copies+[abstract]:
        if first_num is None: numbering.append(node)
        else: first_num.addprevious(node)
    def add_num(abs_id):
        new=OxmlElement('w:num'); value=num_id+len(numbering.findall(q('num')))-base_count; new.set(q('numId'),str(value))
        ref=OxmlElement('w:abstractNumId'); ref.set(q('val'),str(abs_id)); new.append(ref); numbering.append(new); return value
    base_count=len(numbering.findall(q('num')))
    main_num=add_num(abstract_id+len(linked)); copy_num={sid:add_num(abstract_id+i) for i,(sid,_) in enumerate(linked)}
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
        list_format(style,level,main_num)
    parent_name='HBRL Bullet 1 Parent'
    try: parent_style=doc.styles[parent_name]
    except KeyError: parent_style=doc.styles.add_style(parent_name,WD_STYLE_TYPE.PARAGRAPH)
    parent_style.base_style=doc.styles['Normal']
    parent_style.font.size=Pt(sizes[0]/2)
    parent_style.font.color.rgb=RGBColor.from_string(text_colors[0])
    parent_style.font.bold=True
    list_format(parent_style,0,copy_num['HBRLBullet1Parent'])
    for name,level in (('List Bullet',0),('List Bullet 2',1),('List Bullet 3',2)):
        style=doc.styles[name]; style.font.size=Pt(sizes[level]/2); list_format(style,level,copy_num[style.style_id])
    # Word's built-in numbered list shares level 1's left line and spacing.
    number_style=doc.styles['List Number']; list_format(number_style,0)

sys.path.insert(0,str(COMPONENTS))
import hbrl_components as C

GROUND=S['dark']; SUB=S['subtitle']; LINE_DARK=S['cover_topic_rule_color']; F=S['footer']
PNS='http://schemas.openxmlformats.org/presentationml/2006/main'
XMLNS='xmlns:a="%s" xmlns:p="%s" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'%(A_NS,PNS)
FONTS='<a:latin typeface="Inter"/><a:ea typeface="Pretendard"/><a:cs typeface="Pretendard"/>'
emu=lambda pt: round(pt*12700)
def solid(color): return '<a:solidFill><a:srgbClr val="%s"/></a:solidFill>'%color

def bullet_levels():
    """PowerPoint list levels from the slide tokens. Levels past the last allowed
    one repeat it, so Tab can never reach a PowerPoint default marker."""
    b=S['bullet_list']; out=''
    for n in range(9):
        i=min(n,b['max_level']-1); left=b['indent_pt'][i]+b['hanging_pt']
        out+=('<a:lvl%dpPr marL="%d" indent="-%d" algn="just" defTabSz="914400" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1">'
              '<a:lnSpc><a:spcPct val="%d"/></a:lnSpc><a:spcBef><a:spcPts val="%d"/></a:spcBef>'
              '<a:buClr><a:srgbClr val="%s"/></a:buClr><a:buSzPct val="%d"/><a:buFont typeface="Inter"/><a:buChar char="%s"/>'
              '<a:defRPr sz="%d" kern="1200">%s%s</a:defRPr></a:lvl%dpPr>')%(
              n+1,emu(left),emu(b['hanging_pt']),b['line_percent']*1000,round(b['space_before_pt'][i]*100),
              b['marker_colors'][i],round(b['marker_scale'][i]*100000),b['markers'][i],round(b['font_size_pt'][i]*100),solid(b['text_color']),FONTS,n+1)
    return out

def placeholder(sid,name,ph,x,y,w,h,prompt,size=None,color=None,bold=False,anchor='ctr',spc=None,align='l',field=False):
    """One layout placeholder. Without size it inherits the master list styles."""
    style='' if size is None else ('<a:lvl1pPr marL="0" indent="0" algn="%s"><a:lnSpc><a:spcPct val="100000"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:buNone/>'
           '<a:defRPr sz="%d" b="%d"%s>%s%s</a:defRPr></a:lvl1pPr>')%(align,round(size*100),bold,'' if spc is None else ' spc="%d"'%spc,solid(color),FONTS)
    body='<a:fld id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}" type="slidenum"><a:rPr lang="en-US"/><a:t>‹#›</a:t></a:fld>' if field else '<a:r><a:rPr lang="en-US"/><a:t>%s</a:t></a:r>'%prompt
    return ('<p:sp %s><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph %s/></p:nvPr></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            '<p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="%s"><a:normAutofit/></a:bodyPr><a:lstStyle>%s</a:lstStyle><a:p>%s</a:p></p:txBody></p:sp>')%(
            XMLNS,sid,name,ph,emu(x),emu(y),emu(w),emu(h),anchor,style,body)

def footer_logo_box():
    """Picture box (pt) of the logo on content slides. The visible mark starts on the
    left baseline; the PNG itself has a clear margin of 200 px on every side."""
    x,y,w=[F[k] for k in ('logo_x_pt','logo_y_pt','logo_width_pt')]
    return x,y,w,w*708/2400

def layout_picture(layout,sid,name,file,x,y,w,h):
    """A fixed picture on a layout, so every slide that uses the layout shows it."""
    _,rid=layout.part.get_or_add_image_part(str(file))
    return ('<p:pic %s><p:nvPicPr><p:cNvPr id="%d" name="%s" descr="HBRLRG"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr userDrawn="1"/></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="%s"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')%(
            XMLNS,sid,name,rid,emu(x),emu(y),emu(w),emu(h))

def static_text(sid,text,x,y,w,h,size,color):
    return ('<p:sp %s><p:nvSpPr><p:cNvPr id="%d" name="Footer mark"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            '<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="%d">%s%s</a:rPr><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp>')%(
            XMLNS,sid,emu(x),emu(y),emu(w),emu(h),round(size*100),solid(color),FONTS,text)

def replace_shapes(part_element,xml_shapes):
    tree=part_element.find('.//{%s}spTree'%PNS)
    for node in list(tree)[2:]: tree.remove(node)
    for xml in xml_shapes: tree.append(etree.fromstring(xml))

def prepare_master(prs):
    """Turn python-pptx's stock 4:3 Office master into the HBRLRG master."""
    master=prs.slide_master
    # Theme: palette, fonts, flat fills, one 1.5 pt line, no shadows.
    theme=master.part.part_related_by(RT.THEME); root=etree.fromstring(theme.blob); root.set('name','HBRLRG')
    set_theme_colors(root)
    for branch in ('majorFont','minorFont'):
        node=root.find('.//{%s}%s'%(A_NS,branch))
        for tag,val in (('latin','Inter'),('ea','Pretendard'),('cs','Pretendard')): node.find('{%s}%s'%(A_NS,tag)).set('typeface',val)
        for n in node.findall('{%s}font'%A_NS):
            if n.get('script')=='Hang': n.set('typeface','Pretendard')
    flatten_theme(root)
    # New text boxes are justified too; their single lines still look left-aligned.
    root.find('{%s}objectDefaults'%A_NS).append(etree.fromstring('<a:txDef xmlns:a="%s"><a:spPr><a:noFill/></a:spPr><a:bodyPr wrap="square" rtlCol="0"><a:spAutoFit/></a:bodyPr><a:lstStyle><a:defPPr algn="just"><a:defRPr/></a:defPPr></a:lstStyle></a:txDef>'%A_NS))
    theme._blob=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
    # Master text styles.
    styles=master._element.find('{%s}txStyles'%PNS)
    title=('<p:titleStyle %s><a:lvl1pPr algn="l" defTabSz="914400" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1"><a:spcBef><a:spcPct val="0"/></a:spcBef><a:buNone/>'
           '<a:defRPr sz="2600" b="1" kern="1200" spc="-26">%s%s</a:defRPr></a:lvl1pPr></p:titleStyle>')%(XMLNS,solid(INK),FONTS)
    styles.replace(styles.find('{%s}titleStyle'%PNS),etree.fromstring(title))
    styles.replace(styles.find('{%s}bodyStyle'%PNS),etree.fromstring('<p:bodyStyle %s>%s</p:bodyStyle>'%(XMLNS,bullet_levels())))
    for holder in (styles.find('{%s}otherStyle'%PNS),prs.element.find('{%s}defaultTextStyle'%PNS)):
        for d in holder.iter('{%s}defRPr'%A_NS):
            if d.get('sz'): d.set('sz','1300')
    title_ph=placeholder(2,'Title','type="title"',60,68,840,40,'Click to edit the title')
    body_ph=placeholder(3,'Body','type="body" idx="1"',60,150,840,270,'Level 1',anchor='t')
    number=placeholder(4,'Slide number','type="sldNum" sz="quarter" idx="4"',858,F['text_top_pt'],F['right_pt']-858,F['text_height_pt'],'',F['text_size_pt'],MUTED,align='r',field=True)
    replace_shapes(master._element,[title_ph,body_ph,number])
    # Second list level in the master prompt, so both are visible in Slide Master view.
    para=master._element.findall('.//{%s}sp'%PNS)[1].find('.//{%s}p'%A_NS)
    from copy import deepcopy
    second=deepcopy(para); second.insert(0,etree.fromstring('<a:pPr xmlns:a="%s" lvl="1"/>'%A_NS)); second.find('.//{%s}t'%A_NS).text='Level 2'; para.addnext(second)
    # Layouts: keep three, drop the 4:3 leftovers.
    keep={'Title and Content':'HBRL Body','Title Only':'HBRL Title only','Blank':'Blank'}
    for layout in list(prs.slide_layouts):
        if layout.name not in keep: prs.slide_layouts.remove(layout)
    for layout in prs.slide_layouts:
        name=keep[layout.name]; layout._element.find('{%s}cSld'%PNS).set('name',name)
        if name=='Blank': replace_shapes(layout._element,[]); continue
        shapes=[placeholder(2,'Title','type="title"',60,68,840,40,'Slide title'),
                placeholder(5,'Kicker','type="body" sz="quarter" idx="13"',60,42,840,22,'01  ·  SECTION',9.5,BLUE,True),
                placeholder(6,'Lead','type="body" sz="quarter" idx="14"',60,112,840,25,'One lead sentence',14,INK,True,spc=-6,align='just'),
                placeholder(7,'Source','type="body" sz="quarter" idx="15"',60,478,840,12,'Source: author, journal (year)',7.5,MUTED)]
        if name=='HBRL Body': shapes.insert(1,placeholder(3,'Body','type="body" idx="1"',60,150,840,270,'Bullet text',anchor='t'))
        shapes+=[layout_picture(layout,8,'HBRLRG logo',ROOT/F['logo_asset'],*footer_logo_box()),
                 placeholder(9,'Slide number','type="sldNum" sz="quarter" idx="4"',858,F['text_top_pt'],F['right_pt']-858,F['text_height_pt'],'',F['text_size_pt'],MUTED,align='r',field=True)]
        replace_shapes(layout._element,shapes)
    # Default table style: thin row rules, light header with blue text.
    rule=lambda edge:'<a:%s><a:ln w="9525">%s</a:ln></a:%s>'%(edge,solid(HAIR),edge)
    none=lambda edge:'<a:%s><a:ln><a:noFill/></a:ln></a:%s>'%(edge,edge)
    font='<a:fontRef idx="minor"><a:prstClr val="black"/></a:fontRef><a:srgbClr val="%s"/>'
    table=('<a:tblStyleLst xmlns:a="%s" def="%s"><a:tblStyle styleId="%s" styleName="HBRLRG">'
           '<a:wholeTbl><a:tcTxStyle>%s</a:tcTxStyle><a:tcStyle><a:tcBdr>%s</a:tcBdr><a:fill><a:noFill/></a:fill></a:tcStyle></a:wholeTbl>'
           '<a:firstCol><a:tcTxStyle b="on">%s</a:tcTxStyle><a:tcStyle><a:tcBdr/></a:tcStyle></a:firstCol>'
           '<a:firstRow><a:tcTxStyle b="on">%s</a:tcTxStyle><a:tcStyle><a:tcBdr>%s</a:tcBdr><a:fill>%s</a:fill></a:tcStyle></a:firstRow></a:tblStyle></a:tblStyleLst>')%(
           A_NS,TABLE_STYLE,TABLE_STYLE,font%BODY,none('left')+none('right')+none('top')+rule('bottom')+rule('insideH')+none('insideV'),font%INK,font%S['table']['header_text'],rule('bottom'),'<a:solidFill><a:srgbClr val="%s"/></a:solidFill>'%S['table']['header_fill'])
    prs.part.part_related_by(RT.TABLE_STYLES)._blob=('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'+table).encode()
TABLE_STYLE='{8B0C1D5E-2F64-4B53-9A5B-48424C524701}'

def cover_ground(slide): C.box(slide,0,0,960,540,GROUND)
def middle(slide,text,x,y,w,h,size,color,bold=False,align='l',lsp=None):
    parts=[]
    for i,line in enumerate(text.split('\n')): parts+=([('\n',{})] if i else [])+[(line,{})]
    return C.txt(slide,x,y,w,h,parts,size=size,color=color,bold=bold,align=align,anchor='m',lsp=lsp)
def lockup(slide):
    """Official UNIST and Chemistry of Materials band shared by cover and closing."""
    pic=lambda f,x,y,w,h: slide.shapes.add_picture(str(ASSETS/f),PptPt(x),PptPt(y),PptPt(w),PptPt(h))
    pic('logo/unist-wordmark-onnavy.png',59.413,427.413,117.333,44.939)
    middle(slide,'Professor, Graduate School of Semiconductor Materials & Devices Engineering',192.277,428,235.723,44,11.5,SUB,lsp=1.1)
    C.box(slide,452,428,1.5,44,LINE_DARK)
    pic('cm-logo-onnavy.png',458.784,394.486,222.054,111.027)
    middle(slide,'Executive Editor, Chemistry of Materials\nACS Publications',678.568,428,221.432,44,11.5,SUB,lsp=1.1)
def header_logo(slide): C.cover_logo(slide)

def body_slide(prs,kicker,title,lead,source=None,bullets=None,box=None):
    """A content slide on the HBRL layouts: every text sits in a placeholder."""
    from copy import deepcopy
    layout=next(l for l in prs.slide_layouts if l.name==('HBRL Body' if bullets else 'HBRL Title only'))
    slide=prs.slides.add_slide(layout); ph={p.placeholder_format.idx:p for p in slide.placeholders}
    ph[0].text_frame.text=title; ph[13].text_frame.text=kicker
    for idx,text in ((14,lead),(15,source)):
        if text: ph[idx].text_frame.text=text
        else: ph[idx]._element.getparent().remove(ph[idx]._element)
    if bullets:
        frame=ph[1].text_frame
        if box: ph[1].left,ph[1].top,ph[1].width,ph[1].height=[PptPt(v) for v in box]
        for i,(level,text) in enumerate(bullets):
            p=frame.paragraphs[0] if i==0 else frame.add_paragraph(); p.level=level
            run=p.add_run(); run.text=text
            # Only a first-level item with children is semibold.
            if level==0 and i+1<len(bullets) and bullets[i+1][0]>0: run.font.bold=True
    for holder in slide.placeholders:
        for p in holder.text_frame.paragraphs:
            for run in p.runs: C.mark_korean(run)
    for node in layout._element.iter('{%s}sp'%PNS):
        mark=node.find('.//{%s}ph'%PNS)
        if mark is not None and mark.get('type')=='sldNum':
            number=deepcopy(node); number.find('.//{%s}cNvPr'%PNS).set('id','90'); slide.shapes._spTree.append(number)
    return slide

def add_table(slide,x,y,widths,head,rows,row_h=34,ours=None):
    """Native, editable table: thin rules, and the light fill on our column only."""
    shape=slide.shapes.add_table(len(rows)+1,len(head),PptPt(x),PptPt(y),PptPt(sum(widths)),PptPt(row_h*(len(rows)+1)))
    table=shape.table; tblpr=table._tbl.tblPr; tblpr.find('{%s}tableStyleId'%A_NS).text=TABLE_STYLE
    tblpr.set('bandRow','0'); tblpr.set('firstCol','1')
    for col,w in zip(table.columns,widths): col.width=PptPt(w)
    for r,row in enumerate([head]+rows):
        table.rows[r].height=PptPt(row_h)
        for c,value in enumerate(row):
            cell=table.cell(r,c); cell.vertical_anchor=C.MSO_ANCHOR.MIDDLE; cell.margin_left=cell.margin_right=PptPt(12)
            p=cell.text_frame.paragraphs[0]; run=p.add_run(); run.text=value.upper() if r==0 else value
            run.font.size=PptPt(10 if r==0 else 13); run.font.bold=(r==0 or c==0)
            run.font.color.rgb=C.rgb(BLUE if r==0 and ours in (c,None) else MUTED if r==0 else INK if c==0 else BODY)
            # compare_table() rule: only our column is filled, the header row stays clear.
            if c==ours: cell.fill.solid(); cell.fill.fore_color.rgb=C.rgb(PARCH)
            elif r==0 and ours is not None: cell.fill.background()
            tc=cell._tc.get_or_add_tcPr(); ln=etree.fromstring('<a:lnB xmlns:a="%s" w="9525">%s</a:lnB>'%(A_NS,solid(HAIR))); tc.insert(0,ln)
    return shape

def cover_slide(prs,blank,event,title,subtitle,themes,name):
    sl=prs.slides.add_slide(blank); cover_ground(sl); header_logo(sl)
    middle(sl,event,60,108,840,18,12,SUB,bold=True)
    middle(sl,title,60,136,840,100,32,WHITE,bold=True,lsp=1.05)
    middle(sl,subtitle,60,234,840,26,17,SUB)
    for x,label in zip([60,210,360,510],themes):
        C.box(sl,x,288,118,1.5,LINE_DARK); middle(sl,label,x,295,130,18,12,SUB)
    middle(sl,name,60,390,400,22,16,WHITE,bold=True); lockup(sl); return sl
def section_slide(prs,blank,part,title,note):
    sl=prs.slides.add_slide(blank); cover_ground(sl); C.dot(sl,60,174,6)
    middle(sl,part,60,204,840,22,12,SUB,bold=True); middle(sl,title,60,236,840,100,32,WHITE,bold=True,lsp=1.05)
    middle(sl,note,60,344,840,24,14,SUB); return sl
def summary_slide(prs,items,last):
    sl=body_slide(prs,'SUMMARY','Summary','Close with the points the audience should keep')
    # A slide background, not a rectangle, so the layout's logo stays visible.
    fill=sl.background.fill; fill.solid(); fill.fore_color.rgb=C.rgb(PARCH)
    C.summary_list(sl,items,last); return sl
def closing_slide(prs,blank):
    sl=prs.slides.add_slide(blank); cover_ground(sl); header_logo(sl)
    middle(sl,'Thank you',60,162,840,60,32,WHITE,bold=True); middle(sl,'Questions and discussion',60,226,840,26,17,SUB)
    middle(sl,'hbrlee@unist.ac.kr  ·  https://hbrl-research.group',60,390,840,22,13,SUB); lockup(sl); return sl

def eot_font(data,family,slot):
    """Wrap a TrueType font in an uncompressed EOT 2.1 header, the .fntdata format of
    PowerPoint. LibreOffice ignores bare TrueType data. The font itself is unchanged;
    SemiBold is declared as the family's bold face, as in the Word templates."""
    tables={data[o:o+4]:struct.unpack('>II',data[o+8:o+16]) for o in range(12,12+16*struct.unpack('>H',data[4:6])[0],16)}
    os2=tables[b'OS/2'][0]; head=tables[b'head'][0]; bold=slot=='bold'
    ranges=struct.unpack('>4I',data[os2+42:os2+58]); pages=struct.unpack('>2I',data[os2+78:os2+86])
    body=struct.pack('<III',len(data),0x00020001,0)+data[os2+32:os2+42]
    body+=struct.pack('<BBIHH',1,0,700 if bold else 400,struct.unpack('>H',data[os2+8:os2+10])[0],0x504C)
    body+=struct.pack('<6I',*ranges,*pages)+struct.pack('<I',struct.unpack('>I',data[head+8:head+12])[0])+bytes(18)
    style='Bold' if bold else 'Regular'
    for text in (family,style,'',family+(' Bold' if bold else '')):
        raw=text.encode('utf-16le'); body+=struct.pack('<H',len(raw))+raw+bytes(2)
    body+=struct.pack('<H',0)
    return struct.pack('<I',len(body)+4+len(data))+body+data

def embed_slide_fonts(path):
    """Embed Inter and Pretendard (Regular and SemiBold) so the deck looks the same
    on computers without them. The unmodified fonts go into ppt/fonts/*.fntdata in EOT wrappers."""
    R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'; P='http://schemas.openxmlformats.org/package/2006/relationships'
    CT='http://schemas.openxmlformats.org/package/2006/content-types'
    # charset is a signed byte: Hangul is -127. Writing 129 makes PowerPoint offer a repair.
    families=[('Inter','0',('Inter-Regular.ttf','Inter-SemiBold.ttf')),('Pretendard','-127',('Pretendard-Regular.ttf','Pretendard-SemiBold.ttf'))]
    with zipfile.ZipFile(path) as z: parts={n:z.read(n) for n in z.namelist()}
    rels=etree.fromstring(parts['ppt/_rels/presentation.xml.rels']); pres=etree.fromstring(parts['ppt/presentation.xml']); types=etree.fromstring(parts['[Content_Types].xml'])
    assert pres.find('{%s}embeddedFontLst'%PNS) is None, 'fonts are already embedded'
    lst=etree.Element('{%s}embeddedFontLst'%PNS); index=0
    for family,charset,files in families:
        item=etree.SubElement(lst,'{%s}embeddedFont'%PNS); font=etree.SubElement(item,'{%s}font'%PNS)
        for key,val in (('typeface',family),('pitchFamily','34'),('charset',charset)): font.set(key,val)
        for slot,name in zip(('regular','bold'),files):
            index+=1; rid='rIdFont%d'%index; parts['ppt/fonts/font%d.fntdata'%index]=eot_font((ROOT/'fonts'/name).read_bytes(),family,slot)
            rel=etree.SubElement(rels,'{%s}Relationship'%P); rel.set('Id',rid); rel.set('Type',R+'/font'); rel.set('Target','fonts/font%d.fntdata'%index)
            etree.SubElement(item,'{%s}%s'%(PNS,slot)).set('{%s}id'%R,rid)
    pres.find('{%s}notesSz'%PNS).addnext(lst); pres.set('embedTrueTypeFonts','1'); pres.set('saveSubsetFonts','0')
    default=etree.Element('{%s}Default'%CT); default.set('Extension','fntdata'); default.set('ContentType','application/x-fontdata'); types.insert(0,default)
    for name,root in (('ppt/_rels/presentation.xml.rels',rels),('ppt/presentation.xml',pres),('[Content_Types].xml',types)): parts[name]=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in parts.items(): z.writestr(name,data)

def new_deck():
    prs=Presentation(); prs.slide_width=PptPt(960); prs.slide_height=PptPt(540); prepare_master(prs)
    return prs,next(l for l in prs.slide_layouts if l.name=='Blank')

def build_deck():
    prs,blank=new_deck()
    cover_slide(prs,blank,'INVITED RESEARCH SEMINAR','A sample cover title\nfor editable research slides','Use this 16:9 master as a starting point',['THEORY','MATERIALS','PROCESS','DEVICES'],'Han-Bo-Ram Lee')
    sl=body_slide(prs,'01  ·  RESEARCH QUESTION','One idea per slide','State the takeaway first, then use evidence to support it','Source: replace with author, journal (year)',
        [(0,'One clear takeaway'),(1,'Evidence that supports the claim'),(1,'Source, condition, and method'),(0,'A single point stays in regular weight, and a sentence that runs on to a second line is justified'),(0,'Second item with details'),(1,'Press Tab for this level, Shift+Tab to return')],(60,150,404,270))
    C.card(sl,496,150,404,270); middle(sl,'Place a figure or chart here',496,150,404,270,12,MUTED,align='c')
    C.takeaway(sl,434,'TAKEAWAY','Keep one conclusion visible at the end of the evidence path.')
    sl=body_slide(prs,'01  ·  RESEARCH QUESTION','Comparison table','Use thin rules, and the light fill only for our column','Source: replace with author, journal (year)')
    add_table(sl,60,156,[220,310,310],['Item','Conventional','Our approach'],[['Question','Replace this text','Replace this text'],['Method','Replace this text','Replace this text'],['Evidence','Replace this text','Replace this text'],['Outcome','Replace this text','Replace this text'],['Limit','Replace this text','Replace this text'],['Next step','Replace this text','Replace this text']],36,ours=2)
    C.takeaway(sl,434,'TAKEAWAY','Say what the comparison means in one sentence.')
    section_slide(prs,blank,'PART 02','From measured films\nto designed interfaces','Section divider · replace label and title')
    summary_slide(prs,[('First point','Replace with one short sentence'),('Second point','Replace with one short sentence'),('Third point','Replace with one short sentence'),('Fourth point','Replace with one short sentence')],('Main message','The one line to remember'))
    closing_slide(prs,blank)
    prs.core_properties.title=f'HBRLRG Editable Slide Template v{VERSION}'
    prs.core_properties.subject=f'Generated from v{VERSION} rules and tokens'
    deck=OUT/f'hbrlrg-slides-v{VERSION}.pptx'
    prs.save(deck); embed_slide_fonts(deck)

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
