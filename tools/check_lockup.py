#!/usr/bin/env python3
"""Check the exact lockup art and placement on the cover and closing slides."""
import json
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
ROOT=Path(__file__).resolve().parents[1]; VERSION=json.loads((ROOT/'design-system/v2.1/template-tokens.json').read_text())['version']; DECK=ROOT/f'templates/hbrlrg-slides-v{VERSION}.pptx'; PT=12700
def pt(v): return v/PT
def main():
    prs=Presentation(DECK)
    expected={
      'logo/hbrlrg-horizontal-reverse.png':(50.228,46.228,117.264,34.593),
      'logo/unist-wordmark-onnavy.png':(59.413,427.413,117.333,44.939),
      'assets/cm-logo-onnavy.png':(458.784,394.486,222.054,111.027),
    }
    for idx in (0,5):
        slide=prs.slides[idx]
        pics=[x for x in slide.shapes if x.shape_type==MSO_SHAPE_TYPE.PICTURE]
        assert len(pics)==3, f'slide {idx+1}: expected exactly 3 official lockup images, got {len(pics)}'
        for asset,(x,y,w,h) in expected.items():
            raw=(ROOT/asset).read_bytes() if asset.startswith('assets/') else (ROOT/'assets'/asset).read_bytes()
            match=[p for p in pics if p.image.blob==raw]
            assert len(match)==1, f'slide {idx+1}: source image mismatch: {asset}'
            p=match[0]; actual=tuple(map(pt,(p.left,p.top,p.width,p.height)))
            assert all(abs(a-b)<.03 for a,b in zip(actual,(x,y,w,h))), f'slide {idx+1}: {asset} placement {actual}'
        texts='\n'.join(sh.text for sh in slide.shapes if sh.has_text_frame)
        assert 'Professor, Graduate School of' in texts and 'Executive Editor, Chemistry of Materials' in texts, f'slide {idx+1}: lockup wording missing'
    print('check_lockup: PASS (official source images, exact placement and lockup text on cover/closing)')
if __name__=='__main__': main()
