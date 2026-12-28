# HBRLRG design skill

Before creating or changing any design, read the highest version directory under `design-system/` and use its `디자인규칙_확정안.md` and `template-tokens.json` as the sole current source. Current release: v2.1.0.

## Source files
- Rules: `design-system/v2.1/디자인규칙_확정안.md`
- Tokens: `design-system/v2.1/template-tokens.json`
- Slide components: `design-system/v2.0/components/hbrl_components.py` (its v2.0 behavior is interpreted through the v2.1 rules)
- Editable templates: `templates/`

Do not infer rules from recent decks, old guides, legacy CSS, or archived releases. If rules conflict within the same version, the highest-version slide rule takes precedence; record the conflict for the next rule revision.

## Workflow
1. Read the current rules and token file before making a design decision.
2. Search for reusable approved material and preserve official logo, lockup, affiliation wording, and image aspect ratio.
3. Keep slide, document, CV, web, mobile, and figure palette/type/spacing aligned to the current tokens.
4. Check actual rendered output in the target app or browser. A structural check does not establish visual correctness.
5. Record source files, measured values, unresolved items, and scope of visual inspection in the handoff.

For implementation details, use the short pointers in `references/`. The former v1 guides were moved to `references/archive-pre-v2.1/` for historical lookup only.
