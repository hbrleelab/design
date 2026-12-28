#!/usr/bin/env python3
"""Rule-based checks for the current editable slide template."""
from pathlib import Path
import json, re, zipfile
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

ROOT=Path(__file__).resolve().parents[1]
VERSION=json.loads((ROOT/'design-system/v2.1/template-tokens.json').read_text())['version']
DECK=ROOT/f'templates/hbrlrg-slides-v{VERSION}.pptx'
PT=12700
def pt(v): return v/PT

def main():
    p=Presentation(DECK)
    assert len(p.slides)==6, f'expected 6 slides; found {len(p.slides)}'
    assert abs(pt(p.slide_width)-960)<.01 and abs(pt(p.slide_height)-540)<.01, 'canvas must be 960×540 pt'
    body=p.slides[1]
    body_text=' '.join(sh.text for sh in body.shapes if sh.has_text_frame)
    assert all(x in body_text for x in ('One clear takeaway','Evidence that supports the claim','Source, condition, and method')), 'slide 2: nested bullet sample missing'
    levels={q.level for sh in body.placeholders for q in sh.text_frame.paragraphs if sh.placeholder_format.idx==1}
    assert levels=={0,1}, 'slide 2: bullets must be native list levels in the body placeholder'
    with zipfile.ZipFile(DECK) as z:
        master=z.read('ppt/slideMasters/slideMaster1.xml').decode(); theme=z.read('ppt/theme/theme1.xml').decode(); every=''.join(z.read(n).decode('utf8','ignore') for n in z.namelist() if n.endswith('.xml'))
    assert re.findall(r'buChar char="(.)"',master)==['•']+['–']*8, 'master: list markers differ from the rules'
    assert set(re.findall(r'<a:lvl\dpPr[^>]*algn="(\w+)"',re.search(r'<p:bodyStyle.*?</p:bodyStyle>',master,re.S).group(0)))=={'just'}, 'master: body text must be justified'
    f=json.loads((ROOT/'design-system/v2.1/template-tokens.json').read_text())['slide']['footer']
    for layout in p.slide_layouts:
        logos=[s for s in layout.shapes if s.name=='HBRLRG logo']
        assert len(logos)==(0 if layout.name=='Blank' else 1), f'{layout.name}: content layouts carry the logo once'
        for s in logos:
            assert s._element.xpath('.//a:blip/@r:embed') and all(abs(pt(v)-w)<.02 for v,w in ((s.left,f['logo_x_pt']),(s.top,f['logo_y_pt']),(s.width,f['logo_width_pt']),(s.height,f['logo_width_pt']*708/2400))), f'{layout.name}: logo position or ratio'
            assert layout.part.related_part(s._element.xpath('.//a:blip/@r:embed')[0]).blob==(ROOT/f['logo_asset']).read_bytes(), 'logo must be the official file'
    assert 'RESEARCH GROUP' not in every, 'the text footer mark was replaced by the logo'
    assert 'outerShdw' not in every, 'no shadows anywhere, theme included'
    assert not re.search('0EA79A|4F81BD|Archivo|Calibri',every,re.I), 'pre-v2 or Office default colour or font left in the deck'
    assert theme.count('<a:ea typeface="Pretendard"/>')==2 and '<a:ea typeface="Pretendard"/>' in master, 'theme and master must name Pretendard for Korean'
    assert theme and 'typeface="Inter"' in theme and '<a:accent1><a:srgbClr val="004BAE"/>' in theme, 'theme must carry the rules font and blue'
    expected=['INVITED RESEARCH SEMINAR','01  ·  RESEARCH QUESTION','01  ·  RESEARCH QUESTION','PART 02','Main message','Thank you']
    for i,(s,want) in enumerate(zip(p.slides,expected),1):
        texts=[sh.text for sh in s.shapes if sh.has_text_frame]
        assert any(want in t for t in texts), f'slide {i}: required label/title absent'
        for sh in s.shapes:
            x,y,w,h=map(pt,(sh.left,sh.top,sh.width,sh.height))
            assert x>=-.05 and y>=-.05 and x+w<=960.05 and y+h<=540.05, f'slide {i}: object {sh.name} outside canvas'
    for i in (0,5):
        s=p.slides[i]
        first=s.shapes[0]
        assert first.shape_type==MSO_SHAPE_TYPE.AUTO_SHAPE and abs(pt(first.left))<.01 and abs(pt(first.top))<.01 and abs(pt(first.width)-960)<.01 and abs(pt(first.height)-540)<.01, f'slide {i+1}: full-bleed background must be first object'
        assert first.fill.fore_color.rgb and str(first.fill.fore_color.rgb).upper()=='14243F', f'slide {i+1}: cover/closing background must be #14243F'
    print('check_deck: PASS (6 slides, 16:9, native bullets, HBRLRG master and theme, bounds, full-bleed dark backgrounds)')
if __name__=='__main__': main()
