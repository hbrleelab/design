# HBRLRG Homepage — v2.1.1

This directory contains the web reference implementation. `index.html` is the static example and `hbrlrg.css` is its stylesheet. Logo and emblem artwork live in `../assets/` and must remain byte-for-byte unchanged.

## Current design source

Follow `../design-system/v2.1/디자인규칙_확정안.md` and `../design-system/v2.1/template-tokens.json`. The web typefaces are Inter for Latin text and Pretendard for Korean. The shared palette uses BLUE `#004BAE`, DARK `#14243F`, DOC_DARK `#000E2D`, PARCH `#EFF3F6`, WHITE `#FFFFFF`, INK `#111111`, BODY `#333333`, MUTED `#666666`, HAIR `#E3E3E3`, and EMER `#43C1C3` only for dots no larger than 6 pt. Links on dark backgrounds use `#4F94EC` and hover `#7DB1F2`.

The CSS implements the shared bullet hierarchy: filled blue circle, muted en dash, and muted hollow circle. Cards use the v2.1 web radius and no shadow. Do not add accent bars, gradients, or glows.

## Scope and verification

The static HTML/CSS is a reference implementation, not a deployment command. Check the actual site build and its rendered desktop and mobile states with the site owner before publishing. No production deployment is performed from this repository.

`archive/HANDOFF-pre-v2.1.md` is retained as historical handoff material and is not a current design specification.
