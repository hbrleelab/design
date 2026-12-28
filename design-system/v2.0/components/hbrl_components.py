"""HBRLRG 슬라이드 부품 — v2.0(#835, 2026-12-06)
규칙: Apple 문법 + UNIST 팔레트(v6) · 강조색 #004BAE 하나 · 에메랄드 #43C1C3 은 점만 · 그림자·그라데이션 없음
      · 선 1.5 pt 하나(가는 선 0.75 pt) · 반경 9 pt(=18 px)·알약 · 아이콘 = Lucide 한 계열 22 pt · 글꼴 Inter(영)·Pretendard(한)
      · 짙은 남색 #14243F 덩어리는 표지·맺음·구분장·요약 마지막 줄에만.
좌표는 모두 pt(16:9 = 960×540). 완성 견본은 저장소에 두지 않으며, 규칙 문서의 치수와 함수를 사용해 새 슬라이드에 생성한다.
쓰는 법:  from hbrl_components import *; cover_background(slide); cover_logo(slide); takeaway(slide, 440, "Where noble metals go", "Ru–Ir alloy liners …")
"""
import math, os
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree

BLUE, DARK, PARCH, INK, BODY, MUTED, HAIR, EMER, WHITE = "004BAE", "14243F", "EFF3F6", "111111", "333333", "666666", "E3E3E3", "43C1C3", "FFFFFF"
SUB_ON_DARK = "CFD8E5"
LW, R = 1.5, 9
ASSETS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "assets", "logo"))
ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "icons", "png")

# ---------- 기본 ----------
def rgb(h): return RGBColor.from_string(h)
def cover_background(sl):
    """표지·맺음·구분장 전체 배경을 DARK 직사각형으로 만든다.
    반드시 다른 오브젝트보다 먼저 호출해 렌더러에서도 배경이 보이게 한다.
    """
    sh = box(sl, 0, 0, 960, 540, DARK)
    tree = sl.shapes._spTree
    tree.remove(sh._element)
    tree.insert(2, sh._element)  # fixed as the back-most slide object
    return sh
def cover_logo(sl):
    """투명 바탕의 HBRLRG 역상 원본을 표지 위치에 둔다."""
    path = os.path.join(ASSETS, "hbrlrg-horizontal-reverse.png")
    return sl.shapes.add_picture(path, Pt(50.228), Pt(46.228), width=Pt(117.264), height=Pt(34.593))
def box(sl, x, y, w, h, fill=None, r=None, line=None, lw=LW, shape=None):
    """면·카드·선. 그림자 없음(p:style 제거). r = 모서리(pt), line = 테두리 색"""
    shp = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if r else MSO_SHAPE.RECTANGLE)
    sh = sl.shapes.add_shape(shp, Pt(x), Pt(y), Pt(w), Pt(h))
    st = sh._element.find(qn("p:style"))
    if st is not None: sh._element.remove(st)
    if fill: sh.fill.solid(); sh.fill.fore_color.rgb = rgb(fill)
    else: sh.fill.background()
    if line: sh.line.color.rgb = rgb(line); sh.line.width = Pt(lw)
    else: sh.line.fill.background()
    if r and shp == MSO_SHAPE.ROUNDED_RECTANGLE: sh.adjustments[0] = min(0.5, r / min(w, h))
    return sh
def mark_korean(run):
    """한글이 든 글에 언어를 표시한다. 표시가 없으면 PowerPoint가 줄 끝에서 낱말 중간을 끊는다."""
    if any("\uac00" <= ch <= "\ud7a3" for ch in run.text): run._r.get_or_add_rPr().set("lang", "ko-KR")
    return run
def txt(sl, x, y, w, h, parts, size=11.5, color=BODY, bold=False, align="l", anchor="t", lsp=None):
    """align: l 왼쪽 · c 가운데 · r 오른쪽 · j 좌우 정렬(두 줄 이상 이어지는 문장). parts = 문자열 또는 [(글, {size,color,bold})] — '\\n' 원소는 줄 바꿈. 22 pt 이상은 자간 −1 %"""
    tb = sl.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h)); tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(parts, str): parts = [(parts, {})]
    p = tf.paragraphs[0]
    for t, st in parts:
        if t == "\n": p = tf.add_paragraph(); continue
        if lsp: p.line_spacing = lsp
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT, "j": PP_ALIGN.JUSTIFY}[align]
        r = p.add_run(); r.text = t; f = r.font; sz = st.get("size", size)
        f.size = Pt(sz); f.bold = st.get("bold", bold); f.color.rgb = rgb(st.get("color", color)); f.name = "Inter"
        rPr = r._r.get_or_add_rPr()
        for tag in ("a:ea", "a:cs"): e = etree.SubElement(rPr, qn(tag)); e.set("typeface", "Pretendard")
        mark_korean(r)
        if sz >= 22: rPr.set("spc", str(-int(round(sz))))
        if st.get("spc") is not None: rPr.set("spc", str(st["spc"]))
    return tb
def card(sl, x, y, w, h, fill=PARCH): return box(sl, x, y, w, h, fill, r=R)
def dot(sl, x, y, d=6): return box(sl, x, y, d, d, EMER, shape=MSO_SHAPE.OVAL)

# ---------- 아이콘 ----------
def icon(sl, name, x, y, s=22, col=BLUE):
    """Lucide 아이콘 PNG(icons/png/<이름>_<색>.png). 크기 22 pt, 선 1.5 pt 상당. 쓰임: 카드 머리·목록 표지 / 금지: 다른 계열 섞기·색 2개"""
    return sl.shapes.add_picture(os.path.join(ICONS, f"{name}_{col}.png"), Pt(x), Pt(y), Pt(s), Pt(s))
def icon_disc(sl, name, cx, cy, d=44, fill=PARCH, col=BLUE):
    box(sl, cx - d / 2, cy - d / 2, d, d, fill, shape=MSO_SHAPE.OVAL); return icon(sl, name, cx - 11, cy - 11, 22, col)

# ---------- 알약 꼬리표 ----------
def pill(sl, x, y, label, fill=BLUE, col=WHITE, h=18, size=9.5, w=None):
    """작은 알약 꼬리표. 쓰임: 띠 머리말·카드 갈래·「Best」 표시 / 금지: 한 장에 파랑 알약 3개 이상, 문장 넣기"""
    w = w or max(60, len(label) * size * 0.62 + 24)
    box(sl, x, y, w, h, fill, r=h / 2); txt(sl, x, y, w, h, label, size=size, bold=True, color=col, align="c", anchor="m"); return w

# ---------- 화살표 ----------
def arrow(sl, x1, y1, x2, y2, col=BLUE):
    """연결선 + 끝 삼각형(LibreOffice·PowerPoint 모두 방향 일치 — 도형 회전 금지)"""
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(x1), Pt(y1), Pt(x2), Pt(y2))
    c.line.color.rgb = rgb(col); c.line.width = Pt(LW)
    te = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd")); te.set("type", "triangle"); te.set("w", "med"); te.set("len", "med")
    return c

# ---------- takeaway ② 옅은 면형 ----------
def takeaway(sl, y, head, sentence, x=60, w=840, h=36):
    """장 아래 한 줄 결론. 옅은 면 + 파랑 알약 머리말 + #111 보통 굵기 문장(13.5 pt).
    쓰임: 본문 장 하단 1개 / 금지: 짙은 남색 띠·굵은 문장·한 장에 2개"""
    card(sl, x, y, w, h, PARCH); pw = pill(sl, x + 12, y + (h - 18) / 2, head)
    txt(sl, x + 12 + pw + 12, y, w - pw - 36, h, sentence, size=13.5, color=INK, align="j", anchor="m")

# ---------- 핵심 수치 타일 ----------
def kpi(sl, x, y, w, h, num, unit, label, fill=PARCH, nsize=30):
    """큰 숫자(파랑) + 단위 + 회색 설명. 장 바탕이 옅은 면이면 fill=WHITE.
    쓰임: 장의 핵심 수치 1~4개 / 금지: 짙은 띠 위 흰 숫자, 출처 없는 숫자"""
    card(sl, x, y, w, h, fill)
    txt(sl, x + 16, y + 12, w - 32, nsize + 8, [(num, {"size": nsize, "bold": True, "color": BLUE})] + ([(" " + unit, {"size": 13, "color": BLUE})] if unit else []))
    txt(sl, x + 16, y + h - 30, w - 32, 20, label, size=10.5, color=MUTED, anchor="b")
def kpi_row(sl, y, items, x=60, w=840, h=92, gap=18, fill=PARCH):
    """items = [(숫자, 단위, 설명)] — 같은 크기 타일을 가로로"""
    n = len(items); tw = (w - gap * (n - 1)) / n
    for i, (num, unit, lab) in enumerate(items): kpi(sl, x + i * (tw + gap), y, tw, h, num, unit, lab, fill)

# ---------- 강조 카드(형제 중 하나) ----------
def emphasis_card(sl, x, y, w, h, fill=PARCH):
    """같은 크기 카드 중 「우리 쪽·답」 하나 = 파랑 1.5 pt 테두리 + 제목 파랑. 금지: 짙은 남색 채우기"""
    return box(sl, x, y, w, h, fill, r=R, line=BLUE)

# ---------- 비교 표(v6) ----------
def compare_table(sl, x, y, col_w, row_h, headers, rows, ours=None):
    """머리 = 작은 대문자(우리 쪽 파랑 + 에메랄드 점, 나머지 회색) + 가는 선, 우리 쪽 열만 옅은 면.
    headers = ["", "AI-first", "Domain-first"], rows = [["Who asks", "…", "…"], …], ours = 우리 쪽 열 번호.
    금지: 짙은 머리 행, 칸마다 테두리"""
    n = len(headers); H = 32 + row_h * len(rows)
    if ours is not None: card(sl, x + col_w * ours - 6, y - 4, col_w + 6, H + 8, PARCH)
    for j, hd in enumerate(headers):
        if not hd: continue
        c = BLUE if j == ours else MUTED; cx = x + col_w * j + 12
        if j == ours: dot(sl, cx - 2, y + 12, 5); cx += 10
        txt(sl, cx, y + 6, col_w - 24, 20, [(hd.upper(), {"spc": 80})], size=10, bold=True, color=c, anchor="m")
    box(sl, x, y + 32, col_w * n, 0.75, HAIR)
    for i, row in enumerate(rows):
        ry = y + 32 + i * row_h
        for j, cell in enumerate(row):
            txt(sl, x + col_w * j + 12, ry + 8, col_w - 24, row_h - 16, cell, size=13, bold=(j == 0), color=INK if j == 0 else BODY)
        if i < len(rows) - 1: box(sl, x, ry + row_h, col_w * n, 0.75, HAIR)

# ---------- 요약 목록(v5 방식 — 교수님 12/6 확정) ----------
def summary_list(sl, items, last, x=60, y=158, w=840, h=50, gap=8, card_fill=WHITE):
    """흰 카드 줄(장 바탕은 옅은 면 #EFF3F6) + 마지막 줄만 짙은 남색 강조. items = [(제목, 설명)], last = (제목, 설명).
    쓰임: 요약 장 / 금지: 마지막 줄 외 짙은 줄, 5줄 초과"""
    for i, (a, b) in enumerate(items + [last]):
        ry = y + i * (h + gap); dk = i == len(items)
        box(sl, x, ry, w, h, DARK if dk else card_fill, r=R)
        txt(sl, x + 18, ry + 4, 230, h - 8, a, size=16, bold=True, color=WHITE if dk else INK, anchor="m")
        txt(sl, x + 250, ry + 4, w - 260, h - 8, b, size=14.5, color=SUB_ON_DARK if dk else BODY, align="j", anchor="m")

# ---------- 타임라인 ----------
def timeline(sl, events, x0=92, x1=868, yl=252):
    """events = [(연도, 줄1, 줄2)] — 가는 선 + 빈 원(파랑 테두리), 마지막만 채운 파랑 원 + 에메랄드 점(지금). 위·아래 교대 글"""
    box(sl, x0, yl - 0.75, x1 - x0, LW, HAIR)
    for i, (yr, a, b) in enumerate(events):
        cx = x0 + (x1 - x0) * i / max(1, len(events) - 1); last = i == len(events) - 1
        box(sl, cx - 6, yl - 6, 12, 12, BLUE if last else WHITE, line=None if last else BLUE, shape=MSO_SHAPE.OVAL)
        if last: dot(sl, cx - 3, yl + 12)
        ty = yl - 84 if i % 2 == 0 else yl + 20
        txt(sl, cx - 62, ty, 124, 18, yr, size=14, bold=True, color=BLUE if last else INK, align="c")
        txt(sl, cx - 62, ty + 20, 124, 56, [(a, {"color": BODY}), ("\n", {}), (b, {"color": MUTED})], size=10, align="c")

# ---------- 사이클 ----------
def cycle(sl, nodes, center_title, center_sub, cx=225, cy=312, Rr=118):
    """nodes = [(아이콘, 이름, 보조)] 3~4개 — 가는 원 + 아이콘 원판 + 고리 위 짧은 접선 화살표(끝점 지정)"""
    box(sl, cx - Rr, cy - Rr, 2 * Rr, 2 * Rr, None, line=HAIR, shape=MSO_SHAPE.OVAL); n = len(nodes)
    for i, (ic, a, b) in enumerate(nodes):
        ang = math.radians(-90 + 360 / n * i); icon_disc(sl, ic, cx + Rr * math.cos(ang), cy + Rr * math.sin(ang), 52, WHITE)
        mid = math.radians(-90 + 360 / n * i + 180 / n); a1, a2 = mid - math.radians(7), mid + math.radians(7)
        arrow(sl, cx + Rr * math.cos(a1), cy + Rr * math.sin(a1), cx + Rr * math.cos(a2), cy + Rr * math.sin(a2))
    txt(sl, cx - 70, cy - 22, 140, 22, center_title, size=15, bold=True, color=INK, align="c")
    txt(sl, cx - 70, cy + 2, 140, 18, center_sub, size=10, color=MUTED, align="c")

# ---------- 공정 흐름 ----------
def flow(sl, steps, x=60, y=150, w=186, h=132, gap=32, fill=PARCH):
    """steps = [(아이콘, 제목, 설명)] — 옅은 면 카드 + 아이콘 원판 + 카드 사이 화살표. 쓰임: 3~5단계 / 금지: 6단계 이상(장 나눔)"""
    for i, (ic, a, b) in enumerate(steps):
        cx = x + i * (w + gap); card(sl, cx, y, w, h, fill); icon_disc(sl, ic, cx + 34, y + 34, 44, WHITE)
        txt(sl, cx + 16, y + 64, w - 32, 18, a, size=12.5, bold=True, color=INK)
        txt(sl, cx + 16, y + 84, w - 32, h - 90, b, size=10.5, color=BODY, align="j", lsp=1.1)
        if i < len(steps) - 1: arrow(sl, cx + w + 4, y + 66, cx + w + gap - 4, y + 66)

# ---------- 비교 카드 ----------
def compare_cards(sl, left, right, x=60, y=150, cw=404, h=210, gap=32, fill=WHITE):
    """left/right = (머리말, [줄…]) — 왼쪽(기존) 회색 알약 + ✕ 회색, 오른쪽(우리) 파랑 알약 + ✓ 파랑, 가운데 「vs」 파랑 원"""
    for side, (head, rows) in enumerate((left, right)):
        cx = x + side * (cw + gap); ours = side == 1
        card(sl, cx, y, cw, h, fill)   # 장 바탕 옅은 면 전제 — 흰 바탕 장이면 fill=PARCH
        pill(sl, cx + 16, y + 14, head, BLUE if ours else HAIR, WHITE if ours else INK, h=24, size=10.5)
        for j, r in enumerate(rows):
            ry = y + 54 + j * 50
            icon(sl, "circle-check" if ours else "circle-x", cx + 16, ry, 22, BLUE if ours else MUTED)
            txt(sl, cx + 50, ry + 1, cw - 66, 44, r, size=11.5, color=BODY, align="j", lsp=1.1)
    vx = x + cw + gap / 2 - 16; box(sl, vx, y + h / 2 - 16, 32, 32, BLUE, shape=MSO_SHAPE.OVAL)
    txt(sl, vx, y + h / 2 - 16, 32, 32, "vs", size=10, bold=True, color=WHITE, align="c", anchor="m")

# ---------- 사진 이름표 ----------
def photo_label(sl, x, y, w, label):
    """사진 위 이름표 = 흰 바탕 + #111 7.5 pt 굵게(짙은 남색 금지)"""
    box(sl, x, y, w, 15, WHITE); txt(sl, x + 4, y, w - 8, 11, label, size=7.5, bold=True, color=INK)
