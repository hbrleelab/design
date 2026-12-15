#!/usr/bin/env python3
"""Regenerate into a temporary directory and compare all template artifacts."""
import hashlib, json, os, subprocess, sys, tempfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(p):
    p=Path(p)
    if p.suffix.lower() not in ('.docx','.pptx'): return p.read_bytes()
    h=hashlib.sha256()
    with zipfile.ZipFile(p) as z:
        for name in sorted(z.namelist()): h.update(name.encode('utf-8')); h.update(b'\0'); h.update(z.read(name)); h.update(b'\0')
    return h.digest()
def main():
    with tempfile.TemporaryDirectory(prefix='hbrlrg-template-check-') as td:
        env=os.environ.copy(); env['HBRLRG_TEMPLATE_OUT']=td
        subprocess.run([sys.executable,str(ROOT/'tools/build_templates.py')],env=env,check=True,cwd=ROOT)
        target=ROOT/'templates'; generated=set(p.name for p in Path(td).iterdir()); committed=set(p.name for p in target.iterdir() if p.is_file() and p.name!='README.md')
        assert generated==committed, f'template file set differs: generated={generated}, stored={committed}'
        for name in sorted(generated - {'template-manifest.json'}):
            a=digest(Path(td)/name); b=digest(target/name)
            assert a==b, f'{name} is stale; regenerate from current rules and tokens'
        built=json.loads((Path(td)/'template-manifest.json').read_text())
        stored=json.loads((target/'template-manifest.json').read_text())
        assert {k:v for k,v in built.items() if k!='outputs'} == {k:v for k,v in stored.items() if k!='outputs'}, 'manifest metadata is stale'
        assert set(built['outputs']) == set(stored['outputs']), 'manifest output list differs'
        for name, expected in stored['outputs'].items():
            actual=hashlib.sha256((target/name).read_bytes()).hexdigest()
            assert actual==expected, f'{name} raw SHA-256 does not match template-manifest.json'
    subprocess.run([sys.executable,str(ROOT/'tools/check_deck.py')],check=True,cwd=ROOT)
    subprocess.run([sys.executable,str(ROOT/'tools/check_lockup.py')],check=True,cwd=ROOT)
    subprocess.run([sys.executable,str(ROOT/'tools/check_template_tokens.py')],check=True,cwd=ROOT)
    subprocess.run([sys.executable,str(ROOT/'tools/check_docs.py')],check=True,cwd=ROOT)
    print('check_templates: PASS (same OOXML content after regeneration; deck, lockup, and token checks passed)')
if __name__=='__main__': main()
