"""Markdown to a phone-readable PDF in the HBRLRG mobile template.

    python3 mobile/md2pdf.py guide.md guide.pdf

Pass --html to keep the intermediate HTML next to the PDF, which is the quicker
way to see why something laid out oddly.

Two things happen here that CSS alone cannot do.

Tables wider than four columns are rebuilt as one card per row, with each
column heading carried along as the label for its value. On a 124mm measure a
five-column table gives each column about 24mm — two or three Korean syllables
before it wraps — so the table has to become something else, not merely shrink.

Fonts are resolved to real files and declared with @font-face, so Chromium
embeds them in the PDF. Without this the output falls back to whatever the
machine happens to have, and Korean lands on a system face.
"""
import argparse
import html as html_mod
import re
import shutil
import sys
from copy import deepcopy
from pathlib import Path

import markdown
from lxml import etree as ET
from lxml import html as LH

ROOT = Path(__file__).resolve().parent.parent
CSS = Path(__file__).resolve().parent / "hbrlrg-mobile.css"
LOGO = ROOT / "assets/logo/hbrlrg-horizontal.png"

# Above this, a table stops being readable at this measure and becomes cards.
MAX_TABLE_COLS = 4

CHROMIUM_CANDIDATES = [
    "/opt/pw-browsers/chromium-1194/chrome-linux/chrome",
    "/opt/pw-browsers/chromium/chrome-linux/chrome",
    shutil.which("chromium") or "",
    shutil.which("google-chrome") or "",
]

FONTS = (
    "Inter-Regular.ttf",
    "Inter-SemiBold.ttf",
    "Pretendard-Regular.ttf",
    "Pretendard-SemiBold.ttf",
)

FACE = """@font-face{font-family:'Inter';src:url('{Inter-Regular.ttf}') format('truetype');font-weight:400;font-style:normal;}
@font-face{font-family:'Inter';src:url('{Inter-SemiBold.ttf}') format('truetype');font-weight:600;font-style:normal;}
@font-face{font-family:'Pretendard';src:url('{Pretendard-Regular.ttf}') format('truetype');font-weight:400;font-style:normal;}
@font-face{font-family:'Pretendard';src:url('{Pretendard-SemiBold.ttf}') format('truetype');font-weight:600;font-style:normal;}"""


# --- front matter ----------------------------------------------------------
def split_front_matter(text):
    """Pull a leading `--- key: value --- ` block off, if there is one."""
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"\'')
    return meta, text[m.end():]


# --- tables ----------------------------------------------------------------
# Inline markup a cell may carry into a card. A line break and a change of
# weight or size are the author's meaning, not decoration: dropping them runs
# the shop name straight into its address.
INLINE_KEEP = {"br", "b", "strong", "i", "em", "small", "sub", "sup",
               "code", "a", "span", "u", "s", "mark", "abbr"}
DROP_WHOLE = ("script", "style")
BLANK = {"", "-", "—", "–", "n/a", "N/A"}


def inline_fragment(cell):
    """Copy a cell's contents, keeping the inline markup and nothing else.

    Anything that is not inline is unwrapped rather than deleted, so a stray
    block element loses its tag but never its text. Whitespace is collapsed,
    which <br> survives because it is an element, not a space.
    """
    frag = deepcopy(cell)
    frag.tag = "span"
    frag.attrib.clear()
    ET.strip_elements(frag, *DROP_WHOLE, with_tail=False)
    loose = {el.tag for el in frag.iter()
             if isinstance(el.tag, str) and el.tag not in INLINE_KEEP} - {"span"}
    if loose:
        ET.strip_tags(frag, *loose)
    for node in frag.iter():
        if node.text:
            node.text = re.sub(r"\s+", " ", node.text)
        if node.tail:
            node.tail = re.sub(r"\s+", " ", node.tail)
    if frag.text:
        frag.text = frag.text.lstrip()
    for node in reversed(list(frag.iter())):
        if node is not frag and node.tail and node.tail.strip():
            node.tail = node.tail.rstrip()
            break
        if node.text and node.text.strip():
            node.text = node.text.rstrip()
            break
    return frag


def pour(dest, frag):
    """Move a fragment's text and children into dest, keeping order."""
    dest.text = frag.text
    for child in list(frag):
        dest.append(child)


def table_to_cards(table, doc):
    """Rebuild one wide table as a stack of cards, one per row.

    The first column becomes the card's title — in a listing it is the name of
    the thing, and reading it as a heading beats reading it as another labelled
    field. Every other column keeps its heading as the label.
    """
    heads = [" ".join(th.text_content().split())
             for th in table.xpath(".//thead//th")]
    if not heads:
        first = table.xpath(".//tr")[:1]
        if not first:
            return None
        heads = [" ".join(c.text_content().split())
                 for c in first[0].xpath("./th|./td")]

    rows = table.xpath(".//tbody/tr") or table.xpath(".//tr")[1:]
    if not rows:
        return None

    wrap = LH.Element("div")
    wrap.set("class", "cards")
    for tr in rows:
        cells = tr.xpath("./td|./th")
        if not cells:
            continue
        card = ET.SubElement(wrap, "div")
        card.set("class", "card")

        title = ET.SubElement(card, "div")
        title.set("class", "card__title")
        pour(title, inline_fragment(cells[0]))

        for head, cell in zip(heads[1:], cells[1:]):
            frag = inline_fragment(cell)
            if "".join(frag.itertext()).strip().lower() in BLANK:
                continue          # an empty cell is noise as a labelled row
            row = ET.SubElement(card, "div")
            row.set("class", "card__row")
            k = ET.SubElement(row, "span")
            k.set("class", "card__key")
            k.text = head
            v = ET.SubElement(row, "span")
            v.set("class", "card__val")
            pour(v, frag)
    return wrap


def rework_tables(doc):
    """Cards for wide tables; everything else is left as a table."""
    wide = kept = 0
    for table in doc.xpath("//table"):
        header_cells = table.xpath(".//thead//th") or table.xpath(".//tr[1]/*")
        if len(header_cells) > MAX_TABLE_COLS:
            cards = table_to_cards(table, doc)
            if cards is not None:
                table.getparent().replace(table, cards)
                wide += 1
                continue
        kept += 1
    return wide, kept


# --- fonts -----------------------------------------------------------------
def ensure_fonts(font_dir):
    """Resolve the v2.1 font files bundled with the design repository."""
    font_dir = Path(font_dir)
    missing = [name for name in FONTS if not (font_dir / name).is_file()]
    if missing:
        raise SystemExit("필요한 v2.1 글꼴 파일이 없습니다: " + ", ".join(missing))
    return {name: (font_dir / name).resolve().as_uri() for name in FONTS}


def fill_faces(faces):
    """Substitute by name. The keys contain dots, so str.format cannot do it."""
    out = FACE
    for name, uri in faces.items():
        out = out.replace("{%s}" % name, uri)
    return out


# --- page ------------------------------------------------------------------
def build_html(meta, body_html, faces):
    title = meta.get("title", "")
    subtitle = meta.get("subtitle", "")
    date = meta.get("date", "")
    cover = meta.get("cover", "true").lower() not in {"false", "no", "0"}

    head_fonts = fill_faces(faces) if faces else ""

    cover_html = ""
    if cover and title:
        cover_html = f"""<section class="page cover">
  <img class="cover__logo" src="{LOGO.resolve().as_uri()}" alt="HBRLRG">
  <div class="cover__spacer"></div>
  <h1 class="cover__title">{html_mod.escape(title)}</h1>
  {f'<p class="cover__subtitle">{html_mod.escape(subtitle)}</p>' if subtitle else ''}
  {f'<p class="cover__meta">{html_mod.escape(date)}</p>' if date else ''}
</section>
"""

    return f"""<!doctype html>
<html lang="{meta.get('lang', 'ko')}">
<head>
<meta charset="utf-8">
<title>{html_mod.escape(title) or 'HBRLRG'}</title>
<style>
{head_fonts}
{CSS.read_text(encoding='utf-8')}
</style>
</head>
<body>
{cover_html}<section class="page">
{body_html}
</section>
</body>
</html>
"""


def render(html_text, out_pdf, page_w, page_h, margin):
    from playwright.sync_api import sync_playwright

    exe = next((p for p in CHROMIUM_CANDIDATES if p and Path(p).exists()), None)
    tmp = Path(out_pdf).with_suffix(".render.html")
    tmp.write_text(html_text, encoding="utf-8")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=exe) if exe \
                else p.chromium.launch()
            page = browser.new_page()
            page.goto(tmp.resolve().as_uri(), wait_until="networkidle")
            page.pdf(path=str(out_pdf), width=page_w, height=page_h,
                     print_background=True,
                     margin={"top": margin, "bottom": margin,
                             "left": margin, "right": margin})
            browser.close()
    finally:
        tmp.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description="Markdown -> HBRLRG mobile PDF")
    ap.add_argument("source")
    ap.add_argument("output")
    ap.add_argument("--fonts", default=str(ROOT / "fonts"),
                    help="Inter·Pretendard Regular/SemiBold가 있는 저장소 fonts/ 폴더")
    ap.add_argument("--page", default="148mm x 210mm",
                    help='페이지 크기, 예 "90mm x 195mm"')
    ap.add_argument("--margin", default="12mm")
    ap.add_argument("--html", action="store_true", help="중간 HTML 도 남깁니다")
    args = ap.parse_args()

    text = Path(args.source).read_text(encoding="utf-8")
    meta, body = split_front_matter(text)

    body_html = markdown.markdown(
        body, extensions=["tables", "sane_lists", "attr_list"])
    doc = LH.fragment_fromstring(body_html, create_parent="div")
    wide, kept = rework_tables(doc)
    body_html = "".join(
        LH.tostring(c, encoding="unicode") for c in doc.iterchildren())

    faces = ensure_fonts(args.fonts)

    page_w, page_h = [s.strip() for s in args.page.lower().split("x")]
    page = build_html(meta, body_html, faces)

    if args.html:
        Path(args.output).with_suffix(".html").write_text(page, encoding="utf-8")

    render(page, args.output, page_w, page_h, args.margin)

    size = Path(args.output).stat().st_size / 1024
    print(f"  {args.output}  {size:.0f} KB · 카드로 바꾼 표 {wide}개 · "
          f"표로 둔 것 {kept}개")


if __name__ == "__main__":
    main()
