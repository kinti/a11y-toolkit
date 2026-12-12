# Tools reference

Every tool, complete — description, arguments, and behavior annotations, generated from the server itself by `scripts/gen_readme.py` (`server.TOOLS` is the source of truth). All tools accept `lang` (`en`|`es`) unless noted; output is JSON unless noted. Auto-generated — edit `server.TOOLS` and rerun `scripts/gen_readme.py`, never this file by hand.

## Audit

#### `a11y_audit_url`

<sub>read-only · network</sub>

Express WCAG 2.2 audit of a URL or raw HTML: 20+ automated signals with a weighted 0-100 score (missing alt, unnamed controls, unlabeled fields, bad autocomplete, unknown ARIA, blocked zoom, generic link text, missing skip mechanism). Each finding carries criterion, severity and remediation. Filter, not verdict: automation covers about one third of WCAG, static cannot measure class/var() CSS contrast (the report says not_measured), and rendered checks belong to a11y_audit_dom. — JS-rendered content or contrast: a11y_audit_dom; explain a criterion: a11y_criterion. — Prefer a11y_audit_dom when JS renders the content or contrast/2.5.8/focus matter; use pages for light multi-page sampling. Static CANNOT measure class/var() CSS contrast (1.4.3): the report's not_measured says so — a 100 is never 'contrast is fine'. Returns JSON: {mode, url|file, score 0-100, findings [{criterion, severity, signal, issue, remediation}], summary {high, medium, low}, limits, score_note, overlay_widgets? (detected third-party overlay scripts — data, not a WCAG finding)}.


**Arguments**

- `url`: URL to fetch and audit.

- `html`: raw HTML to audit directly (overrides url).

- `pages`: light same-domain crawl: audit up to N pages, aggregated by score and recurring signals (default 1, max 20).

- `lang` — one of ['es', 'en']: output language (en default).

- `timeout`: fetch timeout seconds (30 default).

- `standard` — one of ['en301549', 'rgaa']: en301549: EN clause per finding (EAA procurement, Canada ICT) · rgaa: French RGAA criterion per finding.

- `target` — one of ['web', 'documents', 'software']: EN 301 549 target: web=9.x clauses (default), documents=10.x, software=11.x.

#### `a11y_audit_dom`

<sub>read-only · network</sub>

Deep rendered WCAG 2.2 audit in local Playwright/Chromium: computed text contrast against effective backgrounds with alpha compositing (1.4.3), pixel-sampled text over images and gradients, minimum target size (2.5.8), visible focus indicator (2.4.7), plus rendered versions of the static checks. Findings carry count (real instances, not the examples cap); the report carries coverage and coverage_truncated for every rule input, and same-origin iframes beyond the frame budget (or unreachable ones) land in page_errors: findings stand, coverage incomplete. Prefer over a11y_audit_url when JS renders the content or contrast matters. Requires playwright install chromium. — static-only quick pass: a11y_audit_url; re-verify an old report with a11y_disprove. — Use instead of a11y_audit_url on JS-heavy pages; needs local Playwright. Returns JSON: {mode, url, score 0-100, findings [{criterion, severity, signal, issue, remediation}], summary, score_note} — same shape as the static audit.


**Arguments**

- `url` *(required)*: Page URL to load in Chromium (http/https or file:// for local fixtures).

- `lang` — one of ['es', 'en']: Output language for findings and remediation (default en).

- `timeout`: page load timeout seconds (45 default).

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to audit behind login — local file, never uploaded.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

- `color_scheme` — one of ['light', 'dark']: Emulate prefers-color-scheme: run the contrast pass in dark mode too — dark themes fail where light passes (nobody audits both).

- `standard` — one of ['en301549']: add the EN 301 549 V4.1.1 (2026) clause to every finding plus a standard block.

- `target` — one of ['web', 'documents', 'software']: EN 301 549 target: web=9.x clauses (default), documents=10.x, software=11.x.

#### `a11y_audit_pdf`

<sub>read-only</sub>

PDF accessibility screening, the space axe and Lighthouse do not cover: zero-dependency structural pass on a local file (tagged tree, title, language, outline, alt entries, text layer with scanned detection, encryption, AcroForm fields without accessible labels). Full PDF/UA conformance needs a spec validator; this finds the failures that make it pointless. Local files only. — HTML counterpart: a11y_audit_url; DOCX: a11y_docx_screen.


**Arguments**

- `path` *(required)*: local PDF file path (never fetched remotely — download it yourself first).

- `lang` — one of ['en', 'es']: output language.

#### `a11y_docx_screen`

<sub>read-only</sub>

DOCX accessibility screening — the other half of enterprise paperwork. Zero-dep structural pass on a LOCAL .docx with namespace-aware XML: images with no alt text (docPr without descr), fake headings (bold+big paragraphs with no Heading style — invisible to navigation pane and TOC), document language, tables without marked header row. Full review needs a human; this finds what makes it pointless. Returns JSON: {mode: "docx", language, images, tables, findings, summary, limits}.


**Arguments**

- `path` *(required)*: local .docx file path.

- `lang` — one of ['en', 'es']: output language.

## Locate

#### `a11y_locate`

<sub>read-only · network</sub>

Find an element by its accessible name and get its deterministic route selector (the same tag:nth-of-type identity annotate() uses): controls, headings, images with alt, iframes with title, fields with an explicit name. High confidence only on exact unique matches; when several elements share the name it refuses to pick one and returns the full candidate list (ambiguous) — a match is never invented. Feeds agents that edit code by selector and panel deep-links.


**Arguments**

- `html` *(required)*: raw HTML to search.

- `query` *(required)*: accessible name to find (e.g. "Submit").

- `role`: filter by role: button, link, textbox, checkbox, radio, combobox, heading, h1-h6, image….

- `multiple`: list every exact match instead of refusing (default false).

- `lang` — one of ['es', 'en']: output language (en default).

## Blindfold testing

#### `a11y_journey_verdict`

<sub>read-only</sub>

Blindfold journey verdict: after a real keyboard and accessibility-tree attempt at a task (sign up, checkout, password reset), turns the friction log into a scored verdict. Pass means the task is completable non-visually; friction items map to WCAG criteria and flow into the evidence pack. Task usability evidence, never conformance; run it only after a real attempt. — price the walk, do not replace it: capture the attempt with trace or the journey walk first. Returns JSON: {verdict pass|partial|fail|blocked, score 0-100, findings [{criterion, severity, signal, issue, remediation, step}], summary, rules} — writes a file only when output_path is given. Run only after a real blindfold attempt (the blindfold-task prompt): the verdict prices the walk, it does not replace it.


**Arguments**

- `task`: {"goal": what the agent attempted, "kind": sign-up|checkout|password-reset|search|onboarding|settings|data-export|custom}.

- `steps`: journey steps: {action, target (accessible name), perceived, friction?} — friction is {pattern: journey_* key} or {criterion, severity, issue, remediation?}.

- `outcome`: {"completed": bool, "gave_up": bool, "workaround_used": bool, "notes"}.

- `url`: page(s) where the journey ran.

- `lang` — one of ['en', 'es']: output language.

- `output_path`: write the full verdict JSON here instead of returning it inline.

- `seal`: return the sealed a11y-journey/1 record instead: the walk + judgment + steps, sha-sealed (record_verify re-derives the verdict from the steps).

- `verify_record`: an a11y-journey/1 record to verify instead of judging: returns verified or tampered (sha + deterministic re-scoring).

## Fix & contrast

#### `a11y_autofix`

<sub>read-only</sub>

Deterministic safe auto-fixes on HTML: a short closed list of fixes where the correct answer is unique (unblock viewport zoom, exact autocomplete token, missing html lang, empty title when provided). Everything requiring judgment (alt text, contrast, accessible names) is NOT touched: it comes back as not_applied with remediation. The honest alternative to overlay widgets. — seal what was applied with a11y_patches; judgment fixes are yours: a11y_locate finds the selector. — Only the closed allowlist of provably safe fixes; judgment fixes come back as not_applied with remediation. Returns JSON: {fixed_html, applied [{fix, …}], not_applied [{issue, remediation}]} as text content (the agent writes the file).


**Arguments**

- `html` *(required)*: raw HTML to fix.

- `url`: URL context for the report metadata (default: "(html)").

- `form_errors`: inject the accessible form-error layer into forms without their own handling (default true).

- `lang`: only if provided and <html> lacks lang.

- `title`: only if provided and <title> is empty.

#### `a11y_patches`

<sub>read-only</sub>

Sealed patch-set of the deterministic safe fixes: build runs a11y_autofix once and records WHICH fixes were applied to WHICH page (SHA-256-keyed, format a11y-patches/1, engine version stamped); verify re-checks a set against a page — the same page must reproduce the same fixes, a different page is stale (sets never blind-apply). The artifact an agent or CI applies upstream: fixing the original web is the client job, the engine hands over the evidence.


**Arguments**

- `html` *(required)*: raw HTML.

- `action` — one of ['build', 'verify']: build: run autofix and seal the record (default); verify: check patch_set against this html.

- `patch_set`: a11y-patches/1 artifact (verify only).

- `lang` — one of ['es', 'en']: output language (en default).

- `title`: title for the fixed copy (build only).

#### `a11y_contrast_pair`

<sub>read-only</sub>

Exact WCAG contrast ratio for a color pair: per-criterion verdicts 1.4.3 (AA), 1.4.6 (AAA), 1.4.11 (non-text). Accepts #hex, rgb(), hsl(), CSS color names; rgba/hsl with alpha is composited over the background. If AA fails, suggests the nearest passing color. — For flat pairs; text over images needs a11y_contrast_image. Returns JSON: {text, background, ratio, verdicts [{criterion, level, threshold, passes}], aa_suggestion?}.


**Arguments**

- `fg` *(required)*: Foreground/text color: #hex, rgb(), hsl() or a CSS color name; alpha composites over bg.

- `bg` *(required)*: Background color: same formats; alpha composites over white.

- `lang` — one of ['es', 'en']: output language (en default).

#### `a11y_contrast_image`

<sub>read-only</sub>

TEXT OVER IMAGE contrast: pixel-level sampling of the real background behind the text box → worst/median/p95 ratio, % of area passing AA, and automatic hostile-zone detection on a 3×3 grid (worst_zone). What pair-only checkers cannot do. region="x,y,w,h" recommended. — Use instead of a11y_contrast_pair whenever the background is a photo/gradient. Returns JSON: {worst_ratio, median_ratio, p95_ratio, area_passes_aa_normal_text_4_5, worst_zone, sampled_pixels}.


**Arguments**

- `path` *(required)*: Local path to the screenshot/image the text sits on (PNG/JPG/PPM).

- `text_color` *(required)*: The text color as rendered over the image (must be opaque).

- `region`: Text bounding box as "x,y,width,height" in pixels (strongly recommended: defines what to sample).

- `sample`: Pixel step: 4 samples every 4px (auto-raised for huge regions).

- `lang` — one of ['es', 'en']: Output language (default en).

#### `a11y_contrast_dom`

<sub>read-only · network</sub>

Real contrast of an element against whatever is behind it (image, gradient, video): loads the page in Chromium, screenshots the element with its text turned transparent so only the real background is sampled, and contrasts those pixels with the text color. The automated version of measuring a screenshot by hand. — flat color pairs: a11y_contrast_pair; the rendered audit already includes contrast (1.4.3). — Use instead of a11y_contrast_image when the text lives in a live page (captures and measures it automatically); for flat pairs use a11y_contrast_pair. Returns JSON: {url, selector, text_color, worst_ratio, median_ratio, p95_ratio, area_passes_aa_normal_text_4_5, worst_zone?, sampled_pixels, interpretation}.


**Arguments**

- `url` *(required)*: Page URL where the element lives (http/https or file://).

- `selector` *(required)*: CSS selector of the text element to measure.

- `text_color`: Text color (default: computed from the element).

- `sample`: Pixel step (default 4).

- `lang` — one of ['es', 'en']: Output language (default en).

- `timeout`: Page load timeout seconds (default 45).

- `auth_state`: Path to a Playwright storage_state JSON to measure behind login — stays local.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

#### `a11y_suggest_color`

<sub>read-only</sub>

Nearest opaque color (RGB distance) to fg that reaches the target ratio against bg (4.5 default). Returns the color, its ratio and whether it lightens or darkens. — The fixer companion to a11y_contrast_pair failures. Returns JSON: {color, ratio, action} — the nearest opaque color reaching the target.


**Arguments**

- `fg` *(required)*: The failing foreground color to fix.

- `bg` *(required)*: The background it must pass against.

- `target`: Ratio to reach: 4.5 normal text, 3.0 large text/UI, 7.0 AAA (default 4.5).

## Document

#### `a11y_generate_declaration`

<sub>mutates state</sub>

Generates an Accessibility Statement in HTML: art. 10 RD 1112/2018 (Spanish public sector, framework="rd1112") or European Accessibility Act wording (Directive (EU) 2019/882 / Ley 11/2023, framework="eaa"; EN output uses Directive (EU) 2016/2102 / EAA wording). The generated document is itself accessible. Saves to output_path when given. — Legal statement generator; drive inaccessible_content from audit findings and a11y_evidence. Returns {html, summary} — the accessible legal statement; writes a file only when output_path is given.


**Arguments**

- `entity` *(required)*: Legal entity name as it should appear in the statement.

- `url` *(required)*: Website URL the statement covers.

- `status` *(required)* — one of ['full', 'partial', 'not_conformant']: Compliance state: full | partial | not_conformant (plena | parcial | no_conforme, pre-5.11, still accepted as aliases).

- `inaccessible_content`: Non-accessible content list: one string per item, ideally criterion + reason + alternative.

- `method`: How conformance was evaluated (e.g. "self-evaluation: a11y-toolkit screening + manual review").

- `evaluation_date`: ISO date of the last evaluation (YYYY-MM-DD).

- `review_date`: ISO date of the next scheduled review.

- `feedback`: Contact channel for accessibility feedback (email or URL).

- `complaints`: Claim/complaint procedure URL or address (legally required in several jurisdictions).

- `framework` — one of ['rd1112', 'eaa']: rd1112 (Spanish public sector, art. 10) or eaa (European Accessibility Act / private sector).

- `alternative_format`: Where to get the content in an alternative accessible format.

- `output_path`: save the HTML here (optional).

- `lang` — one of ['es', 'en']: Statement language (default en; es uses the Spanish legal wording).

#### `a11y_generate_vpat`

<sub>mutates state</sub>

Generates a VPAT 2.5 (WCAG edition) in accessible HTML from an a11y_evidence pack or raw audit reports: the 55-criterion WCAG 2.2 A/AA table with Remarks auto-filled from evidence. Levels start at Not Evaluated; automated fails force Does Not Support; a qualified human sets levels via overrides and signs against the pack sha256. The machine fills Remarks, never the claim. — US/ADA counterpart of a11y_generate_declaration (EU/EAA); emit from the same a11y_evidence pack. — The US/ADA counterpart of a11y_generate_declaration; feed it the a11y_evidence pack — levels stay Not Evaluated until a qualified human sets them. Returns {html, summary {level: count}, levels {code: level}, pack_sha256, draft} — the VPAT draft; writes a file only when output_path is given. Run after the audits you trust; a qualified human must set the final levels (overrides) and sign before publishing — the machine fills Remarks, never the claim.


**Arguments**

- `product` *(required)*: Product name as it must appear in the VPAT.

- `pack`: a11y_evidence output (evidence pack); alternative to reports.

- `reports`: Audit report objects to bundle (when pack is not given, the pack is built here first).

- `report_date`: VPAT report date ISO (default: today).

- `product_description`: Product description paragraph.

- `contact`: Contact information for questions about this VPAT.

- `methods`: Evaluation methods used (default: honest automated-screening note).

- `notes`: Additional notes to include.

- `overrides`: Criterion → conformance level set by a qualified human: {"1.1.1": "supports", "1.2.2": "not_applicable", …}.

- `reviewer`: {"name":…, "credential":…, "review_date":…} to prefill the signature block.

- `scope`: a11y_scope output: human-confirmed exclusions become Not Applicable with their reason (machine proposals never); overrides still win.

- `output_path`: save the VPAT HTML here (optional).

- `lang` — one of ['es', 'en']: Document language (default en).

#### `a11y_generate_openacr`

<sub>mutates state</sub>

Generates an OpenACR (GSA open standard, VPAT-derived) YAML from an a11y_evidence pack or raw audit reports: the 55-criterion WCAG 2.2 A/AA matrix as chapters with notes auto-filled from the pack. Levels start at not-evaluated; automated fails force does-not-support; a qualified human sets final levels via overrides and validates in the GSA OpenACR editor. Draft until signed. — machine-readable sibling of a11y_generate_vpat: emit both from the same pack. — The machine-readable (GSA OpenACR YAML) sibling of a11y_generate_vpat — emit both from the same pack: humans read the VPAT, procurement systems parse the OpenACR. Returns {yaml, summary {level: count}, levels {code: level}, pack_sha256, format, draft} — the OpenACR YAML draft; writes a file only when output_path is given. Run after the audits you trust; validate and render in the GSA OpenACR editor (gsa.github.io/openacr-editor) — a qualified human must set the final adherence levels before publishing.


**Arguments**

- `product` *(required)*: Product name as it must appear in the OpenACR.

- `pack`: a11y_evidence output (evidence pack); alternative to reports.

- `reports`: Audit report objects to bundle (when pack is not given, the pack is built here first).

- `product_version`: Product version.

- `report_date`: ACR report date ISO (default: today).

- `product_description`: Product description paragraph.

- `author`: {"name":…, "company":…, "email":…, "website":…} — the ACR author block.

- `contact`: Contact email (author.email fallback).

- `methods`: Evaluation methods used (default: honest automated-screening note).

- `notes`: Additional notes to include.

- `overrides`: Criterion → adherence level set by a qualified human: {"1.1.1": "supports", "1.2.2": "not_applicable", …} (hyphenated forms accepted).

- `scope`: a11y_scope output: human-confirmed exclusions become not-applicable with their reason (machine proposals never); overrides still win.

- `output_path`: save the OpenACR YAML here (optional).

- `lang` — one of ['es', 'en']: Document language (default en).

#### `a11y_badge`

<sub>read-only</sub>

Returns an HONEST accessibility badge as accessible SVG: score, date and scope (automated screening ≈ 1/3 of WCAG), color-coded by score. Deliberately does NOT say "conformant" — the honest seal. Embed it in audited sites or statements. — Scope: the honest SVG seal for audited sites; the machine-readable bundle is a11y_evidence. Returns the honest SVG badge as text content (the agent writes the file).


**Arguments**

- `score` *(required)*: 0-100 (from an audit result).

- `date`: ISO date (today by default).

- `lang` — one of ['es', 'en']: Badge language (default en).

## Watch (regressions)

#### `a11y_snapshot`

<sub>read-only · network</sub>

Accessibility snapshot of a URL: interactive elements (tag, role, accessible name, href) in DOM order, the REAL tab focus order — deep: stops inside open shadow roots are signed host→inner — and when Playwright ≥1.49 is available the computed ACCESSIBILITY TREE (aria snapshot — what a screen reader announces). CSS-generated controls that share the origin element are declared focus_coverage: identity-incomplete. Save it before a deploy and compare after with a11y_diff. Requires local Playwright. — Capture half of the watch loop; compare with a11y_diff (or a11y_diff_urls for two live URLs). Returns JSON: {url, ts, elements [{tag, role, name, ref…}], focus_order}.


**Arguments**

- `url` *(required)*: Page URL to snapshot (http/https or file://).

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to snapshot behind login.

#### `a11y_diff`

<sub>read-only</sub>

Regression diff between two accessibility snapshots (before/after a deploy): added/removed/renamed interactives and focus-order changes. ok=false means a regression to review. Accepts inline JSON (starting with "{") or file paths. — Compares two existing snapshots; a11y_diff_urls snapshots both for you. Returns JSON: {ok, added, removed, renamed, focus_order_changed, first_differences} — ok:false means a regression to review.


**Arguments**

- `a` *(required)*: BEFORE snapshot (inline JSON or path).

- `b` *(required)*: AFTER snapshot (inline JSON or path).

#### `a11y_diff_urls`

<sub>read-only · network</sub>

Snapshot two URLs and diff them in a single call (e.g. staging vs production). Requires local Playwright. — Convenience for staging-vs-production; manual control is snapshot + a11y_diff. Returns the same diff shape as a11y_diff, for two live URLs.


**Arguments**

- `url_a` *(required)*: First URL (usually staging).

- `url_b` *(required)*: Second URL (usually production).

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to audit behind login — stays local.

#### `a11y_aria_live_snippet`

<sub>read-only</sub>

Returns injectable JavaScript for an aria-live announcement monitor (bookmarklet or page.evaluate): logs every dynamic-region announcement with time, politeness, role and text — what a screen reader would say, visible on screen. — Diagnostics aid to inject in a browser; not an audit by itself. Returns the injectable JavaScript as text (bookmarklet or page.evaluate).


**Arguments**

- `lang` — one of ['es', 'en']: monitor panel language (en default).

## Knowledge & context

#### `a11y_criterion`

<sub>read-only</sub>

Explains a WCAG 2.2 criterion in plain language: what it requires, typical failures, and which toolkit tool automates which part, with the official Understanding link. Give a finding signal id instead (for example kbd_trap) and it resolves to the criterion and its published ACT rules. Knowledge lookup: it fetches and audits nothing. — it explains, the audits detect: a11y_audit_url / a11y_audit_dom. — Knowledge lookup; does not fetch or audit anything — includes the official Understanding WCAG 2.2 link for the criterion. Returns JSON: {criterion, level, understanding, toolkit_signals, requires, typical_failures, how_to_check} — signal mode adds {signal, act_rules [{id, name, status, url}]}; {error, …} for unknown codes.


**Arguments**

- `code`: criterion number, e.g. 1.4.3 (or give signal).

- `signal`: engine signal id from a finding (e.g. img_no_alt, kbd_trap) — resolves criterion + ACT rules with w3.org links.

- `lang` — one of ['es', 'en']: Explanation language (default en).

#### `a11y_html_validate`

<sub>read-only · network</sub>

The W3C's own parser as a toolkit mode: checks a URL or raw HTML against the Nu Html Checker (validator.w3.org/nu) — doctype, encoding, structural validity, plus alt/lang/role issues from the authoritative source, mapped to WCAG criteria where they overlap. PRIVACY: html mode POSTs the document to the W3C service (url mode shares only the URL, like a11y_audit_url); self-hosted vnu instances supported via base_url for sensitive content. Returns JSON: Nu validator messages mapped to WCAG criteria where they overlap.


**Arguments**

- `url`: Page URL to validate (shares the URL with the W3C service).

- `html`: Raw HTML to validate — POSTs the content to validator.w3.org/nu; use url or a self-hosted instance for sensitive pages.

- `base_url`: Base URL of a self-hosted vnu instance (docker ghcr.io/validator/validator) instead of the public W3C service.

- `lang` — one of ['es', 'en']: Output language (en default).

## Interactions

#### `a11y_keyboard`

<sub>read-only · network</sub>

Keyboard-trap detection (2.1.2) with real Tab walking in Chromium: up to 60 tab stops, cycle detection, then the decisive test: does Escape release the cycle? A modal that cycles and releases on Escape is correct and is not reported; a cycle Escape cannot leave is a trap (high). Also activates the first skip link once and reports if the target stays hidden. Returns the full tab stop list. — focus visibility lives in a11y_audit_dom; tooltips and Escape: a11y_hover. — Scope: keyboard traps (2.1.2) + rendered bypass landing; focus visibility is part of a11y_audit_dom. Returns JSON: {tab_stops, trap_detected, escape_releases, findings}. Run on pages with modals, dialogs or embedded apps; a plain content page has nothing to trap.


**Arguments**

- `url` *(required)*: Page URL to Tab-walk (http/https or file://).

- `lang` — one of ['es', 'en']: Output language (default en).

- `max_steps`: max real Tab presses (60 default).

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to Tab-walk behind login.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

#### `a11y_forms`

<sub>mutates state · network · not idempotent</sub>

Form error testing (3.3.1, 3.3.3): fills every validatable field with invalid data, really submits, and judges the post-submit DOM: are errors identified in text and associated with the field (aria-invalid, aria-describedby, role=alert), or does the form swallow them? Native validation counts as identification unless the form has novalidate. Use on test or staging forms you own: invalid data is really submitted. — missing labels also surface in a11y_audit_url / a11y_audit_dom; this one really submits invalid data. Returns JSON: per-field error judgments {field, submitted_value_class, error_identified, announced, suggestion_present} plus an overall 3.3.1/3.3.3 verdict. Use on test/staging forms, or forms you own: invalid data is REALLY submitted. Do not run against production forms that trigger real emails, orders or leads.


**Arguments**

- `url` *(required)*: Page URL with the form(s) to test.

- `lang` — one of ['es', 'en']: Output language (en default).

- `timeout`: Page load timeout seconds (45 default).

- `auth_state`: Path to a Playwright storage_state JSON to test forms behind login.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

#### `a11y_hover`

<sub>read-only · network</sub>

Content on Hover or Focus (1.4.13): finds tooltip/overlay candidates, hovers each, and tests whether Escape dismisses the result — tooltips that do not dismiss are flagged. Requires local Playwright. — Scope: tooltips only; full audit is a11y_audit_dom, keyboard traps are a11y_keyboard. Returns JSON: {candidates, dismissed_on_escape, findings}.


**Arguments**

- `url` *(required)*: Page URL to test.

- `lang` — one of ['es', 'en']: Output language (en default).

- `timeout`: Page load timeout (45 default).

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to audit behind login — stays local.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

#### `a11y_reflow`

<sub>read-only · network</sub>

Reflow at 320px (1.4.10), the check axe and Lighthouse do not automate: loads the page at 1280px, then at 320px, and reports real horizontal scroll and the overflowing elements. Run it once per template, not per page: fixed-width layouts are a property of the template. — one pass per template; the full rendered audit is a11y_audit_dom. — Scope: 320px reflow only (1.4.10); for the full rendered pass use a11y_audit_dom. Returns JSON: {url, viewport, horizontal_scroll, offenders [{selector, width}]}. Run once per template, not per page: fixed-width layouts are a property of the template.


**Arguments**

- `url` *(required)*: Page URL to test at 320px (http/https or file://).

- `lang` — one of ['es', 'en']: Output language (default en).

- `timeout`: Page load timeout in seconds (default 45).

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to test behind login.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

#### `a11y_scroll`

<sub>mutates state · network</sub>

Infinite-scroll audit (2.4.3, 4.1.3, 2.2.2): real scrolling batches in Chromium with a live-region observer. Checks whether the focused element survives each batch (a re-render destroys it), whether new content is announced, and whether the feed ends or offers a load-more alternative. Passive by default (scroll only); interactive=true also clicks the load-more control you name with load_more. — for paginated feeds only; the general page audit is a11y_audit_url / a11y_audit_dom. — For paginated feeds only; general page audit is a11y_audit_url/dom. Returns JSON: {mode, url, score, findings [{criterion, severity, signal, issue, remediation}], summary} — same shape as the audits.


**Arguments**

- `url` *(required)*: Feed URL to audit (best on feeds you own or can authenticate into).

- `lang` — one of ['es', 'en']: Output language (default en).

- `max_batches`: scroll batches (5 default).

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to audit an authenticated feed.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

- `interactive`: passive walk by default (scroll only, NEVER clicks); true enables the load-more click test (a real action on the page).

- `load_more`: with interactive=true: the EXACT visible text of the load-more control (full trimmed-text match, never substring).

#### `a11y_sr_transcript`

<sub>read-only · network</sub>

Screen reader transcript: what a blind user hears on the page. Walks the accessibility tree linearly and returns announcements as a list of strings (roles and names embedded in the text), the linearized reading order, plus the raw accessibility-tree snapshot. Read-only: for structure use the snapshot, for keyboard traps use a11y_keyboard. — read-only companion of a11y_audit_dom; for structure use a11y_snapshot. Returns JSON: {url, total, announcements [{time, politeness, role, text}] — the linearized reading order}.


**Arguments**

- `url` *(required)*: Page URL to transcribe.

- `lang` — one of ['es', 'en']: Output language (en default).

- `timeout`: Page load timeout (45 default).

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to audit behind login — stays local.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

#### `a11y_reduced_motion`

<sub>read-only · network</sub>

Does the site HONOR prefers-reduced-motion? Loads the page normally, counts looping CSS animations (>0.15s infinite), then reloads emulating prefers-reduced-motion: reduce and counts again. If the number does not drop, the site ignores the user's preference (2.2.2; 2.3.3 AAA). Nobody else automates this — axe leaves it as manual review. Also reports focus indicators that live only in a box-shadow: measured, Chromium drops the author shadow to none under forced-colors (2.4.7). Covers CSS animations and video[autoplay]; JS/WebGL/scroll-parallax remain manual. Returns JSON: {mode, normal, reduced, respects, score, findings, limits}.


**Arguments**

- `url` *(required)*: Page URL to test.

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to test behind login — stays local.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

- `lang` — one of ['en', 'es']: output language.

- `timeout`: page load timeout seconds (45 default).

#### `a11y_forced_colors`

<sub>read-only · network</sub>

Does content survive forced-colors: active (Windows High Contrast)? Loads the page normally, flags SVGs with hardcoded colored fills (they fall back to inherited and icons can vanish), then emulates forced-colors and compares. Review-grade heuristic — the definitive check is visual on Windows HCM; this prepares it. Heuristic rev 1: SVG fills only, images queued for the next rev. Returns JSON: {mode, normal, forced, score, findings, limits}.


**Arguments**

- `url` *(required)*: Page URL to test.

- `auth_state`: Path to a Playwright storage_state JSON (exported session) to test behind login — stays local.

- `browser` — one of ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge']: Browser engine (auto = detect the first available).

- `lang` — one of ['en', 'es']: output language.

- `timeout`: page load timeout seconds (45 default).

#### `a11y_vtt_check`

<sub>read-only · network</sub>

WebVTT caption quality (1.2.2), not just presence: downloads and parses the .vtt and judges what viewers get: malformed timing lines, empty cues, overlaps, impossible reading speed and coverage against the media duration. Pass the .vtt URL and, if you have it, the duration. Not a substitute for human review of accuracy or speaker identification. — caption presence surfaces in a11y_audit_url (1.2.2); rendered media checks: a11y_audit_dom.


**Arguments**

- `url` *(required)*: URL of the .vtt caption file.

- `duration`: media duration in seconds — enables the coverage check (1.2.2 completeness).

- `lang` — one of ['en', 'es']: output language.

## Coverage & evidence

#### `a11y_evidence`

<sub>read-only</sub>

Builds the evidence pack for WCAG conformance work: the 55-criterion A/AA matrix from one or more audit reports (statuses: automated-fail, automated-review, not-flagged, not-run, manual-only, agent-verified; never a pass), remaining human review by effort class, artifacts sha256-hashed and an empty signature block. Evidence, never conformance: a qualified human reviews and signs. — feed it every audit report you trust; a11y_generate_vpat and a11y_generate_openacr consume the pack. — The tier-3 handoff object; feed it every audit report you have. Returns the pack JSON (a11y-evidence-pack/3) as text content (the agent writes the file). Run after the audits you trust, and pass verified codes from the manual checklist — agent-verified never erases an automated-fail.


**Arguments**

- `reports` *(required)*: audit report objects (any mode).

- `snapshot`: a11y_snapshot output (optional).

- `scope`: a11y_scope output: human-confirmed exclusions become not-applicable rows with their reason (machine proposals never exclude).

- `reviewer`: {"name":…, "credential":…, "review_date":…} to prefill the signature block.

- `verified`: Criterion codes an agent/human verified against this sample (manual checklist protocol) — they become agent-verified in the matrix; automated-fail stays fail.

- `build`: Build reference sealed into the pack sha — the claim→artifact chain: {"commit":…, "ci_url":…} or {"ref": "git:716d870"}.

- `lang` — one of ['en', 'es']: Pack language: matrix status labels and notes (en default).

#### `a11y_disprove`

<sub>read-only · network</sub>

Re-audits the original live page and returns its current findings, score and coverage. Rendered reports are rechecked under their recorded browser, color scheme and session type. Matching findings are confirmed, disappeared findings are rejected, and ambiguous historical matches are kept for review. A re-audit with incomplete coverage (iframes beyond the budget, a page that never finished loading) verifies nothing: findings stay unreviewed. — Use a11y_evidence to seal the fresh measurement. Returns the fresh audit JSON with score_original and disprover {executed, confirmed, rejected, previous_findings} when re-audited.


**Arguments**

- `url` *(required)*: URL to re-verify against.

- `report`: existing audit report (optional; if absent, audits first).

- `auth_state`: Local Playwright session for the original authenticated capture.

- `lang` — one of ['es', 'en']: Output language (en default).

- `timeout`: Timeout seconds (30 default).

#### `a11y_ledger`

<sub>mutates state · not idempotent</sub>

Coverage ledger (from Cloudflare's security-audit-skill): persistent record of what has been audited, when, and with what result. Actions: record (add audit result), gaps (what has never been checked on a URL), summary (portfolio overview). Accumulates across runs — second audits show resolved findings. record returns the stored entry; gaps returns criteria never checked; summary returns {entries, active_signals, resolved, mean_score}. record after every audit run; gaps before planning the next pass. The ledger file accumulates across runs — give each project its own ledger_path.


**Arguments**

- `action` *(required)* — one of ['record', 'gaps', 'summary']: What to do.

- `url`: URL (for record/gaps).

- `report`: audit report object (for record).

- `ledger_path`: ledger file path (default: a11y-ledger.json).

- `lang` — one of ['en', 'es']: Notes language (en default).

#### `a11y_wcag3_preview`

<sub>read-only</sub>

Regroups WCAG 2.2 audit findings under the outcomes of the WCAG 3 Working Draft. Informative only: WCAG 3 is not a completed standard, no official 2-to-3 mapping exists and no score is produced. Use it to show where today's findings land tomorrow; keep auditing against WCAG 2.2. Criteria with no draft provision are listed apart, never grouped under an unrelated outcome. — run it after any audit report; informative only, keep auditing against WCAG 2.2. Returns JSON: {mode, draft, disclaimer, mapping_note, no_equivalent_note, no_score, conformance_model, outcomes [{outcome, draft_url, findings, severity, signals, criteria_22}], no_equivalent [{criterion_22, criterion_name, findings, severity, signals}], counts, unmapped} — never a score. Run after any audit when the team asks "what about WCAG 3?"; re-baseline on each W3C draft publication (roughly March/September).


**Arguments**

- `report` *(required)*: audit report object with a findings list (from a11y_audit_url, a11y_audit_dom, a11y_disprove, …).

- `lang` — one of ['es', 'en']: Output language (en default).

#### `a11y_scope`

<sub>read-only</sub>

Semi-automatic applicability scoping between audit and conformance claim (Government of Canada CIO wizard pattern). Reads the features the reports saw, proposes structural exclusions (no video: 1.2.x; no form controls: 3.3.x) and you confirm or reject each via answers {criterion: {status, reason}}. Only human-confirmed exclusions become not-applicable downstream (evidence, VPAT, OpenACR); a proposal never excludes. standard=en301549 adds clause numbers and the EN-only families. — feed it the reports from a11y_audit_url / a11y_audit_dom; confirmed exclusions flow into a11y_evidence. — The applicability layer before conformance: run after the audits, confirm the machine proposals via answers, then feed the scope here — a11y_evidence/vpat/openacr turn confirmed exclusions into not-applicable with their reason. Returns JSON: {format: a11y-scope/1, standard, target, criteria [{criterion, level, status, clause?, evidence?, reason?}], counters, en301549_families?, sha256} — statuses in-scope|proposed-excluded|excluded; only human-confirmed exclusions count downstream. Run after the audits, before any conformance artifact: confirm the machine proposals via answers, then pass the scope to a11y_evidence — only human-confirmed exclusions become not-applicable, and each exclusion carries its reason.


**Arguments**

- `reports` *(required)*: audit report objects (any mode; reports carrying the features block power the machine proposals, and absence needs the whole sample to carry it).

- `standard` — one of ['wcag22', 'en301549', 'rgaa']: wcag22 (default), en301549 (clause refs + EN families) or rgaa (French 106-criterion checklist).

- `target` — one of ['web', 'documents', 'software']: ICT target: web=9.x clauses (default), documents=10.x, software=11.x.

- `targets`: combined scope across ICT targets (like GSA ART multi-item); rows carry a clauses dict per target.

- `answers`: human confirmations keyed by criterion code: status in-scope|proposed-excluded|excluded.

- `lang` — one of ['es', 'en']: output language (en default).

#### `a11y_oracle`

<sub>read-only</sub>

Semi-automatic oracle for the three approved ACT rules that need judging content (qt1vmo image name descriptive, c4a8a4 title descriptive, 0va7u6 images contain no text). The audit returns them as questions; feed answers [{question_id, answer yes|no, observation}] and get a sealed a11y-oracle/1 record. A result is passed or failed ONLY when the answer cites a report question_id and carries its own observation; an answer with an expected key is rejected; anything else is cantTell. Evidence, never conformance: the record never decides alone, never enters the score. Verify with a11yoracle.verify_record. — the questions come from the static audit (a11y_audit_url / audit --file). — Run after a static audit that came back with questions; answer only what you actually looked at (the image, the page). The record is sealed evidence of who answered and what they saw: verify it with a11yoracle.verify_record, feed it to scripts/act_report.py --answers, and never read it as a score or a conformance claim. Returns JSON: {format: a11y-oracle/1, mode: semiAuto, answered_by, subject, questions, questions_truncated? (omitted image questions), answers, results [{question_id, rule, criterion, signal, selector, result passed|failed|cantTell, reason, answer, observation, mode, answered_by, question}], summary {passed, failed, cantTell}, rejected_answers, unmatched_answers, note, sha256}. A result is passed or failed only for an answer that cites a question_id of the report and brings its own observation; an answer carrying an expected key is rejected, and an unanswered question stays cantTell. Say agent in answered_by when an agent with vision looked at the content: the W3C has not said whether it accepts such answers.


**Arguments**

- `report` *(required)*: audit report object carrying a questions list (from a11y_audit_url on HTML: the static pass asks, the rendered pass does not).

- `answers`: one entry per question: {question_id (from the report), answer: yes|no, observation: what you saw that justifies it}; an answer carrying an expected key is rejected.

- `answered_by`: who looked at the content and answered: human (default), agent (an agent with vision must say so) or a name.

- `lang` — one of ['en', 'es']: output language.

## Routing

#### `a11y_route`

<sub>read-only · network</sub>

Start here when unsure which tool solves the task: state the goal in plain language and get the ordered tool sequence with why each step (deterministic index over the catalog, honest fallback). With url or html it adds sequential diagnosis: the page's cheap vitals order the next exams by expected yield; severity only breaks ties. The ordered plan never replaces the full catalog. — deterministic index, not an LLM guess; when nothing matches it says where everyone begins. Returns JSON: {route, steps [{step, tool, why}], alternates, prompts, cli, note} — the ordered tool sequence for the goal. Diagnosis mode (url/html passed): {mode: diagnose, vitals {score, summary, signals}, symptoms [{symptom, evidence}], steps [...], guarantee} — evidence orders the exams, severity breaks ties.


**Arguments**

- `goal`: the task in plain language (es or en).

- `url`: optional diagnosis mode: page URL — its cheap signals (static pass) order the next exams by expected yield.

- `html`: optional diagnosis mode: inline HTML instead of a URL.

- `lang` — one of ['es', 'en']: Output language (en default).
