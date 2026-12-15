#!/usr/bin/env python3
"""Rule-based checks for the v2.0.8 editable slide template."""
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

ROOT=Path(__file__).resolve().parents[1]
DECK=ROOT/'templates/hbrlrg-slides-v2.0.8.pptx'
PT=12700
def pt(v): return v/PT

def main():
    p=Presentation(DECK)
    assert len(p.slides)==4, f'expected 4 layouts; found {len(p.slides)}'
    assert abs(pt(p.slide_width)-960)<.01 and abs(pt(p.slide_height)-540)<.01, 'canvas must be 960×540 pt'
    expected=['INVITED RESEARCH SEMINAR','01  ·  RESEARCH QUESTION','PART 02','Thank you']
    for i,(s,want) in enumerate(zip(p.slides,expected),1):
        texts=[sh.text for sh in s.shapes if sh.has_text_frame]
        assert any(want in t for t in texts), f'slide {i}: required label/title absent'
        for sh in s.shapes:
            x,y,w,h=map(pt,(sh.left,sh.top,sh.width,sh.height))
            assert x>=-.05 and y>=-.05 and x+w<=960.05 and y+h<=540.05, f'slide {i}: object {sh.name} outside canvas'
    for i in (0,3):
        s=p.slides[i]
        first=s.shapes[0]
        assert first.shape_type==MSO_SHAPE_TYPE.AUTO_SHAPE and abs(pt(first.left))<.01 and abs(pt(first.top))<.01 and abs(pt(first.width)-960)<.01 and abs(pt(first.height)-540)<.01, f'slide {i+1}: full-bleed background must be first object'
        assert first.fill.fore_color.rgb and str(first.fill.fore_color.rgb).upper()=='14243F', f'slide {i+1}: cover/closing background must be #14243F'
    print('check_deck: PASS (4 slides, 16:9, required layouts, bounds, full-bleed dark backgrounds)')
if __name__=='__main__': main()
