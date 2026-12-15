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
    require('49.90 mm')
    require('272.27 mm')
    require('24.32 × 24.32 mm')
    require('31.76 mm')
    require('아래 5 mm')
    require('y=32.50 mm')
    require('17.2 pt')
    assert s['width_pt']==960 and s['height_pt']==540
    assert d['page_mm']==[210,297] and d['margin_mm']==18
    assert d['letterhead_body_top_mm']==58.1 and d['header_rule_y_mm']==49.9 and d['footer_rule_y_mm']==272.27
    assert d['body_pt']==10.5 and d['body_leading_pt']==17.2
    assert d['letterhead_emblem_box_mm']==24.32 and d['letterhead_emblem_x_mm']==18 and d['letterhead_emblem_y_mm']==19.59
    assert d['letterhead_table_logo_slot_mm']==29 and d['plain_header_logo_width_mm']==31 and d['plain_header_logo_slot_mm']==31.5 and d['plain_header_contact_gap_mm']==12
    assert d['letterhead_rule_dot_x_mm']==31.76 and d['letterhead_rule_dot_y_mm']==50.04 and d['letterhead_rule_dot_mm']==0.6
    assert d['letterhead_rule_strip_top_mm']==49.6 and d['letterhead_rule_strip_height_mm']==0.74
    assert d['plain_header_accent_width_mm']==18 and d['plain_header_accent_height_px']==2 and d['plain_header_gap_mm']==5
    assert d['plain_header_accent_x_mm']==18 and d['plain_header_accent_y_mm']==32.5
    print('check_template_tokens: PASS (tokens agree with documented dimensions and palette)')
if __name__=='__main__': main()
