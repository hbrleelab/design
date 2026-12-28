#!/usr/bin/env python3
"""Fail when the token file no longer matches the documented v2.1 rules."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; BASE=ROOT/'design-system/v2.1'
RULES=(BASE/'디자인규칙_확정안.md').read_text(); TOK=json.loads((BASE/'template-tokens.json').read_text())
def require(fragment): assert fragment in RULES, f'rule text missing expected value: {fragment}'
def main():
    s=TOK['slide']; d=TOK['document']; b=d['bullet_list']
    for key in ('blue','dark','doc_dark','parch','emerald','muted','hairline','subtitle','cover_topic_rule_color'): require('#'+s[key].upper())
    for text in ('960×540 pt','y=58.10 mm','y=50.00 mm','y=33.32 mm','y=272.27 mm','25.22 mm','#D8DEE7','6.5 pt MUTED','슬라이드는 최대 2단','일반 문서 연락처 7 pt','다쪽 CV는 행간 1.5','1쪽 CV 본문은 8.5 pt'):
        require(text)
    assert s['width_pt']==960 and s['height_pt']==540
    assert d['page_mm']==[210,297] and d['margin_mm']==18 and d['footer_rule_y_mm']==272.27
    assert d['letterhead_body_top_mm']==58.1 and d['letterhead_rule_y_mm']==50.0 and d['plain_header_rule_y_mm']==33.32
    assert (d['letterhead_emblem_box_mm'],d['letterhead_emblem_x_mm'],d['letterhead_emblem_y_mm'])==(25.22,18,19.22)
    assert d['plain_header_logo_asset']=='assets/logo/hbrlrg-horizontal-blue.png' and d['plain_header_logo_width_mm']==31
    assert d['header_rule_color']=='D8DEE7' and d['header_rule_pt']==0.5
    assert all(v*2==int(v*2) for v in d['font_sizes_pt'].values()), 'Word stores half points only'
    assert d['plain_header_contact_pt']==d['font_sizes_pt']['plain_contact']==7, 'plain header contact must be 7 pt in token and generated style'
    cv=d['cv']; assert cv['multi_page']=={'line_spacing_multiple':1.5,'paragraph_after_pt':6,'bullet_level_font_size_pt':{'2':10.5,'3':10.5}}
    assert cv['one_page']['body_font_size_pt']==8.5, 'one-page CV body must remain 8.5 pt'
    levels=b['levels']; sb=s['bullet_list']
    assert [x['marker'] for x in levels]==['•','–','◦'] and [x['marker_color'] for x in levels]==['004BAE','666666','666666']
    assert [x['marker_scale'] for x in levels]==[1.25,1.0,1.15] and all(x['text_color']=='333333' for x in levels)
    assert sb['markers']==['•','–'] and sb['marker_colors']==['004BAE','666666'] and sb['max_level']==2 and b['max_level']==3
    assert TOK['bullet_list']['slide']==sb and TOK['bullet_list']['document']['levels']==levels, 'the two bullet blocks must stay identical'
    print('check_template_tokens: PASS (tokens agree with documented dimensions and palette)')
if __name__=='__main__': main()
