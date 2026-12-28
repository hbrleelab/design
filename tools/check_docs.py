#!/usr/bin/env python3
"""Check that all four Word templates are valid A4 editable documents with correct header source."""
from pathlib import Path
from docx import Document
from docx.shared import Mm
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import re, uuid, posixpath, json
ROOT=Path(__file__).resolve().parents[1]; T=ROOT/'templates'
VERSION=json.loads((ROOT/'design-system/v2.1/template-tokens.json').read_text())['version']
TOKENS=json.loads((ROOT/'design-system/v2.1/template-tokens.json').read_text())
PLAIN_CONTACT_PT=TOKENS['document']['plain_header_contact_pt']
EMU_PER_MM=36000
WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
FILES=[
 (f'hbrlrg-letter-ko-letterhead-v{VERSION}.docx',True,'ko'),
 (f'hbrlrg-letter-en-letterhead-v{VERSION}.docx',True,'en'),
 (f'hbrlrg-letter-ko-plain-v{VERSION}.docx',False,'ko'),
 (f'hbrlrg-letter-en-plain-v{VERSION}.docx',False,'en'),
]
def main():
    for name,letterhead,lang in FILES:
        path=T/name; d=Document(path); s=d.sections[0]
        with ZipFile(path) as z:
            nr=ET.fromstring(z.read('word/numbering.xml'))
            sr=ET.fromstring(z.read('word/styles.xml'))
            abstract=[a for a in nr.findall('.//{%s}abstractNum'%W) if a.find('{%s}multiLevelType'%W) is not None and a.find('{%s}multiLevelType'%W).get('{%s}val'%W)=='multilevel']
            assert abstract, f'{name}: native multilevel bullet list missing'
            levels=abstract[-1].findall('{%s}lvl'%W)
            assert len(levels)==3, f'{name}: expected three bullet levels'
            assert [l.find('{%s}lvlText'%W).get('{%s}val'%W) for l in levels]==['•','–','◦'], f'{name}: bullet markers differ'
            assert [l.find('{%s}rPr/{%s}color'%(W,W)).get('{%s}val'%W) for l in levels]==['004BAE','666666','666666'], f'{name}: marker colors differ'
            assert all(l.find('{%s}rPr/{%s}position'%(W,W)) is None for l in levels), f'{name}: raised markers render as small superscripts in LibreOffice'
            tags=[n.tag for n in nr]; assert tags.index('{%s}num'%W)>max(i for i,t in enumerate(tags) if t=='{%s}abstractNum'%W), f'{name}: abstractNum must precede num'
            assert [l.find('{%s}pPr/{%s}ind'%(W,W)).get('{%s}left'%W) for l in levels]==['360','720','1080'], f'{name}: bullet indent steps differ'
            style_ids={st.get('{%s}styleId'%W) for st in sr.findall('.//{%s}style'%W)}
            assert {'HBRLBullet1','HBRLBullet2','HBRLBullet3','HBRLBullet1Parent'} <= style_ids, f'{name}: named bullet styles missing'
            parent=sr.find('.//{%s}style[@{%s}styleId="HBRLBullet1Parent"]'%(W,W))
            assert parent is not None and parent.find('{%s}rPr/{%s}b'%(W,W)) is not None, f'{name}: parent-with-children style must be semibold'
            nums={n.get('{%s}numId'%W):n.find('{%s}abstractNumId'%W).get('{%s}val'%W) for n in nr.findall('{%s}num'%W)}
            absts={a.get('{%s}abstractNumId'%W):a for a in nr.findall('{%s}abstractNum'%W)}
            for sid,lev,before in (('HBRLBullet1',0,'160'),('ListBullet',0,'160'),('ListBullet2',1,'0'),('ListBullet3',2,'0'),('HBRLBullet2',1,'0'),('HBRLBullet3',2,'0'),('HBRLBullet1Parent',0,'160'),('ListNumber',0,'160')):
                ppr=sr.find('.//{%s}style[@{%s}styleId="%s"]/{%s}pPr'%(W,W,sid,W)); sp=ppr.find('{%s}spacing'%W); ind=ppr.find('{%s}ind'%W)
                assert (sp.get('{%s}before'%W),sp.get('{%s}after'%W))==(before,'20'), f'{name}: {sid} spacing must be set on the style'
                assert (ind.get('{%s}left'%W),ind.get('{%s}hanging'%W))==(str(360*(lev+1)),'360'), f'{name}: {sid} marker must start on its left line'
                linked=absts[nums[ppr.find('{%s}numPr/{%s}numId'%(W,W)).get('{%s}val'%W)]].findall('{%s}lvl'%W)[lev].find('{%s}pStyle'%W)
                assert linked is not None and linked.get('{%s}val'%W)==sid, f'{name}: {sid} is not linked to its list level'
        assert abs(s.page_width-Mm(210))<400 and abs(s.page_height-Mm(297))<400, f'{name}: page is not A4 portrait'
        assert abs(s.left_margin-Mm(18))<400 and abs(s.right_margin-Mm(18))<400, f'{name}: side margins mismatch'
        body='\n'.join(p.text for p in d.paragraphs)
        assert ('추천서' in body if lang=='ko' else 'Letter of Recommendation' in body), f'{name}: sample body/title missing'
        header_blobs=[rel.target_part.blob for rel in d.sections[0].header.part.rels.values() if rel.reltype.endswith('/image')]
        assert header_blobs, f'{name}: header logo/emblem missing'
        emblem=(ROOT/'assets/unist-emblem.png').read_bytes(); hbrl=(ROOT/'assets/logo/hbrlrg-horizontal.png').read_bytes(); hbrl_blue=(ROOT/'assets/logo/hbrlrg-horizontal-blue.png').read_bytes()
        if letterhead:
            assert emblem in header_blobs, f'{name}: official UNIST emblem missing from letterhead'
            assert hbrl not in header_blobs, f'{name}: do not combine HBRLRG logo with the UNIST letterhead emblem'
        else:
            assert hbrl_blue in header_blobs, f'{name}: blue HBRLRG horizontal lockup missing from plain document'
            assert emblem not in header_blobs, f'{name}: plain header should not contain the UNIST emblem'
        header_text='\n'.join(p.text for p in d.sections[0].header.paragraphs)+'\n'+'\n'.join(c.text for t in d.sections[0].header.tables for row in t.rows for c in row.cells)
        if letterhead:
            assert ('Professor' in header_text and 'Executive Editor' in header_text) if lang=='en' else ('반도체소재부품대학원 교수' in header_text and 'Executive Editor' in header_text), f'{name}: full letterhead identity block missing'
        else:
            assert 'Han-Bo-Ram Lee' not in header_text and 'Executive Editor' not in header_text and 'Professor' not in header_text, f'{name}: plain header repeats letterhead identity'
            assert 'https://hbrl-research.group' in header_text and 'hbrlee@unist.ac.kr' in header_text, f'{name}: plain contact block must show full homepage URL and email'
            assert '052-217-3218' not in header_text, f'{name}: plain contact block must omit phone number'
        with ZipFile(path) as z:
            for member in ('[Content_Types].xml','docProps/app.xml','docProps/core.xml','customXml/item1.xml','customXml/itemProps1.xml'):
                raw=z.read(member)
                assert not re.search(rb'<ns\d+:|xmlns:ns\d+=|\sns\d+:',raw), f'{name}: non-target package part {member} has rewritten namespace prefixes'
            styles=ET.fromstring(z.read('word/styles.xml'))
            ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
            rfonts=styles.findall('.//w:rFonts',ns)
            assert len(rfonts)>=60, f'{name}: expected explicit family on all Word styles'
            for rf in rfonts:
                assert not any(k.rsplit('}',1)[-1].lower().endswith('theme') for k in rf.attrib), f'{name}: theme font indirection remains'
                attrs={k.rsplit('}',1)[-1]:v for k,v in rf.attrib.items()}
                assert attrs.get('ascii')=='Inter' and attrs.get('hAnsi')=='Inter', f'{name}: Latin styles must explicitly use Inter'
                assert attrs.get('eastAsia')=='Pretendard' and attrs.get('cs')=='Pretendard', f'{name}: East Asian style font mismatch'
                assert 'hint' not in attrs, f'{name}: do not add a font hint (Miranda reference structure)'
            for part in ('word/document.xml','word/header1.xml','word/footer1.xml','word/styles.xml'):
                root=ET.fromstring(z.read(part))
                assert not any('eastAsia' in e.attrib for e in root.findall('.//w:lang',ns)), f'{name}: explicit w:lang eastAsia may select a fallback font ({part})'
            theme=ET.fromstring(z.read('word/theme/theme1.xml'))
            for slot in ('accent1','hlink'): assert theme.find('.//a:clrScheme/a:%s/a:srgbClr'%slot,ns).get('val')=='004BAE', f'{name}: theme {slot} must be the rules blue'
            raw_styles=''.join(z.read(n).decode('utf8','ignore') for n in z.namelist() if n.endswith('.xml'))
            assert not re.search('4F81BD|365F91|1F497D|17365D|0EA79A|626975|Archivo|outerShdw',raw_styles,re.I), f'{name}: Office default or pre-v2 colour, font or shadow left'
            assert styles.find('.//w:style[@w:styleId="Title"]/w:pPr/w:pBdr',ns) is None, f'{name}: no rule under the document title'
            assert int(ET.fromstring(z.read('word/document.xml')).find('.//w:pgMar',ns).get('{%s}footer'%W))==1019, f'{name}: footer distance must keep the rule at y=272.27 mm'
            for branch in ('majorFont','minorFont'):
                font=theme.find('.//a:'+branch+'/a:ea',ns)
                assert font is not None and font.get('typeface')=='Pretendard', f'{name}: theme font family mismatch'
                hang=theme.find('.//a:'+branch+'/a:font[@script="Hang"]',ns)
                assert hang is not None and hang.get('typeface')=='Pretendard', f'{name}: Hang theme font mismatch'
            settings=ET.fromstring(z.read('word/settings.xml'))
            setting_ns={'w':W}
            assert settings.find('w:embedTrueTypeFonts',setting_ns).get('{%s}val'%W)=='true', f'{name}: embedded fonts not enabled'
            assert settings.find('w:saveSubsetFonts',setting_ns).get('{%s}val'%W)=='false', f'{name}: full font embedding not enabled'
            fonttable=ET.fromstring(z.read('word/fontTable.xml'))
            fontrels=ET.fromstring(z.read('word/_rels/fontTable.xml.rels'))
            relmap={r.get('Id'):r.get('Target') for r in fontrels.findall('{%s}Relationship'%P)}
            required={('Inter','embedRegular','fonts/Inter-Regular.ttf'),('Inter','embedBold','fonts/Inter-SemiBold.ttf'),('Pretendard','embedRegular','fonts/Pretendard-Regular.ttf'),('Pretendard','embedBold','fonts/Pretendard-SemiBold.ttf')}
            actual=set()
            font_order=[]
            for f in fonttable.findall('{%s}font'%W):
                fam=f.get('{%s}name'%W)
                if fam in ('Pretendard','Inter'):
                    font_order.append(fam)
                    assert f.find('{%s}charset'%W).get('{%s}val'%W)=='00', f'{name}: embedded font charset differs from Miranda reference'
                    assert f.find('{%s}family'%W).get('{%s}val'%W)=='swiss', f'{name}: embedded font family class differs from Miranda reference'
                    assert f.find('{%s}pitch'%W).get('{%s}val'%W)=='variable', f'{name}: embedded font pitch differs from Miranda reference'
                for slot in ('embedRegular','embedBold'):
                    node=f.find('{%s}%s'%(W,slot))
                    if node is None: continue
                    rid=node.get('{%s}id'%R); target=relmap.get(rid)
                    assert target and target.endswith('.odttf'), f'{name}: embedded {fam} font relationship missing'
                    key=node.get('{%s}fontKey'%W); guid=uuid.UUID(key.strip('{}'))
                    raw=z.read(posixpath.normpath('word/'+target))
                    original=bytearray(raw)
                    for i in range(32): original[i]^=guid.bytes[::-1][i%16]
                    srcfont={'Inter':{'embedRegular':'fonts/Inter-Regular.ttf','embedBold':'fonts/Inter-SemiBold.ttf'},'Pretendard':{'embedRegular':'fonts/Pretendard-Regular.ttf','embedBold':'fonts/Pretendard-SemiBold.ttf'}}[fam][slot]
                    assert bytes(original)==(ROOT/srcfont).read_bytes(), f'{name}: embedded {fam} {slot} payload/key mismatch'
                    actual.add((fam,slot,srcfont))
            assert actual==required, f'{name}: expected embedded Inter/Pretendard regular+semibold, got {actual}'
            assert font_order==['Pretendard','Inter'], f'{name}: embedded family order should match Miranda reference'
            ctype=ET.fromstring(z.read('[Content_Types].xml'))
            assert any(x.get('Extension')=='odttf' and x.get('ContentType')=='application/vnd.openxmlformats-officedocument.obfuscatedFont' for x in ctype.findall('{%s}Default'%CT)), f'{name}: obfuscated font content type missing'
            header=ET.fromstring(z.read('word/header1.xml'))
            grid=[int(x.get('{%s}w'%ns['w'])) for x in header.findall('.//w:tbl',ns)[0].findall('./w:tblGrid/w:gridCol',ns)]
        if letterhead: assert grid==[1644,8220], f'{name}: letterhead header grid must be 1644/8220 twips, got {grid}'
        else: assert len(grid)==3 and abs(sum(grid)-9865)<=1 and abs(grid[0]/56.6929-31.5)<.1, f'{name}: plain header grid must preserve logo slot and 174 mm width, got {grid}'
        extents=[(int(e.get('cx')),int(e.get('cy'))) for e in header.findall('.//{%s}extent'%WP)]
        anchors=header.findall('.//{%s}anchor'%WP)
        assert len(anchors)==2, f'{name}: expected page-anchored header rule and logo or emblem'
        anchor=next(a for a in anchors if abs(int(a.find('{%s}extent'%WP).get('cx'))/EMU_PER_MM-174)<.02)
        posh=anchor.find('{%s}positionH'%WP); posv=anchor.find('{%s}positionV'%WP)
        ax=int(posh.find('{%s}posOffset'%WP).text)/36000; ay=int(posv.find('{%s}posOffset'%WP).text)/36000
        line_h_mm=.5*25.4/72
        expected_x=18; expected_y=(50.0 if letterhead else 33.32)-line_h_mm/2
        assert abs(ax-expected_x)<.01 and abs(ay-expected_y)<.01, f'{name}: header accent page coordinates mismatch: {ax},{ay}'
        extent=anchor.find('{%s}extent'%WP)
        assert abs(int(extent.get('cx'))/EMU_PER_MM-174)<.02, f'{name}: anchored rule width mismatch'
        assert abs(int(extent.get('cy'))/EMU_PER_MM-line_h_mm)<.02, f'{name}: anchored rule height mismatch'
        assert not header.findall('.//{%s}srcRect'%A), f'{name}: header mark is cropped in OOXML'
        logo_cell=header.findall('.//w:tbl',ns)[0].findall('./w:tr/w:tc',ns)[0]
        logo_p=logo_cell.find('./w:p',ns); spacing=logo_p.find('./w:pPr/w:spacing',ns)
        if not letterhead:
            assert logo_p.find('./w:pPr/w:ind',ns) is None, f'{name}: page-anchored logo must not use an inline left indent'
            logo_anchor=next(a for a in anchors if abs(int(a.find('{%s}extent'%WP).get('cx'))/EMU_PER_MM-31)<.02)
            logo_h=logo_anchor.find('{%s}positionH'%WP); logo_v=logo_anchor.find('{%s}positionV'%WP)
            lx=int(logo_h.find('{%s}posOffset'%WP).text)/EMU_PER_MM; ly=int(logo_v.find('{%s}posOffset'%WP).text)/EMU_PER_MM
            assert abs(lx-15.41667)<.01 and abs(ly-18.49)<.01, f'{name}: logo page anchor mismatch: {lx},{ly}'
            logo_extent=logo_anchor.find('{%s}extent'%WP)
            assert abs(int(logo_extent.get('cy'))/EMU_PER_MM-(31*708/2400))<.02, f'{name}: anchored logo aspect ratio mismatch'
            right_cell=header.findall('.//w:tbl',ns)[0].findall('./w:tr/w:tc',ns)[-1]
            contact_p=right_cell.find('./w:p',ns)
            contact_spacing=contact_p.find('./w:pPr/w:spacing',ns)
            assert contact_spacing is None or int(contact_spacing.get('{%s}before'%ns['w']) or 0)>=0, f'{name}: contacts must not rely on negative paragraph spacing'
            contact_sizes=[run.font.size.pt for run in d.sections[0].header.tables[0].cell(0,-1).paragraphs[0].runs if run.text and run.font.size]
            assert contact_sizes and all(size==PLAIN_CONTACT_PT for size in contact_sizes), f'{name}: plain header contact must match {PLAIN_CONTACT_PT} pt token, got {contact_sizes}'
        assert spacing is not None and spacing.get('{%s}lineRule'%ns['w'])=='auto' and spacing.get('{%s}line'%ns['w'])=='240', f'{name}: logo paragraph must use automatic 12 pt line spacing so Word can expand around the image without clipping'
        if letterhead:
            assert extents and abs(extents[0][0]/EMU_PER_MM-25.22)<.02 and abs(extents[0][1]/EMU_PER_MM-25.22)<.02, f'{name}: UNIST emblem must be a 25.22 mm square, got {extents[:1]}'
        else:
            assert any(abs(x/EMU_PER_MM-31)<.02 and abs(y/EMU_PER_MM-(31*708/2400))<.02 for x,y in extents), f'{name}: HBRLRG logo must retain its source aspect ratio at 31 mm, got {extents}'
        J=lambda n: d.styles[n].paragraph_format.alignment
        assert J('Normal')==3 and all(J(n)==0 for n in ('Title','Heading 1','Heading 2','Header','Footer','HBRL Table Text','HBRL Table Head')), f'{name}: sentences justified, titles and tables left'
        assert '<w:autoHyphenation w:val="true"/>' in d.settings._element.xml, f'{name}: automatic hyphenation must be on'
        footer_text='\n'.join(p.text for p in d.sections[0].footer.paragraphs)+'\n'+'\n'.join(c.text for t in d.sections[0].footer.tables for row in t.rows for c in row.cells)
        assert 'HBRL RESEARCH GROUP' in footer_text and 'UNIST' in footer_text, f'{name}: two-line affiliation footer missing'
        assert not d.sections[0].footer.tables, f'{name}: A footer uses gray text lines, not a navy band/table'
        assert 'fictional' in d.core_properties.subject.lower() or '가상' in d.core_properties.subject, f'{name}: sample should be marked fictional'
    print('check_docs: PASS (4 editable A4 documents; UNIST letterhead and HBRLRG plain headers are separate)')
if __name__=='__main__': main()
