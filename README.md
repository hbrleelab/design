# HBRLRG Design System · HBRLRG 디자인 시스템

**슬라이드·문서는 규칙 문서를 보고 만든다. 견본 파일은 두지 않는다(2026-12-12 교수님).**

슬라이드와 문서를 새로 작성할 때는 [`design-system/v2.0/디자인규칙_확정안.md`](design-system/v2.0/디자인규칙_확정안.md)와 컴포넌트 코드 [`hbrl_components.py`](design-system/v2.0/components/hbrl_components.py)를 기준으로 삼으세요. 규칙서에는 색, 서체, 판형, 좌표, 여백, 표·카드 규격, 로고 사용법이 있습니다.

**Slides and documents are made from the written rules. No finished samples are kept (Professor, 2026-12-12).**

Create new work from the [design specification](design-system/v2.0/디자인규칙_확정안.md) and [component code](design-system/v2.0/components/hbrl_components.py). The specification defines colours, type, page sizes, coordinates, spacing, tables, cards, and logo use.

## 학생 사용법 · Student use

- **글꼴:** `fonts/`의 Inter·Pretendard와 동봉된 OFL 라이선스를 확인하고 설치합니다. Mac은 `~/Library/Fonts/`에 복사하고, Windows는 글꼴 파일을 우클릭해 설치합니다.
- **슬라이드:** 규칙 문서의 슬라이드 절을 따릅니다. 표지·맺음·구분장은 먼저 `cover_background(sl)`로 전체 배경을 만들고, `cover_logo(sl)`로 투명 HBRLRG 로고를 놓은 뒤 내용을 추가합니다. Python 도형 생성에는 `hbrl_components.py`와 아이콘 원본을 사용합니다.
- **문서:** 규칙 문서의 문서 절에 적힌 A4 판형, 머리글, 여백, 본문·표·바닥글 치수를 적용합니다.
- **색:** 강조 `#004BAE`, 슬라이드 짙은 면 `#14243F`, 문서 짙은 글 `#000E2D`, 옅은 면 `#EFF3F6`, 본문 `#333333`, 작은 점 `#43C1C3`.
- **로고·로크업:** 원본 파일의 모양·색·비율·소속 문구를 바꾸지 않습니다. UNIST 엠블럼과 HBRLRG 로고를 레터헤드 머리에 함께 놓지 않습니다.

## 저장소 구성 · Contents

- `design-system/v2.0/디자인규칙_확정안.md` — 슬라이드·문서·포스터 규칙
- `design-system/v2.0/components/` — 규칙대로 도형을 그리는 코드
- `assets/` — HBRLRG 및 UNIST·CM 공식 로고 원본
- `fonts/`, `design-system/v2.0/icons/` — 글꼴·아이콘 원본 및 라이선스
- `design-system/v2.0/라이선스_장부.md` — 부품·서체 라이선스 기록
- `web/` — 홈페이지에 적용하는 CSS·마크업 규칙

The repository contains rules and source materials only; release assets do not include finished slide or document files. See the [latest release notes](https://github.com/hbrleelab/design/releases/latest) and [design rules](design-system/v2.0/디자인규칙_확정안.md).
