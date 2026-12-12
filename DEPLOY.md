# 배포 규칙 · Release policy

`hbrleelab/design`은 디자인 규칙과 원재료를 배포합니다. 슬라이드·문서는 규칙 문서를 보고 만든다. 견본 파일은 두지 않는다(2026-12-12 교수님).

릴리스는 `docs/release-notes/vX.Y.Z.md`의 변경 기록을 본문으로 게시하며 PPTX·DOCX·PDF 견본이나 `hbrlrg-templates.zip`을 첨부하지 않습니다. 릴리스 워크플로는 과거 릴리스에 남은 완성 파일 자산도 정리합니다.

## 포함 항목

- 디자인 규칙과 변경 이력
- HBRLRG·UNIST·CM 로고 및 워드마크 원본
- OFL 라이선스 글꼴, Lucide 아이콘 원본
- 규칙을 구현하는 코드와 라이선스 장부

## 릴리스 확인

태그는 `vX.Y.Z` 형식을 씁니다. 새 릴리스가 게시되면 GitHub Actions의 **Publish rules-only release** 실행 결과와 자산 목록을 확인합니다. 배포 자산에는 완성 PPTX·DOCX·PDF·템플릿 ZIP이 없어야 합니다.
