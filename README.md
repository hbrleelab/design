# HBRLRG Design System · HBRLRG 디자인 시스템

**2026-12-14 교수님 지시에 따라 규칙에서 생성한 편집 템플릿을 제공하며, 규칙 변경 때 함께 갱신합니다.**

슬라이드와 문서를 새로 작성할 때는 [`design-system/v2.0/디자인규칙_확정안.md`](design-system/v2.0/디자인규칙_확정안.md)와 컴포넌트 코드 [`hbrl_components.py`](design-system/v2.0/components/hbrl_components.py)를 기준으로 삼으세요. 규칙서에는 색, 서체, 판형, 좌표, 여백, 표·카드 규격, 로고 사용법이 있습니다.

**Editable slide and Word templates are generated from the rules and are updated with each design-system release (Professor, 2026-12-14).**

Create new work from the [design specification](design-system/v2.0/디자인규칙_확정안.md) and [component code](design-system/v2.0/components/hbrl_components.py). The specification defines colours, type, page sizes, coordinates, spacing, tables, cards, and logo use.

## 학생 사용법 · Student use

- **글꼴:** `fonts/`의 Inter·Pretendard와 동봉된 OFL 라이선스를 확인하고 설치합니다. Mac은 글꼴 파일을 열어 설치하거나 `~/Library/Fonts/`에 복사하고, Windows는 글꼴 파일을 우클릭해 설치합니다.
- **슬라이드:** 표지·본문·구분·마감 레이아웃이 들어 있는 [`templates/hbrlrg-slides-v2.0.8.pptx`](templates/hbrlrg-slides-v2.0.8.pptx)를 복사해 편집합니다. 도형 부품은 `hbrl_components.py`와 아이콘 원본을 사용합니다.
- **문서:** 레터헤드 문서는 [`국문`](templates/hbrlrg-letter-ko-letterhead-v2.0.8.docx) 또는 [`영문`](templates/hbrlrg-letter-en-letterhead-v2.0.8.docx), 레터헤드 없는 문서는 [`국문`](templates/hbrlrg-letter-ko-plain-v2.0.8.docx) 또는 [`영문`](templates/hbrlrg-letter-en-plain-v2.0.8.docx)을 복사해 편집합니다. A4 판형과 머리글·바닥글 규칙을 따릅니다.
- **문서 유형 차이:** 레터헤드판은 UNIST 공식 세로형 엠블럼만 머리에 두고 이름·소속·편집 직함·연락처와 소속 꼬리말을 씁니다. 일반문서판은 파랑 HBRLRG 로고 오른쪽에 `https://hbrl-research.group`과 `hbrlee@unist.ac.kr`만 두며, 전화번호·소속·직함·UNIST 엠블럼은 넣지 않습니다. 두 판 모두 A안의 회색 두 줄 바닥글을 씁니다.
- **규칙:** [슬라이드·문서 디자인 규칙](design-system/v2.0/디자인규칙_확정안.md)을 확인합니다. 템플릿은 생성 코드와 규칙을 기준으로 매 릴리스에서 동기화합니다.
- **색:** 강조 `#004BAE`, 짙은 면 위 웹 버튼·포커스 `#4F94EC`(hover `#7DB1F2`, 글자 `#000E2D`), 슬라이드 짙은 면 `#14243F`, 문서 짙은 글 `#000E2D`, 옅은 면 `#EFF3F6`, 본문 `#333333`, 작은 점 `#43C1C3`.
- **로고·로크업:** 원본 파일의 모양·색·비율·소속 문구를 바꾸지 않습니다. UNIST 엠블럼과 HBRLRG 로고를 레터헤드 머리에 함께 놓지 않습니다.

## 저장소 구성 · Contents

- `design-system/v2.0/디자인규칙_확정안.md` — 슬라이드·문서·포스터 규칙
- `templates/` — 편집 가능한 PPTX·DOCX 템플릿, 사용법, 생성 원본
- `design-system/v2.0/components/` — 규칙대로 도형을 그리는 코드
- `assets/` — HBRLRG 및 UNIST·CM 공식 로고 원본
- `fonts/`, `design-system/v2.0/icons/` — 글꼴·아이콘 원본 및 라이선스
- `design-system/v2.0/라이선스_장부.md` — 부품·서체 라이선스 기록
- `web/` — 홈페이지에 적용하는 CSS·마크업 규칙

The repository includes editable starting templates generated from the rules; they are not completed presentations or letters. See the [latest release notes](https://github.com/hbrleelab/design/releases/latest) and [design rules](design-system/v2.0/디자인규칙_확정안.md).
