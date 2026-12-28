"""Generate PowerPoint templates from the HBRLRG design system.

The HTML templates in this repository are the source of truth — they are text,
so a change to them shows up in a diff. Office files are binary, so they are
built from the same tokens at release time and attached to the release rather
than committed. See DEPLOY.md §6.

    python3 tools/build_office.py [outdir]

Needs python-pptx, python-docx, and Pillow. Fonts are embedded into the .pptx
when a directory of Archivo TTFs is passed as HBRLRG_FONT_DIR. Document fonts
are embedded by the release workflow after the A templates are built.
"""
import os
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn as pqn
from pptx.util import Emu, Inches, Pt

import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt as DocPt, RGBColor as DocRGB

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# --- design tokens ---------------------------------------------------------
NAVY = RGBColor(0x14, 0x24, 0x3F)
TEAL = RGBColor(0x0E, 0xA7, 0x9A)
INK = RGBColor(0x2B, 0x2F, 0x36)
MUTED = RGBColor(0x6B, 0x72, 0x80)
SURFACE = RGBColor(0xF6, 0xF7, 0xF9)
HAIRLINE = RGBColor(0xE4, 0xE7, 0xEC)
DIVIDER = RGBColor(0xD2, 0xD6, 0xDD)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ON_NAVY = RGBColor(0x93, 0xA2, 0xBC)
ON_NAVY_DIM = RGBColor(0x6E, 0x82, 0xA3)
NAVY_RULE = RGBColor(0x2C, 0x40, 0x66)
FOOT = RGBColor(0x9A, 0xA1, 0xAB)

LATIN = "Archivo"
HANGUL = "Pretendard"

# The master is 1920x1080 on a 13.333in stage: 144px per inch, and a pixel of
# type is half a point. Every number below is the px value from the HTML.
PXI = 1.0 / 144.0
W_PX, H_PX = 1920, 1080
MARGIN = 120
BODY_W = W_PX - 2 * MARGIN

# The group name is already in the logo beside it, so the footer carries
# only the two things an audience member would write down.
CONTACT = "hbrlee@unist.ac.kr    |    https://hbrl-research.group"
NAME = "Han-Bo-Ram Lee"
AFFIL = ("Professor, Graduate School of Semiconductor Materials "
         "& Devices Engineering, UNIST")
EDITOR = "Executive Editor, Chemistry of Materials\nACS Publications"


def px(v):
    return Inches(v * PXI)


def ppt(v):
    return Pt(v / 2.0)


# --- pptx helpers ----------------------------------------------------------
def rect(slide, x, y, w, h, fill):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, px(x), px(y), px(w), px(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def text(slide, x, y, w, h, body, size, colour, *, bold=False, spacing=None,
         align=PP_ALIGN.LEFT, tracking=None, wrap=True, anchor=None):
    box = slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    if anchor:
        tf.vertical_anchor = anchor
    for i, line in enumerate(body.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        r.font.name = LATIN
        r.font.size = ppt(size)
        r.font.bold = bold
        r.font.color.rgb = colour
        # East-Asian font, so Korean typed into the template lands on Pretendard
        rPr = r._r.get_or_add_rPr()
        ea = rPr.makeelement(qn("a:ea"), {"typeface": HANGUL})
        rPr.append(ea)
        if tracking is not None:
            rPr.set("spc", str(int(tracking * size / 2 * 100)))
    return box


def picture(slide, name, x, y, h):
    from PIL import Image
    path = ASSETS / name
    with Image.open(path) as im:
        w = h * im.width / im.height
    return slide.shapes.add_picture(str(path), px(x), px(y), px(w), px(h))


def header(slide, eyebrow, heading, subtitle=None):
    """Eyebrow, heading, and the teal-capped divider — the lab's signature."""
    y = 56
    if eyebrow:
        text(slide, MARGIN, y, BODY_W, 30, eyebrow, 24, TEAL,
             bold=False, tracking=0.14)
        y += 48
    text(slide, MARGIN, y, BODY_W, 90, heading, 60, NAVY, bold=True, spacing=1.1)
    y += 90
    rect(slide, MARGIN, y + 1.5, BODY_W, 2, HAIRLINE)
    rect(slide, MARGIN, y, 88, 5, TEAL)
    if subtitle:
        text(slide, MARGIN, y + 26, BODY_W, 44, subtitle, 28, MUTED)
    return 268


def _pad_right(name):
    """Fraction of the file's width that is transparent on the right of the artwork."""
    from PIL import Image
    with Image.open(ASSETS / name) as im:
        box = im.convert("RGBA").split()[-1].getbbox() or (0, 0, im.width, im.height)
        return (im.width - box[2]) / im.width


def lockup(slide, last_line, light=False):
    """The credential block the cover and the closing slide both carry.

    Two columns: UNIST emblem + affiliation, then the Chemistry of Materials
    logo + editorial title. Both slides use the same geometry as the HTML, so
    they cannot drift apart; every number here is the px value from
    slides/slides-en-dark.html (the light deck shares it).

    On white the emblem file swaps for the light-ground tile; the CM artwork
    carries its own white box, so the one file serves both grounds.

    Each logo's width comes from the file, never from a hard-coded box — the CM
    artwork is 2.0:1, and stating a width stretched it in an earlier version.
    """
    fg, sub, dim = (NAVY, MUTED, MUTED) if light else (WHITE, ON_NAVY, ON_NAVY_DIM)
    rect(slide, MARGIN, 814, BODY_W, 1, HAIRLINE if light else NAVY_RULE)
    text(slide, MARGIN, 840, 900, 40, NAME, 30, fg, bold=True, spacing=1.15)

    emblem_file = "unist-emblem.png" if light else "unist-emblem-onnavy.png"
    emblem = picture(slide, emblem_file, MARGIN, 892, 84)
    # Gaps are measured from the logo's visible edge, not the file's edge: both
    # PNGs carry transparent padding (the CM artwork ~8 % each side), which made
    # the CM text sit 46 px from the visible logo while UNIST sat 24 px (v1.17).
    x = MARGIN + emblem.width / px(1) * (1 - _pad_right(emblem_file)) + 24
    text(slide, x, 892, 543, 84, AFFIL, 24, sub, spacing=1.35,
         anchor=MSO_ANCHOR.MIDDLE)

    # The CM block moves left by the emblem's own right padding, so the gap
    # between the two blocks is the same on both grounds.
    cm_x = 773 - round(84 * _pad_right(emblem_file))
    cm = picture(slide, "cm-logo-onnavy.png", cm_x, 881, 109)
    x = cm_x + cm.width / px(1) * (1 - _pad_right("cm-logo-onnavy.png")) + 24
    text(slide, x, 881, 501, 109, EDITOR, 24, sub, spacing=1.35,
         anchor=MSO_ANCHOR.MIDDLE)

    text(slide, MARGIN, 1013, 900, 40, last_line, 24, dim, wrap=False)


def footer(slide, section=None, on_navy=False):
    """Logo, then the section the slide belongs to, then the contact line.

    The section title tells a listener who joined late where they are, which the
    eyebrow only does while the header is still on screen. Slides that belong to
    no section (the agenda, the closing) pass section=None and get logo only.
    """
    logo = picture(slide, "logo/hbrlrg-horizontal-reverse.png" if on_navy
                   else "logo/hbrlrg-horizontal.png", MARGIN, 1004, 42)
    if section:
        x = MARGIN + logo.width / px(1) + 28
        rect(slide, x, 1015, 1, 20, NAVY_RULE if on_navy else DIVIDER)
        text(slide, x + 29, 1010, 900, 30, section, 24,
             ON_NAVY if on_navy else INK, wrap=False)
    text(slide, W_PX - MARGIN - 900, 1010, 900, 30, CONTACT, 24,
         ON_NAVY_DIM if on_navy else FOOT, align=PP_ALIGN.RIGHT, wrap=False)


def bullets(slide, y, items):
    for line in items:
        rect(slide, MARGIN, y + 17, 14, 14, TEAL)
        text(slide, MARGIN + 36, y, BODY_W - 36, 60, line, 34, INK, spacing=1.4)
        y += 72
    return y


def slot(slide, x, y, w, h, label):
    """A figure well — where a plot or micrograph gets pasted in."""
    box = rect(slide, x, y, w, h, SURFACE)
    box.line.color.rgb = HAIRLINE
    box.line.width = Pt(1)
    text(slide, x, y + h / 2 - 16, w, 32, label, 24, MUTED, align=PP_ALIGN.CENTER)
    return box


def build_pptx(out, light=False):
    """The 12-layout deck. light=True keeps every layout and its geometry and
    moves the five dark grounds (cover, section, full-bleed, statement,
    closing) onto white or Surface: the regular logo instead of the reverse,
    navy type instead of white. The content slides are white in both."""
    prs = Presentation()
    prs.slide_width, prs.slide_height = px(W_PX), px(H_PX)
    blank = prs.slide_layouts[6]

    def new(bg=WHITE):
        s = prs.slides.add_slide(blank)
        rect(s, 0, 0, W_PX, H_PX, bg)
        return s

    dark_bg = WHITE if light else NAVY
    logo = "logo/hbrlrg-horizontal.png" if light else "logo/hbrlrg-horizontal-reverse.png"
    fg, sub = (NAVY, MUTED) if light else (WHITE, ON_NAVY)

    # 01 Title -------------------------------------------------------------
    s = new(dark_bg)
    picture(s, logo, MARGIN, 96, 68)
    rect(s, MARGIN, 248, 88, 5, TEAL)
    text(s, MARGIN, 283, 1560, 240, "Presentation title goes here", 108, fg,
         bold=True, spacing=1.02)
    text(s, MARGIN, 560, 1500, 70, "One line that unpacks the title", 36, sub)
    lockup(s, "Venue  ·  Month 00, 2026", light)
    s.notes_slide.notes_text_frame.text = (
        "표지. 제목은 26자 안팎에서 줄이 바뀝니다. 발표 장소와 날짜는 맨 아래 줄에."
    )

    # 02 Agenda ------------------------------------------------------------
    s = new()
    y = header(s, None, "Agenda")
    for i, item in enumerate(["Background", "ALD fundamentals",
                              "Process optimization", "Results", "Outlook"], 1):
        text(s, MARGIN, y, 80, 50, f"{i:02d}", 34, TEAL, bold=True)
        text(s, MARGIN + 90, y, BODY_W - 90, 50, item, 34, NAVY)
        y += 78
    footer(s)
    s.notes_slide.notes_text_frame.text = "목차. 번호는 본문 슬라이드 아이브로우와 짝을 맞춥니다."

    # 03 Section -----------------------------------------------------------
    # Surface rather than white on the light deck, so a section break still
    # reads as a pause between runs of white content slides.
    s = new(SURFACE if light else NAVY)
    rect(s, MARGIN, 440, 88, 5, TEAL)
    text(s, MARGIN, 486, 1400, 60, "02", 32, TEAL, bold=True, tracking=0.14)
    text(s, MARGIN, 540, 1560, 160, "Section title", 104, fg, bold=True,
         spacing=1.05)
    s.notes_slide.notes_text_frame.text = "섹션 구분. 번호는 목차와 같게."

    # 04 Content -----------------------------------------------------------
    s = new()
    y = header(s, "02  ·  ALD FUNDAMENTALS", "Four steps of the self-limiting cycle")
    bullets(s, y, [
        "Precursor pulse saturates at a single monolayer",
        "First purge removes unreacted precursor and byproducts",
        "Reactant pulse completes the ligand exchange",
        "Second purge closes the cycle — thickness follows cycle count",
    ])
    footer(s, "ALD Fundamentals")
    s.notes_slide.notes_text_frame.text = (
        "본문. 불릿은 상단 절반만 쓰고 아래는 그림 자리로 비워 둡니다."
    )

    # 05 Figure, full ------------------------------------------------------
    s = new()
    y = header(s, "03  ·  PROCESS OPTIMIZATION", "Wafer-scale uniformity")
    slot(s, MARGIN, y, BODY_W, 660, "Drop a plot, micrograph, or schematic")
    footer(s, "Process Optimization")

    # 06 Figure, two up ----------------------------------------------------
    s = new()
    y = header(s, "03  ·  PROCESS OPTIMIZATION", "Growth behavior by material")
    half = (BODY_W - 40) / 2
    slot(s, MARGIN, y, half, 600, "Left figure")
    slot(s, MARGIN + half + 40, y, half, 600, "Right figure")
    text(s, MARGIN, y + 620, half, 40, "Caption for the left figure", 22, MUTED)
    text(s, MARGIN + half + 40, y + 620, half, 40, "Caption for the right figure",
         22, MUTED)
    footer(s, "Process Optimization")

    # 07 Figure + text -----------------------------------------------------
    s = new()
    y = header(s, "03  ·  PROCESS OPTIMIZATION", "Uniformity across the wafer")
    slot(s, MARGIN, y, 980, 620, "Figure")
    bullets(s, y, [])
    tx = MARGIN + 1020
    for line in ["Thickness varies by less than 1% edge to edge",
                 "The window holds across three precursor systems",
                 "Cycle count, not exposure time, sets the thickness"]:
        text(s, tx, y, BODY_W - 1020, 120, line, 30, INK, spacing=1.4)
        y += 130
    footer(s, "Process Optimization")

    # 08 Data --------------------------------------------------------------
    s = new()
    y = header(s, "03  ·  PROCESS OPTIMIZATION", "Standard process conditions")
    cols = [520, 380, 380, 400]
    heads = ["Parameter", "HfO₂", "Al₂O₃", "Note"]
    rows = [["Deposition temperature", "250 °C", "200 °C", "ALD window"],
            ["Precursor", "TEMAH", "TMA", "—"],
            ["Cycles", "300", "250", "±0.8% reproducibility"],
            ["Substrate", "Si (100)", "Si (100)", "Room temperature load"]]
    x = MARGIN
    rect(s, MARGIN, y, BODY_W, 56, SURFACE)
    for w, h in zip(cols, heads):
        text(s, x + 16, y + 16, w - 32, 32, h, 24, MUTED, tracking=0.08)
        x += w
    y += 56
    for row in rows:
        x = MARGIN
        for w, cell in zip(cols, row):
            text(s, x + 16, y + 16, w - 32, 40, cell, 28, INK)
            x += w
        rect(s, MARGIN, y + 66, BODY_W, 1, HAIRLINE)
        y += 68
    text(s, MARGIN, y + 14, BODY_W, 40,
         "Table 1. Captions sit below the table, without terminal punctuation",
         22, MUTED)
    footer(s, "Process Optimization")

    # 09 Metrics -----------------------------------------------------------
    s = new(SURFACE)
    y = header(s, "03  ·  PROCESS OPTIMIZATION", "Three numbers that carry the talk")
    third = (BODY_W - 80) / 3
    for i, (fig, lab) in enumerate([("92%", "Deposition accuracy"),
                                    ("±0.8%", "Thickness reproducibility"),
                                    ("10+", "Cycles simulated end to end")]):
        x = MARGIN + i * (third + 40)
        rect(s, x, y, 88, 5, TEAL)
        text(s, x, y + 40, third, 130, fig, 108, NAVY, bold=True)
        text(s, x, y + 190, third, 60, lab, 26, MUTED, spacing=1.35)
    footer(s, "Process Optimization")

    # 10 Full-bleed image --------------------------------------------------
    s = new(dark_bg)
    slot(s, 0, 0, W_PX, H_PX, "Drop an equipment or laboratory photograph")
    if light:
        # A white caption plate instead of navy type straight on the photo:
        # navy on an unknown photograph is unreadable half the time.
        rect(s, 72, 764, 1100, 244, WHITE)
    rect(s, MARGIN, 812, 88, 5, TEAL)
    text(s, MARGIN, 856, 1000 if light else 1400, 100, "Caption over the image", 72,
         fg, bold=True)
    s.notes_slide.notes_text_frame.text = "전면 이미지. 사진을 넣으면 회색 자리를 덮습니다." + (
        " 사진을 넣은 뒤 흰 설명판과 제목을 맨 앞으로 가져오세요." if light else "")

    # 11 Statement ---------------------------------------------------------
    if light:
        s = new(WHITE)
        rect(s, MARGIN, 340, 88, 5, TEAL)
        text(s, MARGIN, 400, BODY_W, 300,
             "One sentence the audience should leave with.", 84, NAVY, bold=True,
             spacing=1.15)
        s.notes_slide.notes_text_frame.text = "선언. 한 문장만. 로고는 넣지 않습니다."
    else:
        s = new(TEAL)
        text(s, MARGIN, 400, BODY_W, 300,
             "One sentence the audience should leave with.", 84, WHITE, bold=True,
             spacing=1.15)
        s.notes_slide.notes_text_frame.text = "선언. 한 문장만. 강조색 위이므로 로고는 넣지 않습니다."

    # 12 Closing -----------------------------------------------------------
    # The closing carries the same credential lockup as the cover: an audience
    # photographs this slide, so both affiliations have to be on it. It takes no
    # standard footer — the lockup occupies that space.
    s = new(dark_bg)
    picture(s, logo, MARGIN, 96, 68)
    rect(s, MARGIN, 438, 88, 5, TEAL)
    text(s, MARGIN, 471, 1560, 110, "Thank you", 92, fg, bold=True,
         spacing=1.04)
    text(s, MARGIN, 595, 1400, 60,
         "Questions and collaboration proposals are welcome.", 32, sub,
         spacing=1.45)
    lockup(s, CONTACT, light)
    s.notes_slide.notes_text_frame.text = (
        "맺음. 표지와 같은 소속 로크업 — UNIST 와 Chemistry of Materials 둘 다."
    )

    if light:
        # Every rectangle sets its own fill and line, but still points at the
        # theme's effect style. PowerPoint honours the empty effectLst and
        # draws no shadow; LibreOffice, Keynote and the PDF sample draw one,
        # and on white it shows as a grey smear under every bar and plate.
        for slide in prs.slides:
            for shape in slide.shapes:
                style = shape._element.find(pqn("p:style"))
                if style is not None:
                    shape._element.remove(style)
    prs.save(out)
    return len(prs.slides.__iter__.__self__._sldIdLst)


# --- docx ------------------------------------------------------------------
D_BLUE = DocRGB(0x00, 0x4B, 0xAE)
D_NAVY = DocRGB(0x00, 0x0E, 0x2D)
D_PARCH = DocRGB(0xEF, 0xF3, 0xF6)
D_INK = DocRGB(0x11, 0x11, 0x11)
D_BODY = DocRGB(0x33, 0x33, 0x33)
D_MUTED = DocRGB(0x66, 0x66, 0x66)
D_HAIR = "E3E3E3"
D_EMER = "43C1C3"
D_LATIN = "Inter"


def dset(run, size, colour, *, bold=False, latin=D_LATIN):
    run.font.name = latin
    run.font.size = DocPt(size)
    run.font.bold = bold
    run.font.color.rgb = colour
    rPr = run._r.get_or_add_rPr()
    rf = rPr.get_or_add_rFonts()
    rf.set(qn("w:eastAsia"), HANGUL)
    rf.set(qn("w:ascii"), latin)
    rf.set(qn("w:hAnsi"), latin)


def cell_border_bottom(cell, colour, size):
    """size is in eighths of a point."""
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.makeelement(qn("w:tcBorders"), {})
    borders.append(borders.makeelement(qn("w:bottom"), {
        qn("w:val"): "single", qn("w:sz"): str(size),
        qn("w:space"): "0", qn("w:color"): colour,
    }))
    tcPr.append(borders)


def cell_shading(cell, colour):
    tcPr = cell._tc.get_or_add_tcPr()
    shade = tcPr.makeelement(qn("w:shd"), {
        qn("w:fill"): colour, qn("w:val"): "clear",
    })
    tcPr.append(shade)


def rule(doc):
    """Approved A divider: short blue stroke, tiny emerald dot, pale hairline."""
    t = doc.add_table(rows=1, cols=3)
    t.autofit = False
    cap, dot, line = t.rows[0].cells
    cap.width, dot.width, line.width = Cm(1.2), Cm(0.35), Cm(15.85)
    cell_border_bottom(cap, "004BAE", 12)
    cell_border_bottom(line, D_HAIR, 4)
    p = dot.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = DocPt(0)
    r = p.add_run("●")
    dset(r, 5.5, DocRGB(0x43, 0xC1, 0xC3), latin="Arial")
    for c in (cap, dot, line):
        c.paragraphs[0].paragraph_format.space_after = DocPt(0)
    doc.add_paragraph().paragraph_format.space_after = DocPt(4)
    return t


# Both document templates close on the same institutional line. The break is
# deliberate rather than left to wrapping, so the university's name is never
# split across two lines the way it is in a plain run of text.
DOC_FOOTER = [
    "HBRL RESEARCH GROUP  ·  GRADUATE SCHOOL OF SEMICONDUCTOR "
    "MATERIALS & DEVICES ENGINEERING",
    "UNIST (ULSAN NATIONAL INSTITUTE OF SCIENCE AND TECHNOLOGY)",
]


def doc_footer(doc, lines, tracking_em):
    """Section footer, so it repeats on every page rather than sitting once
    at the end of the body."""
    footer = doc.sections[0].footer
    for i, line in enumerate(lines):
        para = footer.paragraphs[0] if i == 0 else footer.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        para.paragraph_format.space_after = DocPt(0)
        para.paragraph_format.line_spacing = 1.5
        r = para.add_run(line)
        dset(r, 7.3, DocRGB(0x88, 0x88, 0x88))
        rPr = r._r.get_or_add_rPr()
        # w:spacing is character tracking in twentieths of a point
        rPr.append(rPr.makeelement(qn("w:spacing"),
                                   {qn("w:val"): str(round(tracking_em * 7.3 * 20))}))
        if i == 0:
            pPr = para._p.get_or_add_pPr()
            pBdr = pPr.makeelement(qn("w:pBdr"), {})
            pBdr.append(pBdr.makeelement(qn("w:top"), {
                qn("w:val"): "single", qn("w:sz"): "4",
                qn("w:space"): "5", qn("w:color"): D_HAIR,
            }))
            pPr.append(pBdr)


def fix_zoom(doc):
    """python-docx writes <w:zoom w:val="bestFit"/>, but w:percent is required.

    Word opens it regardless — it has been in every python-docx document for
    years — but leaving a known error in the file means the schema gate prints
    noise on every run, and a gate people learn to ignore catches nothing.
    """
    settings = doc.settings.element
    zoom = settings.find(qn("w:zoom"))
    if zoom is not None and zoom.get(qn("w:percent")) is None:
        zoom.set(qn("w:percent"), "100")


def build_docx(out, *, letterhead, korean):
    doc = docx.Document()
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = sec.bottom_margin = Mm(18)
    sec.left_margin = sec.right_margin = Mm(18)

    style = doc.styles["Normal"]
    style.font.name = D_LATIN
    style.font.size = DocPt(10.5)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), HANGUL)
    title_style = doc.styles["Title"]
    title_style.font.name = D_LATIN
    title_style.font.size = DocPt(22)
    title_style.font.bold = True
    title_style.font.color.rgb = D_NAVY
    title_style.element.rPr.rFonts.set(qn("w:eastAsia"), HANGUL)
    for key, size in (("Heading 1", 14), ("Heading 2", 12)):
        st = doc.styles[key]
        st.font.name = D_LATIN
        st.font.size = DocPt(size)
        st.font.bold = True
        st.font.color.rgb = D_NAVY
        st.element.rPr.rFonts.set(qn("w:eastAsia"), HANGUL)

    if letterhead:
        name = "이한보람" if korean else NAME
        affil = ("울산과학기술원(UNIST) 반도체소재부품대학원 교수" if korean
                 else "Professor, Graduate School of Semiconductor Materials & Devices Engineering\n"
                      "Ulsan National Institute of Science and Technology (UNIST)")
        table = doc.add_table(rows=1, cols=2)
        table.autofit = False
        left, right = table.rows[0].cells
        left.width, right.width = Cm(2.6), Cm(14.8)
        left.vertical_alignment = right.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        left.paragraphs[0].add_run().add_picture(
            str(ASSETS / "unist-emblem.png"), width=Cm(2.5), height=Cm(2.5))
        p = right.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_after = DocPt(1)
        p.paragraph_format.line_spacing = 1.0
        dset(p.add_run(name), 22, D_NAVY, bold=True)
        lines = [
            (affil, 9.2, D_NAVY, False),
            ("052-217-3218 · hbrlee@unist.ac.kr · https://hbrl-research.group", 8, D_MUTED, False),
            ("Executive Editor, Chemistry of Materials, ACS Publications", 9, D_NAVY, False),
            ("(919) 650-1459 · (202) 350-3293 · lee-office@cm.acs.org", 8, D_MUTED, False),
        ]
        for line, size, colour, bold in lines:
            q = right.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            q.paragraph_format.space_after = DocPt(0)
            q.paragraph_format.line_spacing = 1.0
            dset(q.add_run(line), size, colour, bold=bold)
    else:
        table = doc.add_table(rows=1, cols=1)
        table.autofit = False
        cell = table.rows[0].cells[0]
        cell.width = Cm(17.4)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = DocPt(0)
        p.add_run().add_picture(str(ASSETS / "logo/hbrlrg-horizontal.png"), width=Cm(3.4))

    rule(doc)

    if letterhead:
        p = doc.add_paragraph("2026년 12월 9일" if korean else "December 9, 2026")
        dset(p.runs[0], 10, D_MUTED)
        recipient = ("예시대학교 반도체소재학과\n홍길동 교수님 귀하" if korean else
                     "Department of Semiconductor Materials\nExample University\nProfessor Gildong Hong")
        p = doc.add_paragraph(recipient)
        p.paragraph_format.space_before = DocPt(8)
        p.paragraph_format.space_after = DocPt(10)
        for r in p.runs: dset(r, 10.5, D_BODY)
        p = doc.add_paragraph("가상 추천서 예시 · 디자인 검토용" if korean else
                              "Fictional sample · Design review only")
        p.paragraph_format.space_before = DocPt(5)
        dset(p.runs[0], 9, D_BLUE, bold=True)
        p = doc.add_paragraph("추천서" if korean else "Letter of Recommendation", style="Title")
        p.paragraph_format.space_before = DocPt(4)
        p.paragraph_format.space_after = DocPt(12)
        paras = ([
            ("홍길동 교수님께,", True),
            ("본 서신은 레터헤드 시안 검토를 위한 가상 예시입니다. 가상의 지원자 김민서 씨를 예시대학교 반도체소재 대학원 과정에 추천합니다.", False),
            ("김 씨는 소재 과학의 기초를 성실히 익히고, 실험 계획과 기록을 꼼꼼히 수행하는 태도를 보여 주었습니다. 예상과 다른 결과가 나왔을 때에도 근거를 확인하고 관찰 내용을 동료와 명확하게 공유했습니다.", False),
            ("이러한 성실함과 협업 태도는 대학원 연구 환경에서 꾸준히 성장하는 좋은 바탕이 될 것으로 생각합니다. 본 문안은 디자인 검토용이며 실제 추천이나 인물 평가가 아닙니다.", False),
            ("감사합니다.", False),
        ] if korean else [
            ("Dear Professor Hong,", True),
            ("This fictional sample is provided to review the letterhead design. I recommend Minseo Kim for graduate study in materials science at Example University.", False),
            ("Minseo has shown care in learning foundational concepts, planning work, and keeping clear records. When results differed from expectations, Minseo checked the evidence and communicated observations clearly with collaborators.", False),
            ("I believe this thoughtful and collaborative approach provides a sound basis for continued growth in graduate study. This sample is for design review only and is not an actual recommendation or assessment.", False),
            ("Sincerely,", False),
        ])
        for txt, bold in paras:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = DocPt(9)
            p.paragraph_format.line_spacing = 1.25
            dset(p.add_run(txt), 10.5, D_BODY if not bold else D_INK, bold=bold)
        p = doc.add_paragraph()
        p.paragraph_format.space_before = DocPt(18)
        dset(p.add_run("이한보람" if korean else NAME + ", Ph.D."), 11, D_NAVY, bold=True)
        affil = ("울산과학기술원(UNIST) 반도체소재부품대학원 교수" if korean else
                 "Professor, Graduate School of Semiconductor Materials & Devices Engineering\n"
                 "Ulsan National Institute of Science and Technology (UNIST)")
        q = doc.add_paragraph(affil)
        for r in q.runs: dset(r, 9, D_MUTED)
    else:
        p = doc.add_paragraph("가상 예시 · 디자인 검토 · 2026년 12월 9일" if korean else
                              "Fictional example · Design review · December 9, 2026")
        dset(p.runs[0], 9, D_MUTED)
        p = doc.add_paragraph("샘플 본문 · 연구 데이터 없음" if korean else
                              "Sample content · no research data")
        p.paragraph_format.space_before = DocPt(8)
        dset(p.runs[0], 9, D_BLUE, bold=True)
        title = "내부 기술 검토 메모" if korean else "Internal Technical Review Note"
        p = doc.add_paragraph(title, style="Title")
        p.paragraph_format.space_before = DocPt(4)
        p.paragraph_format.space_after = DocPt(12)
        purpose_title = "1. 목적" if korean else "1. Purpose"
        purpose_body = ("이 가상 메모는 내부 기술 검토 문서의 기본 구조를 보여 줍니다. 검토 질문, 확인할 근거, 다음 조치를 기록합니다." if korean else
                        "This fictional note shows a basic structure for an internal technical review. It records the review question, evidence to consult, and next action.")
        p = doc.add_paragraph(purpose_title, style="Heading 1")
        p.paragraph_format.space_before = DocPt(5)
        p.paragraph_format.space_after = DocPt(4)
        p = doc.add_paragraph(purpose_body)
        p.paragraph_format.space_after = DocPt(7)
        p.paragraph_format.line_spacing = 1.25
        for r in p.runs: dset(r, 10.5, D_BODY)
        title2 = "2. 검토 항목" if korean else "2. Review checkpoints"
        p = doc.add_paragraph(title2, style="Heading 1")
        p.paragraph_format.space_before = DocPt(5)
        p.paragraph_format.space_after = DocPt(4)
        table = doc.add_table(rows=4, cols=3)
        table.autofit = False
        widths = (Cm(3.2), Cm(4.4), Cm(9.8))
        headings = (("항목", "예시", "메모") if korean else ("Item", "Example", "Note"))
        rows = (("검토 질문", "정의함", "필요한 결정을 간결히 적습니다."),
                ("근거 자료", "확인함", "승인된 참고 자료를 표시합니다."),
                ("후속 조치", "담당자·기한", "다음 할 일을 기록합니다.")) if korean else (
                ("Review question", "Defined", "State the decision to be made."),
                ("Evidence", "Checked", "Identify an approved reference."),
                ("Follow-up", "Owner and date", "Record the next action."))
        for ridx, vals in enumerate((headings,) + rows):
            for cidx, val in enumerate(vals):
                cell = table.rows[ridx].cells[cidx]
                cell.width = widths[cidx]
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = DocPt(0)
                dset(p.add_run(val), 9, D_MUTED if ridx == 0 else D_BODY,
                     bold=(ridx == 0))
                if ridx == 0: cell_shading(cell, "EFF3F6")
                cell_border_bottom(cell, D_HAIR, 4)
        title3 = "3. 기록과 후속 조치" if korean else "3. Record and follow-up"
        p = doc.add_paragraph(title3, style="Heading 1")
        p.paragraph_format.space_before = DocPt(6)
        p.paragraph_format.space_after = DocPt(4)
        closing = ("검토를 마치면 결정 내용, 확인한 근거, 다음 담당자와 기한을 기록합니다. 본문은 가상 예시이며 미공개 연구 정보가 없습니다." if korean else
                   "At close-out, record the decision, evidence consulted, and the next owner and date. This sample is fictional and contains no unpublished research information.")
        p = doc.add_paragraph(closing)
        p.paragraph_format.line_spacing = 1.25
        for r in p.runs: dset(r, 10.5, D_BODY)

    # The letterhead's phone, email and homepage are already in its header, so
    # both templates can close on the institutional line without losing anything.
    doc_footer(doc, DOC_FOOTER, 0.07)

    fix_zoom(doc)
    doc.save(out)


def main():
    outdir = Path(sys.argv[1] if len(sys.argv) > 1 else "office")
    outdir.mkdir(parents=True, exist_ok=True)

    for tone in ("dark", "light"):
        n = build_pptx(outdir / f"hbrlrg-slides-{tone}.pptx", light=tone == "light")
        print(f"  hbrlrg-slides-{tone}.pptx  {n} slides")

    for name, lh, ko in (("letterhead-kr", True, True), ("letterhead-en", True, False),
                         ("plain-kr", False, True), ("plain-en", False, False)):
        build_docx(outdir / f"hbrlrg-{name}.docx", letterhead=lh, korean=ko)
        print(f"  hbrlrg-{name}.docx")


if __name__ == "__main__":
    main()
