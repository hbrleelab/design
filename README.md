# 학생 사용법 · Student quick start

1. **글꼴 설치:** Mac — `fonts/`의 `.ttf` 파일을 `~/Library/Fonts/`에 복사한 뒤 앱을 다시 엽니다.
   **Font install:** Mac — copy the `.ttf` files in `fonts/` to `~/Library/Fonts/`, then restart the app.
   Windows — `.ttf`를 선택해 우클릭 → **모든 사용자용 설치**를 누릅니다.
   **Font install:** Windows — right-click each `.ttf` and choose **Install for all users**.
2. **슬라이드 사용:** `design-system/v2.0/components/hbrlrg-slide-components-v2.0.pptx`에서 필요한 장을 복사해 자리표시자를 바꾸세요. 사용자 정의 부품은 `design-system/v2.0/components/hbrl_components.py`를 사용합니다.
   **Slides:** copy a slide from the component deck above and replace its placeholders; for custom editable shapes, run `python -m pip install python-pptx lxml` and use `hbrl_components.py`.
3. **색상:** 강조 `#004BAE`, 짙은 면 `#000E2D`, 옅은 면 `#EFF3F6`, 제목 `#111111`, 본문 `#333333`, 보조 글 `#666666`, 작은 점 `#43C1C3`입니다.
   **Colors:** blue `#004BAE`, dark `#000E2D`, pale `#EFF3F6`, ink `#111111`, body `#333333`, muted `#666666`, small accent dot `#43C1C3`.
4. **로크업:** 표지·맺음 로고와 소속 문구는 저장소의 원본 파일 또는 제공된 슬라이드에서 그대로 쓰고 위치·문구·비율을 고치지 마세요.
   **Lockup:** use the original cover/closing logos and affiliation text without editing wording, proportions, or placement.

글꼴은 SIL Open Font License 1.1이며, 저장소는 공개라 GitHub 계정 없이 받을 수 있습니다. [v2.0 릴리스](https://github.com/hbrleelab/design/releases/tag/v2.0.1) · [디자인 카탈로그](design-system/v2.0/catalog.html)
Fonts are licensed under SIL OFL 1.1. The public repository can be downloaded without a GitHub account. [v2.0 release](https://github.com/hbrleelab/design/releases/tag/v2.0.1) · [Design catalog](design-system/v2.0/catalog.html)

---

# HBRLRG Design

The shared design system — documents, slides, web — for the HBRL Research Group
(UNIST). Anyone in the group can take the latest templates from here.

HBRL Research Group (UNIST) 의 문서 · 슬라이드 · 웹 공통 디자인 시스템 저장소입니다.
연구실 구성원이라면 누구나 여기서 최신 템플릿을 받아 쓸 수 있습니다.

**Get the templates · 최신 템플릿 받기** → [Releases](../../releases/latest)
· everything `hbrlrg-templates.zip` · PowerPoint `hbrlrg-slides-dark.pptx` / `-light.pptx` · Word `hbrlrg-*.docx`
**Letterheads and plain documents · 레터헤드·일반 문서** → [`documents/README.md`](documents/README.md) · [editable HTML originals](documents/) · [approved PDF proofs](documents/proofs/v2.0/)
**Phone-readable documents · 휴대폰에서 읽는 문서** → [`mobile/`](mobile/)
**Conference posters · 학회 포스터** → [`posters/`](posters/) · PowerPoint `hbrlrg-poster-<a0|kcs>-<standard|panel|band>.pptx`
**Current slide system · 현재 슬라이드 시스템** → [`design-system/v2.0/`](design-system/v2.0/) · [v2.0 release](https://github.com/hbrleelab/design/releases/tag/v2.0.1)
**Read the spec · 디자인 규격 보기** → https://hbrleelab.github.io/design/ (current page redirects to v2.0 catalog)

---

## What's inside · 무엇이 들어 있나

```
documents/          A4 document templates · A4 문서 템플릿
  letterhead-kr.html    v2.0 A letterhead, Korean · 레터헤드 A (국문)
  letterhead-en.html    v2.0 A letterhead, English · 레터헤드 A (영문)
  plain-kr.html         v2.0 A plain document, Korean · 일반 문서 A (국문)
  plain-en.html         v2.0 A plain document, English · 일반 문서 A (영문)
  proofs/v2.0/          Approved A PDF proofs · 확정 A PDF 견본
  archive/v1.x/         Archived earlier HTML templates · 이전 HTML 템플릿 아카이브

slides/             16:9 slide template, 1920×1080 · 16:9 슬라이드 템플릿
  slides-en-dark.html   12 layouts, navy cover and breaks · 12종, 남색 표지 · 구분
  slides-en-light.html  The same 12 on light grounds · 같은 12종, 밝은 바탕

mobile/             Phone-readable documents · 휴대폰용 문서 템플릿
  hbrlrg-mobile.css     A5 portrait, pared back · A5 세로, 요소를 덜어낸 판
  hbrlrg-mobile.html    Edit in a browser · 브라우저에서 고치는 견본
  md2pdf.py             Markdown to PDF · 마크다운에서 PDF
  README.md             Usage and the table rule · 사용법과 표 규칙
  sample/               Worked example + PDF · 예제와 샘플 PDF

posters/            Conference posters, 2 columns · 학회 포스터, 2단
  README.md             Student guide (English) · 학생용 사용법 (영문)
  sample/               Six sample PDFs + previews · 샘플 PDF 6종과 미리보기

references/posters/ Layout references for the poster template · 포스터 템플릿용 레이아웃 참고 자료

design-system/      The specification · 디자인 규격서
  index.html            Read it in a browser (KO / EN) · 브라우저로 보는 규격서
  HBRLRG-design-system.md   The same in plain text, for AI tools
                            같은 내용의 텍스트 판 (클로드 등 AI 도구용)

web/                Homepage · 홈페이지
  hbrlrg.css            Stylesheet: tokens + components · 스타일시트 (토큰 + 컴포넌트)
  index.html            Reference implementation · 참조 구현
  HANDOFF.md            Developer's guide · 개발자용 적용 안내서

assets/
  logo/                 The full HBRLRG logo set · HBRLRG 로고 전체 세트
    hbrlrg-horizontal.svg / .png            Horizontal, the default · 가로형 (기본)
    hbrlrg-horizontal-reverse.svg / .png    For dark grounds · 어두운 배경용
    hbrlrg-horizontal-mono.svg / .png       One colour · 단색
    hbrlrg-horizontal-reverse-on-navy.*     Navy ground baked in · 네이비 배경 포함
    hbrlrg-vertical.svg / -mono.svg         Vertical · 세로형
    hbrlrg-symbol.svg / -reverse / -mono    Symbol alone · 심볼 단독
    hbrlrg-icon.svg / -icon.png / -icon-512.png   App icon, avatar · 앱 아이콘 · 프로필
    hbrlrg-favicon-64.png                   Favicon · 파비콘
    README.txt                              Logo spec · 로고 규격 (색 · 서체 · 최소 크기)
  unist-emblem.png        UNIST emblem, light ground · UNIST 엠블럼 (밝은 배경)
  unist-emblem-onnavy.png UNIST emblem, navy ground · UNIST 엠블럼 (네이비 배경)
  cm-logo-onnavy.png      Chemistry of Materials logo · Chemistry of Materials 로고
  qr/hbrl-research-group.png  QR to the homepage, navy · 홈페이지 QR (네이비)

office/             PowerPoint deck builds · 파워포인트 판 (릴리스 생성)
  hbrlrg-slides-dark.pptx         12 layouts, navy cover and breaks · 슬라이드 12종, 어두운 판
  hbrlrg-slides-light.pptx        The same 12 on light grounds · 같은 12종, 밝은 판
  See documents/ for editable HTML originals and A PDF proofs
  편집 가능한 HTML 원본과 A PDF 견본은 documents/ 참고
  hbrlrg-poster-a0-*.pptx         Poster, A0, three styles · 포스터 A0, 스타일 3종
  hbrlrg-poster-kcs-*.pptx        Poster, 900 × 1200 (KCS) · 포스터 900 × 1200

deck-stage.js       Slide viewer: navigation, notes, print · 슬라이드 뷰어
image-slot.js       Image placeholder, drag and drop · 이미지 자리표시자
doc-page.js         A4 print layout engine · A4 인쇄 레이아웃 엔진
```

---

## How to use it · 쓰는 법

### Documents · 문서

The approved document design is **v2.0 A**. A letterhead uses the UNIST emblem only; the plain document uses the original HBRLRG horizontal logo only. Do not combine the logos or alter either logo or affiliation wording. Earlier v1.x HTML is archived under `documents/archive/v1.x/`.

확정 문서 디자인은 **v2.0 A**입니다. 레터헤드는 UNIST 엠블럼만, 일반 문서는 기존 HBRLRG 가로형 로고만 사용합니다. 두 로고를 함께 두거나 로고·소속 문구를 수정하지 마세요. 이전 v1.x HTML은 `documents/archive/v1.x/`에 보관합니다.

1. Open the selected v2.0 A HTML file from `documents/` in a browser<br>`documents/` 에서 v2.0 A HTML 파일을 브라우저로 엽니다
2. Click the sample text and edit it directly; use Word or another HTML editor for structured edits<br>예시 문구를 클릭해 바로 고치거나 Word·HTML 편집기에서 수정합니다
3. Print (⌘P / Ctrl+P) → **Save as PDF**; the approved PDF proofs are in `documents/proofs/v2.0/`<br>인쇄(⌘P / Ctrl+P) → **PDF로 저장**; 확정 PDF 견본은 `documents/proofs/v2.0/`에 있습니다

The A4 margins (18 mm) and the page breaks are automatic. Don't write your own
`@page` rules.

A4 여백(18 mm)과 페이지 나눔은 자동입니다. `@page` 설정을 따로 만들지 마세요.

### Slides · 슬라이드

1. Open `slides/slides-en-dark.html` or `slides/slides-en-light.html` in a browser (see below for which)<br>`slides/slides-en-dark.html` 또는 `slides/slides-en-light.html` 을 브라우저로 엽니다 (고르는 법은 아래)
2. Move with ← →; pick or reorder slides in the thumbnail strip below<br>← → 키로 넘기고, 하단 썸네일에서 슬라이드를 고르거나 순서를 바꿉니다
3. Right-click a thumbnail to delete a layout you don't need<br>필요 없는 레이아웃은 썸네일에서 우클릭 → 삭제
4. **Drag and drop** a plot or a micrograph onto any grey image area<br>회색 이미지 영역에 플롯 · 현미경 사진을 **끌어다 놓으면** 채워집니다
5. Print → Save as PDF, one page per slide<br>인쇄 → PDF로 저장 (슬라이드당 한 장)

The 12 layouts: cover · contents · section break · content · figure (full) ·
figure (two up) · figure + text · table · metrics · full-bleed image · quote · closing.

레이아웃 12종: 표지 · 목차 · 섹션 구분 · 본문 · 그림(전면) · 그림(2단) ·
그림+설명 · 표 · 수치 · 전면 이미지 · 인용 · 맺음.

#### Dark or light · 어두운 판과 밝은 판 고르기

Both decks have the same 12 layouts in the same places. They differ only on the
five slides that frame the talk — cover, section break, full-bleed image,
statement, closing. The content slides are white in both.

![Dark deck (top) and light deck (bottom): cover, section break, full-bleed image, statement, closing](slides/preview-dark-light.png)

두 판은 같은 12종 레이아웃을 같은 자리에 둡니다. 다른 것은 발표의 틀을 잡는 다섯
장 — 표지 · 섹션 구분 · 전면 이미지 · 선언 · 맺음 — 뿐이고, 본문 슬라이드는 둘 다
흰 바탕입니다.

| | Dark · 어두운 판 | Light · 밝은 판 |
| --- | --- | --- |
| Cover, closing · 표지 · 맺음 | Navy, reverse logo · 남색, 반전 로고 | White, regular logo · 흰색, 일반 로고 |
| Section break · 섹션 구분 | Navy · 남색 | Light grey (`#F6F7F9`) · 옅은 회색 |
| Full-bleed image · 전면 이미지 | Caption on a navy fade · 남색 그러데이션 위 설명 | Caption on a white plate · 흰 설명판 |
| Statement · 선언 | Teal ground · 청록 바탕 | White, navy type · 흰 바탕, 남색 글자 |
| Pick it for · 이럴 때 | Dim halls, keynote-style talks; strong section breaks · 어두운 강당, 기조 강연 · 구분이 또렷해야 할 때 | Bright seminar rooms and weak projectors; decks that get printed or read as PDF · 밝은 세미나실 · 약한 프로젝터, 인쇄하거나 PDF 로 읽힐 때 |

Don't mix the two in one talk — pick one and use its cover, breaks and closing
together.

한 발표에서 섞지 마세요. 하나를 골라 그 판의 표지 · 구분 · 맺음을 함께 씁니다.

Your data is the point of the talk, so every content layout deliberately leaves
everything below the top 268 px **empty**. That space is for your plots.

발표 데이터가 중심이므로 모든 본문 슬라이드는 상단 268 px 아래를
**비워 두도록** 설계했습니다. 플롯을 붙일 자리입니다.

### Slide components · 슬라이드 컴포넌트 (v1.17)

The 12 layouts give you the frame; **components** decide how each kind of content
looks inside it. Pick by *what you are putting on the slide*, then copy that slide
from [`components/hbrlrg-slide-components.pptx`](components/hbrlrg-slide-components.pptx).
The rules, variants and "don't" lists are on [`components/slide-components.md`](components/slide-components.md).

레이아웃 12종이 틀이라면, **컴포넌트**는 그 안에 넣는 내용별 디자인입니다.
*슬라이드에 넣을 내용*으로 고르고, [`components/hbrlrg-slide-components.pptx`](components/hbrlrg-slide-components.pptx)
에서 해당 장을 복사해 씁니다. 규칙·변형·금지 목록은 [`components/slide-components.md`](components/slide-components.md).

| Content · 내용 | Component |
| --- | --- |
| A value to remember · 기억할 수치 | C1 Key number — in the title + on the data, dumbbell, slope, highlighted cell (no big-number tiles) |
| Claims with reasons · 주장과 이유 | C2 Bullet statements |
| Measured trends · 측정 추세 | C3 Experimental data chart |
| Exact values · 정확한 값 | C4 Data table |
| Recipe, sequence · 공정 조건 | C5 Process conditions |
| SEM, TEM, AFM, photos · 이미지 | C6 Micrograph / image |
| Before/after, A vs B · 비교 | C7 Comparison |
| How it works (pictures) · 메커니즘 그림 | C8 Mechanism schematic |
| The "so what" · 결론 | C9 Take-home |
| Where it came from · 출처 | C10 Reference / source |
| Plans, history · 일정 | C11 Timeline / roadmap |
| New part of the talk · 구분 | C12 Section divider |
| Cause → effect · 인과관계 | C13 — chain, cycle ring, triangle, convergent, divergent, feedback loop |
| How things relate · 관계도 | C14 — matrix, mapping lines, radial hub, branching tree |

![All component slides](components/preview/00_overview.png)

### If you'd rather work in PowerPoint or Word · 파워포인트 · 워드로 쓰고 싶다면

For the times HTML won't do — co-editing with someone, a conference submission
form — the same spec is also built as `.pptx` and `.docx`. Download them
individually from [Releases](../../releases/latest).

HTML 을 쓰기 어려운 상황(공동 편집, 학회 제출 양식 등)을 위해 같은 규격을
`.pptx` · `.docx` 로도 만들어 둡니다. [Releases](../../releases/latest) 에서
파일을 따로 받으면 됩니다.

- **Every Office file carries its fonts inside it** — Archivo in four styles and
  Pretendard in two. Open one on a machine with neither installed and it still
  sets correctly, in Korean as well as English. That is why each file is around
  2.6 MB rather than 60 KB.<br>
  **Office 파일에는 서체가 들어 있습니다** — Archivo 4종과 Pretendard 2종. 둘 다
  설치되지 않은 PC 에서 열어도 국문 · 영문 모두 제 서체로 나옵니다. 파일이 60 KB 가
  아니라 2.6 MB 인 이유입니다.
- Only Microsoft Word and PowerPoint honour embedded fonts. LibreOffice, Google
  Docs, Pages and the browser previews ignore them, so a document read there
  still needs the fonts installed — or send a **PDF**, which always holds.<br>
  임베드된 서체를 읽는 것은 마이크로소프트 워드 · 파워포인트뿐입니다. LibreOffice,
  구글 문서, Pages, 브라우저 미리보기는 무시하므로 그쪽에서 열 사람은 서체를 설치해야
  합니다. 아니면 **PDF** 로 보내세요. PDF 는 언제나 유지됩니다.
- HTML remains the source. The Office files are rebuilt on every release, so
  don't keep a hand-edited copy and reuse it.<br>
  원본은 어디까지나 HTML 입니다. 규격이 바뀌면 릴리스마다 다시 만들어지므로,
  Office 파일을 직접 고쳐 두고 재사용하지 마세요.

### What has been checked · 검증 범위

Each release validates every generated Office file against the official
ISO/IEC 29500-4 schemas before publishing, and fails rather than ships if a part
is invalid. This matters because a schema-invalid part is exactly what makes
Office offer to "repair" a file instead of opening it — v1.9 shipped one and an
external recipient could not open the deck.

릴리스마다 생성된 Office 파일 전체를 ISO/IEC 29500-4 공식 스키마로 검증하고,
어긋나면 배포를 중단합니다. 규격에 어긋난 파트가 바로 Office 가 파일을 열지 않고
'복구'를 제안하게 만드는 원인이기 때문입니다 — v1.9 에서 실제로 발생해 외부
수신자가 덱을 열지 못했습니다.

| Checked · 검증한 것 | How · 방법 |
| --- | --- |
| Schema conformance · 스키마 적합성 | ISO/IEC 29500-4 XSD, pptx 25 parts / docx 5 parts each |
| Relationships and parts · 관계 · 파트 | Every `r:id` resolves, every target exists |
| Embedded fonts · 임베드 서체 | Each part is a valid sfnt; `.odttf` checked after de-obfuscation |
| Content types · 콘텐츠 형식 | `fntdata` and `odttf` defaults declared |

**Not checked · 검증하지 않은 것** — nobody opens these in Microsoft PowerPoint
or Word as part of the build; the build machine has neither. Schema validity is
necessary for Office to open a file, but it is not a rendering test. **Open a
file once yourself before sending it outside the group.**

**빌드 과정에서 실제 Microsoft PowerPoint · Word 로 열어 보지는 않습니다.** 빌드
환경에 해당 프로그램이 없습니다. 스키마 적합성은 Office 가 파일을 여는 데 필요한
조건이지만 렌더링 검사는 아닙니다. **외부로 보내기 전에 직접 한 번 열어 확인하세요.**

### Homepage · 홈페이지

Load `web/hbrlrg.css` **after** your existing stylesheet. No build tooling needed.
Open `web/index.html` in a browser to see the correct markup for every component;
`web/HANDOFF.md` covers how to apply it and what to watch out for.

`web/hbrlrg.css` 를 기존 스타일시트 **뒤에** 불러오면 됩니다. 빌드 도구 불필요.
`web/index.html` 을 브라우저로 열면 모든 컴포넌트의 올바른 마크업을 볼 수 있고,
적용 절차와 주의사항은 `web/HANDOFF.md` 에 정리돼 있습니다.

### Handing the spec to an AI tool · AI 도구에 규격 전달

One file does it: `design-system/HBRLRG-design-system.md`. Colour, type, spacing,
logo rules and the affiliation wording are all there as plain text, ready to drop
into Claude project knowledge or a conversation. Add the HTML from `documents/`
if you also want it to follow the document markup.

`design-system/HBRLRG-design-system.md` 한 파일이면 됩니다. 색 · 서체 · 간격 · 로고
규칙과 소속 표기가 모두 텍스트로 정리돼 있어, 클로드 프로젝트 지식이나 대화에 그대로
넣어 쓸 수 있습니다. 문서 마크업까지 참고시키려면 `documents/` 의 HTML을 함께 넣으세요.

---

## Brand defaults · 브랜드 기본값

| Item · 항목 | Value · 값 |
| --- | --- |
| Navy — primary · 주색 | `#14243F` |
| Teal — accent · 강조색 | `#0EA79A` |
| Body text · 본문 텍스트 | `#2B2F36` |
| Secondary text · 보조 텍스트 | `#6B7280` |
| Table header fill · 표 헤더 배경 | `#F6F7F9` |
| Logo and Latin headings · 로고 · 영문 제목 서체 | Archivo |
| Korean body · 한글 본문 서체 | Pretendard |

The horizontal lockup is the default, at a fixed 573.5 : 169.1 ratio. On a dark
ground always use the reverse file — swap the file, never recolour the artwork.
Minimum size is 120 px / 25 mm wide.

로고는 가로형이 기본이며 비율 573.5 : 169.1을 유지합니다. 어두운 배경에는 반드시
reverse 파일을 씁니다 (색을 바꾸지 말고 파일을 바꿉니다). 최소 크기는 가로형 너비
120 px / 25 mm 입니다.

There is **exactly one** accent colour, used only for rule caps, bullets and CTAs.
Corners stay square (radius 0). These two rules are what hold the documents,
slides and website together as one thing.

강조색은 **하나뿐**입니다. 구분선 캡, 불릿, CTA에만 씁니다.
모서리는 각지게 유지합니다(radius 0). 이 두 가지가 문서 · 슬라이드 · 웹을
하나로 묶는 규칙입니다.

---

## Affiliation · 소속 표기

Never abbreviate it or reorder it. · 줄이거나 순서를 바꾸지 마세요.

- **English · 영문** Professor, Graduate School of Semiconductor Materials & Devices Engineering, Ulsan National Institute of Science and Technology (UNIST)
- **Korean · 국문** 울산과학기술원(UNIST) 반도체소재부품대학원 교수
- **Editorial title · 편집 직함** Executive Editor, Chemistry of Materials, ACS Publications
- **Address · 주소** 50 UNIST-gil, Ulju-gun, Ulsan 44919, Republic of Korea

---

## Requests and fixes · 기여 · 수정 요청

If a template is wrong or you need a new layout, open an
[Issue](../../issues). The maintainer applies the change and ships it in the
next release.

템플릿에 문제가 있거나 새 레이아웃이 필요하면
[Issues](../../issues) 에 남겨 주세요. 수정은 관리자가 반영한 뒤
새 릴리스로 배포합니다.

Release procedure: [`DEPLOY.md`](DEPLOY.md) · 배포 절차는 [`DEPLOY.md`](DEPLOY.md) 참고.
