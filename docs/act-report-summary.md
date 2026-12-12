# ACT implementation — Achander 5.62.0+dev

781 cases across 49 rules with 0 capture errors.

The W3C consistency algorithm groups passing and inapplicable outcomes for its false-positive check. Exact agreement below distinguishes the two. Complete describes the tested cases on this revision of the corpus. See [scope and limitations](PRECISION.md#16-act-target-selection-and-structural-rules).

**Approved rules** · 34 complete, 3 partial, 0 inconsistent out of 37

**Proposed rules** · 11 complete, 1 partial, 0 inconsistent out of 42

**Expected failures detected** · 238/253

Automatic detections 238 · Assisted detections 0 · Awaiting content review 15 · Other missed failures 0

**Exact outcomes** · 746/781 (95.52%). 0 differences between passed and inapplicable. 35 other differences.

- chromium ran 09o5cg, 59br37, a1b64e, afw4f7, akn7bn, bc4a75, d0f69e, ff89c9, kb1m8s, oj04fd.
- webkit ran 0ssw9k.

The content judgments for 0va7u6, b49b2e, c4a8a4, qt1vmo require evidence. 0 cases used verified answers (earl:semiAuto). 35 await answers (earl:cantTell). 15 had no question (earl:inapplicable). 0 records failed verification.

| Rule | State | Consistency | Declared WCAG requirements | Expected → observed (count) |
| --- | --- | --- | --- | --- |
| [09o5cg](https://www.w3.org/WAI/standards-guidelines/act/rules/09o5cg/) | approved | complete | WCAG2:contrast-enhanced | failed→failed (13), inapplicable→inapplicable (11), passed→passed (11) |
| [0ssw9k](https://www.w3.org/WAI/standards-guidelines/act/rules/0ssw9k/) | approved | complete | WCAG2:keyboard, WCAG2:keyboard-no-exception | failed→failed (2), inapplicable→inapplicable (9), passed→passed (4) |
| [0va7u6](https://www.w3.org/WAI/standards-guidelines/act/rules/0va7u6/) | approved | partial | WCAG2:images-of-text, WCAG2:images-of-text-no-exception | failed→cantTell (5), inapplicable→inapplicable (2), passed→cantTell (8) |
| [23a2a8](https://www.w3.org/WAI/standards-guidelines/act/rules/23a2a8/) | approved | complete | WCAG2:non-text-content | failed→failed (5), inapplicable→inapplicable (5), passed→passed (8) |
| [24afc2](https://www.w3.org/WAI/standards-guidelines/act/rules/24afc2/) | approved | complete | WCAG2:text-spacing | failed→failed (4), inapplicable→inapplicable (9), passed→passed (6) |
| [2779a5](https://www.w3.org/WAI/standards-guidelines/act/rules/2779a5/) | approved | complete | WCAG2:page-titled | failed→failed (6), inapplicable→inapplicable (1), passed→passed (6) |
| [2ee8b8](https://www.w3.org/WAI/standards-guidelines/act/rules/2ee8b8/proposed/) | proposed | complete | WCAG2:label-in-name | failed→failed (16), inapplicable→inapplicable (4), passed→passed (16) |
| [2t702h](https://www.w3.org/WAI/standards-guidelines/act/rules/2t702h/) | approved | complete | WCAG2:name-role-value | failed→failed (3), inapplicable→inapplicable (4), passed→passed (5) |
| [307n5z](https://www.w3.org/WAI/standards-guidelines/act/rules/307n5z/) | approved | complete | WCAG2:name-role-value | failed→failed (5), inapplicable→inapplicable (3), passed→passed (4) |
| [3e12e1](https://www.w3.org/WAI/standards-guidelines/act/rules/3e12e1/proposed/) | proposed | complete | — | failed→failed (3), inapplicable→inapplicable (1), passed→passed (4) |
| [46ca7f](https://www.w3.org/WAI/standards-guidelines/act/rules/46ca7f/) | approved | complete | — | failed→failed (3), inapplicable→inapplicable (1), passed→passed (6) |
| [4e8ab6](https://www.w3.org/WAI/standards-guidelines/act/rules/4e8ab6/) | approved | complete | — | failed→failed (5), inapplicable→inapplicable (4), passed→passed (7) |
| [59796f](https://www.w3.org/WAI/standards-guidelines/act/rules/59796f/) | approved | complete | WCAG2:non-text-content, WCAG2:name-role-value | failed→failed (3), inapplicable→inapplicable (5), passed→passed (4) |
| [59br37](https://www.w3.org/WAI/standards-guidelines/act/rules/59br37/proposed/) | proposed | complete | WCAG2:resize-text | failed→failed (5), inapplicable→inapplicable (5), passed→passed (4) |
| [5c01ea](https://www.w3.org/WAI/standards-guidelines/act/rules/5c01ea/proposed/) | proposed | complete | — | failed→failed (2), inapplicable→inapplicable (2), passed→passed (13) |
| [5f99a7](https://www.w3.org/WAI/standards-guidelines/act/rules/5f99a7/) | approved | complete | — | failed→failed (2), inapplicable→inapplicable (1), passed→passed (5) |
| [674b10](https://www.w3.org/WAI/standards-guidelines/act/rules/674b10/) | approved | complete | — | failed→failed (2), inapplicable→inapplicable (6), passed→passed (3) |
| [6a7281](https://www.w3.org/WAI/standards-guidelines/act/rules/6a7281/) | approved | complete | — | failed→failed (7), inapplicable→inapplicable (4), passed→passed (10) |
| [6cfa84](https://www.w3.org/WAI/standards-guidelines/act/rules/6cfa84/) | approved | complete | WCAG2:name-role-value | failed→failed (6), inapplicable→inapplicable (3), passed→passed (6) |
| [73f2c2](https://www.w3.org/WAI/standards-guidelines/act/rules/73f2c2/) | approved | complete | WCAG2:identify-input-purpose | failed→failed (10), inapplicable→inapplicable (11), passed→passed (9) |
| [78fd32](https://www.w3.org/WAI/standards-guidelines/act/rules/78fd32/) | approved | complete | WCAG2:text-spacing | failed→failed (6), inapplicable→inapplicable (10), passed→passed (8) |
| [7d6734](https://www.w3.org/WAI/standards-guidelines/act/rules/7d6734/) | approved | complete | WCAG2:non-text-content | failed→failed (4), inapplicable→inapplicable (3), passed→passed (3) |
| [8fc3b6](https://www.w3.org/WAI/standards-guidelines/act/rules/8fc3b6/) | approved | complete | WCAG2:non-text-content | failed→failed (6), inapplicable→inapplicable (8), passed→passed (4) |
| [97a4e1](https://www.w3.org/WAI/standards-guidelines/act/rules/97a4e1/) | approved | complete | WCAG2:name-role-value | failed→failed (5), inapplicable→inapplicable (5), passed→passed (7) |
| [9e45ec](https://www.w3.org/WAI/standards-guidelines/act/rules/9e45ec/) | approved | complete | WCAG2:text-spacing | failed→failed (4), inapplicable→inapplicable (9), passed→passed (6) |
| [a1b64e](https://www.w3.org/WAI/standards-guidelines/act/rules/a1b64e/proposed/) | proposed | complete | — | failed→failed (3), inapplicable→inapplicable (4), passed→passed (4) |
| [a25f45](https://www.w3.org/WAI/standards-guidelines/act/rules/a25f45/) | approved | complete | WCAG2:info-and-relationships | failed→failed (4), inapplicable→inapplicable (7), passed→passed (8) |
| [afw4f7](https://www.w3.org/WAI/standards-guidelines/act/rules/afw4f7/) | approved | complete | WCAG2:contrast-minimum | failed→failed (11), inapplicable→inapplicable (11), passed→passed (12) |
| [akn7bn](https://www.w3.org/WAI/standards-guidelines/act/rules/akn7bn/) | approved | complete | WCAG2:keyboard, WCAG2:keyboard-no-exception | failed→failed (1), inapplicable→inapplicable (7), passed→passed (2) |
| [b33eff](https://www.w3.org/WAI/standards-guidelines/act/rules/b33eff/) | approved | complete | WCAG2:orientation | failed→failed (4), inapplicable→inapplicable (6), passed→passed (3) |
| [b49b2e](https://www.w3.org/WAI/standards-guidelines/act/rules/b49b2e/proposed/) | proposed | partial | WCAG2:headings-and-labels | failed→cantTell (4), inapplicable→inapplicable (2), passed→cantTell (6) |
| [b4f0c3](https://www.w3.org/WAI/standards-guidelines/act/rules/b4f0c3/) | approved | complete | WCAG2:resize-text | failed→failed (7), inapplicable→inapplicable (4), passed→passed (5) |
| [b5c3f8](https://www.w3.org/WAI/standards-guidelines/act/rules/b5c3f8/) | approved | complete | WCAG2:language-of-page | failed→failed (4), inapplicable→inapplicable (2), passed→passed (1) |
| [bc4a75](https://www.w3.org/WAI/standards-guidelines/act/rules/bc4a75/proposed/) | proposed | complete | WCAG2:info-and-relationships | failed→failed (10), inapplicable→inapplicable (4), passed→passed (10) |
| [bc659a](https://www.w3.org/WAI/standards-guidelines/act/rules/bc659a/) | approved | complete | WCAG2:timing-adjustable, WCAG2:interruptions, WCAG2:change-on-request | failed→failed (4), inapplicable→inapplicable (8), passed→passed (3) |
| [bf051a](https://www.w3.org/WAI/standards-guidelines/act/rules/bf051a/) | approved | complete | WCAG2:language-of-page | failed→failed (4), inapplicable→inapplicable (1), passed→passed (2) |
| [bisz58](https://www.w3.org/WAI/standards-guidelines/act/rules/bisz58/) | approved | complete | WCAG2:interruptions, WCAG2:change-on-request | failed→failed (3), inapplicable→inapplicable (8), passed→passed (2) |
| [c487ae](https://www.w3.org/WAI/standards-guidelines/act/rules/c487ae/) | approved | complete | WCAG2:name-role-value, WCAG2:link-purpose-in-context, WCAG2:link-purpose-link-only | failed→failed (11), inapplicable→inapplicable (6), passed→passed (11) |
| [c4a8a4](https://www.w3.org/WAI/standards-guidelines/act/rules/c4a8a4/) | approved | partial | WCAG2:page-titled | failed→cantTell (3), inapplicable→inapplicable (1), passed→cantTell (3) |
| [cae760](https://www.w3.org/WAI/standards-guidelines/act/rules/cae760/proposed/) | proposed | complete | WCAG2:name-role-value | failed→failed (4), inapplicable→inapplicable (4), passed→passed (3) |
| [d0f69e](https://www.w3.org/WAI/standards-guidelines/act/rules/d0f69e/proposed/) | proposed | complete | WCAG2:info-and-relationships | failed→failed (3), inapplicable→inapplicable (7), passed→passed (6) |
| [de46e4](https://www.w3.org/WAI/standards-guidelines/act/rules/de46e4/) | approved | complete | WCAG2:language-of-parts | failed→failed (9), inapplicable→inapplicable (5), passed→passed (5) |
| [e086e5](https://www.w3.org/WAI/standards-guidelines/act/rules/e086e5/) | approved | complete | WCAG2:name-role-value | failed→failed (9), inapplicable→inapplicable (3), passed→passed (10) |
| [ff89c9](https://www.w3.org/WAI/standards-guidelines/act/rules/ff89c9/proposed/) | proposed | complete | WCAG2:info-and-relationships | failed→failed (4), inapplicable→inapplicable (5), passed→passed (6) |
| [ffd0e9](https://www.w3.org/WAI/standards-guidelines/act/rules/ffd0e9/proposed/) | proposed | complete | — | failed→failed (8), inapplicable→inapplicable (2), passed→passed (5) |
| [kb1m8s](https://www.w3.org/WAI/standards-guidelines/act/rules/kb1m8s/proposed/) | proposed | complete | — | failed→failed (5), inapplicable→inapplicable (1), passed→passed (3) |
| [m6b1q3](https://www.w3.org/WAI/standards-guidelines/act/rules/m6b1q3/) | approved | complete | WCAG2:name-role-value | failed→failed (2), inapplicable→inapplicable (2), passed→passed (4) |
| [oj04fd](https://www.w3.org/WAI/standards-guidelines/act/rules/oj04fd/) | approved | complete | WCAG2:focus-visible | failed→failed (1), inapplicable→inapplicable (3), passed→passed (5) |
| [qt1vmo](https://www.w3.org/WAI/standards-guidelines/act/rules/qt1vmo/) | approved | partial | WCAG2:non-text-content | failed→cantTell (3), inapplicable→inapplicable (10), passed→cantTell (3) |

Generated on 2026-12-12 against w3c/wcag-act-rules 1255390.

Achander supplied these results. W3C has neither verified nor endorsed them.
