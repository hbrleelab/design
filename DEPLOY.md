# 배포 규칙 · Release policy

`hbrleelab/design`은 디자인 규칙·로고 원재료와 규칙에서 생성한 편집 템플릿을 배포합니다. 슬라이드·문서·CV·웹·모바일은 `design-system/v2.1/디자인규칙_확정안.md`와 `design-system/v2.1/template-tokens.json`을 따릅니다.

각 정식 릴리스에는 현재 규칙과 동기화한 학생용 템플릿(PPTX, 국문·영문 DOCX 4종), 템플릿 사용 안내, 현재 문서 규칙과 파랑 로고 자산을 첨부합니다. 생성본은 `tools/build_templates.py`가 규칙·토큰에서 만듭니다. GitHub Actions는 템플릿을 임시 폴더에 다시 생성하고 `tools/check_templates.py`로 OOXML 내용·manifest 해시·규칙·로고 일치를 검사합니다. 하나라도 어긋나면 릴리스가 실패합니다.

## 포함 항목

- 디자인 규칙과 변경 이력
- HBRLRG·UNIST·CM 로고 및 워드마크 원본과 승인 파생판
- OFL 라이선스 글꼴, Lucide 아이콘 원본
- 규칙을 구현하는 코드와 라이선스 장부
- 자동 생성한 편집 템플릿: PowerPoint 1종과 Word 4종

## 릴리스 확인

태그는 `vX.Y.Z` 형식입니다. 새 태그마다 GitHub Actions의 **Publish HBRLRG design release** 실행 결과를 확인합니다. 릴리스 자산에는 네 DOCX와 PPTX, 템플릿 안내, 문서 규칙, 파랑 HBRLRG 로고가 있어야 합니다.
