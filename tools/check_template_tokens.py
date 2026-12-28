#!/usr/bin/env python3
"""Fail when the generation token file no longer matches documented v2.0 rules."""
import json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RULES=(ROOT/'design-system/v2.0/디자인규칙_확정안.md').read_text()
TOK=json.loads((ROOT/'design-system/v2.0/template-tokens.json').read_text())
def require(fragment): assert fragment in RULES, f'rule text missing expected value: {fragment}'
def main():
    s=TOK['slide']; d=TOK['document']
    for key in ('blue','dark','doc_dark','parch','emerald'):
        value=s[key].upper()
        require('#'+value)
    require('960 × 540 pt')
    require('58.10 mm')
    require('y=50.00 mm')
    require('272.27 mm')
    require('25.22 mm')
    require('#D8DEE7')
    require('hbrl-research.group')
    require('17.2 pt')
    assert s['width_pt']==960 and s['height_pt']==540
    assert d['page_mm']==[210,297] and d['margin_mm']==18
    assert d['letterhead_body_top_mm']==58.1 and d['letterhead_rule_y_mm']==50.0 and d['plain_header_rule_y_mm']==33.32 and d['footer_rule_y_mm']==272.27
    assert d['body_pt']==10.5 and d['body_leading_pt']==17.2
    assert d['letterhead_emblem_box_mm']==25.22 and d['letterhead_emblem_x_mm']==18 and d['letterhead_emblem_y_mm']==19.22
    assert d['letterhead_table_logo_slot_mm']==29 and d['plain_header_logo_width_mm']==31 and d['plain_header_logo_slot_mm']==31.5 and d['plain_header_contact_gap_mm']==12
    assert d['plain_header_logo_asset']=='assets/logo/hbrlrg-horizontal-blue.png'
    assert d['plain_header_logo_anchor_x_mm']==15.41667 and d['plain_header_logo_anchor_y_mm']==18.49
    bullet=d['bullet_list']
    assert [x['marker'] for x in bullet['levels']]==['■','–','○']
    assert [x['marker_color'] for x in bullet['levels']]==['004BAE','626975','626975']
    assert all(x['text_color']=='333333' for x in bullet['levels'])
    assert [(x['space_before_pt'],x['space_after_pt']) for x in bullet['levels']]==[(8,1),(0,1),(0,1)]
    assert all(x['hanging_mm']==6.35 and 'mark_raise_pt' not in x for x in bullet['levels'])
    assert bullet['use_fourth_level'] is False
    require('HBRL Bullet 1 Parent')
    require('세 단계 모두 본문색')
    sb=s['bullet_list']
    assert sb['markers']==['■','–','○'] and sb['font_size_pt']==[13,12,11.5]
    assert sb['marker_colors']==['004BAE','626975','626975'] and sb['text_color']=='333333'
    assert d['header_rule_color']=='D8DEE7' and d['header_rule_pt']==0.5
    assert d['letterhead_rule_y_mm']==50.0 and d['plain_header_rule_y_mm']==33.32
    assert d['plain_header_contact_lines']==['https://hbrl-research.group','hbrlee@unist.ac.kr']
    assert d['plain_header_contact_pt']==7.4 and d['plain_header_contact_color']=='666666'
    print('check_template_tokens: PASS (tokens agree with documented dimensions and palette)')
if __name__=='__main__': main()
