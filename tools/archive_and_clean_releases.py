#!/usr/bin/env python3
"""Back up every release asset locally, verify completeness, then remove finished samples.

Run manually when GitHub API connectivity is available:
  python3 tools/archive_and_clean_releases.py
Backup root is ~/art/design-archive/2026-12-12_견본파일/release-assets/.
No release asset is removed unless every asset for every release has a verified local copy.
"""
from __future__ import annotations
import hashlib, json, os, re, subprocess, sys
from pathlib import Path

REPO = "hbrleelab/design"
ARCHIVE = Path.home() / "art/design-archive/2026-12-12_견본파일/release-assets"
SAMPLE_SUFFIXES = {".pptx", ".docx"}
LOGO_PDF = re.compile(r"^hbrlrg-(?:horizontal|symbol).*\.pdf$", re.I)

def run(args: list[str]) -> str:
    p = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError(f"command failed ({p.returncode}): {' '.join(args)}\n{p.stderr.strip()}")
    return p.stdout

def is_sample(name: str) -> bool:
    lower = name.lower()
    suffix = Path(lower).suffix
    return suffix in SAMPLE_SUFFIXES or (suffix == ".pdf" and not LOGO_PDF.match(Path(lower).name)) or lower == "hbrlrg-templates.zip"

def main() -> None:
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    raw = run(["gh", "api", "--paginate", f"repos/{REPO}/releases?per_page=100"])
    # gh may concatenate page arrays; decode each JSON document.
    decoder = json.JSONDecoder(); pos=0; releases=[]
    while pos < len(raw):
        while pos < len(raw) and raw[pos].isspace(): pos += 1
        if pos >= len(raw): break
        obj, pos = decoder.raw_decode(raw, pos)
        releases.extend(obj if isinstance(obj,list) else [obj])
    releases.sort(key=lambda x:x.get("tag_name",""))
    manifest={"repository":REPO,"releases":[]}
    sample_assets=[]
    for rel in releases:
        tag=rel["tag_name"]; assets=rel.get("assets",[]); dest=ARCHIVE/tag
        if assets:
            dest.mkdir(parents=True,exist_ok=True)
            run(["gh","release","download",tag,"--repo",REPO,"--dir",str(dest)])
        current=[]
        for a in assets:
            f=dest/a["name"]
            if not f.is_file() or f.stat().st_size != a["size"]:
                raise RuntimeError(f"backup incomplete for {tag}/{a['name']}: missing or size mismatch")
            sha=hashlib.sha256(f.read_bytes()).hexdigest()
            current.append({"id":a["id"],"name":a["name"],"size":a["size"],"sha256":sha})
            if is_sample(a["name"]): sample_assets.append((tag,a["id"],a["name"],sha))
        manifest["releases"].append({"tag":tag,"asset_count":len(assets),"assets":current})
    mpath=ARCHIVE/"MANIFEST.json"; mpath.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    # Recheck all samples in the completed manifest before the first remote deletion.
    for tag,asset_id,name,sha in sample_assets:
        f=ARCHIVE/tag/name
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=sha:
            raise RuntimeError(f"backup checksum verification failed: {tag}/{name}")
    for tag,asset_id,name,_ in sample_assets:
        run(["gh","api","--method","DELETE",f"repos/{REPO}/releases/assets/{asset_id}"])
        print(f"removed {tag}/{name}")
    print(f"backup: {mpath}; removed finished assets: {len(sample_assets)}")

if __name__ == "__main__":
    try: main()
    except Exception as e:
        print(str(e),file=sys.stderr); sys.exit(1)
