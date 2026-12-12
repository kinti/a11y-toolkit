# Changelog

## main — pendiente

(nada pendiente)

## 5.63.0 — 2026-12-12

- Keyboard audits now check for delayed focus returns and test a suspected
  cycle with Shift+Tab, Escape and both directions after Escape (ACT
  proposal a1b64e). A confirmed cycle still costs 12 points. Reverse exits
  can clear a previous finding and delayed redirects can expose new ones.
  Unresolved walks, including empty traces with visible tab stops,
  are marked in `act_skipped`. The probe does not activate
  arbitrary controls or test arrow-key exits.

- Static audits now ask whether a named heading describes the first
  meaningful content that follows it (ACT proposal b49b2e, WCAG 2.4.6).
  The 12 new examples include ten content reviews and two inapplicable
  cases. These content judgments add no automatic failures. The question itself
  has no score impact. The first 50 heading questions are returned and
  omitted headings prevent a complete assisted pass.
- Repeated top-level siblings in HTML fragments now have distinct paths.
  Stored selectors and question IDs for later siblings may change. Hidden
  descendant text no longer names a heading, which can expose an empty
  heading and affect the score.

- ACT reports now separate automatic detections, assisted detections,
  outstanding content judgments and other missed failures. The pinned
  precision gate also checks the assisted evidence separately. Two new
  visual reviews cover a photograph in SVG and an image in an HTML object
  under 0va7u6. They leave automatic outcomes and scores unchanged.

- Rendered audits now report missing accessible names on native and ARIA
  fields as `field_name_missing` (4.1.2, high, ACT e086e5). This replaces
  the rendered `field_label` finding without a second score deduction.
  Static label checks (3.3.2) remain separate. Update rendered baselines.
- Orientation-dependent root CSS now triggers `orientation_rotation`
  (1.3.4, medium, ACT b33eff) when the browser confirms a repeatable net
  quarter-turn. Static `orientation_lock` remains a review. The probe
  cannot determine whether a particular orientation is essential.

## 5.62.0 — 2026-12-12

- Four proposed W3C ACT rules now run against the rendered document.
  They cover required role context (`ff89c9`), owned roles (`bc4a75`),
  prohibited global properties (`kb1m8s`) and headers without assigned
  cells (`d0f69e`). The 64 added cases include 22 expected failures.
  Complex table layouts and ambiguous relationships can require review.
  A prohibited global property is a low-severity prompt to inspect its
  impact. An ACT failure alone cannot establish WCAG nonconformance.
- The previous ACT report confused passing and inapplicable outcomes in
  174 cases. Rule-specific HTML and browser checks resolve 172 of those
  outcomes. The other two now ask for image review (SVG `image` and HTML
  `object`). They remain unanswered. The automatic report matches 733
  of 758 outcomes exactly. The gate rejects incomplete, duplicated or
  assisted results and checks exact outcomes for deterministic targets.
  [Measurement and reproduction](docs/PRECISION.md#16-act-target-selection-and-structural-rules)

- The 5.61.0 stability review reproduced false resolutions when a selector
  stopped at 8,000 candidates or a nested report skipped an iframe.
  Budgets, the ledger, SARIF and rechecks now reject incomplete measurements
  at either level. Evidence packs mark them partial. Findings remain
  available. A cap on examples alone still allows comparison.
- Directory redirects and two distinct pages at `/shop` and `/shop/`
  exposed a URL identity error. Link and sitemap discovery preserve the
  path, deduplicate measured destinations and record malformed entries
  without abandoning valid siblings. A nonempty sitemap stays authoritative
  after its last entry. No equivalence is inferred from a trailing slash.
- A failed browser launch or missing storage state could break subsequent
  calls on the same thread. Release acquired resources on setup failure in
  both pool modes. The failed request still returns an error.
- The loss of Tab stop 16 in an open shadow root exposed an early stop.
  Snapshot inventory includes open roots. Keyboard walks track node identity
  and report ambiguous or exhausted walks. Diff, engine comparisons and
  focus-pinned budgets cannot certify equality from a partial walk. Closed
  shadow roots remain outside the inventory.
- A seventh clipped button, a child frame, a striped background and a
  visible solid swatch exposed gaps in the mask check. Compare focused
  pixels against their background with and without clipping, up to eight
  controls per document. Mark unstable and skipped probes partial. Complete
  loss remains high. Partial loss is now a low review hint and does not
  establish a 2.4.11 failure. Scores can change.
- Two buttons without IDs could exchange forced-color results when
  reordered. Compare the same nodes in both modes and check for alternate
  focus styles. The localized medium warning concerns a disappearing
  focus shadow. Keyboard review in Windows High Contrast remains necessary.
- A removed live role, hidden text and empty notifications could satisfy
  scripted announcement checks. Trace events expose `eligible`, and
  changed or missing expectations invalidate a comparison. These checks
  measure browser evidence only. They cannot confirm speech.
- A 4,301-digit refresh delay could break CLI JSON output. Static and
  rendered checks bound conversion and preserve the 20-hour boundary.
  The rendered viewport check also tolerates malformed numeric values.

## 5.61.0 — 2026-12-12

- A focusable control that paints nothing where it sits is now reported
  (2.4.11, external review 2026-12-11 third part): when a CSS mask or
  clip-path on an ancestor covers a focusable element, the rendered pass
  measures the component's pixels — one uniform color is complete occlusion
  (high), a faded edge band is partial (medium). A mask that does not reach
  the control stays silent (negative control pinned).
- A focus indicator that lives only in a `box-shadow` disappears under
  forced-colors: measured — Chromium leaves the author shadow at `none`
  under emulation. `a11y_forced_colors` now reports it (medium, 2.4.7); an
  outline-based indicator stays clean.
- Containers declaring `reading-flow` get a review finding (1.3.2): the
  visual reading order deliberately separates from the DOM order and the
  keyboard walk must be checked against what sighted users follow. Plain
  grids without the property stay silent.

- Pinned synchronization with the W3C ARIA sources (the ACT-corpus pattern
  applied to the specs): `corpus/aria/` freezes the official `roleInfo.js`
  (100 roles, hierarchy and required/disallowed properties) and the
  `html-aria` implicit-semantics tables at exact commits, with a MANIFEST;
  `scripts/aria_sync.py --update` moves the pin on purpose and
  `tests/test_aria_sync.py` checks parity against the engine's
  hand-transcribed tables (roles, exact abstract set, required attributes,
  implicit roles) with every intentional divergence documented. A weekly
  workflow fails when upstream moves, so spec changes arrive as a red with
  a diff instead of silent drift. Measured at the pin: the engine matches
  the specs except two ARIA 1.3 draft roles it deliberately accepts and
  three attributes it deliberately requires.

## 5.60.0 — 2026-12-12

- `a11y_trace` expectation verdicts match by node identity, not selector
  text (external review 2026-12-11): two equivalent CSS selectors pointing
  at the same live region both pass, and a mutation inside a region that is
  hidden, inert or `aria-live="off"` can never satisfy an announcement
  expectation (it failed as `announced` before). A region still
  `aria-busy` at the end of the step is inconclusive: browsers and
  assistive tech differ on when the update is delivered. Each step event
  now carries its eligibility (`_region` when a screen reader had it
  available, `_why` with the reason it did not), and new failure reasons
  are translated in both languages.
- `document.ariaNotify()` is recorded as a document-level announcement
  (the hook covers `Element.prototype` and `Document.prototype`; an
  ariaNotify on any element registers that node, so the script selector
  resolves to it).
- `a11y_snapshot` walks focus DEEP: stops inside open shadow roots are
  signed `host→inner` instead of collapsing to the host, and the wrap
  detection stamps the deep element. A repeated container identity is no
  longer accepted as wrap proof: CSS-generated controls (a carousel's
  `::scroll-button` stops all report the origin element) make the walk
  continue to the cap and the snapshot declares
  `focus_coverage: identity-incomplete`; `a11y_diff` then marks the
  comparison `focus_inconclusive` instead of asserting that two equal
  sequences are the same page.

- The precision gate now names the signals behind every failed outcome
  (the assertion carries its `info`), pins its runner to ubuntu-24.04 with
  playwright 1.59.0 (the build behind the published ACT report and the case
  lock; ubuntu-latest moved to 26.04 where 1.59 installs no browsers), and
  documents two layout-fragile fixtures whose applicability depends on OS
  font metrics and sub-pixel rasterization: on ubuntu x86 the scroll case's
  text overflows (the rule applies and fails there) while macOS measures it
  inapplicable, and a sub-pixel image edge trips the pixel-sampled contrast.
  Only those two documented pairs skip the CI false-positive check, printed
  every run; 692 of 694 pairs stay enforced and the case lock is unchanged.
- CodeQL hardening: the axe-fixture harness server can only read files
  inside the served clone (path containment); the ACT clone server strips
  CR/LF from its Content-Type header; the scorecard action is pinned by
  commit SHA; two findings that do not apply to this codebase (the autofix
  mask keeps segments verbatim, an overlay test asserts on evidence text)
  carry inline suppressions with the reason; vendored benchmark fixtures
  under bench/ are excluded from CodeQL with the reason in the config.

## 5.59.0 — 2026-12-11

- An audit that could not measure everything no longer reads as a pass
  (external review 2026-12-11): a rendered audit that skips same-origin
  iframes beyond the frame budget (or whose frames do not answer) keeps its
  findings but records the gap in `page_errors`, so before/after budgets,
  the ledger, SARIF, evidence packs and `a11y_disprove` treat it as «not a
  complete measurement» instead of a clean capture. The note states how
  many iframes of how many were not measured, in both languages.
- `a11y_disprove` never rejects findings from a re-audit with incomplete
  coverage: what the re-audit did not look at stays unverified, which is
  the honest result (before, a finding inside a skipped iframe came back
  «rejected»).
- The site crawler resolves relative links against the final URL with its
  directory slash intact: from `/docs/`, `href="intro"` now audits
  `/docs/intro`, not `/intro`. Page deduplication goes through page
  identity, which now ignores the trailing slash, so a redirect to the
  canonical form does not audit the same page twice.
- `a11y_scope` only proposes structural exclusions when every report in the
  sample carries the features block: a mixed sample (an older report
  without it) keeps the criteria in scope with an explicit note, and the
  scope declares `features_coverage` (how many reports spoke and how many
  stayed silent). Presence evidence (a finding, a features count) still
  applies to the whole sample.
- The precision gate matches report assertions by ACT rule id (the case
  title joins several signals, which left 98 pairs of 4 rules unprotected)
  and runs the scroll-region rule (`0ssw9k`) in WebKit, the configuration
  its published measurement uses; CI installs WebKit and the case lock
  covers those 2 detections. Running the gate locally now needs
  `playwright install chromium webkit`.

## 5.58.1 — 2026-12-11

- Label in name applies to links and form controls with a visible text label
  (ACT `2ee8b8`). Roles that only require a name, such as tooltip, tab or
  progressbar, no longer enter that comparison when they carry an aria-label
  beside visible text, which the precision gate reported as a false positive
  on the rule's inapplicable tooltip fixture.

## 5.58.0 — 2026-12-11

- Static and rendered audits detect the conditions exposed by the published
  axe-core 4.14.1 rule fixtures: 334 of 748 expected failures now reported
  on the same element (227 before), 231 by the rule's criterion (124
  before). New signals: naming a role that forbids a name (plus a review
  twin when the element has text) and broken ARIA relationships. Role
  fallback tokens and abstract roles, ARIA value tables and ranges,
  unnamed button inputs, labels that wrap a button, dead `for` attributes,
  invalid `lang` where text is read, roles that require a name (progressbar,
  meter, tab, tooltip, slider, menuitemcheckbox, menuitemradio, option) and
  exposed decorative iframes are checked. Findings that only carried a value
  or a role name now locate their elements, and a contrast finding locates
  every failing element. Accessible names match Chromium where a
  `labelledby` reference points at a control without its own name, and
  `<option label>` names the option. A whitespace-only `role` attribute no
  longer aborts the static audit. Contrast composition (text-stroke,
  display-p3 shadows) and required-children, conditional-attr and list
  structure rules stay out of this round. [Measurement](docs/PRECISION.md#12-detection-against-the-axe-core-rule-fixtures-11-december-2026)

## 5.57.1 — 2026-12-11

- In VS Code, Audit what changed now handles the CLI's exit code 2 as a blocked
  audit and shows the per-file findings in Problems. A failed launch or capture
  shows the error from the CLI. This stays within the changed HTML audit.
- Static URL audits identify Python TLS certificate verification errors and
  explain how to choose an interpreter with the appropriate trust store in
  English and Spanish. Certificate validation stays enabled.
- Publish the Achander website (`https://achander.com`) as the website of the
  current MCP Registry entry, with the existing server identifier.
- The public website leaves the engine repository. The Astro site and its
  content now live outside this repo and the engine is Python-only again,
  with no Node dependencies and no website build. Nothing changes in the
  CLI, the MCP server, the checks or the test suites.

## 5.57.0 — 2026-12-10

- Introduce Achander as the name of the web accessibility engine and move
  its source to `kinti/achander`. The new `achander` command uses the same
  CLI as `a11ytoolkit` and the existing npm launcher. Package names, the
  MCP server identifier, tool names, scoring and report formats retain
  their existing contracts. Refresh the terminal banner, demos and install
  examples together. The migration guide documents the public names and
  the checks that verify a release.

## 5.56.0 — 2026-12-09

- Refresh the pinned ACT report with the original fixture assets. The
  keyboard test for scroll regions (`0ssw9k`) uses WebKit, where the failing
  examples lack native focus. Chromium verifies visible focus (`oj04fd`)
  and the other rendered rules. Across 694 fixtures, the automatic run
  completes 34 of 37 approved rules. With 23 verified oracle records for
  `0va7u6`, `c4a8a4` and `qt1vmo`, the assisted run completes 37 of 37 and
  detects all 224 expected failures. The README badge identifies the
  assisted run on this corpus.
- Rendered audits include a `computed_roles` diagnostic based on the original
  WPT HTML-AAM and Core-AAM role fixtures. It covers native form controls,
  contextual landmarks and lists, tables, decorative images, and fallback
  from explicit roles. The WPT runner executes upstream role assertions and
  reports toolkit and Chromium AX results by subtest. The diagnostic samples
  up to 200 specific roles and leaves scoring to the audit findings.

## 5.55.0 — 2026-12-08

- Accessible-name computation (2.4.6/4.1.2/1.1.1 evidence) measured per element
  against the original WPT AccName corpus: the engine's own name resolver is
  now called on the exact target of every `data-expectedlabel` expectation,
  which separates a correct empty name, a calculation gap and a report
  omission. The measured set moved from 411 to 469 of the 490
  Chromium-confirmed expectations; the 12 remaining are CSS `counter()`
  content, deferred by impact. Fixed by WPT pattern: containers named by
  `fieldset>legend`, `table>caption` and SVG `title` (including on child
  shapes); `aria-owns` concatenates to content and excludes relocated
  content from the original parent while ignoring hidden owners or fully
  hidden targets; a labelledby reference to a form control contributes that
  control's accessible name (label element or aria-label over the value);
  nested elements with author names contribute their own name in
  name-from-content, with slot text taking precedence over the slot's
  aria-label; already-referenced nodes are not repeated within one
  computation; `visibility:hidden` hides the node, not the subtree (visible
  children still contribute); an `alt` attribute present but empty closes an
  image's name chain (no fallthrough to title); literal CSS generated text
  joins without invented spaces and the `content: " x " / " alt "` alternative
  text syntax resolves with attr() substituted; `display:contents` and other
  box-less rendered elements enter the name diagnostic and unnamed-control
  findings (geometry-only checks still measure real boxes). Regression tests
  per pattern plus a realistic component in tests/test_accname_wpt.py.
- The precision gate now also blocks losing a confirmed detection: the pairs
  it detects as failures today are case-locked in
  tests/act_failures_locked.json (177 pairs, corpus pin 1255390) and the gate
  fails if any locked pair stops being detected. Regenerate on purpose after
  a coverage improvement with scripts/act_lock_update.py.

## 5.54.0 — 2026-12-08

- Report scroll regions that rely on browser-provided focus as a low-severity
  keyboard compatibility review (2.1.1), based on the cross-browser behavior
  of ACT rule `0ssw9k`. Keep the failure when the audited browser gives the
  region no focus and there is no sequential focus stop inside it. Check the
  browser's fallback for invalid tabindex values, and recognize controls
  assigned to slots in open shadow trees. This audit probes the current
  browser and leaves keyboard behavior in other browsers for review.
- Pause pre-existing infinite animations while taking focus evidence
  screenshots (2.4.7). Resume them when the probe ends. Animations that
  start in response to focus remain part of the evidence.

## 5.53.0 — 2026-12-08

- Check label in name (2.5.3) on the rendered controls with author-supplied
  names, and count static candidates across the full HTML input instead of
  stopping at 30. Include literal CSS pseudo-element text and image alternatives
  when computing names from content.
- Preserve frame totals independently of example limits. Report frame coverage
  and propagate candidate truncation from frames. Count scrollable regions
  beyond the example limit and test native focus when no tabindex is supplied.
- Require a solid cover across the focused box for the automated 2.4.11
  finding, including covers that ignore pointer events. Measure pointer widgets
  from the same selector used to qualify them and use line geometry for the
  2.5.8 inline exception. Accept consecutive terms in description lists and
  require a chart indicator before requesting a data equivalent.
- Add a paired benchmark with default and WCAG 2.2 A/AA axe profiles and
  uniquely resolved node samples on an unchanged DOM. A paired run rejects
  changed page states and the paired gate rejects declared partial coverage.

## 5.52.0 — 2026-12-08

- **The five rendered false positives on the ACT suite are gone, measured
  on the same 96 cases.** Focus obscured (2.4.11) requires full coverage
  of the visible area AND a cover that actually paints (opacity and
  background alpha along the elementFromPoint hit chain): a 60 percent
  cover and a transparent layer no longer produce a wrong AA failure;
  the fully opaque cover still does, and the tall fixed header without
  proven occlusion stays focus_obscured_review (low). Target size (2.5.8)
  counts pointer-operable interactives with tabindex="-1" as targets
  (links, buttons, widget roles work with a mouse) and drops the
  same-destination exemption: two adjacent links to the same href are two
  targets. Accessible names: an image inside a link resolves its own name
  (aria-labelledby, aria-label, alt, title, in that order) instead of only
  alt, and a placeholder is the last-resort name for text inputs, matching
  the Chromium tree (3.3.2 placeholder-only stays flagged by the static
  pass). aria-hidden is flagged only when focusing the candidate keeps
  focus on it: a focus sentinel redirecting to a dialog is not exposure.
  Measured with the external reviewer's harness on the pinned ACT corpus
  (six rules, 96 approved cases, paired runs with identical DOM state,
  axe-core 4.14.1 as reference): failures auto-confirmed 45 of 45 (axe:
  41 of 45 with 4 sent to review), false positives 0 of 51 conforming
  (5.51.0 had 5; axe: 0). Both engines still missed the same two
  20x20 tabindex=-1 targets; now neither does ours. The five probes are
  regression tests in tests/test_precision_axe.py case 8 and the whole
  comparison is documented in docs/PRECISION.md section 8. Honest
  baseline, unchanged: axe-core carries far more rules for a CI gate;
  this engine detects the known failures of these rules automatically
  and adds reflow and contrast-over-images checks.

## 5.51.0 — 2026-12-08

- **Precision pass against the axe-core comparison, without copying axe.**
  The rendered candidate budget rises from 600 to 8,000 or 2 seconds and
  every rule input now declares `coverage` (`found`, `examined`, `budget`,
  `truncated`); the report adds `coverage_truncated`. Example caps no longer
  become totals: each capped signal carries a real total (`contrastTotal`,
  `unnamedTotal`, `imgsTotal`, `targetsTotal`, and siblings), and contrast
  counts elements instead of foreground/background groups. Target size 2.5.8
  now applies only to sequential tab stops, exempts a target only when its
  block has nonwidget text on the same line, and measures the WCAG 24 px
  circle from the target centre to the neighbour border (same destination
  ignored). `aria_hidden_focusable` uses real sequential focus (disabled,
  inert, closed details, hidden boxes and modal scope), and 2.4.11 requires
  observed occlusion through `elementFromPoint`; a tall fixed header alone is
  a low `focus_obscured_review`. `dl_structure` (1.3.1) validates description
  lists in the static and rendered passes. Wikipedia Madrid: unnamed links
  4 → 136 rendered (axe 140), links distinguished only by color 1 → 11 (axe 10), definition
  lists 0 → 4 (axe 4), target size 4 matching elements → 32 (axe 31); the
  Gutenberg focus false positive is gone. Full method, limits and regression
  tests: `docs/PRECISION.md`.
- Fix the rendered accessible-name regression in implicit labels. The
  field being named no longer contributes its own value. Values from
  separate embedded controls still contribute when their subtree or the
  control itself is referenced as a label. The capped `computed_names`
  diagnostic includes named native fields and headings and identifies
  repeated siblings, open shadow roots and sampled frames separately.
  Accessible-name computation still covers a subset of AccName.
- Calibrate against original WPT fixtures served from the corpus root.
  The comparison matches each fixture's elements to Chromium's
  accessibility tree and reports uncovered cases separately. This
  supersedes the cross-file comparison used for the 5.50.0 figures. In
  the sampled AccName fixtures from WPT `7291071`, Chromium matched 490
  expectations. The engine matched 389, disagreed on 72 and returned no
  diagnostic name for 29.
- The table review applies to visible tables with multiple header levels
  and missing explicit associations. Simple row-and-column edge headers
  and hidden tables are exempt. The pattern is covered by WCAG 1.3.1.
- The line-clamp review catches even one clipped line (WCAG 1.4.10).
  It exempts visible, keyboard-reachable disclosure controls associated
  through `aria-controls`. Reviewers can verify other ways to read the
  full text. The check measures the initial layout and treats the
  associated control as a clue to disclosure behavior.
- Trace streaming bursts by the live region's actual identity within its
  document. Multiple regions with the same selector and updates to
  unfocused `aria-live="off"` regions no longer create false
  `announcement_storm` records. The datum reflects observed DOM updates
  eligible for announcement. Speech output remains a manual check.

## 5.50.0 — 2026-12-07

> Calibration correction: the WPT script reused IDs across fixture files.
> The accuracy and coverage figures in this entry are superseded by the
> per-fixture comparison documented above. The diagnostic covered a subset
> of visible elements.

- **Accessible names now cover every visible element, and the biggest
  measured accname gap is closed.** The rendered computed-names diagnostic
  runs in two passes: controls and role-bearing elements first (unchanged
  behavior and priority), then every other visible element until the cap —
  the WPT accname corpus expects names on plain elements (headings, divs,
  labels), and phase 2b showed the engine had nothing to compare for most
  of them. The name computation itself now follows accname step 2F for
  EMBEDDED CONTROLS: a labelled subtree containing an input or a select
  contributes its value (the selected option's text for selects, the value
  for text-like inputs; password/hidden/file/button-ish types excluded) —
  innerText never carries control values, so the painted-text shortcut is
  skipped for subtrees containing a control. Measured against the W3C accname
  corpus (data-expectedlabel fixtures, pairs where Chromium agrees with the
  spec): the engine now matches 100 of 344 decidible pairs (29%), up from
  54 of 265 (20%) at the phase-2b baseline, and out-of-coverage collapses
  from 87 to 8 — the remaining gap is the accname long tail (tooltips,
  display:contents, host-language edge cases). Three more checks:
  line-clamp that cuts REAL content — text overflowing and hidden with no
  way out (1.4.10, low review; only when scrollHeight clearly exceeds the
  clamp box) — is the 100%-zoom sibling of text_clipped_zoom (interop
  #243); a multi-dimensional table (headers in 2+ rows) with no
  scope/headers anywhere is flagged as review (1.3.1, low: readers cannot
  resolve row-column crossings; any single association exempts); and the
  trace records an announcement_storm datum when one live region emits 8+
  announcements across the journey — the streaming-chat pattern that turns
  4.1.3 into unusable noise. TetraLogical 16/16 unchanged.

## 5.49.0 — 2026-12-07

- **Six more checks from the same mining wave, now on the rendered and
  pattern layers.** Unnamed dialogs are a real failure (4.1.2, high): unlike
  live regions, dialogs REQUIRE an accessible name (aria-label,
  aria-labelledby or title; they are not named from their content) — both
  the static and the rendered pass flag visible role=dialog/alertdialog and
  open native dialogs without one. A caret color below 3:1 against the
  field's effective background is measured in the rendered pass (1.4.11,
  that criterion's first automated signal — coverage moves to 50 of 55
  A/AA, 91%; transparent carets keep their own 2.4.7 finding). CSS-generated
  content without an alternative (1.1.1, low): url() without the / "alt"
  syntax, or a letter-less symbol without / "", on an element with no text
  of its own. Words split into one-character spans are flagged in the
  rendered pass (1.3.1, low; runs of 4+, aria-hidden letters exempt).
  Carousels get measured, not guessed (2.2.2, patterns layer): a two-second
  mutation window detects auto-advance; if no pause-vocabulary control
  exists it is a finding, and if one exists it is CLICKED and a second
  window verifies the movement actually stops (a pause button that does
  not pause is its own finding). The trace records a
  duplicate_announcements datum when ariaNotify and a live region announce
  the same text in the same step (the user hears it twice). TetraLogical
  16/16 unchanged; the landing demo page still audits clean.

## 5.48.0 — 2026-12-07

- **Nineteen new signals across the static, rendered and journey layers**
  (coverage of A/AA criteria moves to 49 of 55: audio without transcript
  lifts 1.2.1 out of the manual-only set). Static: paste blocked on
  credential fields (3.3.8 — password managers paste, typing from memory
  is exactly the cognitive test the criterion forbids), literal junk alt
  text like `null`/`undefined`/`none` (1.1.1 — template artifacts that pass
  every presence check), `popovertarget` on elements that are not
  button/input, where declarative invocation does not exist (4.1.2),
  popovers without an explicit role (4.1.2 — exposed as generic when they
  open), an invoker command on a submit/reset button, which WHATWG HTML
  forbids for form owners (4.1.2 — the command is a silent no-op),
  accessible names made only of icon-font private-use glyphs (4.1.2 —
  non-empty but meaningless in every reader), `aria-hidden="true"` on
  html/body (1.3.1 — the whole document leaves the tree), audio players
  with no track or associated description (1.2.1, honest low: the
  transcript may live on another page), hidden live regions (4.1.3 —
  hidden regions announce in no measured reader) and View Transitions
  with no reduced-motion override (2.3.3, AAA — the API ignores
  `prefers-reduced-motion` by design). Rendered: transparent caret color
  on inputs (2.4.7), tables whose semantics CSS strips away — display
  block on the table or half its cells, the stacked-table responsive
  pattern (1.3.1, an explicit role re-declaring the semantics exempts),
  nameless options in a customizable select (4.1.2), invisible Tab stops
  measured at the moment of focus on the real keyboard walk (2.4.3 —
  correct skip links reveal themselves on focus, so they are not hit),
  and the dialog pattern now checks that Escape returns focus to its
  identifiable launcher (2.4.3, APG contract; only judged when the
  launcher is declaratively identifiable). Journeys: volatile error
  messages that vanish when the field loses focus (3.3.1, forms layer),
  silent SPA route changes (4.1.3, trace data — URL changed, nothing
  announced, focus untouched), the same field filled twice across a
  submission (3.3.7, trace data — redundancy candidates for human
  confirmation), and the trace announcement collector now records
  `ariaNotify()` calls (the platform announcement API bypasses live
  regions entirely; without the hook a journey is blind to that channel).
  Also: WAI-ARIA 1.3 role vocabulary (`sectionheader`/`sectionfooter` no
  longer unknown) and multi-id `aria-details` reference validation.
  Findings and scores change only on pages exhibiting these conditions.
  Does NOT do: full accname computation (embedded control values,
  tooltips — measured roadmap item), CSS carousel scroll-marker naming
  (spec and interop still moving), drag-alternative judgment (2.5.7
  stays with the human oracle).

## 5.47.0 — 2026-12-07

- **Rendered pass: name computation extended to all elements with an
  explicit role** (the accname spec computes names for role-bearing
  elements, not only controls). The computed-names diagnostic now covers
  them, and the engine's own name computation follows aria-owns into owned
  elements. The unnamed flagging stays control-only: an empty
  role=alert/status div is the standard live-region pattern, and flagging
  it would be a false-positive machine (measured against the interop
  accname fixtures). Phase 2b of the WPT calibration measured the engine's
  name TEXT against the spec expectations on the 265 decidible pairs:
  54 agree (20%) — the accname implementation is control-centric, and full
  accname (embedded control values, tooltips, aria-owns exclusions) is the
  biggest precision roadmap item. Presence-level agreement stays at 96%.
## 5.46.0 — 2026-12-07

- **Rendered report: computed_names, the accessible name the engine
  computed per control** (target + name, up to 200; merged across iframes).
  Diagnostic, not a finding: it lets anyone check what the engine read as
  the name of each button or link, and it is what made the WPT accname
  calibration measurable at text level. It also exposed the next roadmap
  item: the engine only computes names for controls (a, button, summary,
  link, button roles) — a role-bearing div without a name is invisible to
  it today. Extending name computation to all role-bearing elements is the
  next precision step, same direction the WPT interop is pushing.
## 5.45.0 — 2026-12-07

- **Phase 2 of the WPT calibration: Chromium against the spec, element by
  element.** New scripts/wpt_fase2.py loads every fixture with expectations
  (accname + roles) and compares the browser's native computed name and role
  with the expectation, per element: Chromium agrees with the accname spec on
  90% of the 454 name expectations and 87% of 175 role expectations; most
  role disagreements are proposal areas Chromium has not implemented
  (fallback roles, sectionheader/sectionfooter). The cases where Chromium
  fails are 'engines differ' territory, not calibration material. Phase 1
  (name presence: 96%/97% for the engine) stays as the solid baseline;
  text-level measurement of the engine itself is phase 2b.
## 5.44.0 — 2026-12-06

- **Rendered pass: names cross the shadow DOM and follow aria-owns**
  (interop-accessibility: the accname suite's shadow and aria-owns cases;
  our earlier run flagged six of them as nameless). The name-from-content
  walk now traverses shadow roots, `<slot>` assigned nodes (or the slot's
  default content) and `aria-owns` owned elements. Measured against the
  WPT accname shadow fixtures: six false positives gone; the one case that
  still needs work is an aria-label that lives INSIDE the shadow tree
  (needs accname recursion, phase 2). The `innerText` fast path is
  unchanged for pages without shadow.
## 5.43.0 — 2026-12-06

- **Rendered pass: CSS-generated text names a control** (interop-accessibility
  #250: all four engines expose ::before/::after text in the accessible
  name). A button labelled only by generated content was reported nameless
  (4.1.2) and, if tiny, as a small target: measured false positives. The
  name computation now reads resolved ::before/::after text; url() and
  counters are not invented. The static pass still cannot see generated
  content and its message says so.
- **The ACT corpus pin follows the W3C** (shipped in 5.42.0 and this docs
  commit): the rules repository moved since 4ce3d61 (the corpus watch in the
  precision gate caught it), so the implementation report, the mapping and
  the summary are regenerated against the new commit 1255390 with engine
  5.42.0: 33 of the 37 approved rules complete, 3 partial (the oracle
  rules), none inconsistent, 212 of 224 expected failures, zero flagged
  conforming cases. Badge, README rows in both languages, the llms.txt ACT
  line and the workflow pin follow. Historical documents keep their original
  pins: they describe the measurements of their date.

## 5.42.0 — 2026-12-06

- **Precision gate over the official W3C ACT cases** (the next step promised
  in issue #486): tests/test_precision_gate.py runs every mapped rule's
  official cases against a local clone of the rules mirror (GitHub, never
  w3.org) and FAILS on any flagged conforming case. A new workflow runs it on
  every change to main and weekly with Chromium for the rendered rules, and
  also watches the corpus: if testcases.json moves from the commit pinned in
  the implementation report, the job fails with the regeneration
  instructions. Today it measures zero false positives; the W3C corpus has
  moved since our pinned commit and one approved rule would drop from
  complete against their current main, so the pin and the issue text are a
  decision to make, not something to do silently.
- **The README states the no-AI fact** in both languages: no language model
  decides any result. Verifiable from the codebase; it answers the question
  the ACT group now asks every implementation.

## 5.41.0 — 2026-12-06

- **The MCP weighs less.** Tool descriptions were rewritten to one honest
  sentence plus sibling routing (the 20 longest dropped from 21.6 KB to
  16.3 KB; the description catalog every MCP client loads is now 24 KB
  instead of 29.5 KB). In audit reports the repeated `not_measured` reason
  and the oracle `questions` text were compressed to one line each: the
  same 9-finding test page reports 8.1 KB instead of 9.3 KB, and a page
  with many image questions saves about 200 characters per question.
  Nothing was cut from findings: issue, remediation, examples and paths
  stay as they were. Same signals, same score, same tools (38).
## 5.40.0 — 2026-12-03

- **CLI terminal signature.** Interactive `a11ytoolkit` commands print a
  large green ASCII wordmark with the `a11y-toolkit by a11y.es` signature
  on stderr. Narrow terminals show the signature on one line. Set
  `NO_COLOR=1` for plain text. All three terminal GIFs open with the same
  green wordmark.

- **Six README visuals in both languages.** Show the existing save-gate GIF,
  the newsletter beside its Chromium tree, the annotated form, badges from
  three audits, the real `a11y_sr_transcript` output and measured text
  contrast over a sample photo. The visual examples cover fixture results
  and automated screening.

## 5.39.1 — 2026-12-03

- **README: the two demo GIFs render expanded** instead of behind a
  click-to-expand block; their caption lines stay. The only remaining
  collapsed blocks are the tool catalogs. What it does NOT do: no new
  media yet, no engine change.

- **README copy pass, both languages.** The rendered-checks paragraph states
  capabilities, not history ("is not reported", "no se acusa", dropping
  "no longer"/"ya no"); the score paragraph says it reflects rather than
  ranks what the checks saw; the `a11y_disprove` sentence is split in two;
  the npm OIDC paragraph is gone and its release-workflow link now sits on
  the npm launcher line; the generated tool-table intro uses a colon where
  it had em dashes (fixed in `scripts/gen_readme.py`, table regenerated).
  Spanish: "La CLI" in the consistent gender, "sale con código 1" instead of
  "exit 1", and the madebyhuman badge alt text without the em dash. What it
  does NOT do: no engine change; no claim, number or link removed (the
  release-workflow link moved, it did not disappear).

- **README: an emoji per section and the store badges of the Lince browser
  extension.** Eight section headings in each README carry a fitting emoji;
  the tool and prompt catalogs and "About" stay clean. Below the language
  links, both READMEs link the free Lince extension for Chrome and Firefox
  with branded badges. What it does NOT do: no engine change; the extension
  is not part of this package.

## 5.39.0 — 2026-11-30

- **`trace`: an action of the script can expect an announcement (WCAG 4.1.3).** A
  script action may carry `expect_announcement`, the selector of the live region
  that must announce after it (for example: after clicking Publish,
  `#confirmation`). Each such step records an `expectation` with one of three
  results: passed (the region announced), failed (the region was rendered before
  the step and did not announce, or does not exist after it) or inconclusive (the
  action failed, the step has no announcement data, or the region was not rendered
  before the step: a region shown and filled at once is recorded by the collector,
  but a screen reader can miss it). `trace` exits 2 on a failed expectation and 1
  on an inconclusive one; `trace diff` treats a failed expectation of the
  candidate as a measured regression (exit 2) and an inconclusive one as an error
  (exit 1). Traces without expectations are unchanged: announcements stay
  reported, not gated.
  - **Measured:** on four variants of the same publish flow in Chromium, the
    correct confirmation and a legitimate rewording pass, a confirmation written
    outside the live region fails, and the region shown and filled at once asks
    for review. Before this change `trace diff` returned 0 for all of them.
  - **What it does NOT do:** it does not hear a screen reader; it checks what the
    accessibility tree had available, in the browser the trace runs on. It cannot
    tell that a confirmation should exist: a person declares the expectation in
    the script. There is no approved or proposed ACT rule for 4.1.3, so this is
    not mapped to one.
- **npm workflow: the tarball path survives a `prepack` script.** `npm pack` prints the script banner
  to stdout, so in 5.38.2 the captured path was wrong and npm and the MCP registry stayed at
  5.38.1 (PyPI was not affected). The workflow now takes the last line of that output and
  accepts an existing tag (`ref` input) to publish a release whose npm door failed.
## 5.38.2 — 2026-11-30

- **Assisted ACT review: the document now says the review was not
  blind.** In the official fixtures of the images-of-text rule the page
  title is the name of the case ("Failed Example 2"), and the review
  rendered the pages with their titles. `docs/act-oracle-review.md` and
  the README rows in English and Spanish state it. The 23 sealed records
  and every number of the assisted run are unchanged.
- **Shipped in 5.38.0 without this note.** Two changes of that release
  had no entry:
  - **New rendered signal `text_clipped_zoom` (1.4.4, medium):** a box
    with `overflow: hidden` or `clip` and a fixed height cuts lines of
    text when the page is zoomed to 200 % (the page is re-laid out at
    640×512, which is 1280×1024 at 200 %). It fires only when the box cuts
    a line in half and the line height is explicit or the height is in
    pixels. A box that can be scrolled, that does not clip, that is tall
    enough or that is hidden is not flagged. It implements the proposed
    W3C ACT rule 59br37 completely (14 official cases).
  - **The search link of 2.4.5 counts only inside the same site.** Only a
    root-relative link to the search page (`/search`, `/buscar`) is a way
    to find pages; a link to an external search engine no longer counts.
- **Rendered audit says what it measured.** `a11y_audit_dom` / `a11ytoolkit dom`
  now emits its own rendered `score_note` instead of reusing the static one
  that claimed contrast (1.4.3) and target size (2.5.8) were not measured.
- **Write-time gate: empty HEAD side = zero findings.** A brand-new file
  missing only `<html lang>` or `<title>` now blocks as new medium findings
  instead of being allowed as "known"; the phantom baseline came from
  auditing the empty string as an empty page.
- **Clean CLI errors instead of tracebacks.** Missing input files or paths in
  `audit --file`, `diff`, `init`, `journey`, `journey-budget`, `fix`,
  `locate`, `patches`, `annotate`, `evidence` and `fingerprints` now return a
  JSON `{"error": ...}` and exit 1.
- **`a11ytoolkit init` prints the correct paths.** The agent-hook line now
  points to `AGENTS.md`; the gate line keeps pointing to `.claude/settings.json`.
- **`a11y_diff` MCP tool accepts snapshot objects** (not only inline JSON
  strings or file paths) and returns a clear error for invalid types.
- **Wizard piped prompts end with a newline**, so the final summary no longer
  sticks to the last question.
- **npm launcher is self-contained for manual `npm pack`.** `npm/package.json`
  gains a `prepack` script that bundles the engine; `uv.lock` is updated to
  5.38.1.

## 5.38.1 — 2026-11-29

- **Comparable journey gates.** `trace diff` returns code 1 for different
  scripted action sequences or missing evidence for a requested dialog
  check. A measured focus or dialog regression still returns code 2.
  The report keeps the focus diagnostics and supports `--lang es`.
- **Assisted ACT review.** An agent with vision recorded observations for
  all 23 pending cases. The sealed answers matched all 23 reference
  outcomes. The assisted run and the automatic baseline are reported
  separately.

## 5.38.0 — 2026-11-29

- **ACT capture and oracle integrity.** Failed or incomplete captures report
  `earl:untested` and make the report command exit 1. The ACT import matches
  verified answers against the current URL, source hash and rule questions.
  An unanswered or omitted image keeps the rule at `cantTell` unless a
  reviewed image already fails. Image questions cover image buttons and CSS
  URLs in inline backgrounds. Valid `aria-labelledby` references take
  precedence over `aria-label`. Questions and answers stay outside the score.
- **Registry publishing.** The npm workflow uses Node 24 and GitHub OIDC
  and can retry a tagged version. The MCP job waits for the exact PyPI
  version and the npm tarball before registering the manifest.
- **Python package metadata.** The build declares MIT as an SPDX license
  expression and includes the license file in the published artifacts.

- **Semi-automatic oracle (`a11y_oracle`, tool 38): the engine asks, someone
  answers with evidence.** The pattern is the semi-automatic mode of Alfa
  (Siteimprove's engine) and the W3C's table of ACT implementations, where a
  rule counts as implemented only when a procedure decides it. Three approved
  rules require judging the content and no automatic engine can decide them:
  qt1vmo (image accessible name is descriptive, 1.1.1), c4a8a4 (page title is
  descriptive, 2.4.2) and 0va7u6 (images contain no text, 1.4.5). Until now
  they were the "3 not implemented".
  - **The static audit asks.** `audit_html` reports gain a `questions` list
    (empty when there is nothing to ask; the rendered audit does not ask
    yet). Each question carries a stable `question_id` (hash of rule, element
    and content, the same in es and en), the ACT rule, the criterion, the
    signal (`alt_descriptive`, `title_descriptive`, `image_no_text`), the
    element route, the text of the question and what can be measured without
    downloading anything: the accessible name and `src` of the image, the
    `<title>` and the first `h1`. Questions are not findings: they never
    enter the score or the summary. Above 50 questions on images of text the
    report says how many it left out (`questions_truncated`).
  - **`a11y_oracle(report, answers, answered_by?, lang?)` records the
    answers** in a sealed `a11y-oracle/1` record. A result is `passed` or
    `failed` only when the answer cites a `question_id` of the report and
    brings an observation of its own; an observation that repeats the
    accessible name (or the title) does not count. An answer carrying an
    `expected` key is rejected: it would come from the official test-case
    file, and the oracle judges what someone saw, never what a case expects.
    Everything else is `cantTell`, with its reason.
    `a11yoracle.verify_record(record)` re-derives the results from the stored
    questions and answers and says whether the record still holds
    (`verified`, `tampered` or `invalid`).
  - **`scripts/act_report.py`:** without answers, a case the engine asked
    about comes out `earl:cantTell` and a case with nothing to ask comes out
    `earl:inapplicable`; never `earl:passed`. The new `--answers FILE.json`
    applies verified oracle records to those cases (`earl:passed` or
    `earl:failed`, mode `earl:semiAuto`, the observation in `result.info`)
    and writes its report, summary and mapping apart, with the `-semiauto`
    suffix; `--out-dir` redirects every output. Records that do not verify
    are rejected and counted in the summary.
  - **The catalog tells the truth:** the three signals join the signal to
    criterion map and `ACT_MAP` (published rules), and the "how it is
    checked" text of 1.1.1, 2.4.2 and 1.4.5 now says that the engine asks and
    that a person or an agent answers.
  - **What it does NOT do:** it never decides by itself, never signs
    conformance and never enters the score. A record full of `cantTell` is an
    honest record: it says nobody looked. `answered_by` (default `human`)
    records who looked; the W3C has not said whether it accepts answers from
    an agent with vision, so an agent must declare itself as such.
  - **Effect on the ACT report without answers:** the three rules (38
    official cases) now appear as partial, because the engine asks and
    cannot answer, and their 11 expected failures count as not detected.
    That is the honest automatic result. Regenerated on 2026-11-29: 694
    official cases, 34 approved rules complete, 3 partial, none
    inconsistent, 213 of 224 expected failures detected.
- **New signal `aria_attr_not_permitted` (4.1.2, medium): an `aria-*` state or
  property that the role of its element does not support.** It comes from the
  proposed W3C ACT rule 5c01ea (ARIA state or property is permitted), which
  the engine now implements completely by the W3C consistency algorithm (17
  official cases); 6 of the 42 proposed rules are complete. Browsers ignore
  such an attribute, so the state it was meant to announce never reaches
  assistive tech. Today it covers `aria-sort` outside a column header or row
  header, and `aria-orientation` on a role that does not take it.
  - **Precision before breadth:** the check reads a short table, and every
    other state or property is left unchecked; the ACT mapping says so. There
    is no finding when the role cannot be known for certain: a role that
    depends on the context (`th`, `td`, `section`, most `input` types), an
    explicit `role="none"` or `presentation`, an unknown role, or content
    that is hidden.
  - **Measured:** on the 1211 official cases the signal fires only on the
    two failed examples of its rule; on nothing else tried, neither on the
    137 HTML pages of the ARIA authoring practices, nor on the 37 HTML
    fixtures of this repository, nor on five real pages saved locally (15
    uses of the two attributes).
  - **Not mapped:** `role_orphan` agrees with the 15 official cases of the
    proposed rule ff89c9 (ARIA required context role), but not with the rule
    itself: it does not flag an orphan `role="row"`, it skips the check when
    a container with another role sits in between, and it flags `listitem`
    inside a `<menu>`, which the rule passes. The rule stays untested until
    the signal is corrected.

## 5.37.0 — 2026-11-29

- **ACT sprint: 34 of the 37 approved W3C rules implemented completely,
  measured with the W3C's own algorithm.** This comes from studying how the
  leading evaluators are built and audited: the W3C implementation registry is
  the yardstick others are measured with, and precision comes before breadth.
  - **The report is now in the official shape** (`docs/act-implementation-report.json`):
    an `Assertor` node with the release version, and each assertion names the
    procedure and declares the WCAG criteria it fails. Until now every
    assertion carried that field empty, so the W3C tooling could not classify
    the toolkit; the "20 of 20" of 5.36.0 only counted the toolkit's own
    rules. `scripts/act_report.py` classifies every rule with the W3C
    algorithm (complete, partial, inconsistent, untested; approved test cases
    prevail over proposed ones), transcribed in `tests/test_act_algorithm.py`.
    `docs/act-implementation-mapping.json` is the procedure-to-rule map the
    registry asks for. Result on 625 official test cases: 34 approved rules
    complete, none partial, none inconsistent, 206 of 206 expected failures
    detected, no conforming case flagged; 4 of 42 proposed rules complete.
  - **17 approved rules went from missing or partial to complete:**
    m6b1q3, 24afc2, 9e45ec, 78fd32, 7d6734, 2t702h, a25f45, bisz58, 5f99a7,
    4e8ab6, 46ca7f, 307n5z, b33eff, oj04fd, akn7bn, 0ssw9k and 09o5cg, plus
    8fc3b6 (an `object` rendering non-text content needs a name).
  - **New signals:** `object_no_name` (1.1.1, medium), `meta_refresh_long`
    (2.2.1, low), `aria_attr_unknown` (4.1.2, medium), `decorative_exposed`
    (1.1.1, medium), `presentational_children_focusable` (4.1.2, medium),
    `iframe_taborder_excluded` (2.1.1, high: the controls inside cannot be
    reached by keyboard), `scroll_region_unfocusable` (2.1.1, medium) and
    `contrast_enhanced_fail` (1.4.6, AAA). The last one is reported in the new
    `aaa` list of the rendered report, never in `findings` and never in the
    score. The signal map has 169 signals.
  - **Existing signals that changed:** `img_no_alt` covers `svg` with an
    explicit image role and no longer counts an element twice; `ctrl_name`
    flags any element with `role="menuitem"` and, in the rendered pass, takes
    the name from the content of controls built with `div` or `span`; only the
    first direct `<summary>` of a `<details>` needs a name; `headers_attr_bad`
    ignores hidden tables and tables with another role;
    `text_spacing_important` flags a spacing of `0 !important` and stays
    silent when an inline fixed width proves the text cannot wrap;
    `role_required_attr` follows the required properties of WAI-ARIA 1.2 for
    every role (`spinbutton` is no longer flagged, `treeitem` requires
    `aria-selected`); `orientation_lock` sees a page locked with a CSS
    transform on `html` or `body`; `focus_invisible` is decided on rendered
    pixels, so a focus style drawn by an external stylesheet counts;
    `<a role="button" tabindex="0">` is no longer reported as a link without
    `href`.
  - **Test bench:** the official cases that need a browser are served from a
    local server with the W3C's own paths, and every external resource is cut
    (one official case embeds w3.org). Opened as local files, the focus
    visible cases could not load their stylesheet and one failing case came
    out as passed.
  - **Rule statuses follow the official clone:** `3ea0c8` is retired (it was
    cited as proposed) and proposed rules are linked under `/proposed/`.
  - **False-positive battery:** the 76 official WAI-ARIA example pages were
    run through the engine. Two false positives were found and fixed (the
    `<a role="button">` case and the name of controls built with `div` or
    `span`). What the engine still flags on those pages are real defects of
    the W3C's own pages (iframes without a title, a link whose visible text is
    not in its name, a tree without `aria-selected`, a duplicated id inside a
    shadow root, a code area that cannot be scrolled by keyboard) or static
    pass limits that the rendered pass resolves.
  - The WCAG 3 preview maps 1.4.6 to the same outcome as 1.4.3.
  What it does NOT do: the 3 remaining approved rules (a descriptive title, a
  descriptive image name, text inside an image) need to judge the content, and
  no automatic tool implements them; the toolkit is not listed in the W3C
  registry yet; no new criterion is covered (48 of 55). Scores move: a page
  with an iframe removed from the tab order or an unnamed object now scores
  lower; a page whose only findings were the two false positives scores higher.

## 5.36.0 — 2026-11-29

- **Criterion-by-criterion remap, round 0: dead signals, pass disagreements
  and closed lists fixed at the root.** The engine was remapped against the
  official W3C text (the 55 A/AA criteria: 277 sufficient techniques, 81
  failures) and the published ACT rules, and five root patterns explained most
  defects. This round fixes what is plainly a bug, before the per-criterion
  pass:
  - **Two signals could not fire.** `fieldset_missing` (1.3.1) and
    `required_no_indication` (3.3.2) only triggered for fields carrying a
    `placeholder`, because of an indentation slip in the parser. A radio group
    without a fieldset and a required field without an indication now warn for
    every field.
  - **Static and rendered passes disagreed on six cases** and now agree: an
    `<img>` named with `aria-label` or `title`, a muted `<video>`, an icon
    button named by a visually hidden span, `inert` with `aria-hidden`, exempt
    iframes, and `meta refresh` outside 0 to 72000 seconds.
  - **Names follow the accessibility tree.** Text hidden only by clipping
    (`sr-only`) names a control; text under `aria-hidden`, `display: none` or
    `visibility: hidden` does not; a control inside a closed dropdown keeps the
    name it has when shown. The standard icon button is no longer reported as
    unnamed, and a button whose only text is `aria-hidden` is.
  - **Language tags are validated against the IANA Language Subtag Registry**
    (File-Date 2026-11-18: 8,275 languages, 258 extended language subtags, 224
    scripts, 301 regions, 141 variants). `ast`, `fil`, `zh-Hans`, `en-SG` and
    `de-CH-1996` are no longer reported invalid; `xx`, `english`, `esp`,
    `en-ZZ` and `i-lux` still are. An empty `lang` on an element is not
    flagged (ACT treats it as inapplicable), whitespace-only is.
  - **Text spacing is judged by value, not by `!important`.**
    `text_spacing_important` (1.4.12) compares the declared value with the
    WCAG minimum (line height 1.5, letter spacing 0.12em, word spacing
    0.16em). It used to flag every inline `!important`, including all 20
    conforming official cases of ACT rules 24afc2, 78fd32 and 9e45ec.
  - **Rendered contrast: shadow and opacity.** A text shadow is composited
    over the real background with its own alpha, and a shadow in the text
    colour is ignored because it only thickens the glyph. Text inside an
    `opacity: 0` ancestor is hidden at measurement time and is not judged. The
    evidence names the background that decides. A shadow that does not reach
    the threshold behind the text is still a failure, as the published rule
    says (ACT afw4f7, Failed Example 11). Controls inside a closed `<details>`
    are no longer measured as small targets.
  - **Site level: one navigation mechanism at a time.** Pages are grouped by
    navigation mechanism (at least half of the smaller menu shared) before
    3.2.3 and 3.2.6 are judged, so a multilingual sample is no longer reported
    as inconsistent. 3.2.6 compares the relative order of the help links, as
    the criterion asks. An internal link to the search page counts as a way to
    find pages (2.4.5).
  - **Spanish output completed.** The 55 effort notes exist in Spanish; the
    auto-fix labels, the invoker command examples, the focus-obscured and
    keyboard focus examples, and the scroll and journey errors are no longer
    hardcoded in one language (strings fixed in one language inside reports:
    19 to 0). Ten Spanish remediations with typos were rewritten.
  - **The catalog says what the engine does.** 1.4.11 no longer claims the
    focus indicator contrast is computed; 1.4.5 and 1.2.5 describe the real
    detection; 2.4.11 matches the criterion text. Six journey friction
    patterns join the signal map (155 to 161), so `a11y_criterion` resolves
    them.
  - **ACT report regenerated** against w3c/wcag-act-rules 4ce3d61: 20 of 20
    rules consistent, 134 of 134 expected failures detected, 273 of 355 exact
    outcomes (77 %). Against today's official cases the previous engine
    already missed one failure (ffd0e9, Failed Example 8) and flagged one
    conforming case (2ee8b8, Passed Example 12); both are fixed.
    `scripts/act_report.py` now derives the global figures and stamps the
    date and the clone commit, and `llms.txt` reads them instead of a typed
    "100 % consistent, regenerated per release".
  - **Verdict level as data.** `penalty_counts(findings)` and
    `compute_verdict(findings, score=None)` turn the findings into weighted
    counts and into one of four neutral levels (`serious_findings`, `clean`,
    `high_score`, `needs_improvement`), derived from the score arithmetic:
    with the 12/6/2 table a single high finding leaves 88, so 90 is a
    threshold and not a round number. An explicit `score` wins over a trimmed
    sample. No level is a conformance claim: `clean` means no automated
    findings.

  Scores move: pages with the fixed patterns score higher (fewer false
  findings) or lower (fieldsets and required fields now count). What it does
  NOT do: no new criterion is covered (48 of 55). The closed word lists of
  2.4.2, 2.4.4, 2.4.6, 2.4.1 and 3.3.4, the focus checks (2.4.7, 2.4.11), the
  target size check (2.5.8), and remediation texts anchored to official
  techniques come in the next rounds, one criterion at a time.
## 5.35.6 — 2026-11-27

- **README: what problem it solves, who is behind it, and a section for
  blindfold testing.** Above the badges, a first-time visitor now reads one
  sentence on the problem (an automated check finds some of the issues and
  stops there), the license and the author (MIT; auditing websites for
  accessibility since 2003), and that a11y.es uses the toolkit for hosted
  monitoring. The `blindfold-task` prompt gets its own section with the new
  `docs/blindfold.gif`, and the "Choose the right check" table gains a row
  for task-based testing. The dependencies badge now reads "core
  dependencies: zero", which is what the tagline already said: the engine is
  stdlib-only, the browser checks need Playwright and Pillow. The alt text
  of the demo GIF now describes what the GIF shows: an audit flags an image
  without alt text and a field without a label; the contrast check suggests
  the darker color. Both READMEs, English and Spanish. What it does NOT do:
  no engine change, no score change, no new tool.
- **Visuals regenerated, with three generator fixes.** `docs/demo.gif` was
  last generated on 2026-11-01 and still said "35 tools · 6 prompts" and
  58/100; it now shows the current real output (37 tools, 5 prompts, 64/100
  before the fix). The social preview carried a hand-typed "23 MCP tools";
  the count now comes from `server.TOOLS` and test_solido rejects a typed
  one. The social preview was also captured at the GIF width (1024 px)
  instead of its own 1280 px, so the right fifth of the card was cut off; it
  is now captured whole, and carries a "blindfold testing" chip.
  `docs/blindfold.gif` comes from `docs/gen-visuals.py`: the log of a real
  blindfold run on a demo page authored to fail, priced on every `make
  visual` by `a11yjourney.verdict()`, never stored. GIF frames are quantized
  to 64 colors (the demo GIF goes from 488 KB to 432 KB). The drift itself is
  now guarded: the generator records the counts in `docs/visuals.json`, and
  test_solido fails when they differ from `server.TOOLS`, so adding a tool
  without `make visual` turns the suite red.

## 5.35.5 — 2026-11-26

- **The CLI writes UTF-8 on every platform (Windows fix).** `a11ytoolkit`
  printed its reports with `ensure_ascii=False` through whatever encoding the
  process had inherited. On Windows, a pipe or a redirected file inherits the
  legacy ANSI code page (cp949 on a Korean system, cp1252 on a Western one),
  and the first character that page cannot encode raised
  `UnicodeEncodeError` and killed the run mid-report. Every `audit` report
  carries the minus sign of `score_note` (U+2212), so every redirected run
  died there at the latest. The same happened in reverse on stdin: piping a
  report into `wcag3 --from-audit -`, `budget --init` or `guard --hook` died
  reading UTF-8 bytes as cp949. Before dispatching any subcommand, the CLI
  now sets stdin, stdout and stderr to UTF-8, the guard `server.py` already
  had, and a character that cannot be encoded is escaped (`\u2212`) instead
  of being fatal. Reported with a repro in discussion #1. What it does NOT
  do: no flag and no report content change; a direct Windows console was
  already UTF-8; an explicit `PYTHONIOENCODING` is still honored, only
  without the crash. `PYTHONUTF8=1` is no longer needed.
- **README example for `--capture-dialog-state` restored.** The README
  refresh of 5.35.x dropped the example that issue #16 shipped in 5.32.0.
  Both READMEs carry the two commands again. No code change.

## 5.35.4 — 2026-11-25
- **Closed menus without false positives.** The accessible name of a link,
  button or field no longer depends on layout. Chromium keeps layout boxes
  for the content of a closed `<details>` without painting it, so every
  link of a closed menu was reported as having no accessible name (4.1.2)
  and as never receiving focus (2.4.7). The focus pass now skips content
  that is not rendered. A really empty link is still reported. Pinned with a
  closed menu in a real browser. What it does NOT do: a named graphic is
  still asked for a data equivalent (a logo with `role="img"` included),
  `a11y_snapshot` still reads names from the painted text, and Firefox and
  WebKit report nothing for an empty link inside a closed `<details>`.
- **Snapshot after a browser audit.** `a11y_snapshot` runs right after
  `a11y_audit_dom` in the same process. The shared browser left its event
  loop marked as running in the thread, and the second session failed with
  "Please use the Async API instead". Only `a11y_snapshot` releases and
  restores that marker. `A11Y_BROWSER_POOL=0` still works. What it does NOT
  do: the shared browser is still not safe for several threads at once.
- **`a11y_contrast_dom` load timeout.** A page that does not load returns a
  clean error object (`error`, `url`), the same contract as an HTTP 400,
  instead of an exception. No retry and no longer timeout. An error inside
  the contrast pass itself still raises.
- **Slow `load` in `a11y_audit_dom` (contract change).** When the `load`
  event exceeds `timeout` but the navigation arrived and the document was
  parsed, the page is audited. The tool no longer returns `error`: it
  returns the report with a non-empty `page_errors` list and without
  `http_status`. That measurement is not complete: the evidence pack and
  the comparison tools still treat a report with `page_errors` as partial.
  Raise `timeout` for slow sites. What it does NOT do: a gate that only
  checks `error` now reads the findings of that partial report. A main
  document that never answers is still a load error.
- **Language fixes.** The load error of `a11y_scroll` follows the report
  language. The Spanish catalog says "lector de pantalla" instead of
  "lector de screen reader". The fourth item of the limits sentence was
  removed from both catalogs because it said nothing; the sentence keeps
  keyboard, screen reader and real contrast. What it does NOT do: no
  replacement text was invented for the removed item.
- **`count` in rendered findings.** Every rendered finding that knows its
  total carries `count`, the number of instances on the page. Examples
  stay capped at 6. With this field `budget` detects a page that grows
  from 8 to 11 images without alt text, pinned with two real rendered
  reports through the budget. Scores do not change. A signal that reports
  no total carries no field.
- **The gate fails closed.** `guard` no longer answers `allow` when the
  engine cannot audit a save (over 3 MB, unparseable content). It returns
  `decision: "error"` with `failed` and the cause, exit 1 from the CLI and
  exit 2 from the hook, in English or Spanish (`--lang`, `A11Y_LANG`).
  `A11Y_GATE=off` now disables the hook; it was documented and not
  implemented. An unreadable hook payload still allows the save. What it
  does NOT do: it does not audit above the 3 MB limit, and the block
  message is still English only.
- **The gate that `init` installs works.** `a11ytoolkit init` writes
  `a11ytoolkit guard-hook` into the client hook settings, and the CLI only
  dispatched `guard`. The command answered "Unknown subcommand" with
  exit 2 on every save, clean or not, so the client refused all of them.
  The CLI now dispatches `guard-hook` with the protocol of `guard --hook`.
  Pinned with the installed command through the dispatcher inside a real
  Git repository. Existing installs need no change.
- **The automatic fix declares what it did not measure.** `fix` and
  `a11y_autofix` return `error` when their final audit fails, and the CLI
  exits with 1. The fixed file is still written. `patches build` does not
  seal an incomplete record and its CLI exits with 1. The deterministic
  fixes are still applied.
- **Slow pages are measured.** A complete HTTP body that takes longer than
  the read window is audited when its size agrees with `Content-Length` or
  the stream ended cleanly. A truncated body still returns an error. What
  it does NOT do: a server that trickles without closing is not cut off by
  the deadline.
- **Crawling without spending the quota on failures.** Failed URLs no
  longer consume the number of pages requested. Failures are capped at
  twice the quota, and the site report says so with `failed_pages_capped`.
- **Budgets match instances by a stable identity.** Static findings carry
  `stable_paths` (id, `data-testid`, ARIA name), aligned with `paths` and
  `null` where the element has no stable attribute. The budget matches
  instances by them before falling back to positional paths, so a sibling
  inserted before an element is not counted as new. An instance budget
  reads reports without `count` or paths and lists in `sampled_counts` the
  signals known only through a sample. What it does NOT do: an element
  without a stable attribute is still compared by position, and the anchors
  do not check for uniqueness.
- **Clean errors in the budget CLI.** A missing file or broken JSON passed
  to `budget` returns JSON with `error` and exit 1.
- **Benchmark with A and AA criteria.** `bench/compara.py` crosses only the
  A and AA criteria of WCAG 2.2 with axe. The AAA and retired criteria
  (1.4.6, 2.4.9, 4.1.1) are listed in `axe.out_of_scope`. What it does NOT
  do: a AAA or retired criterion that this toolkit also emits stops
  counting as an agreement.
- **`disprove` decides with path samples.** A finding with more instances
  than saved paths is confirmed when the signal is still on the same page,
  and is rejected only with complete proof. A numeric `criterion` or
  `paths`, or an invalid findings list, returns an error instead of a
  trace. What it does NOT do: with several candidates of the same signal
  and criterion the finding stays `not-rechecked`.
- **Corrupt DOCX without a trace.** Any exception raised while reading a
  DOCX (zlib, zip, XML) returns the error JSON and exit 1. What it does
  NOT do: a programming error in the screening is reported the same way,
  as an error instead of a trace.
- **README examples.** The browser example no longer passes `--browser` to
  `a11ytoolkit dom`: the CLI has no such option and uses the first engine
  it finds, and the engine is chosen with the `browser` argument of the
  MCP tools. The `annotate` example writes `marks.json`, the list of
  marked elements. Next to the coverage figure, both READMEs say that any
  signal counts, including a partial one.
- **Changelog history closed.** The entries of 5.34.0, 5.34.1, 5.35.0,
  5.35.1, 5.35.2 and 5.35.3 (32 entries) were still under `pendiente`
  although those versions are published; each one is now under its
  version. The 5.34.1 entry no longer repeats the failed-page retention
  that 5.34.0 introduced.
- **Bilingual README.** Both editions start with a working CLI example
  and follow a finding through repair, regression checks and evidence.
  Coverage and benchmark figures link to their methods and results.
## 5.35.3 — 2026-11-25
- **Complete corpus submissions.** The scorer reports valid coverage of
  mutants and placebo controls separately. Missing, repeated, unknown or
  malformed cases make `corpus evaluate` exit 1 with diagnostic JSON. Scores
  on complete submissions use the same frozen ground truth.
- **Exact benchmark panel.** The axe comparison checks the configured set
  of requested pages and requires distinct final URLs. Divergence details
  use exact WCAG codes. Live-page counts measure engine agreement, and
  accuracy requires independently reviewed ground truth.
## 5.35.2 — 2026-11-25
- **Document CLI errors.** PDF, DOCX and WebVTT input failures return JSON
  and exit 1. PDF files above the read limit and incomplete or oversized
  caption downloads return an error before scoring.
- **Evidence from complete inputs.** Older truncated reports remain in the
  pack as partial artifacts and contribute no automatic coverage. The
  independent verifier checks that the recorded status agrees with the input.
- **Complete export sources.** SARIF and EARL return an error for failed or
  partial source audits. The verdict names failed pages when available.
- **Namespace-aware DOCX screening.** WordprocessingML elements and
  attributes are read by namespace. Header checks stay with their own table.
- **WebVTT syntax.** The checker validates the signature, timestamp fields and
  cue order before adding a cue to the coverage and reading-speed measures.
## 5.35.1 — 2026-11-25
- **Installed npm launchers.** The MCP binary responds to initialization and
  the fallback CLI forwards its subcommand and arguments to the pinned `uvx`
  release. Node MCP instructions select the server binary explicitly. The
  npm workflow tests both binaries from the tarball it publishes.
- **HTTP errors in browser tools.** Interaction audits, visual probes and
  snapshots reject HTTP error responses before collecting measurements. An
  error page contributes no completed coverage to an evidence pack.
- **Comparable browser sessions.** Rendered audits record the browser,
  color scheme and whether a local session file was supplied. `disprove`
  requires the original session for an authenticated capture. Budgets and
  ledgers require recorded matching conditions for rendered comparisons.
- **Failed scripted actions.** Trace captures record whether actions ran.
  A failed action makes `trace diff` exit 1 even when the focus matches.
- **Crawling without a sitemap.** Link discovery follows links found on child
  pages when the sitemap is unavailable, up to the requested page limit.
- **Active measurements in evidence.** The evidence matrix derives values
  from the same findings as its current verdict. Historical rejected rows
  remain available in the embedded audit for review.
## 5.35.0 — 2026-11-25
- **Complete re-audits.** `disprove` uses the fresh score, coverage and findings,
  including any new signals. Matching element paths support confirmation.
  An ambiguous prior match stays available for review.
- **Comparable rendered captures.** Regression budgets and coverage ledgers
  check the recorded color scheme before comparing a rendered page. Start a
  fresh baseline or ledger entry when the previous capture lacks that metadata.
- **Trace navigation failures.** `trace` detects HTTP errors when a click or
  keyboard interaction navigates the main frame. Subresource errors do not
  count as failed page navigations.
- **Changed-file audit.** The Git gate includes staged and untracked HTML
  paths with non-ASCII characters and other characters Git normally quotes.
- **Evidence pack v3.** Generated packs expose human review classes and
  criterion counts. Minute estimates are no longer emitted. The verifier
  continues to verify sealed v2 packs.
- **Template sampling.** The README examples describe template fingerprints
  as a sampling aid. Pages sharing a fingerprint can have different findings.
## 5.34.1 — 2026-11-25
- **Complete static measurements.** Local HTML above the input limit and
  HTTP bodies cut short or over the size limit after decompression return an
  audit error, and the changed-file gate exits with an error if a file could
  not be measured.
- **Same-page reverification and evidence.** `disprove` checks the final URL
  against the original measurement. A different destination leaves the
  original findings and score in an error result. An unverified finding
  stays in the evidence pack as `automated-review`; repeated calls on a
  crawl still require page-level reverification.
- **Coverage ledger comparability.** Crawl entries collect findings from
  the measured pages. A failed capture, a changed audit mode or missing
  previously recorded pages leaves the ledger unchanged. The first complete
  crawl upgrades an older entry with an unknown sample. `ledger gaps` runs
  in the CLI and accepts `--lang`.
- **Regression budgets with capped routes.** When reports expose only a
  sample of their element paths, the budget reports a provable minimum from
  the paths and total counts. It sets `basis` to `partial-paths` when the
  paths prove a stronger delta than the totals alone.
- **Native listbox context.** An explicit option can inherit its required
  listbox context from a native `select` with `multiple` or `size` greater
  than one. A genuinely orphaned option still emits the existing signal.
## 5.34.0 — 2026-11-25
- **`count` in static findings.** A static finding whose signal measures a
  total carries `count`, the number of instances on the page. `examples`
  and `paths` stay capped at 5, so the total could not be read from them.
  The budget compares these totals. A signal that reports no total carries
  no field.
- **Page and instance regression budgets.** Crawl reports retain failed
  URLs under `page_errors`. `budget` returns exit 1 for an incomplete run,
  a missing baseline page or a changed audit mode. Fresh baselines use
  page URLs and element paths or measured counts, so a second image
  without alt text consumes the budget. Existing signal-only files still
  work. Recreate them from a complete report to enable instance tracking.
  Counts can detect growth when a report caps its paths. They cannot
  establish which instance moved when paths are missing. The GitLab CI
  example preserves the gate's exit code while saving its JSON verdict.
- **Evidence input validation.** Empty or malformed reports cannot
  contribute automated coverage. Artifacts record their measurement status,
  and the standalone verifier checks report inputs separately from the
  SHA-256 seal. Failed and partial captures can still be archived.
- **Benchmark identity and rule mapping.** Static, rendered and axe passes
  must land on the same final URL. The comparator uses axe's WCAG criterion
  tags, including multi-criterion rules, and excludes untagged best practices
  from the WCAG comparison. Earlier result files remain historical records.
- **ARIA context and input navigation.** Required-parent checks share a
  parent-linked context, examine every candidate and cap displayed examples
  only. An anchor in inert template content cannot satisfy a skip link.
  The static 3.2.2 signal is review severity since the script alone cannot
  establish whether users received advance notice.
- **Publication boundary.** The standalone statistical inference module for
  WCAG-EM effort projections has moved out of the public distribution.
  Releases check all staged content for private working material before
  committing. The local audit, evidence and conformance draft commands retain
  their public entry points.
- **`bench/pr-flow.py`: page-level findings enter the diff.** A finding that
  is not tied to an element (a missing `title`, a missing `lang`) used to
  vanish from the comparison: a page that lost its title reported zero new
  findings, in the static pass and in the rendered one. Each page-level
  finding now counts as one instance, in both directions (new and fixed), and
  it never produces a phantom: a finding that is simply absent on one side is
  not reported as the opposite. Pinned for static and rendered, with the bug
  reintroduced to confirm the pin goes red. What it does NOT do: a page-level
  finding cannot be located, so its element is `null`.
- **`bench/compara.py`: axe has to audit the same page the toolkit audited,
  on a sane response.** The benchmark loads the URL a third time for axe. A
  404 in that load is not a navigation error for the browser, so axe audited
  the error page, the row came out with the three engines marked ok and
  `--check` accepted it: the toolkit on the real page against axe on an
  error page. Now the row fails when axe's own load answered 4xx/5xx or when
  it ended on a different final URL than the toolkit, before axe runs. Each
  row records `axe.http_status` and the `url_final` of both engines, and
  `--check` rejects a row without them or with a mismatch. Pinned with a
  local server that answers 200 to the toolkit passes and a 404 (or a
  redirect) to axe's load. What it does NOT do: result files recorded before
  this change carry no HTTP status and are rejected by `--check`; they stay
  valid as history.
- **`select_auto_focus` (3.2.1) narrowed to focus, and a new
  `select_auto_focus_input` (3.2.2).** Two corrections to the signal shipped
  in 5.33.0. First, reading the URL on focus (`logger(location.href)`,
  comparing it) was flagged as a change of context and blocked a valid
  change: only a script that changes the context counts now (assigning the
  URL, navigating, opening a window, submitting, moving the focus). Second,
  WCAG separates a change of context on receiving focus (3.2.1) from one on
  input (3.2.2), and the signal hung both from 3.2.1: a script on `onfocus`
  stays in `select_auto_focus` (3.2.1); a script on option change, input or
  key goes to the new `select_auto_focus_input` (3.2.2). A select carrying
  both gets two findings. Score-moving on purpose; 3.2.2 gains a static
  signal. Pinned with the read cases and with each signal firing on its own
  event and only on it. What it does NOT do: a select without `autofocus`
  that navigates on change is still not a static finding (the rendered pass
  measures that with `input_navigates`).
## 5.33.0 — 2026-11-24
- **Comments in the public sources tidied, and the hygiene check can read a
  private list.** A few code comments carried internal working labels. They
  are rewritten in neutral terms, comments only: the code on each changed
  line is identical. `tests/test_solido.py` can now verify this on every run:
  it reads the list of terms that must never appear in a tracked file from an
  untracked file inside `.git/`, so the list itself stays out of the
  repository, and it skips with a notice when that file is absent. What it
  does NOT do: the check only runs where the private list exists; elsewhere
  the pre-commit hook and the read before publishing remain the guard.
- **CI: the 3.9 grammar guard now covers every Python directory.** The
  previous commit shipped a test with a backslash inside an f-string
  expression. That compiles on Python 3.12 and later, so the local suite was
  green, and it is a SyntaxError on 3.9 to 3.11: the CI matrix went red on
  the Python 3.10 job. The line is fixed. `tests/test_solido.py` already had
  the detector (the v5.18.0 lesson) but only scanned `a11y_toolkit/`; it now
  scans `tests/`, `bench/`, `scripts/` and `docs/` as well, it fails on a
  tracked file that does not even tokenize instead of passing it silently,
  and it carries a self-check built from the offending line (both failure
  paths verified by reintroducing them). What it does NOT do: the guard
  reads f-string tokens, so it only runs on 3.12 and later; on an older
  interpreter it is skipped and the CI matrix stays the real check.
- **`bench/compara.py`: the monthly benchmark runs with the default
  configuration, and its gate requires the three engines.** The benchmark
  opened its own Playwright session for axe right after the rendered audit.
  That audit keeps the engine's browser pool alive, and a second sync session
  in the same thread fails with "Sync API inside the asyncio loop": every
  monthly run failed before reaching axe unless `A11Y_BROWSER_POOL=0` was
  set, and the workflow set nothing. Both bench scripts now borrow a page
  from the engine's pool (`bench/browser.py`), so they run with the pool on
  and off alike. The gate is a command now,
  `python3 bench/compara.py --check results.json --expect N`: a row only
  counts with results from toolkit static, toolkit rendered and axe (an
  `engines` map in each row; `axe.rules_inapplicable` proves axe executed
  its rules). The old inline gate only checked that the toolkit found
  something, so a run could go green with axe not running. What it does NOT
  do: it does not change how pages are fetched or compared; live pages drift
  and that is still expected. Pinned in `tests/test_bench_flow.py` (new
  suite, auto-skipped without Playwright; the axe half also needs a local
  axe-core copy).
- **`bench/pr-flow.py`: regressions are compared instance by instance, and a
  failed pass is never a clean zero.** Three ways it used to under-report.
  A page going from 6 to 7 images without alt reported zero new findings,
  because the engine aggregates per signal and carries only the first 5
  element routes. With `--axe`, a failure moving from image A to image B
  reported zero new and zero fixed, because it compared rule plus count. And
  a static pass that returned an error ended as zero findings with exit 0.
  Now toolkit findings are compared per element (route in the static pass,
  example text in the rendered one) and axe per failing node (rule plus
  target). A finding at or past the carried cap is always listed under
  `insufficient_evidence` with the count delta read from the message (6 to 7
  images: 1 new, unlocatable), and `summary.inconclusive` names the tools
  and signals affected. A pass that fails still prints JSON with its
  `error` and exits 1; an opt-in that cannot run is `skipped` with the
  reason. `--rendered --axe` no longer dies with a traceback (same pool
  cause as the benchmark). What it does NOT do: routes are positional, so
  inserting an element shifts the routes of its later siblings and they read
  as moved instances; a move between two elements the report does not carry
  cannot be seen, only declared. Documented in `bench/README.md`.
- **Three static signals recalibrated: valid pages no longer get a blocking
  finding.** The gate refuses a save on any new high or medium finding, so
  each of these could block a change that fails nothing. Score-moving on
  purpose; pinned in `tests/test_audit.py`.
  - `select_auto_focus` (3.2.1): a `select` with `autofocus` and nothing else
    is no longer a finding. Measured in Chromium 147 headless: the control
    receives focus on load, the initial option stays, nothing changes. The
    signal fires only when the select also carries an inline script that
    changes the context (navigation, new window, submit, focus move) on
    focus, on selection change or on a key event, and the message names that
    script instead of asserting a screen reader behavior.
  - `role_orphan` (1.3.1): resolves `aria-owns`, as ARIA 1.2 asks (the
    element must be contained in, or owned by, its required context). An
    `option` owned by its `listbox`, directly or through a `group` the
    listbox owns, is no longer an orphan. In the other direction a
    `treeitem` inside a `group` that lives outside every `tree` is now
    flagged: a `group` only counts as a step and needs its own context (`tree`
    or another `treeitem`). The context table follows ARIA 1.2 (`menuitem`
    and `option` accept `group`; `menu` is no longer accepted as a parent of
    `listitem`). The example is language-neutral, `role="option":
    group/listbox`, where English reports used to carry Spanish text.
  - `skip_broken` (2.4.1): the fragment is percent-decoded before looking
    for the id (`#secci%C3%B3n` reaches `id="sección"`) and the classic
    `<a name="...">` target counts (both measured in Chromium 147). The
    example limit now cuts between skip links instead of in front of them: a
    broken skip link that comes after 12 ordinary internal links is
    examined.
  The three findings now carry element paths. What it does NOT do: handlers
  attached from external scripts are invisible to the static pass (the
  rendered pass measures those with `focus_navigates` and `input_navigates`),
  and implicit roles (`<li>` outside a list) stay out of `role_orphan` on
  purpose.
- **`a11y_wcag3_preview`: a failed source audit stays failed.** A rendered
  report of an HTTP 404 keeps its findings and declares the error. The
  preview used to drop that state: one mapped finding came out as a clean
  preview and the CLI exited 0. The preview now carries the source `error`,
  `http_status` and a `source_error_note` in both languages; the mapping is
  kept so the findings can still be read; MCP marks the result `isError`
  and the CLI exits 1 for `--from-audit`, as it already did for `--url`.
  What it does NOT do: no score and no claim, as always.
- **Document screening: two gaps closed.** DOCX: every member the screening
  reads goes through one capped reader. `word/document.xml` and
  `word/styles.xml` passed a check up front, but `word/_rels/document.xml.rels`
  was read without it, so a relationships member above the intake cap got in.
  PDF: the PDF/UA declaration is read in both of its XMP serializations, the
  attribute (`pdfuaid:part="2"`, the only one read before) and the element
  (`<pdfuaid:part>2</pdfuaid:part>`). With the element form `pdfua_claimed`
  was null and a declaration contradicting its own document went unflagged.
  Pinned per variant, plus a structural pin that keeps a single ZIP read in
  the DOCX module.
- **README (both languages): one coverage sentence aligned.** The "Honesty,
  built in" section said "automation covers 87% of the 55 A/AA criteria". It
  now says what the introduction and the coverage table say: 48 of the 55
  A/AA criteria (87%) carry at least one automated signal, and the rest
  needs a human. A gender agreement typo in the Spanish introduction is
  fixed. No number changed.
- **`a11y_wcag3_preview`: the criterion-to-outcome map, placed row by row
  against the published draft.** Seven rows sent findings to a guideline the
  draft does not put them in: 1.4.13 hover/focus content sat under Expected
  behavior (the draft places it under Input operation), 1.4.1 use of color
  under Text appearance (its home is Single sense), and the same for 1.3.3,
  2.1.4, 2.2.2, 2.5.3 and 3.3.7. All seven re-homed. Two rows gained their
  direct home next to the existing one (2.4.1 bypass blocks also under
  Structure, 2.5.1 pointer gestures also under Input operation) and two more
  gained the provision that actually matches (1.3.5 also under Avoid
  exclusionary cognitive tasks, 1.4.5 also under Text-to-speech). Three
  criteria the September 2026 draft has no provision for (2.5.8 target size,
  2.4.5 multiple ways, 3.2.2 change of context on input) used to be grouped
  under unrelated outcomes: they now go to a new `no_equivalent` list
  (`counts.findings_no_equivalent`, `no_equivalent_note`), so nothing is
  dropped and nothing pretends the draft covers it. Same pattern as the
  ingest checks: verified against the source and pinned by the test (a
  placement table in `tests/test_wcag3.py`). What it does NOT do: no score,
  tier or claim, as always; no provision-level type (core/supplemental) yet;
  "no equivalent" is this toolkit's reading of the draft (the target size
  case matches the Working Group's own issue #808) and is re-checked on every
  re-baseline. Score-neutral: the preview never scores.
- **README (both languages): the honest-axe framing.** A short paragraph now
  opens the capability table: axe-core is the reference engine for automated
  rule detection and this toolkit does not try to out-rule it; it competes on
  the loop the reference set leaves open (local audit, exact element,
  reproduced regression, evidence a human signs), and every table row is
  reproducible from the repository (`bench/`). The coverage claim gained the
  defensible precision "at least one automated signal" (pinned), and the
  budget CLI line carries the adoption message: legacy debt does not block,
  adopt CI today and don't let accessibility get worse while you pay it
  down. Spanish README is a full sibling, as always.
- **`blank_no_warning`: title no longer counts as the new-window warning**
  (in both the static and rendered passes). A tooltip only appears on
  hover: keyboard-only users never see it, and the requirement exists for
  exactly them. What still saves a `target=_blank` link: visible text,
  aria-label (the screen reader announces it) and the alt of an inner
  image. Score-moving on purpose; pinned all three ways.
- **`bench/pr-flow.py` — the regression-flow measuring harness** (the
  piece the external review asked for): give it before/after snapshots of
  a page and it reports, per tool, which findings are NEW (the regression
  gate signal) and which disappeared, with toolkit static always on,
  rendered and axe as opt-ins that degrade with a notice. Verified live:
  an introduced missing-alt regression shows up as new with the score
  delta (98 → 86) and exit 0 (this measures; the budget gate decides).
- **Document screening, the six-signal batch (DOCX 3 + PDF 3):**
- **`docx_fake_list` (1.3.1, medium)** — bullets or numbers typed as text
  instead of a real Word list (no `w:numPr`): screen readers announce
  neither list nor item count. Threshold: 2+ consecutive bullet-glyph
  paragraphs, or 3+ consecutive numbered ones incrementing by one (dates
  like "1. Januar" fail the increment rule and stay out; real Word lists
  are exempt by construction).
- **`docx_heading_skips` (1.3.1, low)** — heading level jumps (Heading 1 →
  Heading 3) flatten the navigation pane. Levels come from direct
  `HeadingN` pStyles or from styles.xml name resolution (localized Word
  writes numeric styleIds whose name is "heading N"/"Encabezado N"); TOC
  styles are skipped. The report now exposes `heading_levels`.
- **`docx_generic_link` (2.4.4, medium)** — hyperlink text without purpose:
  a generic label appearing 2+ times ("click here"/"pincha aquí"), the raw
  target URL as display text, or an image-only hyperlink whose docPr has no
  description. Targets resolve through word/_rels/document.xml.rels.
- **`pdf_table_no_header` (1.3.1, medium)** — tagged tables with `/S /TD`
  cells and zero `/S /TH`: the table sits in the tag tree with no header
  row for the reader to announce columns.
- **`pdf_no_heading_tags` (1.3.1, low)** — tagged, 3+ pages, zero H1-H6 and
  no role-map to them: heading navigation does not exist. Low and
  review-worded on purpose: a letter or brochure without headings is
  legitimate, the message says so. Exempts form documents.
- **`pdfua_contradiction` (1.3.1, high)** — the XMP declares
  `pdfuaid:part` while language, title or tagging are missing: the seal
  contradicts its own document. The report exposes `pdfua_claimed`
  (None or the part number) and `tag_counts` for every PDF.
- All pinned with synthetic DOCX/PDF fixtures built by the suite itself
  (the repo had no document fixtures): 7 DOCX cases and 6 PDF cases,
  positive and exempt, plus the clean-document baselines updated to carry
  real structure.
- **MCP protocol negotiation + structuredContent:** the server now supports
  2024-11-05, 2025-06-18 and 2025-11-25 and negotiates per the spec — a
  supported requested version is answered as-is, an unknown one gets our
  latest. Tool calls in a 2025-06-18+ session return the result object as
  native `structuredContent` alongside the text (clients no longer parse
  JSON out of a text block); 2024-11-05 sessions stay text-only, byte
  compatible. Verified over real stdio: modern session (negotiated + native
  == text), old session (text only), unknown version (latest answered).
  What it does NOT do: per-tool `outputSchema` declarations (the 37 tools
  keep their JSON shapes undocumented in the schema layer) and batching
  remain out.
- **Five additions closing the external-review gap:**
- **`role_orphan` (1.3.1, medium)** — explicit widget roles without their
  required container: role=listitem outside a list, menuitem outside
  menu/menubar, option outside listbox, tab outside tablist, treeitem outside
  tree/group. Parents count by explicit role OR implicit element (ul/ol =
  list). Explicit roles only — implicit `<li>` outside lists is a different,
  noisier family left out on purpose. This is the gap the external
  comparison caught (a role=listitem outside a list that axe flagged and
  both toolkit modes missed). Narrowed before release
  (aria-owns resolved, group context validated, table per ARIA 1.2): see the
  calibration entry above.
- **`skip_broken` (2.4.1, medium)** — skip links whose fragment target does
  not exist (failure F89): the bypass mechanism aims at nothing and the user
  stays trapped in the repeated navigation. Skip-vocabulary links only
  (the 3e12e1 pattern); a broken footnote anchor is a different, lesser
  issue and stays out. Narrowed before release (fragment
  decoded, `<a name>` targets, limit applied to skip links only): see the
  calibration entry above.
- **`select_auto_focus` (3.2.1, medium)** — a select carrying autofocus: in
  the screen reader forms mode, arrow keys change the committed option
  without the user intending it. Narrowed before release (the
  attribute alone is not a finding; it needs a context-changing script): see
  the calibration entry above.
- **`autocomplete` (1.3.5) now covers password fields** — current-password/
  new-password tokens were missing from the applicability set; the auth
  bundle is complete.
- Pins cover the five positive cases and the clean page (password with the
  right token, select without autofocus, listitem inside ul and inside
  role=list, skip link to an existing id, broken non-skip anchor exempt).
- **The monthly benchmark can no longer false-green** (external review,
  2026-11-23): a Playwright/engine failure inside `bench/compara.py` used to
  land as an `{'error': ...}` row with exit code 0, and a failed rendered
  pass looked like "zero findings". Now an engine error raises inside the
  comparison, failed rows carry `failed: true`, the JSON still prints for
  the workflow's post-check, and the process exits 1 with a stderr summary.
- **Two message calibrations from the same review** (the wording claimed
  broader failure than the evidence shows): `aria_level_gt6` now states the
  value is valid ARIA, Chromium exposes it as-is, and the documented JAWS
  downgrade is the reason to verify; `alert_polite` now states the explicit
  polite silences the role's implicit assertive (Chromium behavior) and the
  risk is reader divergence, not undefined behavior. Same signals, same
  severity, honest claims.
- **README coverage numbers reconciled**: the round-4 boundary (48/55, 87%,
  7 manual-only with the derivation note) had left a stale "4 manual-only"
  paragraph in the EN file and a 51/93% intro line in the ES file; both now
  match the pinned claim in both languages.
- **Three static signals (4.1.2 / 1.3.1):**
- **`nested_interactive` (medium)** — an interactive element inside another
  interactive (button in a[href], link in button, input in button…): the HTML
  content model forbids it, the inner control is misannounced and the outer
  loses its boundary. Ancestry is read from the real element stack; plain
  a-in-a stays exempt (every browser repairs it to siblings), as are
  href-less anchors. Pinned 3 positive pairs + 3 exempt patterns.
- **`invoker_command_bad` (medium)** — `commandfor`/`command` invoker buttons
  with broken contracts: unresolved target id, show-modal/close aimed at a
  non-`<dialog>`, popover commands aimed at an element without the `popover`
  attribute. Validated post-parse (the target may come after the button),
  same IDREF rigor as the aria-ref checks. Pinned 3 broken + 2 clean.
- **`aria_level_gt6` (low)** — headings (h1-h6 or role=heading) carrying
  aria-level above 6: heading levels end at 6, screen readers downgrade the
  value and the announced hierarchy stops matching the written one. Pinned
  both branches.
- **`accessibility_statement` report data (a11y_audit_url/html):** detects and
  lists visible links to the site's accessibility statement — vocabulary in
  es/en/gl/pt/de/nl/sv/fi (both word orders plus the Dutch/Swedish/Finnish
  compounds), max 3 links with text+href. Directive (EU) 2016/2102 art. 7 and
  its national transpositions (e.g. RD 1112/2018) require the statement
  linked, so audits of conformance need this verifiable — but no WCAG
  criterion dictates it: reported as data with an absence note, never a
  finding. Pinned 6 languages + clean-negative-with-note.
- **`text_render` / `ocr_layer_only` report data (PDF screening):** the
  content-stream scanner now tracks the `Tr` text render mode per text-showing
  op; when EVERY op draws in mode 3 (invisible), the visible content is
  imagery — an OCR layer or an invisible-font text layer — and the report
  carries the counts plus a review note (tagging/alternatives of the scan,
  invisible layer announcing text nobody sees). Data, not a finding. Pinned
  pure-invisible vs mixed synthetic PDFs.

## 5.32.0 — 2026-11-23

- **Static audit patterns.** Added signals for interactive anchors without
  `href`, nested `main`, bullet-and-break lists, polite alerts, conflicting
  `lang` / `xml:lang`, and broken `headers` references. Table validation
  checks every ID against its own data table, keeps nested and consecutive
  tables separate, and locates the affected cell. These HTML and ARIA
  patterns support review of rendered behavior.
- **Trace input validation.** Capture treats an HTTP 4xx/5xx from its first
  load or a scripted `goto` as an error. The diff CLI exits 1 for unreadable,
  invalid or failed captures, and 2 for regressions. Empty or malformed
  dialog evidence is inconclusive. The focus verdict still applies to valid
  captures with inconclusive dialog evidence.
- **Compact routes and one-pass annotation.** Store parent links and
  individual segments, and build CSS paths as findings need them. Audit
  and annotation now share the same route parser, including implicit
  `tbody`. Markup insertion joins slices in offset order, preserving all
  source text outside the marks and assigning IDs in finding order.
  Routes from older reports that omit an implicit `tbody` remain usable. See the
  [annotation and trace recipes](docs/cookbook.md#15-locate-a-broken-table-header-in-the-original-html)
  and the [local measurements](bench/README.md#local-parser-and-annotation-measurements).
- **Optional dialog-state regression gate for trace diff (issue #16,
  @AkiyamaKira2003).** `trace --capture-dialog-state` records, after each
  step, the minimal non-sensitive modal state (count of open
  dialog/alertdialog[aria-modal] + dialog[open] elements, and whether focus
  is inside one — never content, ids or text); `trace diff
  --gate-dialog-state` opts into comparing it. The exact gap the reporter
  demonstrated: identical focus sequence (opener → inside → opener) while an
  Escape leaves the modal open in the candidate build — focus-only diff
  says ok. With the gate: same actions + same focus + diverging modal state
  = regression (ok=false, exit 2). Missing evidence (either trace not
  captured with the flag, a step whose dialog state is absent) or diverging
  action sequences read INCONCLUSIVE — never a false PASS, and never
  blocking: ok stays decided by focus unless the gate has solid evidence of
  divergence. Focus-only comparison remains the untouched default. Verified
  with the reporter's own two fixtures in Chromium (reference closes on
  Escape, regression returns focus to the opener but keeps the modal
  visible): identical focus traces, gate reports the divergence at the
  Escape step. Visibility filter measures `getClientRects()` — a `hidden`
  dialog whose CSS pins `position:fixed` still counts as closed.
- **A11Y_BROWSER_POOL=0: opt-out del pool para hosts multihilo.** Vendorear
  5.31.0 en a11y.es destapó el límite real del pool de la ronda 1: deja un
  event loop asyncio CORRIENDO en el hilo que lo crea — el servidor MCP
  (single-thread, proceso exclusivo) convive bien, pero un host que mezcla
  su propio Playwright síncrono o atiende en threadpool (FastAPI) no puede.
  Con la variable a 0 el motor vuelve al ciclo por llamada (el modelo
  pre-pool): cada auditoría crea y cierra SU navegador.

## 5.31.0 — 2026-11-22 (ronda 7: verificación de v5.30.0)
- **External review, ROUND 7 — VERIFICATION PASS (2026-11-22, on v5.30.0):
  the reviewer re-ran the 44 suites and every original case.** Most fixes
  confirmed; the partials and stragglers below are now closed, starting with
  the one the reviewer ranked first: the end-to-end HTTP contract.
- **The HTTP false-green is dead at every layer (P1):** a rendered 404
  carried a note but score 100 and exit 0, the pack marked 19 criteria
  not-flagged and budget said ok — and the rendered report kept the
  REQUESTED URL after a redirect while the crawler resolved the first
  page's links against it. Now: a 4xx/5xx response carries a
  machine-readable `error` (the content is still audited and embedded), so
  the CLI exits 1, budget refuses the report and the evidence pack counts
  nothing as covered — by contract, not by prose. The rendered report's
  `url` is the FINAL page (requested_url kept), and the crawler resolves
  and reports the first page against its final URL too.
- **`versionar` no longer mistakes a LOCAL tag for a published release:**
  the retry check now asks the REMOTE (`git ls-remote --tags origin`) — a
  tag created by an attempt that failed after tagging, or in a repo without
  a remote, resumes the full gate instead of printing "published" and
  exiting 0.
- **`contrast-dom --walk` dark pass keeps its own unparsed counter:** the
  dark summary now reports its own `unparsed_colors` (a display-p3 color in
  dark mode vanished with "zero unmeasured" before).
- **The ACT claim tells the truth (doctrine "cobertura verdad"):** the
  badge and both READMEs said 20/20 rules "consistent" while the published
  report contains 82 outcome divergences in 16 rules. The public claim is
  now two separate numbers: **134/134 expected failures detected (zero
  missed failures)** and **273/355 exact outcome match (77%)** — the
  divergences are passed↔inapplicable applicability edges, never a missed
  failure; the summary's per-rule ✓ is relabeled to what it means.
- **PDF streams decode by their DECLARED filters (P1 leftovers):**
  uncompressed content and the ASCII85→Flate chain now decode (the filter
  list comes from the stream's OWN dictionary — a window over neighboring
  dicts applied Flate twice and killed valid streams); RunLength/LZW/DCT
  are declared unconvertible, never silently skipped. Both variants now
  measure the low-contrast gray the direct Flate version always caught.
- **Static-engine stragglers:** a button inside `inert aria-hidden` no
  longer reports as focusable-hidden (the DOM collector skips the inert
  subtree); a heading with an UNKNOWN role (`role="bogus heading"`) keeps
  its heading semantics — only a VALID different role replaces them; the
  corpus evaluator declares `incomplete` based on the SUBMISSION's placebo
  pages (the corpus's own placebos made a control-less submission look
  complete) and reports `control_pages_evaluated`; 2.4.5 index/related
  detection broadened to word substrings in the last path segment
  (`/blog/index.php`, `/articulos-relacionados`).
- **Widget/measurement stragglers:** a text-only element clipped by its OWN
  overflow:clip box is measured with a Range (children-rect comparison
  never fired for paragraphs without child elements); all dialog handles
  are captured BEFORE any closing (closing the first dialog re-indexed the
  visible list and the second went untested); a 3.2.2 advisory only counts
  when its text actually talks about navigation/change («Choose a region»
  no longer exempts a silent redirect).
- **Still open (carried):** parser path memory O(depth²), network
  isolation for rendered mode, crawl attempt budget, one-pass annotate,
  `auth_state` in disprove.

## 5.30.0 — 2026-11-22 (revisión externa: seis rondas sobre edfcc21)
- **External review, ROUND 6 (2026-11-22, same audited commit): the widget
  audit could approve keyboard-dead controls and accuse working ones.** Every
  case reproduced in Chromium with local HTML before the fix.
- **Disclosures and menus are tested with the KEYBOARD (P1):** the pattern
  audit only click()ed — a `div[role=button]` disclosure that flipped
  aria-expanded on mouse clicks passed while Enter did nothing, and a menu
  button that flipped the attribute without ever SHOWING the menu passed too.
  Disclosures now activate with Enter/Space on the focused control (new
  signal `pattern_disclosure_keyboard_dead`, 2.1.1 high, for mouse-only
  ones) and "open" means the PANEL (aria-controls) becomes visible, not an
  attribute flip; menu buttons open via Enter/ArrowDown/Space with the same
  visibility requirement.
- **Dialog tests walk the whole cycle and pin the dialog (P1):** a modal
  with two buttons let focus escape on the second Tab and passed (the test
  pressed Tab once); and after closing one dialog the re-resolving locator
  pointed at the next one and accused it of not closing. Handles are pinned
  per dialog and the focus cycle runs forward (2×stops+3, capped) and back
  (Shift+Tab).
- **Sliders pick the direction from the value:** a slider sitting at max
  failed because the test pressed only increment keys; ArrowLeft/Down are
  tried at the ceiling (and increments at the floor).
- **Combobox popups are the control's own:** Escape closing the combobox's
  popup was called a failure because an unrelated listbox stayed visible;
  visibility binds to aria-controls now (fallback: expanded state).
- **Tooltip tests stamp node identity:** two id-less buttons made the
  tag-selector hover the first one twice and miss the second's persistent
  tooltip; a pre-existing unrelated tooltip was attributed to a button.
  Candidates are stamped `data-a11yhover=<i>`, only tooltips that APPEAR on
  activating the control count, pre-existing ones never do, and the stamps
  are cleaned up.
- **3.2.2 judges the advisory, records the observation:** a select WITH an
  aria-describedby advisory fired `input_navigates`, and only the first
  select was ever tested. Up to three selects are tried; each navigation is
  recorded per control in `select_observations` (with its prior-advisory
  state) and the finding fires only for silent navigation.
- **The ARIA monitor disconnects on close:** observers kept running after
  the panel closed (updates landing in a removed DOM node) and
  `aria-live="off"` regions were logged as announcements. Close disconnects
  every observer; off-politeness regions are skipped.
- **sr_transcript's published contract matches reality:** the docs promised
  objects with time/politeneness/role/text; the tool returns a list of
  strings plus `arbol_raw`. The description (and generated docs) now state
  the real shape — clients reading strings keep working.
- **SARIF resolves standard target and location per child report:** a PDF
  exported alone got EN clause 10.2.4.2, but inside a `reports` batch got
  9.2.4.2 (the top-level mode decided); the location said `(html)` even when
  the child carried `file`. Target, clause and artifact URI now come from
  each child; mixed batches carry distinct rule ids per clause.
- **External review, ROUND 5 (2026-11-22, same audited commit): a tool that
  acted while declaring itself read-only, and drafts whose seal didn't cover
  what they showed.** Every fix reproduced against Chromium or a local
  server, each with its pin. Still open from this round: PDF stream filter
  chains (uncompressed and ASCII85→Flate variants skip the contrast scan —
  the fix is a declared-filter decoder plus spatial text-background
  evidence, a stream-layer change with its own fixtures).
- **a11y_scroll is passive by default (P1):** the load-more fallback matched
  the SUBSTRING `load` and clicked «Download monthly report» on a page whose
  feed it did not own — while MCP declared the tool read-only. The walk now
  scrolls only and never clicks; testing the load-more alternative requires
  `interactive=true` PLUS `load_more="the exact visible text"` (full
  trimmed-text match, never substring). MCP annotations now tell the truth:
  readOnlyHint false — the tool CAN act when explicitly asked. The report
  carries `interactive` and a passive-mode note.
- **The scroll focus finding separates cause from observation (P1):** a
  STATIC feed kept the same focus start-to-end and the audit's own scrollTo
  took it off-viewport — and `scroll_focus` fired. Off-viewport is now a
  finding only when the feed GREW (new content left a quiet focus behind);
  the report records `focus_tracking` (lost / offscreen / feed_grew) so the
  test-induced scroll is distinguishable from a real 2.4.3 concern.
- **VPAT/OpenACR drafts bind BOTH seals (P1):** applying a confirmed scope
  changed 1.2.2 to not-applicable while both drafts kept the ORIGINAL
  pack_sha256 — a seal that didn't cover the matrix being shown. Both
  generators now carry `scope_sha256` + `derived: true` in the result, print
  the scope seal next to the pack seal in the signature (VPAT) and the YAML
  header (OpenACR), with the i18n line saying which seal covers what.
- **DOCX tables judged individually:** the first table's header hid the
  second table's missing one (global count), and `<w:tblHeader
  w:val="true"/>` — attributes! — didn't match the empty-element regex. Each
  `<w:tbl>` is checked for itself; `w:val="0/false/off"` doesn't count.
- **PDF title from the document's metadata only:** the first `/Title` of ANY
  object was read — a bookmark titled «Chapter one» titled an untitled
  document. The chain is now: the trailer's /Info object → XMP dc:title →
  (minimal PDFs without trailer) a /Title in a dict carrying metadata keys
  (Producer/Author/Creator) — bookmark dicts (Dest/Parent/Next) never
  qualify.
- **prefers-reduced-motion judged per element:** the verdict compares the
  per-element animation signatures of both passes — partial reduction (one
  stops, one keeps running) is `respects: false` + `motion.partial` with the
  survivors named (a global count said "respects" with an animation still
  live); CSS-paused animations count as controlled (`paused_css`); and an
  element with one infinite and one finite animation (iterationCount is a
  LIST) counts.
- **Text spacing compares before and after, container included:** a single
  post-injection measurement flagged paragraphs clipped BEFORE the change
  and missed others. The check snapshots clip state (own box or any
  overflow:hidden/clip ancestor) before injecting the WCAG overrides and
  reports only the NEWLY clipped — `overflow: clip` included.
- **External review, ROUND 4 (2026-11-22, same audited commit): two failures
  that could invalidate a whole audit, plus rule and evidence fixes.** Every
  fix was reproduced against a local server or Chromium before landing, each
  with its regression pin. Still open from this round: the parser's full-path
  strings (O(depth²) memory on 1,200-deep chains — parent refs + lazy
  materialization is the fix, a parser refactor), and the "decorated
  headings" case (could not be reproduced without the reviewer's fixture).
- **The audit now says WHICH page it actually looked at (P1):** `/account`
  redirecting to `/signin` scored 100 "under /account", and a rendered HTTP
  404 scored 100 as if it were the requested page. Every static and rendered
  report now carries `http_status` and — after a redirect — `requested_url`
  plus a `redirect_note`; error responses get an explicit `http_error_note`.
  The crawler resolves relative links against the FINAL URL of each page
  (it used the queued one, visiting wrong paths and undercounting the crawl)
  and dedupes redirect landings. CI consumers can finally tell an audited
  page from an error response.
- **2.5.3 Label in Name compares against the EFFECTIVE name (P1):** the rule
  compared the visible text with `aria-label` while the browser names the
  control via `aria-labelledby` — correctly-named buttons were penalized and
  the inverse case (labelledby diverging from visible text) passed at 100.
  The verdict is now computed post-parse over the accname-precedence name
  (labelledby > aria-label; content-named controls pass trivially), and the
  icon-font exemption only covers single-token controls (a ligature like
  `shopping_cart`), never a two-word text button. All four reviewer cases
  pinned.
- **Published coverage now derives from emitted signals:** the README claimed
  1.2.5, 1.4.11 and 3.2.4 as "with automated signal" — none has one (the
  audio-description absence fires under 1.2.3; 1.4.11/3.2.4 are
  heuristic-only). Coverage drops to the true **48 of 55 (87%)** in both
  READMEs, the three move to the manual column with their reasons, they left
  `MODES_BY_CRITERION` (a static-only pack can no longer clear them), and
  the invariant test now pins the claim AND forbids the phantom ranges.
- **Name/role honesty in the static engine:** an empty `<label>` no longer
  names a field (Chromium exposes it unnamed — `field_label` fires again);
  control names come from VISIBLE text only (`display:none` text never
  contributed to accname; `.sr-only` clip text still does); subtrees under
  `inert` are non-interactive and out of the a11y tree (a button inside
  `inert` is no longer "focusable").
- **3.2.3 judges the ORDER of repeated navigation:** comparing nav-link SETS
  missed two swapped links and fired on a contextual insertion that moved
  nothing. The parser now records nav order; the rule compares the sequence
  of SHARED links per page pair (≥2 shared), so swaps fire and insertions
  don't. A substituted link (only one shared) is outside the criterion's
  letter — the old pin that enshrined set-drift was rewritten.
- **2.4.5 accepts more ways:** an index/TOC/related-links page counts as a
  way to find content (the rule only looked for search/sitemap and fired on
  sites with an index); when neither search nor sitemap shows up in a small
  sample, the finding drops to low and declares its evidence partial.
- **1.3.5 evaluates applicability and coverage separately:** a recipient
  email (`to_*`, `recipient*`, `destinatario*`…) is not the user's own data
  and is exempt; `autocomplete="off"` (or `on`) no longer counts as coverage
  — per ACT 73f2c2 those tokens don't identify purpose.
- **Cross-engine verdicts are symmetric:** diff is directional and pair
  order came from engine names — a stop missing in one engine read
  "removed" (blocks) and in the other "added" (didn't), and a reorder plus
  an addition slipped through. The engines pair verdict is computed here in
  both directions (`missing_in_either`) and the ORDER of shared stops is
  judged independently of adds/removes (`order_diverged`).
- **An empty journey can never seal a pass:** `steps: []` + `completed:
  true` returned pass with 100 — nobody walked, nobody looked. It is now a
  structural fail at 0, and the corpus evaluator declares itself
  `incomplete` when a submission carries no control (placebo) pages, because
  "zero false positives" is unfalsifiable without them (the reviewer's
  re-score without the three controls still shows 100% kills / 0 FPs).
- **Fingerprint serialization is collision-free and versioned:** the classes
  view joined tokens with dots, so `class="alpha.beta"` and
  `class="alpha beta"` produced the same view, and an attribute value with
  spaces could read as two attributes. Lists and pairs are now JSON-quoted
  and the report carries `serialization: classes-and-attrs-json-2`.
- **External review, ROUND 3 (2026-11-22, same audited commit): autofix and
  WebVTT prioritized as asked — three P1s plus five confirmed accuracy
  fixes.** Every fix was reproduced against real behavior (Chromium, a local
  HTTP server) before landing, and every fix carries its regression pin.
- **autofix no longer changes which submissions are possible (P1):** the
  injected error layer set `noValidate` and only checked DESCENDANT fields —
  a "Guardar borrador" button with `formnovalidate` stopped submitting, and a
  required field associated via `form=` outside the tree let empty submits
  through. The layer now replicates native semantics exactly: it captures the
  original `novalidate` state BEFORE touching anything (assigning
  `noValidate=true` reflects into the attribute — the first draft guarded on
  its own footprint), honors `formnovalidate` on the submitter via
  `ev.submitter`, and walks `f.elements` (form-associated included). Pinned
  end-to-end in Chromium against a local server: the draft button submits,
  the empty required submit is blocked with a message + aria-invalid, and the
  external field is validated. A fragment without `</body>` now gets the
  script appended at the end instead of declaring the layer applied with
  dangling references.
- **`a11y_vtt_check` accepts `text/vtt` (P1):** the tool borrowed the HTML
  downloader's MIME allowlist and rejected captions served with the format's
  own standard MIME (`err_not_html`). It now passes `accept_ct=('text/vtt',)`
  — the plumbing existed. Pinned with a REAL local HTTP server serving
  `Content-Type: text/vtt; charset=utf-8`; the old suite never saw it because
  it substituted the downloader.
- **Contrast thresholds judge the EXACT ratio (P1):** `pair` and
  `contrast-dom --walk` rounded to 4.50 before the verdict and approved
  #557e7d on white (4.499934646:1) — below the WCAG threshold. Both now
  compare the exact value and round only for display; when rounding masks the
  verdict, `ratio_exact` travels alongside so the reader sees why. The DOM
  audit already judged exactly. The old pin that enshrined display=verdict
  coherence was rewritten to pin the standard's side.
- **Forms (3.3.1) measurement honesty:** a pre-existing alert UNRELATED to
  the form cleared a silently-failing submit (only alerts that are NEW after
  the submit count now — same before/after doctrine as describedby);
  `aria-invalid` alone no longer counts as error identification (the
  criterion demands text — it marks state, doesn't explain it); and a form
  with no fillable-invalid field (checkboxes/radios only) now emits the new
  scope-review signal `form_untestable` (low) instead of a silent 100.
- **Keyboard traps longer than 12 stops are detected:** the cycle detector's
  fixed period cap of 12 let a 13-stop trap burn the whole Tab budget with
  no finding; the cap now derives from the observed sequence (len/2, with
  the two-full-repetitions guard), and a page that exhausts the step budget
  without completing a circle declares `cycle.budget_exhausted` instead of
  implying "no trap".
- **`color(srgb …)` is measured (CSS Color 4):** Chromium returns computed
  colors in that syntax for modern declarations and all three DOM parsers
  (audit, walk, hover) silently skipped them — `color(srgb .6 .6 .6)`
  measured nothing while the same color as `#999` failed at 2.85:1. All
  parsers convert srgb-space colors now (percent and `/ alpha` included);
  unconvertible color spaces are COUNTED and declared (`unparsed_colors` in
  the DOM report and the walk summary) — never silently dropped.
- **EARL keeps the page-finding pair in crawls:** a crawl with a clean cover
  and an `img_no_alt` on /gallery attributed the failure to the cover URL.
  Findings from nested page reports now carry their own page's URL (with the
  evidence-pack precedence: non-empty top-level findings are the re-verified
  copies).
- **WebVTT coverage by union, inverted cues rejected:** two cues overlapping
  0-5s in a 10s video counted as 10s captioned; a cue with inverted
  timestamps produced −8s and a bogus "too fast". Intervals are validated
  (`end <= start` → malformed, excluded from every measurement) and coverage
  plus `captioned_seconds` are computed as the union of intervals.
- **External review, ROUND 2 (2026-11-22, same audited commit): two more
  ways CI could go green when it should fail, a privacy leak in exported
  traces, and five accuracy fixes.** Every finding was reproduced or read in
  code before the fix; every fix carries its regression pin.
- **A failed audit no longer passes the budget or rewrites the ledger (P1):**
  feeding `budget` a report with `error` returned exit 0 and declared the
  whole baseline resolved; `ledger record` moved every active signal to
  "resolved". Both now refuse failed reports (error + exit 1), a partially
  failed crawl compares its good pages and declares `pages_failed`, and the
  ledger keeps the last valid state untouched.
- **The GitHub Actions example no longer swallows the gate (P1):** the
  budget step piped through `tee`, and Actions' default shell returns tee's
  exit code — a red gate (exit 2) went green. The step now runs with an
  explicit `shell: bash` + `set -o pipefail`.
- **Focus signatures no longer export form values (P1, privacy):** the
  shared focus key fell back to `input.value` with no type filter, so a
  field without id/name could carry typed data (passwords included) into
  exported snapshots/traces/engine matrices. The signature now reads values
  only from button-type inputs (their value is the static label) — the same
  rule the element collector already followed. String-pinned.
- **`init` refuses to clobber an unreadable Claude config (P1):** a JSON
  read error used to continue from `{}` and overwrite `.claude/settings.json`
  — permission rules included. Now: clean error, original file untouched,
  and valid installs write atomically (tmp + rename).
- **Retrying a failed release resumes instead of faking success (P2):** a
  failed `versionar.py` run left the files bumped; retrying the same version
  printed "nothing to do" and exited 0 without running any test. Now the
  same-version-no-tag case resumes the full gate and, with `--tag`, the
  publish; only an existing tag means genuinely done.
- **`disprove` re-verifies rendered reports under their ORIGINAL color
  scheme:** a dark-theme contrast fail re-checked under light came back
  "rejected" (88→100 with the page untouched). Reports that don't record
  their `color_scheme` now come back `not-rechecked` instead of rejecting
  findings nobody re-checked under the right condition.
- **The focus walk no longer truncates on duplicate names:** the secondary
  "signature repeats" stop ended the walk at the SECOND of two same-named
  controls (Edit, Edit, Continue → one stop). Only the stamped first element
  (node identity) closes the circle; the cap remains the safety net.
- **New review signal `focus_static_indicator` (2.4.7, low):** a permanent
  border/shadow used to count as a focus indicator because the heuristic
  only looked at the focused state. It now compares rest vs focus: an
  appearance that does not change is flagged as ambiguous (review —
  programmatic focus can't trigger :focus-visible) instead of silently
  passing; real :focus outlines and fully bare controls behave as before.
- **`scope` flattens crawls before collecting evidence:** mixing a site
  crawl with standalone pages left the crawl's nested features uncounted
  and scope proposed excluding captions/forms criteria the sample actually
  contained. Same flattening doctrine as the evidence pack; error reports
  contribute nothing.
- **`locate` understands native labels and emits browser-resolvable
  routes:** a field wrapped in `<label>` now exists by its visible name
  (implicit and `for=` labels, same resolution as the auditor), and paths
  crossing `<table>` reflect the implicit `<tbody>` browsers insert —
  `table>tr` selectors matched zero elements in Chromium before.
- **`diff` focus comparison builds each set once:** O(a·b) rebuilds per stop
  took 646 ms at 4,800 stops; precomputed sets do it in under 1 ms with the
  same resulting order.
- **External review triage (2026-11-22) — the three P1s and the cheap P2s,
  all verified in code before touching anything.** What this does NOT do:
  the ACT-consistency claim republishing, the crawl attempt-budget and the
  one-pass annotate insertion stay open (the review's "Mejoras" section —
  each needs its own verified numbers before touching public claims).
- **Browser pool owns its driver (P1 — "Event loop is closed"):** every
  rendered tool used to open `with sync_playwright()`, park the browser in
  the pool and let the with-block kill the session that created it — the
  orphaned object (stale `is_connected()`) poisoned every later MCP call
  after an authenticated audit. Now the pool starts, owns and closes
  Playwright and the browser TOGETHER (`_close_pool` on recycle + atexit),
  audits only close their own page/context (`_pooled_page`), and the driver
  dies once per process instead of leaking per call. Pinned by
  tests/test_pool_lifecycle.py: sr-transcript+auth → dom+auth → dom →
  reflow+auth → recycle, all in ONE process.
- **Evidence pack: coverage is derived from what actually ran (P1):** the
  matrix used to mark 34 criteria `not-flagged` with ZERO reports, an
  error-only report counted as coverage, and a clean rendered audit cleared
  2.1.2/3.3.1/3.3.3 — criteria only a11y_keyboard/a11y_forms can test. Now
  `not-flagged` requires an ACCEPTED report (no `error`) of a mode that can
  signal that criterion; everything else is `not-run` with a note naming the
  missing tool. Single source: `MODES_BY_CRITERION` (a11ycrit), re-derived
  from the emission points by test_solido — the derivation corrected six
  criteria where the journey friction catalog testifies and the first draft
  missed. Sample pack re-emitted (30→29 not-flagged, 16→17 not-run);
  evidence-pack-schema.md sharpened. VPAT/OpenACR mapping unchanged
  (not-run already mapped to not-evaluated).
- **npm launcher isolated from the audited project (P1 — hijack via CWD):**
  the launcher ran `python -m` from the caller's working directory, so a
  module named like the engine inside the audited project shadowed the
  bundled one and ran with the user's permissions (VS Code launches the bin
  from the workspace root). Now Python runs the bundled bootstrap in
  isolated mode (`-I`: no CWD on sys.path, no env-var paths, no user site)
  and the engine loads by absolute package path. Pinned end-to-end:
  test_npm_wrapper runs the real bin from a hostile CWD with a planted
  `a11y_toolkit.py` — the bundled engine must win and the plant must never
  execute.
- **a11y_reflow honors auth_state (P2):** the parameter existed and was
  ignored — the login screen scored 100 because the cookie never rode along.
  The session context now carries the viewport; the CLI gained
  `--auth-state`.
- **CLI exit codes: execution failure ≠ accessibility finding (P2):** dom,
  reflow, forms, kbd, hover and `audit --file` could return 0 with an error
  in the JSON — a false green for anything gating on the exit code. They now
  return 1 on execution errors (contrast-dom already did); findings still
  don't block (that's guard/budget's job).
- **DOCX intake cap (P2):** ZIP members are checked against their declared
  `file_size` (40 MB) before decompression — hostile-document ingestion no
  longer unzips without a limit.
- **Self-audit calibration (the dog ate its own homework):** deploying 5.29.0
  to a11y.es ran the site through its own new engine and /checklist surfaced
  two findings, both calibrations not regressions:
  - `heading_quality`: «SVG» added to `_SHORT_HEADINGS` — a technical-acronym
    section title, same class as the already-whitelisted CSS/API/FAQ.
  - `sensory_text` (1.3.3): QUOTED fragments («...», "...") are mentions, not
    instructions — /checklist cites the anti-pattern «el botón de la derecha»
    to teach exactly that; the search now strips quoted spans before matching,
    same principle as the template spellchecker's `_sin_citas`. Real
    instructions still fire (pinned both ways).

## 5.29.0 — 2026-11-18
- **Two new static signals, three verified overlay vendors, one rendered
  data block:**
- **`heading_role_removed` (1.3.1, medium)** — any explicit role OTHER than
  `heading` on an h1-h6 REPLACES its heading semantics (first rule of ARIA):
  the heading silently vanishes from
  screen-reader heading navigation, which is how 71.6% of SR users find
  information first (WebAIM SR Survey 10). The engine previously still
  COUNTED such headings; now it stops counting them and flags each one
  (h2 role=button, h2 role=link…), with the correct pattern in the
  remediation (the control goes INSIDE: h2 > button). role=none/presentation
  stays silent (author intent), template/hidden headings stay out. Pin:
  4-heading fixture where exactly the role=button one fires and level skips
  are no longer computed through the replaced heading.
- **`text_spacing_important` (1.4.12, medium)** — inline styles with
  letter/word/line-height set to `!important` block the user's own text
  spacing overrides: mechanical failure, zero ambiguity, straight from ACT
  rules 24afc2/78fd32/9e45ec (each ships test cases). First signal ever for
  1.4.12 — and the release-curation pass caught a phantom: the README's
  compact ranges had listed 1.4.12 as covered for weeks WITHOUT a signal, so
  real A/AA coverage was 50 while the claim said 51. With this signal the
  long-claimed **51 of 55 A/AA (93%)** becomes true for the first time
  (partition now pinned by test: 55 A/AA in the catalog, 51 with signals,
  4 manual-only; CRIT's 52nd entry is 3.2.5, an AAA bonus via blank_no_warning
  that the A/AA claim correctly does not count).
- **`overlay_widgets` +3** — verified against overlayfactsheet.com (which
  names 46 products but no script domains, so each domain was verified
  against the vendor's own site): Eye-Able (eye-able.com), AccessiWay
  (accessiway.com), Equally AI (equally.ai). MaxAccess, named on the sheet,
  stays OUT until its domain is verified. Report-only as ever.
- **`a11y_forms` label_focus data block** — each associated label is clicked
  once (submit-like controls excluded) and the tool records whether its field
  received focus: native behavior is spec-mandated, so a failure points at
  JS sabotaging it (preventDefault). DATA, not a finding, until real-world
  prevalence is calibrated (filter, not verdict). Limits text documents it;
  pin: fixture where the honest label passes and the sabotaged one is
  recorded.
- What this does NOT do: no rendered checks for the new signals (both are
  pure-source deterministic), no severity promotion for label_focus, and the
  remaining ACT gaps (scrollable keyboard access, table headers-attr,
  orientation, subtag consistency, ARIA owned-context) stay in the backlog.
- **publish.yml: the registry job waits for PyPI and npm** (the 5.28.0 release
  race, hit twice live: the MCP registry validates BOTH packages declared in
  server.json against their public indexes while this workflow's own PyPI and
  npm publishes are still landing — two 400 "version was not found" on a
  release where build, publish and npm all finished green, both cleared by a
  manual failed-jobs rerun once the indexes caught up): the registry job now
  polls PyPI and the npm index for the server.json version before attempting
  the publish (active wait, 8 minute ceiling, `::notice::` and proceed
  anyway if they never show — the registry stays the final authority). What
  it does NOT do: it does not merge the npm workflow into this one
  (cross-workflow `needs` does not exist in GitHub Actions) and it does not
  retry the publish step itself.

## 5.28.0 — 2026-11-17 — "the write-time gate, the known-good bench"
- **`placeholder_contrast` — rendered 1.4.3 for `::placeholder`** (placeholder
  text is guidance real users must read and the criterion does not distinguish
  pseudo-elements): `a11y_audit_dom` now reads
  the computed `::placeholder` color of every visible, enabled input/textarea
  with an empty value and audits it against the field's effective background
  with the same thresholds as text (4.5:1, 3:1 large). No author color means the
  browser's default gray is what gets painted — getComputedStyle returns it, and
  if it fails, the failure is real and visible. Same exemptions as text: disabled
  controls, image backgrounds (go to contrast_review territory), fields holding
  a value. Severity medium (supplementary text, same criterion class).
  Calibration: the TetraLogical 16-page panel stays 16/16 clean (their
  text-input placeholder is styled compliant). What it does NOT do: it does not
  flag placeholder PRESENCE (placeholder_only, 3.3.2, already exists) nor empty
  hidden fields.
- **`autocomplete_mismatch` — static 1.3.5 purpose contradiction**: when the
  declared field type and the autofill token disagree, the browser cannot
  decide the input purpose. `a11y_audit_html` now flags
  inputs whose `type` and `autocomplete` token belong to incompatible data
  families — `type=email` with `postal-code`, `type=tel` with `email`,
  `type=url` with `organization`, and the whole family tables (tel/address/name/
  misc families, deterministic, hard contradictions only). Deliberate exemptions:
  `username` is exempt everywhere (type=email + autocomplete=username is THE
  email-login pattern and is legitimate), as are password-family tokens. Only
  fires when the autofill ABNF is already valid (invalid tokens keep their own
  signal). Severity medium. Test pins the 3-of-4 case (the exempt one included).
  What it does NOT do: it does not judge rare-but-legal text combos (type=text
  accepts any token by definition) and does not touch missing_autocomplete.
- **`overlay_widgets`: four more long-standing vendors join the list**
  (each domain verified against the vendor's own site):
  `_OVERLAY_WIDGETS` gains Texthelp (Browsealoud/ReachDeck, domains
  texthelp.com/browsealoud.com/reachdeck.com), Recite Me (recite.me), User1st
  (user1st.com) and UsableNet (usablenet.com), same domain-of-script detection,
  same report-only treatment: still data for buying diligence, still zero
  findings, zero score, dedup per vendor. Test pins each new vendor. What it
  does NOT do: it does not judge (no criterion says "don't use overlays"; the
  public position stays the community overlayfactsheet.com) and it does not
  change any existing report beyond recognizing four more script domains.
- **`docs/severity-data.md` — the user-pain axis gets its source** (the
  2015-era survey-6 landmarks figure still circulates and no longer holds): a
  short doc pinning WHERE the "how much does
  it hurt" ordering comes from — WebAIM Screen Reader Survey #10 (Dec
  2023 to Jan 2024, 1,539 responses) with its exact most-problematic list,
  the quotable numbers (71.6% navigate by headings first; landmarks 3.7%
  primary method; 85.9% websites over AT; 99.8% JS enabled) and the quoting
  rules (retire the 63% landmarks figure of survey 6; never claim sample
  representativeness). What it does NOT do: it moves no score — severity
  stays calibrated against the expert benches; this informs docs, roadmap
  and panel ordering only. Linked from docs/sr-crosscheck.md.
- **`skip_target_hidden` — rendered bypass landing check (2.4.1)**: after the
  real Tab walk,
  `a11y_keyboard` activates the FIRST real skip link (skip-vocabulary text +
  existing `#id` target, same vocabulary as the static 3e12e1 pattern) and
  reports a `medium` finding when the target is still not exposed after
  activation — display:none, hidden, an aria-hidden subtree; a closed `<details>`
  does NOT fire because Chromium opens it natively on fragment navigation (the
  calibration pass caught this before the test shipped). Focus landing on the
  target is deliberately NOT required: modern browsers move the sequential-focus
  start to the fragment with or without tabindex="-1", so requiring
  activeElement==target would fabricate failures. New `skip_link` data block in
  the result; limits text documents the scope. What it does NOT do: it does not
  touch the static `no_bypass` best-practice signal, does not fire on pages
  without a real skip link (the TetraLogical 16-page panel stays 16/16 clean,
  re-verified), and SPA hash routers that swallow the navigation are honestly
  out of scope (documented in limits).
- **bench/tetra-acl — calibration against known-good components** (TetraLogical's
  accessible-components-library v1.0.0, ISC, commit-pinned): the 16 vendored example
  pages are audited by this engine and every finding is reviewed and pinned — first
  reading: 13 static findings, ALL of them the expected page-context `no_headings`/
  `no_h1` (1.3.1, the upstream examples are heading-less fragments) and zero component-
  markup noise; rendered keyboard walk + 320px reflow clean on 16/16 with Playwright.
  `tests/test_tetra_acl.py` makes the reviewed allowlist the invariant: a new signal
  firing on known-good markup fails the suite until triaged. What it does NOT do: it
  does not vendor their Gherkin scenarios or docs (upstream's, only referenced), and
  the rendered half degrades to static without Playwright, like test_engines.
- **`lang_invalid` — the complete ISO 639-1 table** (FP from the 2026-11 external
  review: valid BCP-47 tags gd, eo, yi were rejected because the v3-era hand list
  carried only 77 of the registry's codes): `_LANG_CODES` now embeds the complete
  two-letter language set straight from the canonical BCP-47 source, the IANA
  language-subtag-registry (File-Date 2026-09-17): 190 subtags, deprecated ones
  included (in/iw/ji/jw/mo/sh are still alive on real pages), so the page-level
  (3.1.1) and element-level (3.1.2) checks accept every valid two-letter code while
  typos like `lang="xx-YY"` or `lang="english"` keep failing. What it does NOT do:
  it does not add a new signal or move any other score — same signal, same severity,
  a wider honest pass set.
- **publish.yml: the already-published guards** (the 400 File already exists from the
  12-nov manual dispatch: main carried 5.27.0 and PyPI is immutable — and the 14-nov
  verification dispatch proved the MCP registry rejects duplicate versions too):
  the publish job now reads the version off the built wheel and skips the PyPI upload
  with a `::notice::` when it is already there, and the registry job reads the version
  off server.json and skips the same way when the registry already has it — both runs
  go green, and a failed check never blocks (PyPI and the registry stay the final
  authorities). What it does NOT do: tag-driven releases are untouched — a new version
  exists nowhere yet, both guards pass, everything publishes exactly as before.
- **`llms-install.md` + `docs/logo-400.png` — the directory-submission kit** (Cline
  Marketplace's llms-install convention + its 400×400 PNG logo requirement): a
  two-path install guide for agents (uv via `uvx`, npm via `npx -y -p` — the `-p`
  matters, the package ships the CLI and the MCP server as two bins and plain npx
  would run the CLI), where BOTH paths were verified over real stdio before landing
  (initialize, tools/list = 37 tools, tools/call `a11y_contrast_pair` with the real
  `fg`/`bg` arguments), and the square transparent logo rendered from the a11y.es
  medal SVG. What it does NOT do: no engine change, no new tool — and the directory
  submissions themselves (SkillsMD, Cline Marketplace, Raycast Registry) live
  outside this repo.
- **`a11ygate` — the write-time guard** (the edit-gate pattern, our engine under it): `a11ytoolkit init` now installs a real client hook (Claude Code PreToolUse) that audits every save of a user-facing file against git HEAD — NEW high/medium findings refuse the write with the fix right there (the AI holding the pen applies it instantly); low severity and known findings warn. Kinds, not counts (the engine aggregates); fails open on unreadable input; `A11Y_GATE=off` disables; `--no-gate` skips install. The gate refuses on OUR engine error too... never: it fails open by design. What it does NOT do: it is not a conformance verdict — the refusal carries the honesty line.
- **README: the managed path, said out loud** — the engine section now states the covenant plainly: building your own monitoring with cron + budget/diff is legitimate and deliberate, and a11y.es exists for those who would rather not maintain it (free to start with 3 sites; pricing promises live on a11y.es, not here).
- **`onfocus_blur` — focus-stealing static signal (2.1.1, high)** (the exact case GitHub's scanner misses, their issue #288): an element whose `onfocus` handler calls `blur()` removes itself from keyboard reach entirely — aggregate high finding with the element snippet as example and annotate-compatible paths. Harmless onfocus handlers (highlight etc.) do not trigger.
## 5.27.0 — 2026-11-06 — "the ladder: annotate, trace, locate, seal"
- **`financial_no_confirm` recognizes the Spanish confirmation-checkbox
  pattern** (found by eating our own cooking: the Action flagged a11y.es
  forms that DO have an enforced review checkbox named `confirmo`): the
  3.3.4 checkbox regex was anglocentric (terms/accept/agree) and could not
  see `confirmo`, `confirmar*` or `revisado` — the most common Spanish
  pattern there is. Boxes whose name carries confirm/revis now count as
  the review step; an unrelated checkbox still does not.
- **`alt_quality` — low-quality alt text signal (1.1.1)** (stolen from
  GitHub's accessibility-scanner alt-text plugin, the honest way): alt that
  PASSES the presence check (axe `image-alt` included) but says nothing —
  filenames (`chart.webp`, `IMG_2023.jpg`), generic words (`image`, `foto`,
  `icon`, `logo`), placeholders (`-`, `x`), and the SAME alt repeated on 4+
  images (an icon list that should be `alt=""`). Aggregate medium finding
  with examples, distinct-value dedupe, annotate-compatible paths;
  presentation/hidden/empty alts excluded (missing alt stays `img_no_alt`).
  Scores move on pages with junk alts — regression tests pin the fixture.

- AGENTS.md documents the constellation (the private pro layer, the
  vendoring products, the frozen draft generators and what they imply for
  any change here) — the map agents and contributors read first.

- **Founder decision (2026-11-04): the consulting playbook leaves the
  public engine.** Moved to a private repo (`a11y-toolkit-pro`, what our
  SaaS consumes by pin): the Section 508 GSA applicability tree
  (`--standard 508`), the procurement-annex generator
  (`scope --solicitation`), the WCAG-EM sampling methodology
  (`a11ywcagem` CLI + the conformance-wcagem MCP prompt), and the
  remediation-planning layer (`a11yplan` CLI). Rationale: none of it has
  developer-community value; it IS the consulting playbook (what to ask,
  how much to audit, how to word a tender annex, in what order to
  remediate). The wizard keeps wcag22/EN 301 549/RGAA; `scope` keeps the
  same three standards; the prompts go 6 → 5; the tools stay 37. The
  docs say "moved to the private pro layer" — no mystery, no lie.
- **The conformance DRAFT generators (VPAT, OpenACR, declarations) stay
  public but FROZEN** (stated in each module docstring): the machine
  fills Remarks/texts, never the claim — every document prints that a
  qualified human must set levels and sign. They receive maintenance
  fixes only; new conformance capabilities go to the SaaS. This is the
  Deque line: the engine stays open, the practice stays ours.
- Tests for the moved pieces live in the pro repo now; the public suite
  re-verifies their ABSENCE (wizard without 508/annex, scope enum
  without 508, prompts == 5, locales without std508/sol).

## main — pendiente — "external QA 2026-11: round 4 — fresh-eyes from zero"

- **Fresh full-repo re-analysis from zero** (6 fresh reviewers + live chain
  on the post-120-fix tree) found what a day of fixes leaves behind —
  every finding verified live before fixing, every fix pinned
  (tests/test_round4.py, 31 pins). One regression of our own caught and
  killed: a duplicated edit had registered img-alts twice for
  aria-labelledby resolution ("Acme Acme").
- **Static engine**: svg[role=img] with no name is now a 1.1.1 finding (the
  svg dispatch was consuming the tag before the role machinery — the
  svg-title lookup was dead code); captions/descriptions counted per-TRACK
  anywhere now count per-VIDEO (two tracks on one video no longer pardon a
  second video; template/orphan tracks never pardon); nested
  presentation/template tables no longer corrupt the enclosing table's
  verdict (identity-keyed stack); border="1" means DATA table per the HTML
  spec (only border=0 stays layout-suspect) — a 1990s visible-borders data
  table can no longer vanish; template text is inert everywhere (was
  feeding reading level, 3.1.2 lang checks and control names);
  stray-click delegation only exempts on REAL operability (a href-less
  <a>, hidden/disabled inputs or template content no longer pardon the
  wrapper); a href-less anchor dragged past its </div> is still counted;
  ids inside <template> no longer exist (dup_ids FP, broken-ref FN);
  username/fullname inputs now trigger 1.3.5; an SVG-root document gets no
  HTML title_missing; multi-viewport pages point zoom findings at the meta
  that decides; tabindex superscripts can no longer destroy the report;
  the redirect guard allows same-host hops (localhost dev /app→/app/,
  http→https — the user's stated host preserves their intent) and its
  message travels the bilingual catalog; .a, .b {} grouped CSS selectors
  feed BOTH classes to the hidden-class sets; an svg <title> no longer
  counts as VISIBLE text (2.5.3 label-in-name).
- **Live microscopy found the last FP class**: the W3C WAI search button
  carries its aria-label on the child <svg> — accname 2F.ii includes
  descendant names, so the button IS named; w3.org/WAI now audits 94 with
  zero false highs (was 82 with one). aria-hidden inner elements never
  contribute names.
- **Rendered layer**: the forms driver's 3.3.1 HIGH signal was dead (JS
  wrote `campos`, Python read `fields`) — restored; the scroll tool
  crashed with auth_state (BrowserContext.new_page takes no viewport);
  sr_transcript leaked one Playwright driver per call (pw.stop() now
  guaranteed); the browser pool never pooled for browser='auto'; vertical
  tablists (aria-orientation) are no longer flagged HIGH for not answering
  ArrowRight (ArrowDown accepted per APG); rendered severities aligned
  with the static engine (zoom_max high, no_bypass/no_h1/no_headings low)
  — the round-1 claim is now true on BOTH layers; trace via the CLI hub
  works (argparse subcommand prepended — the README example was a lie in
  both languages).
- **Conformance chain**: a disprover-processed SITE report re-animated its
  dead findings in the pack (the flattening preferred the nested unmarked
  copies over the re-checked top-level ones) — pinned with the real
  audit→disprove→evidence pipeline; VPAT/OpenACR Remarks were EMPTY for
  crawl packs (the citation walker did not descend into reports[]) —
  fixed both directions (clean crawls cite, dead findings never do);
  earl flattens sites and survives hostile JSON; build_pack/
  normalize_report accept findings-as-dict without tracebacks; the
  patches CLI --lang actually reaches the build; the solicitation annex
  survives a criterion without a title.
- **Infra/docs**: the vscode extension spawns npx.cmd on Windows (was
  silently dead for every Windows user); the skill taught agents to read
  `remediacion`/`score_nota` — keys that do not exist (now remediation/
  score_note); the Cursor rule referenced a dead a11y_audit tool; the
  pre-push hook runs `make fast` (its hand list had drifted 6 suites from
  the Makefile — the exact class that hid test_locate); versionar prints
  the failing suite's output tail and catches timeouts; count pins now
  enforce EXACT tool counts on plugin.json/npm-README (a stale 34 passed
  the old <=) and the Spanish README table is pinned row-by-row with its
  self-demoting "may lag" disclaimers deleted; README.md's garbled
  Install paragraph repaired, corpus-verify line parity, Development
  sections teach `make test`; gen_llms derives the prompts count; the npm
  README describes the self-contained launcher; the corpus builder
  defaults to 2026.11.0; the verify_pack not-applicable pin was dead code
  after a sys.exit() — revived as a real build_scope→build_pack→verify
  chain; the audit-report schema's "validated programmatically" claim
  softened to what is true. No release is cut from this entry.

## main — pendiente — "external QA 2026-11: round 3 — the gate and the surface"

- **The gate now runs everything.** `make test` executes EVERY
  `tests/test_*.py` by discovery (sorted loop) instead of a hand-picked
  list that omitted 8 suites — `test_locate` had been broken (pinned to
  36 tools, tool #36) with no gate seeing it. The release gate
  (`scripts/versionar.py`) and CI (`.github/workflows/ci.yml`) now run the
  same full discovery — a red suite can no longer hide outside the list.
  AGENTS.md's release-flow wording updated to match.
- **scripts/verify_pack.py accepted only 6 of the 7 pack states**: packs
  built with a human-confirmed scope (not-applicable rows) were rejected
  by the independent verifier — exactly the packs an auditor uses after an
  applicability analysis. 'not-applicable' added, pinned by a test that
  builds a scoped pack and verifies it.
- **`browser` param was decorative** in every rendered tool: 13 direct
  `p.chromium.launch()` sites now go through the existing browser pool
  (`_get_browser(preferred=…)`) — a11ydom's nine rendered functions plus
  scroll/patterns/trace; forms/hover gained the param; the MCP schemas for
  forms/hover/scroll now declare what the dispatch passes
  (schema↔dispatch contract green).
- **Spanish leaks closed in English paths** (the bilingual invariant,
  enforced nowhere until now): a11ydom load errors and the
  forced-colors/reduced-motion limits are bilingual via the function's
  `lang`; a11ydiff's note bilingual (+ `diff(lang=)`); journey validation
  errors bilingual; disprove reject_reasons bilingual; ledger
  gaps/summary/recurrence notes bilingual (+ `lang` param, MCP schema);
  the Nu-validate notice bilingual; autofix's `not_applied` respects
  `lang` (the audit inside was hardcoded to English) and its do-not-touch
  reasons are bilingual. The snapshot key `arbol_accesible` is now
  `accessibility_tree` (the public surface is English — readers accept
  the old key: existing snapshots still diff).
- **a11ycrit `_C` es branch: ~55 untranslated strings** (typical failures
  and how-to-checks were English inside the Spanish rows) translated; a
  phrase-level leak test pins it (loanwords like tooltips/sliders are
  deliberate).
- **hsl() with slash alpha lost the channel**: `hsl(0 0% 0% / 0.5)`
  parsed opaque while rgb-with-slash worked — same treatment now, pinned.
  SARIF `driverVersion` was frozen at '3.2.0' — derived from the single
  version source. `--standard rgaa` was silently dropped in site crawls
  and `--changed` (`_apply_standard` only knew EN 301 549) — RGAA
  enriches post-hoc now, pinned.
- **Honest server surface**: `_RETURNS` no longer promises output_path
  writes for badge/autofix/evidence (they return content; the agent writes
  the file); a11y_evidence passes `lang` through to build_pack (a Spanish
  matrix was impossible via MCP); `destructiveHint` is now true only for
  a11y_forms (which really submits data to the audited site) — writing
  the file you asked for is not "destructive" in MCP semantics.
- **The badge practices what it measures**: default palette colors all
  pass 4.5:1 with the badge's white text (were 1.69-3.22:1) — computed
  with the toolkit itself and pinned. Declaration `--feedback` URLs
  render as links (same as complaints, RD 1112 art. 10.1(b)). vtt CLI
  catches network errors (clean JSON, exit 1). audit_forms dead code
  removed; a11yfix CLI declares only the languages that exist (es/en);
  docs/ARCHITECTURE corrected (86 criteria, not 56); vscode/package.json
  versioned with the engine (was an orphan 0.1.0; versionar bumps it).
  What does NOT change: tool count (37), prompts (6), scores, no release.

## main — pendiente — "external QA 2026-11: engine truth pass"

- **Round 2 (same day, "soluciona todo")**: element paths extended to the
  attribute-level signals — zoom_no/zoom_max point at the viewport meta,
  meta_refresh at its meta, field_label/blank_no_warning/tabindex_pos at
  their elements (bugs.html fixture: 18/27 findings now carry paths, up
  from 6/27; the rest are page-level or inherently ambiguous — duplicate
  ids/accesskeys make selectors meaningless by definition). Layout-table
  heuristic: a `<table>` with presentational-era attributes (width/
  cellpadding/cellspacing/border) and NO data markers (th, caption,
  summary, scope, headers) is treated as layout — not flagged under 1.3.1
  (the classic false positive on 1990s-style sites like Hacker News);
  with any data marker the th requirement stands. SECURITY.md documents
  the default private-IP redirect guard. Both READMEs gain the
  `a11ytoolkit dom` CLI line (the command registered earlier today).
  Pinned by regression tests (paths per signal, layout-vs-data table).

- **Static engine — 13 false positives and 3 false negatives fixed, every
  one reproduced live before the fix and pinned by a regression test.**
  A page built only from canonical W3C patterns (search landmark,
  `<template>`, muted hero video, SVG-title icon button) scored 32/100
  with four HIGH false findings; it now scores 96 with none. What changed:
  `role="search"` is a landmark, not an unlabeled field (the W3C tutorial
  pattern no longer yields HIGH 3.3.2); `<template>` content is inert
  (per the HTML spec — no more phantom missing alts/labels from web
  components); an SVG `<title>` is the svg's accessible name (the
  recommended icon-button pattern has a name); autoplay with `muted` or
  `controls` is not 1.4.2; `no_status_regions` (4.1.3) only fires on
  strong interactivity evidence, as review severity; the hamburger-menu
  pattern (`display:none` by class + aria-hidden) is not a HIGH 4.1.2
  failure; `<track>` without `kind` counts as subtitles (the spec
  default); `role="presentation"` tables are not asked for `<th>`;
  `aria-rowcount="-1"` is the ARIA-mandated unknown-total value; a
  `<div onclick>` wrapping a native control is delegation, not a 2.1.1
  failure; accesskey is no longer reported under 2.1.4 (it needs a
  platform modifier); an image inside a heading is not an image *of text*
  (logotypes are exempt per 1.4.5 itself); a captcha outside an
  authentication form is not 3.3.8. New review signal `role_no_tabindex`
  (low, 2.1.1): interactive roles without tabindex. Severity corrections:
  `no_bypass`/`no_h1`/`no_headings` are best-practice LOW (axe's own
  tagging), not scored mediums — a bare page no longer loses 12 points
  for structure WCAG does not require; `zoom_max` matches `zoom_no` at
  HIGH (ACT b4f0c3 does not distinguish them).
- **Static engine — robustness and precision infrastructure.** A single
  valueless attribute (`<div role>`, `<meta name>` — valid HTML5) no
  longer destroys the whole report (`'error': unparseable HTML'`); the
  fuzz suite now pins this class. Duplicate attributes resolve first-wins
  (HTML spec) instead of last-wins. Mismatched end tags pop the element
  stack to the matching frame (a stray `</span>` no longer
  mis-attributes text). `label[for]` pointing elsewhere no longer labels
  the field it wraps (FN closed). `aria-labelledby` pointing at an image
  resolves to its alt. Most element-level findings now carry element
  paths (ctrl_name, aria_hidden_focusable, click_nonfocusable,
  video_captions, video_autoplay, table_no_th, dup_ids, the new
  role_no_tabindex) — the annotation kernel marks what it can locate.
  Redirect hops are resolved and rejected when they land on private
  networks (loopback/RFC1918/link-local incl. cloud metadata): the URL
  the user typed is never blocked, only implicit redirect pivots
  (defense for the vendored server-side use; injection point unchanged).
  audit_site survives a hostile page (error page skipped, crawl
  continues) and recomputes per-page summaries. 2.4.5 no longer fires on
  single-page samples.
- **i18n**: n=1 messages render in grammatical singular in both languages
  ("1 interactive element", "1 campo de formulario") via the CLDR
  one/other machinery — 21 keys converted; the mojibake in the Spanish
  PDF contrast remediation fixed; fetch/parse errors travel through the
  catalog (no more Spanish-only or English-only error strings).
- **Deterministic fix chain (a11yfix/a11ypatches/a11yannotate)** — the
  "provably safe fixes" promise repaired: build parameters (lang/title/
  form_errors) are sealed in the patch-set and verify replays with them,
  so form-error sets no longer verify as false "engine drift or tampered"
  (P1: build ran with form_errors=True, verify re-ran with False);
  mask/unmask order fixed (a commented-out script no longer leaks
  \x00A11YFXMASK tokens into "fixed" output); the own-error-handling
  guard reads the real script bodies (was reading masked text — always
  empty); the form/textarea opening-tag regexes are quote-aware
  (`action="/search?q=a>b"` is no longer rewritten to a broken tag —
  reproduced and pinned); self-closing inputs stay well-formed;
  maximum-scale≥2 no longer records a phantom viewport fix; lang
  detection ignores xml:lang/data-lang and fills empty lang="" in place;
  the autocomplete hint requires word boundaries (name="hotel" is not a
  phone); the error-layer JS injects before `</BODY>` case-insensitively.
  annotate: a stale report (sha mismatch) no longer injects marks on
  colliding paths — everything falls to unplaced; two findings on one
  element share a single data-a11y-id.
- **Evidence/conformance chain — honesty repairs.** build_pack flattens
  site-crawl reports (findings nested in reports[] were silently dropped:
  a crawl with real failures produced an all-not-flagged pack —
  reproduced, fixed, pinned); VPAT/OpenACR Remarks no longer quote
  findings the disprover rejected; **behavior change: review-level
  signals no longer auto-set "Partially Supports" — every level starts
  Not Evaluated, only an automated fail forces Does Not Support, the
  evidence stays in Remarks** (the machine fills Remarks, never the
  claim, now also in the level mapping); SARIF filters dead findings and
  degrades on hostile --from-audit JSON; the badge escapes quotes in
  aria-label (attribute breakout), truncates before escaping and escapes
  brand; apply_scope recomputes effort_pending/manual_pending (excluded
  criteria cost zero); RGAA scope honors human answers; Section 508
  machine proposals never override a human answer in either direction;
  EN 301 549 software targets surface honest human-review rows for
  clauses 11.5-11.7; the declaration renders --complaints URLs as links
  (RD 1112/2018 art. 10.1(b)) and reads the clock once.
- **Behavioral layer**: a scripted `goto` no longer kills a11ytrace
  (collector re-injected, guarded drain, null-safe summary); journey
  records seal their language and verify cross-language without false
  "tampered"; the snapshot focus walk stops by element identity
  (duplicate signatures no longer truncate the tab order) and diff
  counts duplicate controls; engines gives the pip advice when Playwright
  is missing; scroll exits 1 on failed load; the ledger persists
  resolutions with their original date and computes criteria-without-
  signal for audited URLs; WCAG-EM aggregate rejects unknown statuses and
  tolerates null effort; the corpus seals its README (submission
  contract) — corpus rebuilt as 2026.11.0; budget/sarif/plan hardening.
- **Documents**: PDF `re` rectangles are no longer parsed as RGB (false
  low-contrast on nearly every designed PDF); TJ-array text is visible to
  the contrast check; hex `/Alt` counts; decompression enforces a
  cumulative budget; DOCX scores use the shared weights (cross-mode
  comparability) and `<w:b w:val="0"/>` is not bold; VTT accepts a BOM
  and measures reading speed on visible text (markup excluded, voice
  tags included); contrast converts hue units properly (turn/rad/grad),
  returns clean errors on garbage colors instead of tracebacks, rejects
  PNG color-type 4/interlaced with clear errors, and rounds the ratio
  before the verdict (display and verdict always agree).
- **MCP/CLI**: stdio forced to UTF-8 (a CJK finding can no longer kill
  cp1252 pipes mid-protocol); initialize answers with the supported
  protocolVersion; a11y_ledger rejects invalid actions by name;
  a11y_aria_live_snippet defaults to English per its schema;
  a11y_journey_verdict accepts verify-only calls; the rendered
  nameOf resolves multi-id aria-labelledby with correct accname
  precedence (labelledby > aria-label > label > content > title) — it now
  agrees with the static layer; the router routes "document the
  accessibility…" to the statement goal and speaks Spanish in diagnosis
  evidence; **the four CLI commands the READMEs advertise now exist:
  criteria (criterion alias), dom, hover, wizard** (they all exited 2);
  criterion exits 1 on unknown codes with bilingual errors and honors
  --standard/--target/--json.
- **Packaging/publication**: rgaa.json ships in the wheel/sdist (it
  crashed every pip-installed `--standard rgaa`; the CI smoke test now
  imports it from the installed copy); the CHANGELOG's accidentally
  duplicated history removed (1773 lines) and 11 tagged versions dated;
  the Spanish README's broken code fence (a heading rendered inside the
  block) and tool-table drift fixed; the stale "33/34 tools" counts
  (server router text, plugin.json, npm/README) corrected to 37;
  the npm tarball no longer ships __pycache__; the 508 citation
  corrected to E205.4.1; a stray run artifact (evidence-pack.json)
  removed from the tree and gitignored; the Nu validator UA derives
  from the single version source. What this does NOT change: tool count
  (37), prompts (6), the score weights, zero telemetry, and no release
  is cut from this entry.

### earlier main-pending work (same unreleased batch)

- **License & name — MIT for the code, the name is reserved** (founder
- **`a11y-journey/1` — the sealed journey record** (deal-flow pick, the
  "replayable traces" the whole monitoring market sells): `seal_record`
  bundles the walk (the agent's steps as walked), the outcome, the
  deterministic verdict and an optional a11ytrace capture into one
  SHA-256-sealed envelope; `record_verify` re-derives the verdict from the
  stored steps (the scoring is deterministic) and demands it matches —
  tampering is caught twice, by sha AND by re-scoring. MCP:
  `a11y_journey_verdict` gains `seal` (return the record) and
  `verify_record` (judge a record instead of steps); the plain verdict
  path is untouched. Same input → same record: baselines and deltas now
  have a portable artifact.
- **`a11y_patches` — sealed patch-sets of the deterministic fixes**
  (deal-flow pick, the "signed repairs verified after updates" demand):
  `build` runs autofix once and seals the record — format `a11y-patches/1`,
  source SHA-256, engine version, what was applied AND what was declined.
  `verify` re-runs the deterministic fixes and cross-checks: same page →
  same fixes or nothing applies; different page → the set declares itself
  `stale` (patches never blind-apply); divergence → `mismatch` with both
  lists. Serves the doctrine "fixing the original web is the client's job":
  the agent takes the JSON upstream. Tool #37, CLI `a11ytoolkit patches`.
- **`a11y_locate` — find an element by its accessible name** (deal-flow pick,
  "Semantic Locators" demand): parses with the SAME `_Auditor` the audit uses
  (shared deterministic routes and naming — the locator and the auditor cannot
  drift) and returns the route selector + confidence for controls, headings,
  images with alt, iframes with title and fields with an explicit name. The
  honesty rule intact: several elements sharing the name → `ambiguous: true`
  plus the full candidate list (`multiple` to list anyway), never an invented
  pick. Headings now carry their route in `headings_raw` (the auditor stamps
  the path at start-tag). What it does NOT do: no fuzz, no rendering — static
  HTML only. Feeds agents that edit code by selector and panel deep-links.
  Tool #36, CLI `a11ytoolkit locate`.

- **Per-element annotation kernel** (`a11yannotate`): every element gets a
  deterministic CSS route during the parse (`tag:nth-of-type(n)` from the
  root; ids ignored by design — duplicate ids cannot break identity) and
  findings can carry `paths`. `annotate(html, report)` re-parses the same
  html with the SHARED route algorithm and injects `data-a11y-id` attrs by
  byte-exact offset surgery: the copy equals the original except the
  injected attributes. Reports seal their source (`source_sha256`);
  annotation flags `source_mismatch`. CLI: `a11ytoolkit annotate`.
- **Standards workbench**: `--standard 508` on scope (the GSA "Determine
  which Standards apply" tree as data — product questions, WCAG
  exceptions for non-web E203/E204, chapters 302/502/503/504/602/603),
  `--solicitation FILE` (procurement annex es/en from the scope:
  numbered requirements by principle, confirmed exclusions with reasons,
  evidence list, traceability to the scope sha), `--targets web,documents`
  (multi-ICT combined scope, clauses dict per target), families with
  `status_per_target`.
- **`wizard` — the guided entry point** (the Canadian pattern, inverted,
  in the terminal): 2-3 questions a person CAN answer (what are you
  building, which standard applies to your market, the 508 product
  questions) configure everything: the audit runs with the right
  standard, the scope artifact carries the machine proposals, and the
  tender annex is generated in the chosen language — landing next to the
  scope. Everything it composes is also available as the individual
  non-interactive commands (it composes, it does not hide); piped stdin
  works (tests, CI) and an exhausted stdin aborts gracefully pointing to
  those commands.
- **`criteria --list --filters`**: the offline Quick Ref — `--level`,
  `--new-in 2.2` (the nine 2.2 SC), `--signal-filter yes|no`,
  `--standard en301549 --target` (clause per row), `--json`.
- **Community invitation layer** (from the community-growth research: the
  entry point must be concrete and labeled the way the good-first-issue
  indexes crawl): the **"Add a language (translation)" issue template**
  (pre-labeled `good first issue` + `help wanted`), **Community +
  Contributors sections in both READMEs** (contribution ladder:
  translate → docs → bug → feature; credit promised per release), and the
  CONTRIBUTING translations bullet rewritten to point at the seeded locale
  issues (fr, pt-BR, de). What it does NOT do: no external translation
  platform (Crowdin/Weblate deliberately deferred until 3+ languages — plain
  git/PR by design), no contributor bot.
- **`engines` — cross-engine behavioral matrix** (the cross-browser lab
  pattern): ONE url snapshotted in chromium/firefox/webkit (or
  `--engines chrome,msedge`), pairwise divergence per pair. DOM-level facts
  (added/lost/renamed interactives, focus-order fork) BLOCK (exit 2); the
  engine-computed accessibility tree is reported as `tree_changed` but never
  blocks (engines legitimately compute some roles/names differently). Honest
  `engines_failed` per engine and `insufficient_engines` (fewer than 2 launch
  → exit 1, never a fake pass). `a11ydiff.snapshot` gains `engine=`.
  What it does NOT do: no screen-reader binaries (NVDA/JAWS/VoiceOver are
  separate AT, not engines), no cross-OS matrix, no cloud farm — the engine
  matrix runs where you run Playwright.
- **Structural budget** (`budget --init-snapshot` / `--snapshot`): the SRE
  error-budget doctrine applied to the RENDERED structure. Today's snapshot
  is ACCEPTED as the baseline (stable keys: `#id` or tag+name+href); only
  what is NEW blocks — added interactives (up to `max_new`), a lost baseline
  element (`removed_block`, on by default: it contradicts the approved
  baseline), a reorder of the surviving focus chain (relative order of common
  keys, same semantics as the diff — appended new elements are governed by
  `added`, not double-punished as focus churn), expired `review_date`. Exit
  0/2 like the static budget. What it does NOT do: it does not judge whether
  the accepted baseline is accessible (the audit and its own budget do that)
  — it freezes structure so a release gate survives noise.
- **`contrast-dom --walk` — perceptual pass over every rendered text**
  (the design-system-facing layer of the contrast family, idea seed: measure
  what users SEE, not declared values): per-element table over all visible
  text — computed color vs effective background with alpha compositing,
  WCAG large-text threshold from the COMPUTED font-size/weight (24px, or
  18.66px bold → 3.0; else 4.5), verdict per element, `contrast.suggest`
  color for the worst flat-background fails. Text over images/gradients is
  PIXEL-sampled (worst case, same mechanics as contrast-dom) up to
  `--max-sample`; the rest is declared `unmeasured`, never invented.
  `--dark` adds a second pass under `prefers-color-scheme: dark` plus the
  delta (new fails / resolved) — display conditions the declared CSS cannot
  show. What it does NOT do: no shadow DOM/canvas/video/pseudo-element text,
  no AAA pass/fail claims — a filter finding (1.4.3), not a verdict.
- **Journey catalogue grows**: 6 new friction patterns with bilingual
  remediation (`journey_drag_only` 2.5.7, `journey_error_no_suggestion`
  3.3.3, `journey_focus_not_visible` 2.4.7, `journey_hover_only` 1.4.13,
  `journey_reflow_breaks` 1.4.10, `journey_zoom_blocked` 1.4.4) and
  recommended task kinds (sign-up, checkout, password-reset, search,
  onboarding, settings, data-export, custom) documented across the MCP
  schema and the blindfold-task prompt. Kinds stay free-form (comparability
  by convention, not enforcement); the journey test now derives its criteria
  whitelist from the A/AA catalog instead of a hardcoded list.
- **`trace` — behavioral trace + journey gate** (`a11ytrace`): one keyboard
  walk of a page recording PER TAB STEP the focused element's stable
  signature (shared `FOCUS_KEY_JS` with the snapshot — one key doctrine),
  the aria-live announcements the step triggered, and the url, plus the
  accessibility tree at the end. The collector is SILENT (no panel
  injected): a trace must not mutate the page it measures. `trace diff`
  compares two traces: a lost or forked focus sequence BLOCKS (exit 2);
  announcement counts are informational (a collapsed announcement layer is
  flagged, not gated). The journey release gate that completes the ladder:
  structure (`budget`) → rendered structure (`engines`) → journey (`trace`).
  What it does NOT do: it captures the tree/live-region layer, not
  synthesized NVDA/JAWS speech (real AT testing stays human/agent —
  a11y_journey_verdict is the complement); it does not script clicks (v1 is
  the keyboard walk).
- **`patterns` — APG keyboard contracts, tested live** (`a11ypatterns`):
  detect the widget pattern in the rendered page and PROVE its keyboard
  contract: dialogs (Esc closes; focus stays inside a modal), tablists
  (ArrowRight/Left move focus — roving tabindex; selection follows focus or
  Enter/Space), disclosures (activation flips aria-expanded). Findings
  family `pattern_*` with bilingual remediation (new `patterns` locale
  section). What it does NOT do: only patterns VISIBLE at load — opening a
  closed dialog means guessing a trigger flow, never acceptable on a live
  site; combobox/menu/slider are declared future operators, not silent
  gaps. A clean pass proves THESE contracts at THIS moment, not full APG
  conformance.
- **`canvas_no_accessible_layer` — the data-viz signal (1.1.1)**: the audit
  never looked at canvas (svg[role=img] without a name was already covered
  by img_no_alt — verified, not assumed). Static: a canvas with no
  aria-label/labelledby/title/role and no fallback text is flagged MEDIUM —
  an honest filter, because chart libraries routinely inject the layer at
  runtime; the RENDERED pass is the judge (computed accessible name in the
  live DOM → HIGH). Conservative: decorative/hidden canvases are never
  accused. What it does NOT do: no chart-type detection, no data-table
  equivalence heuristics — those are review-level.
- **`ledger recurrence` + evidence `build` — the review queue without ML**
  (the deterministic core of "predictive guardrails"): `ledger recurrence`
  aggregates the ledger itself as the model — chronic signals (active on
  many urls, or resolved somewhere and still active elsewhere = `recurring`),
  hot urls by score, review queue note. Evidence pack gains an optional
  `build` reference ("git:sha" or JSON commit/ci) SEALED into the pack
  sha256: the chain between the WCAG claim and the build that produced it.
  What it does NOT do: no predictions, no risk scores — ranking of what the
  ledger actually saw, nothing more.
- **`trace --script` — scripted real journeys**: a JSON action list
  (`click`/`fill`/`select`/`press`/`wait`/`goto`, each with a CSS selector)
  replaces the keyboard walk — the trace records what a REAL journey does,
  step by step, with the same focus signature and the same announcement
  collector, so `trace diff` works identically over scripted traces. A
  failed action is recorded as a step (`(failed: …)`), never swallowed.
  What it does NOT do: no auto-discovery of journeys (you write the script),
  no password entry (values land in the trace file — never put secrets in a
  script; use test accounts).
- **`patterns` grows to 6 operators — combobox, menu button, slider**:
  combobox (ArrowDown opens the popup + flips aria-expanded; Escape closes),
  menu button (activation opens a visible menu; Escape closes and returns
  focus), slider (ArrowRight/Up and ArrowLeft/Down change aria-valuenow;
  the value trio valuenow/valuemin/valuemax must be exposed — its absence is
  its own finding, 4.1.2). Menu buttons are excluded from the disclosure
  operator (they carry aria-expanded too — double-testing left them open).
  What it does NOT do: nested/edge cases (combobox with inline autocomplete
  filtering, multi-level menus) remain review-level.
- **`chart_no_data_equivalent` (1.1.1, LOW — review finding)**: the
  data-viz pass now asks the next question after naming: does a NAMED chart
  expose its DATA in machine-visible text? Equivalent = resolvable
  `aria-details`/`aria-describedby`, or a real `<table>` inside the same
  figure/section/cell/list item (a generic parent does NOT count — one
  chart's table must not vouch for its neighbors). Rendered pass only.
  What it does NOT do: it does not judge whether the equivalent is GOOD, nor
  detect chart types, nor verify keyboard exploration — those stay human
  review; the finding exists so the gap is at least VISIBLE.

## 5.26.0 — 2026-11-01 — "EN 301 549 + applicability scope"

- **`a11y_scope` (tool 35) — semi-automatic applicability scoping** (the
  pattern of the Government of Canada CIO wizard for EN 301 549, informed
  by the audit instead of 118 hand-answered questions): the reports'
  new `features` block is positive evidence of what the audit SAW — zero
  media elements proposes 1.2.x excluded, zero form controls proposes
  3.3.x; embedded iframes leave media undetermined (nothing proposed);
  reports without the block emit zero proposals. The machine PROPOSES
  (`proposed-excluded`), the human CONFIRMS (`answers`), and only
  confirmed exclusions flow downstream — each with its reason. Live
  counter: N of 55 in scope (the mirror of the wizard's "Total Clauses").
- **EN 301 549 V4.1.1 (2026) as an output of the engine**: `--standard
  en301549` on audit (CLI + MCP) adds the clause to every finding
  (9.x web / 10.x documents / 11.x software; pdf/docx default to 10.x)
  and a standard block; SARIF rules gain `en301549` properties + tags
  (filterable in code scanning). The SC↔clause numbering identity was
  verified against the standard's official applicability wizard: 55/55
  A/AA mirrored in clauses 9, 10 AND 11. AAA is not claimed. The EN-only
  families (5, 6, 7, 8, 12, 13) appear in the scope as honest rows this
  toolkit does not evaluate.
- **Scope sealed inside the evidence chain**: `evidence --scope` embeds the
  scope artifact (sha256) and turns confirmed exclusions into
  `not-applicable` rows with their reason; VPAT/OpenACR render them as
  Not Applicable (overrides still win); `apply_scope` applies a scope to
  an already-built pack without touching its seal.
- **Honesty rule, pinned**: a machine proposal never excludes anything —
  only a human answer does (49 checks in tests/test_scope.py, including
  8 regressions from an independent review).
- **GIF banner now derives from `server.TOOLS`** (count drift impossible);
  AGENTS.md / Cursor rules / npm description re-pinned to 35 tools by the
  solido suite.

## 5.25.2 — 2026-10-31 — "the slim sdist + the serious badges"

- **README in Spanish** (`README.es.md`) with a language switcher at the top
  of both; **README conversion optics** — the demo GIF and quickstart come
  first, the 15-badge trust row moved to its own "Trust, verified" section;
  **Human in the Loop** badge added next to the thesis line.
- **Cookbook fixes** — three recipes used subcommands that don't exist
  (`dom`, `sr`) or a script that doesn't ship in the package
  (`verify_pack.py` under uvx); the repeated 22× uvx prefix is now a
  one-line runner; every recipe verified against the CLI.
- **Tests stay OUT of the sdist** (`MANIFEST.in`: `prune tests`) — the
  published artifact ships the product; tests live at the release tag.
  sdist 1598KB → ~290KB, and three scanner claim-surface categories
  (env, eval literal, most of shell) dissolve because the code truly
  leaves the artifact. LESSON: setuptools merges SOURCES.txt
  incrementally and never removes entries — plain omission re-added
  tests from stale manifests; `prune` is impermeable (verified with a
  rebuild without cleaning).
- **Filesystem boundary pinned** (test_solido): the engine opens ZERO
  hardcoded absolute paths and never touches the user's home — the
  verified answer to the scanner's "Filesystem access" category, now
  unable to regress silently. SECURITY.md rows expanded (namespaces are
  format identifiers, never fetched; arialive.js is browser-only UI).
- **OpenSSF Scorecard workflow** (weekly + push to main, published
  results) — the industry-standard supply-chain score joins the README
  badge row, next to: Socket (audited), npm version, ACT Rules 20/20,
  releases OIDC provenance signed, dependencies zero, Python versions,
  GitHub release. The score starts wherever it starts and climbs with
  real fixes per release — the house never paints the meter.

## 5.25.1 — 2026-10-30 — "mcpName (registry requirement)"

- **npm/package.json gains `mcpName: io.github.kinti/a11y-toolkit`**: the
  official MCP registry now validates the npm package during publish and
  rejects it without the field (400 "missing required 'mcpName' field").
  JSON-only patch — no engine change; the npm version is immutable, so the
  field ships as its own patch release (PyPI+npm stay version-aligned via
  versionar, as always).

## 5.25.0 — 2026-10-30 — "the ecosystem corpus + honest intervals"

- **Supply-chain hardening (Socket PyPI review, 84)**: the five scanner
  findings audited against the actual 5.24.0 sdist — one was real and is
  GONE: the CLDR plural rule was `eval()`'d (`a11yi18n.plural_category`),
  which made a community-editable locale pack (or a third-party
  `use_overlay()` pack) a code-execution vector. It is now parsed by an
  AST whitelist (`eval_plural_rule`: comparisons, and/or/not, % + - *,
  int/float, `n` — anything else raises, never executes; 11 hostile
  payloads pinned as rejected in test_locales, plus a repo-wide no-eval
  pin). The other four findings are declared capabilities, not defects:
  `SECURITY.md` (new, ships in the sdist via MANIFEST.in) documents
  filesystem/network/subprocess/env usage with the exact why — subprocess
  is list-argv only (`git` under `--changed`, macOS `sips` fallback), the
  runtime engine reads zero environment variables, and every w3.org URL
  is a static documentation link in the knowledge catalog.
- **Tasteful star nudge (CLI `fix`, once per machine)**: after a fix writes a
  file, stderr gets one line — "if it saved you time, a star helps other
  auditors find it". Never in CI (env-detected), silenced with
  `A11Y_NO_STAR_NUDGE=1`, marker in the system temp dir (never the user's
  home — the filesystem-boundary pin applies), stdout JSON stays
  machine-parseable (the line goes to stderr). The explicit star-gate idea
  was rejected: it would be starjacking with extra steps and contradicts
  the zero-telemetry promise.
- **`a11ycorpus.py` + `corpus/` v2026.10.0 — the versioned audit corpus
  (VK-LSVD translation)**: the sealed mutant exam frozen as a DATASET
  RELEASE. 18 mutants (one per operator, 13 criteria) + 3 placebo
  controls, byte-frozen pages + `cases.jsonl` with the sealed ground
  truth + `MANIFEST.json` sealing every file hash (a11y-corpus/1) +
  `results/reference.json` — this engine's own baseline published WITH
  the dataset (kill 1.0, 0 false positives, 3 additional findings
  honestly reported-not-scored). The evaluation contract is
  ENGINE-NEUTRAL: one JSON line per case with WCAG criterion codes, so
  axe, Lighthouse, IBM or any evaluator can be scored by the same
  harness (`corpus evaluate` → kill rate, placebo false positives,
  per-criterion confusion; JSONL or a JSON array, both accepted). A
  published version is never edited (D22): changes ship as a new
  version + changelog entry, every hash sealed. CLI `a11ytoolkit corpus
  build|verify|evaluate|reference`. The recipe is VK-LSVD's: dataset +
  baselines + neutral contract = ecosystem gravity.
- **`a11ydistrib.py` — the statistics layer of WCAG-EM aggregation (HEGM
  translation)**: WCAG-EM reports stop publishing naked point estimates.
  Every criterion row in `a11ywcagem` now carries its sample prevalence
  with a Wilson score interval (what a random unaudited page may hold);
  the report gains an `inference` block — per-page human effort modeled
  as a zero-inflated mixture (declared point mass at zero + exponential
  tail + gaussian body, pure-Python EM with declared init) plus a seeded
  percentile bootstrap over BOTH minute bands (minutes are a range per
  criterion everywhere; the interval is the declared OUTER ENVELOPE,
  never a point that hides the range), and a site projection when the
  plan declares `estimated_pages`. HEGM's own failure catalog is
  imported as fit validations: dead component, collapsed variance,
  single distinct value — a fit that trips one NEVER publishes an
  interval; the rejection and the bootstrap fallback are declared in the
  output (D21). On small samples the mixture honestly refuses more often
  than it fits; that is the finding, not an embarrassment. Format bumped
  to a11y-wcagem-report/2 (seal unchanged, covers the new block).
  Statistics over the sample, never conformance.

## 5.24.0 — 2026-10-30 — "one audit per template (twin-page fingerprints)"

- **`a11yfingerprints.py` + CLI `fingerprints`** — multi-hash template
  fingerprints: every page hashed from three independent views (structure /
  classes / attributes) per landmark region, text always excluded and the
  id-referencing volatile attributes (id, for, name, href, src, aria-*
  references…) excluded by design — csrf tokens and per-page ids can never
  split a template. The template IS the structure view (a declared rule,
  not fuzzy similarity); inside a template each page is compared
  view-by-view against the representative, so divergence is localized
  ({page, region, view}: "header diverges in classes, footer identical"),
  and `sample_suggestion` collapses the audit budget to one representative
  per template — the WCAG-EM Step 3 helper. Deterministic hashlib-only,
  hostile-HTML tolerant, cross-process determinism pinned by test.
  CLI-only like the sealed exam (D17 — the tool count does not move);
  tests in every gate; recipe 13 in the cookbook; D20 in ARCHITECTURE.
  Cross-industry origin: multi-hash identification from industrial
  recommender systems (one hash breaks with one token; several independent
  hashes identify by intersection).

## 5.23.0 — 2026-10-30 — "the fix plan" (in tree, awaiting seal)

- **`a11yplan.py` + CLI `plan`** — findings → ordered fix route: batches by
  shared cause, declared phase ordering (infrastructure → design-system →
  instances; redesign zones flagged last), minute ranges from declared
  severity assumptions or the evidence pack's effort pricing, cumulative
  totals, declared grouping savings, root seal. Deterministic, no ML, no
  network; the human reorders. Cross-industry origin: planning over
  evolving state (arXiv 2607.02115), translated into an auditable
  heuristic. Tests in every gate; recipe 12 in the cookbook.

## 5.22.3 — 2026-10-30 — "the three adds (WCAG-EM, Cursor rules, VS Code) + npm hygiene"

- **`a11ywcagem.py` + CLI `wcagem`** — the WCAG-EM 2.0 layer: a validated
  evaluation plan (scope, conformance target, support baseline, sample set)
  plus one sealed pack per sample aggregate into a root-sealed report
  (sha over the pack seals). Worst-status-wins per criterion across the
  sample, priced human work, the standard's step trace — and zero
  conformance claims: random selection (3.2) stays with the evaluator.
  Tests in every gate; recipe 11 in the cookbook; ticket 22 closed.
- **Cursor rules + commands** (`rules/a11y-toolkit.mdc`,
  `commands/a11y-audit.md`) — the two Agent Plugins components we were
  missing: contextual discipline while writing HTML/CSS, and a
  slash-command audit flow.
- **VS Code extension v0.1** (`vscode/`) — audit the open file or the
  branch diff from the editor, findings in the Problems panel, powered by
  the self-contained npm package (no config, no telemetry). Ships as
  source; Marketplace publish needs the kinti publisher account.


- npm package metadata catches up with the self-contained reality: the
  description no longer says "launcher via uv" (the engine ships inside),
  `bugs` URL added, and **LICENSE now travels in the tarball** (whitelist
  + workflow). Verified with `npm pack --dry-run` before sealing — the
  packaging protocol born from the 5.22.1 lesson.

## 5.22.2 — 2026-10-30 — "the self-contained npm package (this time for real)"

- The 5.22.1 tarball shipped WITHOUT the engine: npm's `files` whitelist
  excluded `a11y_toolkit/` even though the workflow bundled it. Now the
  whitelist includes it (94 engine files verified via `npm pack --dry-run`
  before sealing — the test the 5.22.1 seal deserved).

## 5.22.1 — 2026-10-30 — "the self-contained npm package"

- **The npm package now carries the engine inside** (a11y_toolkit/, pure
  stdlib): `npx -y @kinti/a11y-toolkit …` runs the bundled Python directly
  via `python3 -m` — zero downloads at runtime, zero uv requirement, offline
  by construction. Falls back to the version-pinned uvx when python3 is
  absent. Pinned end-to-end by tests (a real `pair` through the Node bin).
  The CI bundles the engine into the tarball at publish time; the published
  npm tarball is now self-contained like the PyPI one.

## 5.22.0 — 2026-10-30 — "the cookbook"

- **`docs/cookbook.md`** — ten start-to-finish recipes (audit → fix → seal
  → document → CI → hear → disprove), every command verified against the
  real CLI (four doc-bugs caught and fixed by that verification: vpat/openacr
  take `--reports`, disprove takes `--file`, declaration takes `--output`).
  The last roadmap doc after interop.md: now a newcomer can go from zero to
  a sealed pack with copy-paste. Linked from the README.

## 5.21.0 — 2026-10-30 — "an agent plugin, properly"

- **npm launcher: `@kinti/a11y-toolkit`** — a 2KB Node wrapper so the whole
  npx-first MCP ecosystem gets a working one-liner (`npx -y
  @kinti/a11y-toolkit a11y-toolkit-mcp`). The engine stays Python/stdlib;
  the wrapper runs it via uv and, if uv is missing, prints the exact
  install line for the user's OS. server.json now carries BOTH packages
  (PyPI + npm); versionar bumps them together; publishes on tag via
  `.github/workflows/npm.yml` (needs the NPM_TOKEN secret).
- **`docs/interop.md`** — composition recipes with the most-used MCP servers
  (Playwright/Chrome DevTools capture → audit, GitHub issues with the pack
  seal, Filesystem/Fetch/Context7) — the agent-facing integration layer.
- **Agent Plugins 1.0.0 compliance** (the Cursor/open-plugins standard,
  backed by Cursor/Microsoft/OpenAI/Amazon/Vercel): `plugin.json` manifest +
  `mcp.json` (stdio, uvx launch — the same official registry command) at the
  repo root, and `skill/` renamed to `skills/` so `skills/*/SKILL.md` is
  discoverable as a plugin component. `versionar.py` now bumps plugin.json
  with every release so the manifest never drifts. Cursor (and any
  Agent-Plugins-compatible client) can now install the whole toolkit —
  34 tools + the skill — as a one-click plugin.

## 5.20.0 — 2026-10-29 — "verify it yourself"

- **`scripts/verify_pack.py` — the independent evidence-pack verifier.**
  Copy the single stdlib-only file anywhere with Python 3.9+ and verify any
  `a11y-evidence-pack/2`: recomputes every embedded body hash and the pack
  seal (current rule: minus `sha256`/`generated`; legacy pre-5.13 rule
  labelled), checks the 55-criteria matrix and summary consistency, exits
  0/1 naming the field that broke the chain. `--json` for machines. It
  deliberately imports NOTHING from the engine — a third party verifies
  without installing us (`tests/test_verify_pack.py`, all gates). The
  evidence format is now verifiable by anyone: the last link of the
  de-facto-standard play.
- **evidence-pack spec fixes** (found by the verifier's first run):
  `docs/evidence-pack-schema.md`'s normative hash rule still described the
  pre-5.13 seal and the pack/1 `artefactos[]` key — now states the current
  rule and both eras; the sample pack was hand-edited at some point (its
  recorded hashes no longer matched its content) and is regenerated with
  the current builder; `(sin name)` leftover → `(no name)` in audit
  examples (the -0e decision, applied everywhere).
- **Official GitHub Action + GitLab CI template** —
  **[`kinti/a11y-watch@v1`](https://github.com/kinti/a11y-watch)** (published;
  composite action: audit → SARIF → budget ratchet; first run without
  `budget.json` generates the accepted baseline and fails with instructions
  — adoption is explicit; this folder is the mirrored source); the
  copy-paste workflow gained its missing SARIF generation step; GitLab
  template `examples/a11y-watch-gitlab.yml` (include-by-remote).
- **`bench/RUNBOOK.md`** — the monthly benchmark loop (fixed page panel,
  raw JSON always in-repo, every divergence explained; mutant cross-check
  phrasing rule) so the monthly credibility cadence is a 30-minute routine.
- Gate hygiene: the pre-push hook now runs the mutant suite it claimed to
  cover (drift since 5.18.1).
- Registry card now points at **https://a11y.es** (the service brand;
  jquin.net stays author credit only).

## 5.19.0 — 2026-10-29 — "the overlay tell + the procurement YAML"

- **`a11y_generate_openacr` (tool 34) + `a11ytoolkit openacr`** — OpenACR
  (GSA open standard, VPAT-derived) generator: the evidence pack becomes a
  machine-readable ACR in YAML (chapters success_criteria_level_a/_aa, one
  `web` component per criterion, 55 criteria). Same honesty rule as the
  VPAT: the machine fills the adherence `notes`, never the level — every
  criterion starts at `not-evaluated` unless an automated fail forces
  `does-not-support`; a qualified human sets levels via `overrides`
  (VPAT vocabulary; hyphenated OpenACR forms accepted). Fixed-schema YAML
  emitter where JSON escaping is valid YAML double-quoted style: zero
  dependencies AND no injection — user text can never break the document.
  Every remark cites the pack sha256 (tamper-evidence chain). US federal
  procurement and GSA buyers parse OpenACR; humans keep the VPAT.
- **Overlay widget detection in the static audit** — `a11y_audit_url`
  (and `audit_site` pages) now fingerprint third-party accessibility
  overlay scripts (accessiBe, UserWay, AudioEye, EqualWeb, FACIL'ITI) by
  script domain and report them as `overlay_widgets` + a localized note
  citing the community Overlay Fact Sheet. Deliberately NOT a WCAG
  finding and score-neutral: no success criterion says "don't use
  overlays" — it is procurement-diligence data, detection ≠ judgment.
  SaaS layering: products can add their own overlay-guide link via the
  existing locale `use_overlay()` mechanism.

## 5.18.1 — 2026-10-29 — "3.9 grammar guard"

- **Fix: v5.18.0 was broken on Python ≤3.11** — one `_DIAG` lambda in
  `a11yroute.py` had a backslash inside f-string braces (`\b` in a regex
  inside the interpolation): valid from 3.12, `SyntaxError` on the
  product floor 3.9, so every import of the CLI/router crashed there.
  Local dev on 3.13 swallowed it; only CI's 3.9 job caught it (after
  PyPI had already published). Fixed; per T14 the burned tag stays,
  superseded by this one.
- **New invariant in test_solido (every gate)**: no backslash inside
  f-string braces anywhere in the package — a tokenize-based guard that
  self-validates against the exact line that burned v5.18.0. On <3.12
  interpreters the suite cannot even run past import, so the guard only
  needs teeth on 3.12+.

## 5.18.0 — 2026-10-29 — "the sealed exam + sequential diagnosis"

- **`a11ymutants.py` — the engine examines itself (WCAG mutation
  testing)**: a seeded mutant bank where the exam is regenerable — same
  seed, same exam (byte-identical, stable across processes and Python
  3.9–3.13); fresh seed, an exam nobody has memorized. 18 operators
  inject one violation each into clean generated pages, every operator
  derived from the engine's own signal→criterion map (13 criteria; a
  test pins bank↔map, they cannot diverge). The sealed answer log
  (operator/signal/criterion) opens only after scoring. Placebo control
  pages ride every exam: any finding on them is a false positive by
  construction. The suite clamps the engine's kill rate at 1.0 — a
  detection regression in ANY of the 18 signals turns `make test` red
  (detection now has a regression gate, like parsing always had the fuzz
  suite). `run_exam(engine=…)` scores EXTERNAL evaluators (with or
  without `lang=`) — the door to measuring axe, an LLM judge or a human
  auditor on a fresh exam any day. CLI: `a11ytoolkit mutants --seed 7
  --n 12 [--out dir]` (writes pages + answers.json for external
  examiners). D18. Academic precedent: Ma11y (2024); the product delta
  is the regenerable exam shipped inside the analyzer.
- **`a11y_route` v2 — sequential diagnosis (evidence orders, severity
  only breaks ties)**: pass `url` or `html` (MCP params, CLI `--url` /
  `--file`) and the router takes the page's cheap vitals (the static
  pass: score, findings) and lets its symptoms — forms, menus, video,
  animation, SVG — order the next exams by expected yield. Differential
  diagnosis, not a fixed criterion priority: a page without forms does
  not need the form exam however severe 3.3.1 is on paper. The rendered
  deepener (`a11y_audit_dom`) closes every plan, and the guarantee ships
  in every response (es/en): diagnosis ORDERS the exams, never trims
  them — the full catalog stays one `route(goal)` away. Goal routing is
  unchanged (test_route sections 1–7 still pin it). D19.
- **versionar.py regenerates llms.txt after the bump**: v5.17.0 shipped
  llms.txt still saying 5.16.0 (the version is embedded; the release
  script never regenerated it). Now it always does, and RAPIDAS runs the
  new mutant suite too.

## 5.17.0 — 2026-10-28 — "a11y_route: the router"

- **llms.txt (generated)**: the repo publishes its own index for
  agents (llmstxt.org convention — the pattern a11y.es invented,
  ported): what is verifiably true, quickstart, the 33 tools by
  category, prompts, docs and the honest boundary. Generated from
  `server.TOOLS` by `scripts/gen_llms.py` with `--check` pinned in
  the Makefile gates — a new tool regenerates the index, nobody
  edits it by hand. D17 recorded in ARCHITECTURE: grow in signals,
  not tools.
- **Tool 33, `a11y_route` — the router nobody has**: state a goal in plain
  language ("gate my PR", "fix the contrast of my hero", "quiero una
  declaración EAA") and get the ordered tool sequence with the why of each
  step, the matching prompts and the CLI equivalent. Deterministic by
  design: a word-boundary keyword index over an 18-route table (es/en),
  NOT an LLM; when nothing matches, the honest fallback says where everyone
  starts (the express audit). Turns the "too many tools" penalty into the
  opposite argument: 33 specialized tools, an O(1) choice. CLI:
  `a11ytoolkit route --goal "gate my PR"`. Pinned by tests/test_route.py
  (every referenced tool/prompt/CLI exists, determinism, es/en, fallback,
  hostile goals) in every gate (make test, make fast, RAPIDAS, pre-push).

## 5.16.0 — 2026-10-25 — "README: quickstart + compact tool table, honest labels"

- **README restructured for onboarding**: a `## Quickstart` at the top (MCP
  one-liner, `pip install`, two example commands, the zero-dep vs Playwright
  split), a one-line tagline, and the tools section reduced to a compact
  32-row table (Tool | Category | What it does) — the full reference moved to
  the new `docs/tools.md`. README goes from ~860 to ~310 lines.
- **`docs/tools.md` — the full tool reference, auto-generated**: the long
  claim is now literal on two surfaces. `scripts/gen_readme.py` emits both the
  README table and the `docs/tools.md` catalog from `server.TOOLS`, with
  `--check` (exit 1 when stale) wired into `make test`, `make fast` and CI —
  neither surface can drift.
- **Behavior annotations restored on every tool**: labels now surface the
  three MCP annotations — `read-only`/`mutates state` · `network` ·
  `not idempotent`. This fixes a regeneration regression that mislabeled
  `a11y_generate_declaration`/`a11y_generate_vpat` as read-only, and restores
  the network/not-idempotent signals an agent needs before running
  `a11y_forms` or `a11y_ledger`.
- **`a11y_wcag3_preview` openWorldHint corrected** (pure report→outcomes tool,
  not network) so its label stops lying.
- **Features table** (`What no other a11y tool…` → `## Features`): ✗/✓ replaced
  by No/Yes (screen-reader friendly), two rows added (ACT Rules interop,
  WCAG 3 draft preview), and the "93% of A/AA" vs "~1/3 of WCAG" wording
  reconciled in one sentence.

Tests: `scripts/gen_readme.py --check` (two surfaces) folded into `make test`/
`make fast`/CI; `test_solido.py` now pins both the README table and
`docs/tools.md` entries.

## 5.15.0 — 2026-10-25 — "the whole bible + 100% ACT + WCAG 3 from source"

- **The whole bible: WCAG 2.2 A/AA/AAA ingested from the canonical source**:
  `scripts/wcag22_ingest.py` extracts every success criterion (number, name,
  level) from the w3c/wcag repository (guidelines order gives numbering;
  4.1.1 Parsing numbered then excluded as removed). The catalog now covers
  ALL 86 criteria — the 31 AAA entries authored bilingually (name, what it
  requires, typical failures, how to check — pointing at the right toolkit
  tool where one applies, honest "manual" where none does). `a11y_criterion`
  explains the complete standard with Understanding links; the A/AA set and
  every level are verified against the source snapshot
  (`docs/wcag22-criteria-source.json`), pinned in test_solido (86/86,
  zero level drift).
- **WCAG 3 ingested from the canonical source**: `scripts/wcag3_ingest.py`
  verifies the preview's outcome registry against the w3c/wcag3 repository
  itself (guidelines/groups structure) — 46/46 names verified; the snapshot
  (`docs/wcag3-outcomes-source.json`) is pinned by tests/test_wcag3.py, so
  every future draft re-baseline is a diff against the source, not a guess.
- **README regenerated from the server itself** — the long-standing claim
  is now literal: `scripts/gen_readme.py` builds the tools section from
  `server.TOOLS` between markers, with `--check` (exit 1 when stale) for CI;
  new categories (Knowledge & context, Coverage & evidence) and a tool
  without a category fails the generator. a11y.es is demoted to a two-line
  mention at the end ("The engine behind a11y.es") — the repo is the engine,
  not the service.
- **Naming: `ej` → `example`** across 105 coordinated sites (code kwargs,
  locale placeholders es/en, JS transport keys) and the injected-JS Spanish
  purge (~25 local identifiers). Note for pack consumers: the value key
  rename changes regenerated pack sha256s.
- **EN 301 549 v4.1.1 status note** in every generated statement (both
  frameworks, es/en): adopts WCAG 2.2 and adds the EAA mapping, but not yet
  cited in the Official Journal — presumption of conformity stays with the
  already cited v3.2.1 (WCAG 2.1 AA) until then.
- **Independent adversarial review of the whole wave** (executable reviewer,
  protocol round): 14 real issues the suites missed, all fixed and
  re-verified — contrast symbol-filter exempted all non-Latin text (CJK/
  Cyrillic/Arabic pages measured nothing; now Unicode-property aware);
  role-controls closed on nested same-tag endtags (React icon-button
  pattern produced false unnamed-control highs; close now requires depth
  match); orphan alpha-zone marker burned 30s timeouts per element;
  placeholder+id fields escaped every 3.3.2 signal (placeholder-only now a
  post-parse decision); search inputs never reached the label check; the
  style-rule scan was quadratic (450x overhead with inlined CSS — now
  cached); icon-font exemption required an actual font declaration; the
  ACT runner applicability table carried dead keys (EARL outcomes now
  semantically honest); AAA 2.5.5 documented as 24×24 instead of 44×44;
  later aria-toggles erased earlier real collapse toggles; id-text
  accumulation was quadratic; the 4.1.3 dynamism gate read a post-parse
  flag. Clean probes: hostile HTML, walker JS syntax, glyph-diff sampler,
  deep DOMs, real pages (cross-validated against browser naming).
- **20/20 — 100% consistent with every published ACT rule implemented**.
  The final wave closed every residual: label-in-name implements the full
  2.5.3 algorithm (punctuation removed WITHOUT splitting words — "11×3=33"
  is one token; contiguous word-slice matching — "discover it" does not fit
  "discover italy"; DOM-faithful text concatenation — inline-div letters
  are "ACT", spaced "W C A G" is four words; single symbolic letter exempt);
  icon-font pages exempt buttons (their "text" may be glyphs); <style>-based
  visually-hidden classes excluded from the visible label; bypass = a
  toggle whose function actually collapses (body says `display` inline, or
  the function name does when the JS is external — off-screen/aria toggles
  do not count); element language by effective inheritance incl. img alt
  as text, whitespace lang invalid but empty lang is not. Rendered contrast
  (afw4f7) became fully decisive: aria-hidden/disabled-ancestor/symbol-only
  and single-char text excluded; element+ancestor OPACITY composed into the
  text alpha; text-shadow treated as the effective background (improves or
  fails, no longer deferred); alpha text over gradients measured at BOTH
  composition extremes; and the sampler now measures the background ONLY at
  glyph pixels (two-screenshot diff) — a gradient the text only crosses at
  its light end can no longer fail by its dark end. 34/34 official
  contrast cases, 355/355 overall, zero inconsistencies, published as-is
  in docs/act-report-summary.md.
- **ACT precision wave II — 14/20 rules consistent (was 12/20, originally
  1/20)**: first-`<title>`-in-document model (a body title counts when no
  head title exists, per the case truth table); off-screen focus sentinels
  decided post-parse against the full script text (an unwired sentinel is a
  failure, a wired one is exempt); element language validated by the
  EFFECTIVE language of each text node (nearest ancestor with lang — a
  child with valid lang covers its text even under an invalid ancestor);
  field names per e086e5 semantics (placeholder IS a name for the
  accessibility tree — our separate placeholder_only signal keeps the honest
  3.3.2 review position; label[for] only labels labelable elements;
  role-fields get name-from-content; role=none/disabled/hidden skip);
  aria-value validation skips valueless attributes, accepts tri-state
  "mixed" for pressed/checked, and validates aria-relevant token-wise; a
  button toggling a nav (onclick referencing its id) is a valid bypass
  mechanism (a link toggle is not). Rendered-contrast rule (afw4f7) kept
  static on purpose: the rendered pass caught 5 real fails but added 9
  false positives on indeterminable backgrounds — machinery (file:// +
  Playwright) is in the runner, ready when contrast applicability learns
  gradients/unmeasurable backgrounds.
- **ACT precision wave — 12/20 rules consistent (was 1/20)**: the official
  W3C test cases drove a real engine overhaul. New in the parser: inherited
  visibility model (aria-hidden with `false` re-enabling for accname,
  hidden/display:none/visibility:hidden stacks), an id→text registry
  resolving `aria-labelledby` post-parse (ids can be declared later),
  focusability model for 6cfa84 (native elements + tabindex, `disabled`
  disables, aria-disabled does not, tabindex=-1 does not count, off-screen
  focus sentinels whose id is wired in scripts are exempt, nested
  aria-hidden=false does NOT exempt), the exact ACT/WHATWG autocomplete
  grammar (section-* → shipping|billing → contact modifier only before
  email/impp/tel* → field → webauthn; disabled/hidden/aria-disabled fields
  out of applicability), meta-refresh per the HTML declarative steps (first
  parseable wins — `0:` with a colon does not parse; 0s and >20h exempt),
  zoom blocking on invalid user-scalable/maximum-scale values (negatives
  and device-width do not block), title only in (explicit or implied)
  head and never in templates/bodies, multi-token role validation, and
  name sources for img/input-image/iframe/links/buttons/headings/fields
  (alt, aria-label, resolved labelledby, title, inner image names,
  presentational/hidden exemptions with the focusable exception).
  label-in-name now implements the WCAG 2.5.3 algorithm (parens removed,
  word-level containment, single-symbol visible labels exempt, CSS-hidden
  text is not the visible label) and covers buttons, not just links.
  ARIA 1.2/1.3 roles added (searchfield, comment, suggestion, blockquote).
  Per-rule detail in docs/act-report-summary.md; residuals documented
  there (rendered-only contrast, icon-font labels, bypass heuristics).
- **ACT implementation report (W3C WAI listing play)**: `scripts/act_report.py`
  runs the shipped static engine over the official ACT test cases (single
  w3.org testcases.json, 1211 cases; ours: the rules in ACT_MAP) and emits
  the EARL JSON-LD implementation report (`docs/act-implementation-report.json`,
  act-rules.github.io format) plus an honest per-rule consistency summary
  (`docs/act-report-summary.md`). Outcomes derive from mapped signals —
  failed when a mapped signal fires; passed/inapplicable via a per-signal
  applicability table; never cantTell. Polite crawler (w3.org rate-limits
  bursts: local cache + backoff). Published as-is, inconsistencies included:
  they are the precision backlog. Submission to the W3C implementations
  list = GitHub issue w3c/wcag-act-rules with the permanent raw URL.
- **PDF forms screening (a11y_audit_pdf)**: AcroForm fields without an
  accessible label — `/TU` is what a screen reader announces; without it a
  field is heard as its technical name or as bare "button". Clear-cut case
  (zero /TU in the document) reports by type: inputs/choices/signatures →
  3.3.2 medium, buttons → 4.1.2 high; the partial case reports the honest
  count (N of M) without splitting buttons (radio-group /Parent inheritance
  makes per-field pairing unreliable in an object-parser-free screening).
  The report gains `form_fields` and `form_labels`. Same nobody-automated
  lane as the rest of the PDF screening; public-sector forms are the use
  case.
- **a11y_evidence lang= now covers manual_pending and verified manual rows**:
  the manual-only and agent-verified rows of the criteria matrix used the raw
  English MANUAL_AA strings while the rest of the matrix localized — a pack
  in Spanish reached the client with four English rows. All criterion names
  in the pack now come from the bilingual catalog in the pack's language.
  (Found live at the a11y.es vendor sync: its pack-language test caught it.)

## 5.14.0 — 2026-10-23 — "WCAG 3 preview + EN 301 549 v4.1.1"

- **a11y_wcag3_preview (tool 32) — the WCAG 3 demo nobody ships**: takes any
  audit report and re-groups its WCAG 2.2 findings under the 46 outcomes of
  the WCAG 3 Working Draft (10 September 2026), with the draft's exact
  outcome names. Honest by construction: NO score, NO tier, NO conformance
  claim (the draft's tier thresholds are explicitly TBD); the criterion→
  outcome map is curated by a11y-toolkit and labeled as such — the W3C has
  published no official WCAG 2 → WCAG 3 mapping (transition materials are
  planned). The output carries the Working-Draft disclaimer in es/en, the
  conformance-model summary (single level, core-requirement tags physical
  harm/risk/barrier/friction, reporting tiers 1–6 with tier 3 = conformance,
  per the W3C introduction) and an honest `unmapped` list. Signal-reachable
  criteria are 100% covered (pinned by tests/test_wcag3.py). Re-baseline on
  each W3C draft publication (roughly March/September). CLI:
  `a11ytoolkit wcag3 --from-audit audit.json`.
- **EN 301 549 v4.1.1 status note in every generated statement**: v4.1.1
  (published September 2026) adopts WCAG 2.2 as the web/documents/software
  benchmark, adds six 2.2 requirements, drops obsolete 4.1.1, and is the
  first version built for the EAA (new EAA mapping annex). It is NOT yet
  cited in the Official Journal: presumption of conformity stays with the
  already cited v3.2.1 (WCAG 2.1 AA) until that citation — the note says
  exactly that, in es/en, in both rd1112 and eaa frameworks. Sourced from
  the AccessibleEU Centre (European Commission) announcement.
- Docs sweep: removed a byte-identical duplicate of the a11y_audit_pdf
  entry in README (paste error), and fixed two stale pre-5.11 Spanish
  param names in README/skill (`contenido_no_accesible`, `marco=` →
  `inaccessible_content`, `framework=`).

## 5.13.0 — 2026-10-23 — "locale packs + dictionary-verified English"

- **Community locale packs (the i18n system)**: every user-facing message
  moved out of Python into `a11y_toolkit/locales/<lang>.json` — one file per
  language (es/en ship), namespaced, editable from the GitHub web UI.
  Adding a language = copy `_template.json`, translate keeping `{placeholders}`,
  and `tests/test_locales.py` validates it mechanically: same keys as English,
  same placeholders per message, a working CLDR plural expression, no empty
  values. Zero runtime dependencies (stdlib loader `a11yi18n.py`); English
  fallback chain at runtime; `{"one", "other"}` plural entries supported;
  `use_overlay(path)` lets downstream products layer brand wording without
  forking. The axe-core community-locales model, with the validation layer
  axe-core doesn't pin. Guide: docs/i18n.md.
- **Hardening wave upstreamed** (general engine quality, previously carried
  as downstream patches): `_fetch` reads with a total clock (a dribbling
  server can no longer reset per-operation timeouts forever) and prefers the
  HTTP header charset over body sniffing; `validate_redirect` injection hook
  (callers auditing untrusted URLs can veto each 3xx hop — SSRF boundary);
  `audit_site(budget=seconds)` bounds the crawl and reports
  `budget_exhausted` honestly; disprove handles site-mode reports without
  inventing score 100 (not-rechecked per page); TODAY() computed per call;
  the VPAT document is self-contained and accessible (fixed color-scheme,
  wrapping, keyboard-scrollable table — it must audit clean itself);
  `badge(brand=, palette=, height=)` lets products ship their own seal;
  the evidence pack gains `lang=` (bilingual notice/matrix/criteria names
  via locale packs) and a seal stable across re-emission (sha256 excludes
  the generation clock).
- **Native CLDR plurals**: pack entries may be `{"one", "other"}` resolved
  by the locale's plural rule — "1 pair of links / {n} pairs" is now real
  i18n, not a post-format patch.
- **Identifiers verified against real dictionaries**: every identifier in the
  package is checked against a 613,821-word Spanish-only list (Spanish
  dictionary minus English dictionaries, shipped gzipped) — not a curated
  lexicon. ~530 more Spanish identifiers found and renamed (sitios, pesos,
  firmas, _COLORES, veredicto, flujos…), including three public `a11y_diff`
  output keys (foco_* → focus_*). Both this repo and the a11y.es vendor run
  the dictionary pin. Comments stay Spanish by design (maintainer
  readability) — decision recorded in the naming pins.

## 5.12.0 — 2026-10-23 — "official sources"

- **a11y_criterion now cites the source**: every criterion explanation
  includes `understanding` — the official W3C Understanding WCAG 2.2
  document URL for that criterion (87-entry map extracted from the w3.org
  index). Agents and users get the authoritative text one link away; an
  invariant in test_solido pins that no catalog criterion ever ships
  without its link.
- **a11y_criterion understands signals**: pass `signal=kbd_trap` (the id in
  every finding) instead of a code and it resolves the criterion AND the
  published ACT rule(s) behind it — with official w3.org rule URLs and an
  honest published/proposed status. Criterion answers also list the
  toolkit signals that feed them (`toolkit_signals`). The signal→criterion
  map (115 entries) is derived empirically from the emission points and
  pinned: a new signal without its criterion fails the suite.
- **ACT map verified against the canonical w3c/wcag-act-rules repo**
  (94 rules parsed): all 21 cited rules exist; 6 titles realigned with the
  canonical wording; 5 rules are AG-WG "proposed" (now labeled as such,
  never cited as published). 17 published rules touching our criteria
  remain unmapped — curated candidates analyzed for a future release.
- **WCAG-EM cited in every audit score note** (es/en): the score is
  explicitly framed as WCAG-EM-style sampling, never as a conformance
  evaluation.
- **`a11ytoolkit init` — the agent hook**: writes (or merges, idempotently)
  an AGENTS.md block into any project telling coding agents the rule that
  matters — after any UI change, re-audit before calling the work done —
  with the exact uvx commands, how to act on findings (judgment fixes are
  human calls) and the pre-deploy snapshot+diff loop. Prints the MCP config
  and the optional skill install. `--check` is CI-friendly (exit 1 when the
  hook is missing). The repo itself gains a root AGENTS.md with the
  contribution invariants.
- **README**: the free-analyzer section now points at a11y.es only (single
  brand for the service); stale-reference sweep clean.
- **`a11ytoolkit audit --changed` — the CI gate**: audits ONLY what changed
  since HEAD (or `--base origin/main` for a branch). HTML files audited;
  untracked new files included (a fresh page cannot escape the local gate);
  deleted files skipped; other web-touched files (.css/.jsx/.vue/…) listed
  as not auditable with the reason — the honest boundary: no build, no HTML.
  Exit contract: 0 clean, 2 when high/medium findings in changed files.

## 5.11.0 — 2026-10-22 — "English-only, all the way down" (naming, evidence-driven)

The TDQS registry score (2026-10-17) flagged Naming Consistency 2/5. The
empirical scan behind this release found three layers of Spanish leaking
into the public surface an agent sees — params in the tool schemas, keys in
the returned JSON, and finding signal codes. All renamed to English, with a
permanent test (tests/test_naming.py, seven sections: schema params and
enums, descriptions, dict keys, code identifiers, string-key READS — the
exact hole where four string-reference bugs hid — and phrase-table/JS
placeholder consistency) so Spanish can never slip in again:

- **Schema params** (aliases still accepted, nothing breaks):
  `metodo`→`method`, `fecha_evaluacion`→`evaluation_date`,
  `reclamacion`→`complaints`, `disponibilidad_alternativa`→`alternative_format`
  (a11y_generate_declaration), `fecha`→`date` (a11y_badge),
  `max_pasos`→`max_steps` (a11y_keyboard), `max_tandas`→`max_batches`
  (a11y_scroll). Status enum is now `full | partial | not_conformant`
  (`plena | parcial | no_conforme` still accepted).
- **Output keys**: `aplicados/no_aplicados/por_que_no`→`applied/not_applied/
  why_not` (autofix), `tandas/fin_alcanzado/anuncios_vivos/fuera_de_pantalla/
  alternativa_cargar_mas`→`batches/end_reached/live_announcements/offscreen/
  load_more_alternative` (scroll), `pasos/paradas/ciclo{detectado,
  escape_libera}`→`steps/tab_stops/cycle{detected,escape_releases}` (keyboard),
  `campos_invalidados/detalle`→`invalid_fields/detail` (forms),
  `iframes_anidados/elementos_interactivos`→`nested_iframes/
  interactive_elements` (rendered), `idioma`→`language` (docx),
  `paginas/score_peor/senales_recurrentes/descubrimiento`→`pages/worst_score/
  recurring_signals/discovery` (site), `ultimo_audit/score_peor/score_mejor/
  total_resueltas`→`last_audit/worst_score/best_score/total_resolved` (ledger),
  `guardado_en`→`saved_to`, `accion`→`action`, `mediciones`→`measurements`,
  `razon_rechazo`→`reject_reason`, `criterios_disponibles`→`available_criteria`.
- **Signal codes** (7 renamed, all backward-compatible on ingest):
  `imgs_alt`→`img_no_alt`, `descarga_error`→`fetch_error`,
  `lang_partes`→`element_lang_invalid`, `lang_region_invalida`→
  `lang_region_invalid`, `docx_falsos_encabezados`→`docx_fake_headings`,
  `docx_sin_idioma`→`docx_no_lang`, `docx_sin_tabla_header`→
  `docx_table_no_header`. `normalize_signal()` runs at every ingest point
  (ledger, evidence pack, disprove, SARIF, ACT/EARL, budget), so reports,
  ledgers and budgets saved before 5.11.0 keep comparing correctly.
- **String-reference bugs (found by the independent review, all fixed and
  pinned)**: the injected form-error JS read `F.corto`/`F.patron` after the
  phrase table became `short`/`pattern` (TypeError killed the 3.3.1/3.3.3
  layer); `kbd_trap` messages kept a `{ciclo}` placeholder while the kwarg
  became `cycle` (crash exactly on a real trap); three error paths read dead
  table keys (`carga_error`, `selector_falta`, `color_invalido`…); Spanish
  JS transport keys (`campos`, `ejemplos`, `hayMas`, `svgColoreados`…)
  renamed together with their Python readers — verified live with Playwright.
- **Fixed along the way (found by the same scan)**: contrast guidance text
  pointed agents at output keys that no longer existed (`ratio_peor`,
  `area_pasa_aa_texto_normal`) — both languages now cite the real keys;
  keyboard `limits` and scroll `note` were hardcoded Spanish even with
  `lang=en`; the tab-stop fallback label (`parada N`) was always Spanish;
  `worst_zone.cell` position values (`superior-derecha`…) are now
  `top/middle/bottom-left/center/right`; docs/audit-report.schema.json
  documented keys the code never emitted — rewritten against the real output.
- **Total homogenization (the part earlier passes never reached)**: ~1,900
  Spanish identifiers renamed across all 25 modules via token-level rewrite
  (variables, functions, parser attrs, constants — string literals and
  comments untouched). `declaracion.py` → `a11ystatement.py`. The 2026-09
  v5.0.0 "english on the wire" pass renamed the audit-report keys and a few
  declaration params, and deliberately kept signal IDs Spanish; nothing was
  pinned, so every layer added since (scroll, keyboard, docx outputs, new
  params) shipped Spanish again. v3.9.5 had already caught "4 Spanish-only
  rendered signals shipped since 3.6" — same failure mode, point fix. The
  identifier pin (below) ends the cycle.
- **CLI flags** renamed to English across modules (declaration, vpat, badge,
  keyboard, scroll); Spanish content output (`lang=es`) is untouched.

Breaking: output KEY names changed (renames above). Input params and status
values keep working through aliases. Reports persisted by older versions are
normalized on read everywhere they are consumed. Programmatic imports of
internal functions/renamed modules (a11ystatement.generate, suggest,
build_pack, compute_score…) must switch to the English names.

## 5.10.1 — 2026-10-20 — "painted background"

The PDF contrast check (5.10.0) assumed a white background — but a PDF can
paint one with `re` + `f` before the text. White text on a dark painted rect
was a false positive (the real ratio is high). The parser now tracks the
painted fill as the effective background per text run: same bug, same fix,
same lesson as CSS var() in the HTML audit — resolve the background before
judging contrast.

Also: text-layer detection covers uncompressed content streams (was
Flate-only — legitimate uncompressed PDFs were flagged as scanned).

## 5.10.0 — 2026-10-17 — "PDF contrast + fake links — the next gap"

Two more PDF detections (extending the screening from 5.9.0), verified
with crafted PDFs and validated against the URI-annotation control:

- **`pdf_low_contrast` (1.4.3)**: parses the content stream for `rg` fill
  colors and computes WCAG contrast against the PDF's default white
  background. White-on-white and light-gray text now flagged (medium).
  No cascade, no var() — the operator IS the color, fully measurable.
- **`pdf_fake_link` (2.4.4)**: bluish fill (the classic "looks like a
  link" pattern) with NO URI annotation on the page → flagged. With
  URI annotations present, bluish text is presumed real links (control
  case verified). Screen readers do not announce styled text as links.

Both are review-grade heuristics: a PDF's painted background may exist
(detectable via `re f` operator — queued); default white is the honest
assumption. Full contrast needs the painted-background resolution.

## 5.9.0 — 2026-10-17 — "the details, part two"

The queued detail pass, shipped. Three new tools (31 total) plus precision:

- **a11y_reduced_motion**: does the site HONOR prefers-reduced-motion?
  Counts looping CSS animations, reloads emulating reduce, counts again.
  If the number does not drop, the site ignores the user's preference
  (2.2.2; 2.3.3 AAA). Nobody else automates this.
- **a11y_forced_colors**: does content survive forced-colors: active
  (Windows High Contrast)? Flags SVGs with hardcoded colored fills.
- **a11y_docx_screen**: DOCX accessibility screening — images with no alt
  text, fake headings, document language, tables without header rows.
- **Precision**: bold 700; 2.5.8 spacing exception; 1.3.5 token values vs
  WHATWG section 7.5; reading_level by page language; not_measured in
  static reports; dark-mode contrast.
- Contract tests new — first run caught three live bugs fixed here.

31 MCP tools + 6 prompts; 15 suites green.

## 5.8.0 — 2026-10-16 — "the details nobody saw"

The detail pass over WCAG 2.2 — ten delicate checks verified in code,
three real gaps found and closed, the rest confirmed correct (bold 700 ✓,
region validation now real ✓, muted-autoplay exemption ✓, img-in-link
naming ✓, asterisk+required ✓):

- **2.4.2 generic titles**: "Untitled document", "Inicio", "Page 1" were
  accepted. Now a `title_generic` review finding (low) — the empty case
  stays `title_missing` (medium).
- **3.1.1 invented regions**: `lang="en-ZZ"` passed as valid. The region
  subtag is now validated against ISO 3166-1 alpha-2 + UN M49 numeric
  (es-AR ✓, en-ZZ flags, es-419 ✓) — a `lang_region_invalida` review
  finding (low), because a reader cannot pronounce a region that does not
  exist.
- **2.5.8 spacing exception**: undersized targets pass when the nearest
  neighbor is ≥24px away — no more false positives on isolated small
  controls (the standard’s own exception, never implemented here).
- **1.3.5 autocomplete VALUES validated** against WHATWG §7.5 (one-time-
  code, webauthn, contact schemes, section-* wildcard, on/off), not just
  presence.
- **Bold threshold 700** (spec): semibold no longer gets the large-text
  3:1 pass (three computation sites).
- **reading_level**: Fernández-Huerta for Spanish pages, Flesch for
  English — selected by the page's `lang`, computed over visible prose
  only (script/style/title excluded), never scored (3.1.5 is AAA).

Precision is measured in the replays: every fix above has a live
verification (generic title fires / good title silent / en-ZZ flags /
es-419 passes / isolated 20px button exempt / adjacent 20px buttons
flagged / dark-only contrast failure caught).

## 5.7.0 — 2026-10-16 — "measurement quality + the spaces nobody automated"

The precision pass over every measurement, plus two capabilities that close
real gaps (each verified live, reviewed, and re-reviewed before shipping —
the review caught 2 P1s and 5 P2s in the first draft, all fixed):

**Measurement precision**
- Bold threshold 600→700 everywhere (spec's "bold" is 700: semibold text
  was getting the 3:1 large-text pass it must not).
- 2.5.8 target size implements the **spacing exception**: undersized
  targets pass when the nearest neighbor is ≥24px away (precomputed
  neighbors, early condemnation — no more false positives on isolated
  small controls).
- 1.3.5 validates autocomplete **values** against the WHATWG §7.5 token
  set (incl. one-time-code, webauthn, contact schemes, section-*), not
  just presence.
- Static reports carry `reading_level` (Fernández-Huerta for Spanish
  pages, Flesch for English — chosen by the PAGE's lang, computed over
  visible prose only): informational 3.1.5, never scored.

**New: the spaces nobody automated**
- **`a11y_vtt_check` (tool 27)**: caption CONTENT quality — malformed
  timing, empty cues, overlaps, >21 chars/second (BBC/Netflix standard),
  coverage vs media duration (union of intervals). Everyone stops at
  "<track> exists"; this judges what viewers actually get.
- **`a11y_audit_pdf` (tool 28)**: zero-dep PDF structural screening —
  tagged tree, title, /Lang, outline, /Alt, text layer (scan detection
  requires the image+no-text pattern), encryption at the trailer, zlib-
  bomb-capped stream inspection. axe, pa11y, Lighthouse: HTML only.
- **Dark-mode contrast**: `a11y_audit_dom(color_scheme="dark")` emulates
  prefers-color-scheme — dark themes fail where light passes, and nobody
  (axe included) audits both.
- HTTP fetch gate accepts content-types per caller (text/vtt for
  captions); reading-level and 2.5.8 fixes above.

28 MCP tools + 6 prompts; 15 suites; prefers-reduced-motion check queued
(design note: needs a second page context, not a param).

## 5.6.0 — 2026-10-13 — "contract & usability gates"

Four bets from the quality pass, each tested before, retested after and
reviewed twice (a code-review pass found one P1 and two P2s in the first
draft — all fixed and live-validated before this release):

- **Contract tests** (`tests/test_contract.py`): every tool's schema,
  dispatch and real function signature must agree — verified by parsing the
  dispatch source and cross-checking with `inspect`. First run found three
  live bugs (auth_state silently dropped in a11y_hover and
  a11y_sr_transcript; a11y_autofix's schema missing url/form_errors) and a
  schema-drift family: five stray `browser` entries living OUTSIDE
  `properties` (invisible to every client). Fixed at the source; the
  runtime patch is gone; a shape-guard now rejects orphan inputSchema keys.
- **Journey budgets** (`a11ytoolkit journey-budget`): the usability
  regression gate — rerun the same blindfold task after each deploy and
  only NEW high friction (or a pass degrading) blocks. Keys are stable
  `criterion:signal` (D3); severity collisions resolve to the worst; exit 2
  = NO-GO, exit 1 = usage error, and `--init` refuses to write a poisoned
  baseline.
- **Ledger is crash-safe**: atomic writes (tempfile + fsync + os.replace),
  per-path thread lock plus flock for multi-process, and corrupted files
  are quarantined (.corrupto-TS) instead of crashing the run. Stress-tested
  with 8 threads × 25 records.
- **Precision fixes**: tooltip dismissal judged per-element with real
  visibility (checkVisibility; display:none/visibility:hidden/opacity:0
  hiding now works — live-validated) and forms 3.3.1/3.3.3 only count
  NEW/changed post-submit text (help text no longer masquerades as error
  identification — validated in Chromium with novalidate fixtures).
- **October axe benchmark published**: bench/README.md + results/2026-10.json
  (gov.uk: 5 criteria vs axe's 1, including the 3.91:1 axe marks incomplete).

13 suites green (test_contract new); D14/D15 in the architecture map.

## 5.5.1 — 2026-10-13 — "static honesty"

External critique: a static audit scored 100 while a button failed on
screen — its 1.4.3 check never resolves class-based CSS
(`.btn-primary{background:var(--x)}`), and the report never said so. The
rendered audit always could (that's the gov.uk 3.91:1 finder); the hole
was the static report's silence. Closed three ways:

- **`not_measured` in every static report**: the 17 criteria that require
  the rendered audit, each with its reason — a static 100 can no longer
  read as "contrast is fine".
- **The score note says it out loud** (es/en): "THIS static pass did NOT
  measure contrast (1.4.3), target size or the criteria in not_measured".
- **`RENDERED_ONLY` is now canonical in `a11ycrit`** — one shared set for
  the static reports and the evidence pack's not-run logic (previously a
  private set inside the packer). The MCP routing hint for a11y_audit_url
  states the limit too.

No scoring change: the score still measures what it measures; the report
now says what it doesn't.

## 5.5.0 — 2026-10-12 — "US/ADA + measurement + interop"

Five bets from the ecosystem gap analysis, landed together (no release yet —
`make release` when the author signs off):

- **VPAT 2.5 (WCAG edition) generator** (`a11yvpat.py`, MCP tool
  `a11y_generate_vpat`, CLI `a11ytoolkit vpat`): the US/ADA counterpart of
  the EAA declaration. The full 55-criterion WCAG 2.2 A/AA table with
  Remarks auto-filled from the evidence pack (status, measured values,
  examples, remaining human effort). Honesty rule pinned in `test_vpat.py`:
  every Conformance Level starts at **Not Evaluated**, automated fails force
  Does Not Support, and only a qualified human's `overrides` + a signature
  block referencing `pack.sha256` turn the DRAFT into a claim. The machine
  fills Remarks, never the level.
- **Pixel-sampled contrast over images/gradients in the rendered audit**
  (`a11ydom.py`): text zones the computed-contrast pass could only count as
  "review" are now captured in-browser and measured for real — screenshot
  clip, pure-Python PNG decode (new `decodificar_png`, zero-dep), sampling
  with text pixels excluded (new `sample_rgb(excluir_texto=…)` in
  `contrast.py`). Failures ship as `contrast_image_fail` (high) with the
  worst ratio and % of AA-passing area; what cannot be measured stays an
  honest `contrast_review`. This is the axe gap
  ([dequelabs/axe-core#4628](https://github.com/dequelabs/axe-core/issues/4628)):
  gradient backgrounds, marked "incomplete" there, measured here.
- **`a11y_contrast_dom`** (MCP tool + CLI `a11ytoolkit contrast-dom`): the
  auto-region companion — one selector, and the tool screenshots, decodes and
  samples the element against whatever is behind it. No manual screenshot,
  no region math.
- **ACT Rules interop** (`a11yact.py`, CLI `a11ytoolkit earl`): curated
  signal → ACT rule map (22 signals, 23 published rules, partial by design —
  never invented rules, documented in `ACT_NOTES`) + EARL 1.0 JSON-LD export
  where failures are asserted and absence is never asserted as pass.
- **Screen-reader cross-check scaffold**: `docs/sr-crosscheck.md` (NVDA via
  CI harness + VoiceOver via Caption Panel) and
  `scripts/voiceover-capture.applescript` (experimental, human-driven).
- **Watch loop productized**: the audit → budget → pack → badge loop runs as
  a hosted companion built on this engine (separate codebase, not in this
  repository).

Tests: `tests/test_png.py` (PNG decoder + sampler), `tests/test_vpat.py`
(derivation honesty + overrides + pack hash in the document),
`tests/test_act.py` (canonical ids, no orphan signals, EARL outcomes).
Counts bumped 24 → 26 MCP tools across README, ARCHITECTURE, visuals and the
pinned invariants.

- **a11y.es companion**: the server instructions point to the hosted
  companion (separate private codebase, decoupled from this engine).
  Auditing stays free; the human signature and monitoring are the paid
  part.

## 5.4.2 — 2026-10-11 — "changelog correction"

Release-process note: the tag v5.4.1 was burned — it was cut by hand
(changelog + commit) without the atomic version bump, so its files still
said 5.4.0 and PyPI rightly refused the duplicate wheel. Our own D12 rule,
applied to ourselves: a published id is never edited, it is superseded.

The re-review of v5.4.0 caught something worse than any bug: **five fixes
that our own changelog announced were not in the code.** This release fixes
all five for real, plus the two regressions our own patches introduced, and
pins each one in `tests/test_revision_externa.py` (round 2).

Corrections to 5.4.0’s claims, now actually in the code:

- **autofix and `<script>`**: 5.4.0 said "no longer touches scripts" — false.
  There was no masking; the double-quoted case corrupted the JS (the
  single-quote case survived by accident). Now: real masking of
  `<script>/<style>/<!-- -->` before every transform, restored before
  return. `<textarea>` deliberately stays unmasked — its error layer goes
  after the close (5.2.1) and its content stays intact.
- **rendered contrast and TEXT alpha**: 5.4.0 claimed the main scan composes
  text alpha — the edit never landed. Now it does, with an inline `over_`
  that tolerates alpha-less parses; verified live in Chromium:
  `rgba(255,255,255,.3)` on black reads 2.48:1 (was a silent false 21:1).
- **browser detection chain**: `p` → `pw` in the chrome/msedge lambdas
  (we had "refuted" this by grepping the wrong shape — the bug was
  `lambda pw: p.chromium`, not `lambda p`).
- **focus indicator by border** (2.4.7): `outline:none; border:3px solid`
  no longer reported as invisible.

New regressions from our own 5.4.0 patches, fixed here:

- `_attrs` read single-quoted attributes as empty strings (findall fills
  `''`, not `None`) — the autofix silently stopped applying autocomplete to
  single-quoted HTML. Now `finditer` with true group semantics.
- viewport removal scanned for `>` without respecting quotes
  (`data-note="a>b"` corrupted the document). Quote-aware tag-end scan.

Both external reviewers were right where it counted. The lesson is pinned
next to the tests: **a fix is not shipped when the changelog says so — it is
shipped when the reproduction fails.**

## 5.4.0 — 2026-10-11 — "the second review" (40 findings, verified one by one)

A deeper external review (full module read, all suites executed, browser
verification of rendered failures) reported ~40 findings. Same protocol as
5.3.0: verify first, fix what reproduces, refute what doesn't, pin
everything. Fixed here:

**Critical / high**
- autofix no longer touches `<script>`, `<style>` or `<!-- -->` content in
  its attribute paths (verified clean; masked-tag regex now quote-aware, so
  `value="a>b"` survives autocomplete injection and error-layer placement).
- viewport removal consumed only up to the closing quote, leaving an orphan
  `>` in the page (`<head>></head>`). Now removes the whole tag.
- JSON-RPC 2.0 compliance: parse errors answer `-32700`, non-object
  requests `-32600` (previously the stdio process died on `null`/`[]`/`123`
  and stayed silent on malformed lines).
- `lang` in declarations is HTML-escaped in depth (defense behind the BCP-47
  validation) — the injection path is closed twice.
- rendered audit composes the TEXT color alpha, not only the background:
  `rgba(255,255,255,.3)` on black now reads ≈2.46:1 (was a false 21:1).
- 1.2.2 captions: the `elif` branch was unreachable — every page with a
  `<video>` produced a guaranteed false positive. One merged branch.
- `audit --pages N` (the README's flagship example) crashed on a missing
  `--no-sitemap` argparse flag. Fixed; flag added.
- `fieldset_missing` fired on correctly-wrapped radio groups (final-state
  boolean). Now tracked per group.
- 3.3.2 massive blind spot: checkbox/radio/file/range/color without labels
  were never flagged. Now every input but `hidden` is checked.
- color channels clamped at parse (rgb negatives, hsl >100%) and `hexs`
  defends — `rgb(-10,300,5)` produced invalid hex `#-58a03` and a fake ratio.

**Medium**
- PPM parser: CRLF headers shifted every pixel by one byte — plausible but
  wrong output (red-on-red scored 2.92). Fixed, and `.ppm` now always uses
  our spec-compliant parser (PIL shifts too).
- aria-live monitor: announcement text was interpolated into `innerHTML` —
  DOM XSS from the audited page. Rebuilt with `createElement`/`textContent`;
  embedded module regenerated.
- journey: friction now honors `lang='es'`; outcome booleans are strict
  (`"false"` no longer means true).
- evidence: disprover-rejected findings can't revive (extends 5.3.0);
  `mode: 'static'` present in every static report (SARIF/evidence contract).
- static audit: boolean `required` detected; fieldset tracked per group.

**Low (batch)**: `test_journey` + review suite in `make test` and CI;
`.playwright-mcp/` snapshots out of the repo; `autoplay muted` no longer a
1.4.2 finding; `aria-live="off"` not a status region; `tabindex=" 1"`
detected; badge truncates before escaping.

**Queued for 5.4.x/5.5** (verified real, needs design): rendered tooltip
check by element visibility (not node counts); forms JS distinguishing
help-text from error identification; ledger atomic writes + per-mode scope;
WCAG-EM consistent-navigation by order; es-catalog 27 typical_failures still
in English; hostile-input fuzz table for parse_color/image_contrast.

## 5.3.0 — 2026-10-11 — "the external review"

An external code review (2026-10-11) landed 6 P1/P2 claims and 10 further
findings. Every claim was **verified before acting** — 12 confirmed, 2
refuted (no `p`/`pw` lambda bug; the textarea case needed a `<form>` wrapper
to reproduce, then confirmed). All twelve confirmed findings are fixed and
pinned in `tests/test_revision_externa.py`:

- **`a11y_disprove` crashed on every call** (UnboundLocalError): our 5.1.1
  rename touched the signature but not the body. Fixed; and modes without a
  re-verifier now return `not-rechecked` instead of substituting a static
  audit — `rejected` is reserved for checks that actually disprove.
- **MCP contract**: `prompts/get` (the spec method) implemented — we only
  handled `prompts/call`, and our own test replicated the wrong method. Both
  now work; the test asserts the standard.
- **`auth_state` was accepted and silently dropped** in the dispatch of
  audit_dom, snapshot, scroll, keyboard, reflow and diff_urls — clients got
  unauthenticated audits of login-walled pages. Now transmitted everywhere.
- **`browser` parameter** exposed in the schemas of the rendered tools that
  support it (audit_dom, keyboard, reflow, sr_transcript).
- **autofix no longer corrupts `textarea`/`select`**: the error layer was
  injected INSIDE content-bearing elements, becoming their value. It now
  goes after the close; options and content preserved (regression-tested).
- **`_attrs`** crashed on empty attribute values (`value=""`) — StopIteration.
- **contrast**: modern space syntax with alpha (`rgb(0 0 0 / 50%)`) crashed;
  negative channels now clamp to 0. Focus-state text contrast uses the
  typographic threshold (4.5:1, or 3:1 for genuinely large text) instead of
  a blanket 3:1.
- **`a11y_diff`**: losing a focusable element is now `ok:false` with
  `focus.removed` — the exact regression (tabindex="-1" on the pay button)
  the old common-order comparison let through.
- **evidence pack**: findings marked `rejected`/`not-rechecked` by the
  disprover can no longer revive as failures; `_RENDERED_ONLY` now covers
  the specialized modes (forms, hover, keyboard, scroll) so static-only
  packs say `not-run` instead of implying coverage.
- **declaration**: the default method no longer claims expert manual review,
  axe-core checking and screen-reader testing that nobody performed — it
  states, in both languages, that the document is an unvalidated draft.
- **limits**: gzip responses decompress under a hard cap (61 bytes → 10 KB
  was the reviewer's proof); `_descarga` enforces the http/https-only policy
  for every path (the multi-page crawl skipped it).
- **CI/tests**: the dead `or True` assertion removed; `prompts/get` asserted;
  Playwright + Chromium now installed in CI so the rendered suites run, and
  Python 3.9 (our declared floor) entered the matrix.

Refuted claims are documented in the review-response commit message.

## 5.2.1 — 2026-10-09 — "annotations that tell the truth"

A TDQS audit (Glama's per-tool scoring) caught what the wire already said
about two tools and what the annotations denied:

- **`a11y_ledger`**: `record` mutates a persistent file and is not idempotent
  — `readOnlyHint` and `idempotentHint` were both wrong (scored 1/5 on
  Behavior). Now `false`/`false`.
- **`a11y_forms`**: it REALLY submits forms with invalid data — no longer
  declared read-only, and its description now carries the explicit usage
  guard: test/staging forms or forms you own; never production forms that
  trigger real emails, orders or leads.
- **Every tool description now states its return shape** ("Returns JSON:
  …") — 24 of 24, closing the Completeness penalty on tools like
  `a11y_audit_dom`.
- **`pages` parameter** gains `minimum: 1, maximum: 20` constraints.
- Optional `output_path` writers (badge, autofix, evidence, journey,
  declaration) disclose in-description that they write only when given.

No behavior changes — the wire verbs, schemas and outputs are untouched;
the annotations and descriptions now match what was always true.

## 5.2.0 — 2026-10-05 — "navigate like a screen-reader user"

Blindfold, level two — the research pass:

- **Five new friction patterns** model how real screen-reader users move:
  `journey_heading_nav_broken` (2.4.6) and `journey_landmark_missing`
  (2.4.1) — SR users navigate by headings and landmarks FIRST, Tab second,
  so a Tab-walk alone never sees these; `journey_mode_confusion` (4.1.2,
  keyboard-swallowing custom widgets), `journey_duplicate_targets` (4.1.2,
  ambiguous accessible names), `journey_dynamic_stale` (4.1.3, the tree
  changed under the agent with no announcement). Catalog: 15 patterns,
  parity-tested.
- **The `blindfold-task` prompt now instructs SR-native navigation**: list
  headings and landmarks from every snapshot and jump by them — navigation
  itself is under test.
- **Golden rule added** to the skill: navigate by headings/landmarks first,
  Tab as fallback; broken hierarchies are findings, not inconveniences.
- **Worked example, run for real**: `docs/journey-example.md` — the author
  executed a blindfold journey against a failing fixture strictly by the
  rules (snapshot-only perception, accessible-name actions, gave_up
  protocol). Result: blocked, 0/100, six findings across six criteria.
  The run validated state-preserving perception, the new navigation rules
  and the gave_up protocol in the wild.

## 5.1.1 — 2026-10-05 — "blindfold sees with the right eye"

Functional fix to the blindfold loop: the prompt told the agent to perceive
via `a11y_sr_transcript`, which opens a FRESH page — mid-journey that loses
session state (filled forms, open dialogs). Perception now happens through
the agent's own browser accessibility snapshot at every step (state-
preserving); `a11y_sr_transcript` stays as an optional one-shot at journey
start for the linearized prose. Tool description and skill row updated, plus
four golden rules for running journeys (no vision fallback, same tab,
friction logged at the step it happened, 320px runs for mobile).

Also: the one code comment naming a specific marketplace is now generic.

## 5.1.0 — 2026-10-05 — "blindfold"

The capability no other accessibility tool has: **task-based non-visual
usability testing, where the agent IS the screen-reader user.**

- **New prompt `blindfold-task`**: the agent attempts a REAL task ("sign up",
  "checkout", "password reset") perceiving ONLY the accessibility tree
  (`a11y_sr_transcript` / `a11y_snapshot`) and acting only by accessible name
  and keyboard. Reading HTML, screenshots or CSS is forbidden by the prompt —
  what is not in the tree does not exist. After every action it re-perceives
  and logs friction.
- **New tool `a11y_journey_verdict`**: turns the friction log into a
  deterministic scored verdict — start 100, −25/−12/−5 per high/medium/low
  friction, −15 if the task was only completable via a workaround; verdicts
  pass / partial / fail / blocked (gave_up is a paid outcome, not an agent
  failure). Friction items map to WCAG criteria via a 10-pattern catalogue
  (`journey_unnamed_control` → 4.1.2, `journey_focus_lost` → 2.4.3, …) or raw
  criterion + issue, validated against the 55 A/AA set.
- **Evidence pack integration**: journeys enter as `report:journey`; a high
  friction observed in a real task is an `automated-fail` in the matrix —
  usability evidence with the same hash chain as everything else.
- Honesty guard: the verdict's score_note states a pass means ONE task was
  completable non-visually by an AI agent — not conformance, not a human
  screen-reader user.
- Also: MCP argument `informe` → `report` in `a11y_disprove` (a v5.0.0
  rename leftover), and gen-visuals fully on English keys (GIF regenerated
  at 24 tools · 6 prompts).

## 5.0.0 — 2026-09-23 — "english on the wire"

Every JSON key the toolkit emits is now English. The toolkit was born as a
personal Spanish tool and, when the project went English-first, the prose was
translated but the wire keys froze — `criterios`, `estado`, `esfuerzo`,
`hallazgos`, `minutos`, `severidad`, `senal`… That split is gone.

- **Evidence pack → `a11y-evidence-pack/2`**: every key renamed
  (`criterios`→`criteria`, `estado`→`status`, `esfuerzo`→`effort`,
  `esfuerzo_pendiente`→`effort_pending`, `artefactos`→`artifacts`,
  `evaluador`→`reviewer`, `manual_pendiente`→`manual_pending`,
  `formato`→`format`, `generado`→`generated`, …).
- **MCP arguments**: `informes`→`reports`, `verificados`→`verified`,
  `evaluador`→`reviewer`, `entidad`→`entity`, `marco`→`framework`.
- **Audit reports**: `hallazgos`→`findings`, `severidad`→`severity` with
  values `high`/`medium`/`low`, `senal`→`signal`, `remediacion`→`remediation`,
  `resumen`→`summary`, `score_nota`→`score_note`, `modo`→`mode`.
- **Contrast tools**: `veredictos`→`verdicts`, `ratio_peor`→`worst_ratio`,
  `area_pasa_aa_texto_normal_4_5`→`area_passes_aa_normal_text_4_5`,
  `zona_peor`→`worst_zone`, `sugerencia_aa`→`aa_suggestion`, …
- **Snapshot/diff**: `elementos`→`elements`, `orden_foco`→`focus_order`,
  `aniadidos`→`added`, `eliminados`→`removed`, `renombrados`→`renamed`, …
- **Budget/ledger/criterion tool**: `senales`→`signals`,
  `bloqueantes`→`blocking`, `historial`→`history`, `exige`→`requires`,
  `fallos_habituales`→`typical_failures`, `como_comprobar`→`how_to_check`, …

Coordinated with the Countersignatory exchange before their resolver hardens:
their draft-2 schema referenced the Spanish keys and updates to English in the
same window (their namespace, their rename).

Signal identifiers (stable codes like `img_sin_alt`) are unchanged — they are
IDs, not prose, and renaming them would invalidate existing error budgets.

## 4.0.1 — 2026-09-23 — "aligned with the market"

Docs-only release: the canonical effort-class documents adopt the two rules the
Countersignatory exchange formalized against the published table
(cs-a11y-classes-2026-09-23):

- Rule 1 is now two-sided: confirming a measured `automated-fail` is the MIN
  human class; certifying a PASS always costs the criterion's full table class.
  A MIN confirmation can never become a pass.
- The NA settlement rule: a criterion quoted at its class settles at MIN when
  the human verdict is `not_applicable` with a reason — the buyer does not pay
  for examination that did not happen.

No code changes; `_EFFORT` and the packs it emits are unchanged.

## 4.0.0 — 2026-09-22 — "the package"

The repository grew a proper layout — 37 tracked files sat in the repo root;
now the root is 7 files and 8 directories:

- **`a11y_toolkit/` package**: all 18 Python modules plus `arialive.js` moved
  under one package; intra-package imports are relative. The supported
  surfaces are unchanged: console scripts (`a11ytoolkit`, `a11y-toolkit-mcp`),
  `python3 -m a11y_toolkit.<module>`, and the MCP stdio protocol.
- **`tests/`**: the seven suites moved out of the root; every CLI end-to-end
  test now drives the module (`-m`) path, not a file path.
- **`.github/`**: SECURITY, CODE_OF_CONDUCT and CONTRIBUTING moved there
  (GitHub still surfaces all three).
- **BREAKING (hence the major)**: direct `import a11yaudit` from the
  installed package no longer works — use `from a11y_toolkit.a11yaudit
  import …`. Console scripts and the wire protocol are untouched, so every
  documented client (uvx, pipx, smithery.yaml, server.json package
  arguments) keeps working verbatim.
- `scripts/versionar.py`, the Makefile, CI and the pre-push hook follow the
  new paths; versionar's obsolete test_mcp version bump is gone (the
  assertion derives from `server.VERSION` since 3.21.0).

## 3.21.0 — 2026-09-21 — "the priced pack"

The evidence pack now prices the human half, and the count drifts are gone:

- **Human-effort classes as data**: `_EFFORT` in `a11ycrit.py` classifies all
  55 A/AA criteria by what the human still does after the machine's best
  signal — MIN 23 (read and confirm, 1-3 min), MED 19 (verify in the
  browser, 5-10 min), MAX 13 (real interaction and judgment, 15-30 min).
  Canonical table: [docs/effort-class-table.md](docs/effort-class-table.md).
- **`a11y_evidence` emits the priced scope**: every matrix row carries
  `esfuerzo {clase, minutos, porque}` and the pack adds
  `esfuerzo_pendiente` — remaining human minutes by class and in total
  (313-649 min for a full page, before any `agent-verified` promotion).
  The quote input for a review marketplace, computed, not estimated.
- **Normative rules pinned**: a measured `automated-fail` earns its
  criterion the MIN human class; `not-flagged` on a partially-covered
  criterion never earns a lower class. `test_solido` pins the normative
  A/AA set (55, w3.org/TR/WCAG22), the level of every criterion, the
  effort distribution and the pack totals — the drift this release fixed
  cannot silently return.
- **Two real drifts found and fixed** by diffing the catalog against
  w3.org/TR/WCAG22: the coverage claim said "51 of 54 (94%)" when the
  normative A/AA set is 55 (→ "51 of 55, 93%"); the evidence matrix
  carried AAA 3.2.5 (Change on Request) as if it were A/AA while AA 1.4.12
  (Text Spacing) was missing from it. The catalog also mislabeled 2.4.4 as
  AA — it has been Level A since WCAG 2.0 (2.4.9 is the AA variant).
  The signal list in the README gained the real 1.4.4 and 1.4.13 signals.

## 3.13.1 — 2026-09-15 — "the review pass"

The post-release from-zero review caught three drifts, one functional:

- **`verificados` was documented in the a11y_evidence schema but the server
  dispatch did not pass it through** — the function worked, the MCP tool
  ignored the parameter. Found by calling the installed PyPI package
  end-to-end; now pinned by an MCP-level regression test (schema-documents-
  it ≠ dispatch-passes-it — the same class as the CLI dispatcher bug of
  3.9.1: every public path needs its own test through the real boundary).
- The published spec (docs/evidence-pack-schema.md) predating agent-verified:
  status and `verificacion` field now documented, with the pack/1 additive-
  extension note for anyone building against it.
- docs/evidence-pack.sample.json regenerated (36 matrix entries carried the
  duplicated-criterion-code bug from pre-3.13; sample now built with 3.13).

*(3.14–3.20: internal iterations, released without changelog entries — history lives in git)*

## 3.13.0 — 2026-09-15 — "beyond"

The three gaps a real consultant hits daily — and no MCP a11y tool covers.

- **Sitemap-driven site audits**: `a11ytoolkit audit --pages N` now enumerates
  pages from /sitemap.xml first (WCAG-EM's own sampling source, incl. nested
  sitemap indexes, bounded at 200 URLs), falling back to link discovery when
  no sitemap exists. The report records which strategy ran (`descubrimiento`).
  Two real bugs found shipping it: nested sitemaps exceeded the 3MB fetch
  ceiling (sitemaps now parse a 2MB prefix — full files are not needed for a
  bounded sample), and the no-crawl extension guard (.xml is a non-HTML
  extension!) was eating the nested sitemaps themselves.
- **Audits behind login**: all five rendered tools (audit_dom, reflow,
  keyboard, scroll, snapshot) accept `auth_state` — a path to a Playwright
  storage_state JSON exported from a logged-in session. Staging environments
  are finally auditable; the file stays local, nothing is uploaded.
- **The agent-verified status**: the conformance ladder always promised
  "agent-verified" but the evidence pack could not record it. `verificados`
  (criterion codes checked against the sample per the skill's manual
  checklist) now promotes manual-only and not-flagged criteria to
  `agent-verified` in the matrix, with the verification source recorded —
  and automated-fail STAYS fail: verification never erases a finding. The
  human homework list shrinks to what is actually unreviewed.

## 3.12.1 — 2026-09-15 — "the missing descriptions"

Glama/TDQS scored us 4/5; the breakdown pointed at real gaps, now closed:

- **100% parameter documentation**: every input of all 17 tools carries a
  description (a11y_generate_declaration went from 8% coverage and 3.6/5 —
  the worst tool — to fully documented, including what estado/marco/reclamacion
  mean legally).
- **Sibling-routing guidance** added to every tool description ("prefer
  a11y_audit_dom when…") — the TDQS Usage Guidelines dimension.
- Both pinned by test_solido: a parameter without a description, or a tool
  without routing/title/annotations, now fails CI. The score cannot rot.
- Deliberately NOT changed: tool names (verb/noun mix — renaming would break
  published users for a heuristic) and the 17-tool count (>15 "ideal" — each
  maps to a distinct workflow step; cutting tools to please a scorer would
  make the toolkit worse).

## 3.12.0 — 2026-09-07 — "the honest two-thirds"

Can you cover all of WCAG? No — several criteria are judgment by definition,
and claiming otherwise is the overlay trap. So we grew the two coverages that
are honest: machine signals and knowledge.

- **12 new partial signals** on previously manual-only criteria, all
  review-severity where judgment is still needed:
  static — 2.2.2 (marquee/blink/inline infinite animations), 2.5.1
  (gesture/drag handlers with no click alternative), 2.5.4
  (deviceorientation/devicemotion), 1.3.4 (orientation lock incl. script
  bodies), 1.2.3/1.2.5 (missing descriptions tracks), 1.3.3 (sensory-only
  instruction text, es+en patterns);
  rendered — **1.4.12 Text Spacing** (injects the official override set and
  counts clipped texts — not even axe automates this), 1.4.1 Use of Color
  (link-in-text-block: color-only links, no underline, <3:1 vs surrounding
  text), 1.3.2 (DOM-vs-visual order inversions per parent), 2.2.2 (computed
  looping animations);
  site-level — 3.2.3 (nav-signature drift across crawled pages) and 2.4.5
  (multiple ways: search/sitemap detection) via the existing crawl, as a
  pure function (evaluar_sitio) testable without network.
- **Criteria touched: 26 → 38 of ~55 A/AA.** Knowledge catalog complete:
  every touched OR manual A/AA criterion (53) now has an a11y_criterion
  entry — the manual ones say exactly how an agent verifies them by hand.
- Evidence pack homework list shrank 27 → 15, each removal backed by a
  real signal (not promises). README/comparison updated to 38.
- Regression fixtures for every new signal; the criteria-count invariant now
  asserted in one place only.

## 3.11.0 — 2026-09-07 — "the countersignature-ready pack"

Born from an outside insight (a UK marketplace founder noted the seam our own
ladder already documented: an agent can produce a thorough audit and still not
a conformance statement, because conformance needs a person behind it). We
took the design lesson, not the dependency.

- **New tool `a11y_evidence`** (17th): builds the vendor-neutral machine→human
  handoff object. Input: any mix of audit reports (static, rendered, reflow,
  keyboard, scroll) + optional snapshot. Output: full criteria matrix
  (automated-fail / automated-review / not-flagged — explicitly NOT pass /
  manual-only), the 27 A/AA criteria with no automated signal anywhere (the
  human reviewer's homework), every artifact SHA-256-hashed with timestamps,
  and an empty signature block whose statement must reference the pack's own
  hash — tamper-evidence by construction. Any qualified human can
  countersign it; the toolkit never claims conformance.
- CLI `a11ytoolkit evidence`, wcagem-guide tier 2→3 bridge section, skill
  decision-table row. Hash determinism and tamper-response tested.

## 3.10.0 — 2026-09-07 — "actually English-first"

The repo claimed EN-first while defaulting to Spanish. A full-language audit
fixed every surface:

- **Default output language is now ENGLISH everywhere** (39 call sites:
  all functions, CLI argparse, MCP server; `--lang es` / `lang: "es"` still
  selects Spanish — the bilingual output remains the product feature).
- **bench/README.md translated** (36 Spanish lines — a whole doc had shipped
  in Spanish).
- **All 13 module docstrings in English** — they are the CLI `--help` text.
- Remaining Spanish runtime/argparse strings translated (contrast usage
  hints, budget errors, download errors now bilingual via the catalog).
- **CI fixed for Python 3.10**: test_solido imported `tomllib` (3.11+);
  version now parsed with a regex — stdlib-only on 3.9+ again.
- Process fix after two mid-flight script aborts: mechanical regex replaces
  with post-verification grep instead of anchor-asserted batches that abort
  halfway and leave trees half-applied.

## 3.9.5 — 2026-09-07 — "solid by construction"

The fragility classes eliminated at the root, not patched again.

- **`test_solido.py` (invariants suite)**: catalog es/en parity, every
  finding key has its `_rem` pair, CRIT parity, version equality
  (pyproject == server == server.json), README/GIF tool+prompt counts pinned
  against reality, and a deterministic hostile-HTML fuzz battery.
  **It caught a real shipped bug on its first run**: four rendered-mode
  signals (focus_obscured, kbd_trap, reflow_fail, state_contrast) existed
  only in Spanish — English users received the raw signal key as the finding
  text since v3.6. EN texts added.
- **`scripts/versionar.py` / `make release V=X.Y.Z`**: the single command for
  releases — atomic bump of all four files with anchor asserts, fast suites
  as a gate, refuses to proceed on red. Replaces ten releases of manual
  triple bumps.
- **`.githooks/pre-push` (`make hooks`)**: no push leaves this repo with a
  red suite again — the exact failure that shipped 3.9.3 is now structurally
  impossible in any clone that ran `make hooks` once.
- a11ydiff: graceful message without Playwright (was a raw traceback) and
  `diff` now exits 0/2 by verdict (dead `0 if True else 1` finally retired).
- Makefile (test/fast/hooks/visual/release), CONTRIBUTING "hard-won rules"
  section, CI runs the invariants suite.

## 3.9.4 — 2026-09-07 — "fresh eyes, round two" (supersedes 3.9.3: explicit criterion registry shipped)

Same content as 3.9.3 plus the registry fix (26/26 standalone, no import side effects). 3.9.3 was published minutes before the hotfix; same-version republication is not possible on PyPI.

## 3.9.3 — 2026-09-07 — "fresh eyes, round two"

A second from-zero pass over surfaces the first one didn't attack.

- **Protocol battery**: the server under hostile input — unknown tool, missing
  required args, unknown prompt, unknown method, notifications, raw garbage.
  Exactly 5 responses for 7 inputs (notifications and garbage correctly
  ignored), tool errors as isError results, -32601 for unknown methods,
  protocolVersion 2025-11-25 echoed. No crashes, no hangs.
- **CLI coverage gap closed**: image / declaration / snapshot / diff had never
  been executed through the dispatcher by any suite — all verified working
  (diff self-comparison → ok:true).
- **Comparison table honesty**: "✓ (fuller rule set)" vs Lighthouse was not
  sustainable (~41 signals vs ~57 axe rules in Lighthouse) — now states the
  factual "weighted across 26 WCAG criteria". No comparison games in an
  honesty-branded project.
- CLI ergonomics: bare `a11ytoolkit` now exits 0 (help convention), unknown
  subcommand exits 2 with the list; bench/compara.py verified self-contained
  (axe auto-downloads; the 553KB MPL-licensed engine is gitignored, never
  redistributed).
- **Import-order fragility eliminated (found the hard way)**: the 26-criteria
  count depended on `import a11ydom` side effects — removing a seemingly dead
  import in test_cli silently dropped it to 21. The registry is now complete
  and explicit in a11yaudit; the scattered CRIT mutations in a11ydom are gone.
  Meta-lesson recorded: silent str.replace patches need asserts on the anchor
  — this exact failure mode struck three times now.

## 3.9.2 — 2026-09-07 — "fresh eyes"

A from-zero re-review, as if the reviewer had never seen the repo.

- **Security: `a11y_audit_url` no longer accepts non-http(s) schemes.** A
  probe showed `file:///etc/…` was actually opened (local file read via URL —
  an exfiltration channel if a prompt-injected agent points the tool at local
  paths; findings flow back into the conversation). Local HTML has `--file` /
  the `html` argument. Threat model documented in SECURITY.md (rendered tools
  keep file:// for fixtures: the MCP already runs with user privileges; the
  meaningful boundary is exfiltration channels).
- **Language purity enforced by test**: EN outputs no longer leak Spanish —
  ARIA-value labels said `(entero)`/`(número)` and DOM contrast examples said
  "sobre… (p. ej. …)" in English reports. Now language-aware, with a
  kitchen-sink regression test grepping for Spanish in every EN field.
- **False claim removed**: README said "Listed on Smithery too" — the listing
  was never claimed (the badge 404'd and was removed earlier).
- server.py docstring listed 10 of 16 tools (agents reading the module header
  saw a stale map) — complete now. README Development section now lists all
  6 suites. Watch recipe badge step reads `score` or `score_medio` (crawl
  mode has no top-level score — the step would have crashed).

## 3.9.1 — 2026-09-07 — "solidification"

A self-audit found real damage; all fixed with the tests that would have
caught each one.

- **CRITICAL: the CLI dispatcher had been broken since v3.7.0** — `import
  a11ydom` was missing, so EVERY `a11ytoolkit …` command died with NameError.
  The MCP server (what all suites tested) was fine; the public CLI was not.
  Fixed (import + `_main` dispatch mechanism for reflow/kbd).
- **Injection hardening**: this toolkit writes HTML and SVG, so it must never
  be an injection vector — `a11y_autofix` now escapes `title`, validates
  `lang` against BCP-47 shape before writing; `a11y_badge` XML-escapes
  fecha/alcance. Proven by adversarial tests (</title><script>, lang breaking
  out of the attribute, SVG fecha injection).
- **Doc-drift pinned by tests**: "26 criteria touched" is now asserted against
  the real catalog (found it was 25 — 1.4.3 Contrast was never registered
  despite being measured; registered, making the claim true).
- Dead `--stdin-audit` argument removed from the fixer; bench/compara.py now
  auto-downloads axe-core instead of depending on /tmp/axe.min.js.
- **New suite `test_cli.py`**: every CLI subcommand executed as a real
  subprocess against fixtures — the missing layer that let the dispatcher bug
  ship twice. 6 suites in CI now.

## 3.9.0 — 2026-09-07 — "spec-fresh + WCAG 2.2 sweep"

Two evidence-driven passes: the current MCP spec (2025-11-25, via Context7) and
the full WCAG 2.2 criteria list, hunting what is automatable and missing.

- **MCP protocol modernization**: every tool now carries `title` (UI display
  name) and `annotations` per the current spec — readOnlyHint/destructiveHint/
  idempotentHint/openWorldHint. Clients can auto-approve read-only tools:
  less confirmation friction on every call.
- **Five new automated criteria** (26 criteria now touched):
  - **2.5.3 Label in Name** (AA): aria-label must CONTAIN the visible text —
    voice-input users say what they see (static).
  - **3.1.2 Language of Parts** (AA): element-level lang validity, BCP-47
    (static).
  - **2.5.2 Pointer Cancellation** (A, advisory): down-event activation
    suspicion — onmousedown/ontouchstart/onpointerdown (static).
  - **3.3.8 Accessible Authentication** (AA, NEW in WCAG 2.2): captcha
    detection (reCAPTCHA/hCaptcha/Turnstile/inputs) with the alternative
    requirement stated (static).
  - **2.4.11 Focus Not Obscured (Minimum)** (AA, NEW in WCAG 2.2): root-cause
    detection in the rendered audit — sticky/fixed header height vs
    scroll-padding-top. Empirically separated: without padding → flagged,
    with 64px padding → clean. (The per-stop intersection approach was
    discarded: browser minimal-scroll never lands under headers in DOM order.)
- a11y_criterion catalog extended to the new criteria.
- Regression fixtures for all five. 16 MCP tools + 5 prompts.

## 3.8.0 — 2026-09-07 — "the infinite scroll auditor"

The one nobody automates. Documentary basis (verified): Deque's «Infinite
Scrolling & Role=Feed Accessibility Issues» + the ARIA APG Feed pattern;
applicable criteria 2.4.3 (focus order), 4.1.3 (status messages), 2.2.2
(auto-updating). NO official W3C failure technique exists for infinite scroll —
our docs say so instead of inventing one.

- **New tool `a11y_scroll`** (16th): real scrolling batches in Chromium with a
  live-region observer installed before scrolling. Measures: (1) does the
  focused element SURVIVE each batch — the documented failure is re-rendering
  the container, which destroys focus (alta); (2) is new content ANNOUNCED —
  aria-live/status receiving text during loading or role="feed" (4.1.3);
  (3) does the feed END or offer a load-more alternative — footer reachability,
  explicit-load button tried as the healthy path (2.2.2-adjacent); (4) APG
  feed pattern (role=feed + role=article + aria-busy) as positive signal.
- Honest guard: with login/bot walls or non-standard markup (medium.com,
  reddit tested), no unfounded findings — a note explains what was not
  measurable. Best used on feeds you own or can authenticate into (the
  consulting use case).
- Validated: disaster fixture (re-render + silence + unbounded) → focus-loss
  alta + 4 findings; healthy fixture (append-only + role=status announcements
  + load-more + finite) → 100 with announcements recorded. Regression
  fixtures to follow in the test suites.
- 16 MCP tools + 5 prompts.

## 3.7.0 — 2026-09-07 — "escape velocity"

- **New tool `a11y_keyboard`** (15th): keyboard-trap detection (2.1.2) with REAL
  Tab walking — up to 60 real tab presses in Chromium, stop-by-stop. Cycle
  detection identifies the modal pattern; then the decisive test: does ESCAPE
  release the cycle? A modal that cycles and releases is correct and gets NO
  finding; a cycle Escape cannot leave is a trap (high severity, with the
  trapped controls listed). The full tab-stop list comes back too. Nobody else
  automates this — it is the #1 modal complaint.
- Verified: trap fixture (Tab handler with preventDefault, no Escape) flagged
  alta; the same modal with an Escape close handler passes clean; example.com
  walks clean. Fixtures kept in the session bench; static audit confirmed to
  already cover `<template>` content and declarative shadow DOM
  (`shadowrootmode`) — documented, tests added in the suites.
- 15 MCP tools + 5 prompts.

## 3.6.0 — 2026-09-07 — "the toolkit that fixes, honestly"

The requested next axis: not only find — fix, with provable safety. Plus the
one automated check nobody else ships.

- **New tool `a11y_autofix`** (13th): deterministic safe fixes applied to HTML
  with a CLOSED allowlist — unblock viewport zoom (1.4.4), exact autocomplete
  tokens per field (1.3.5: type=email→email, postal/city/country/name patterns),
  missing `<html lang>` and empty `<title>` only when the caller provides them.
  Everything requiring judgment returns in `no_aplicados` with the reason and
  the remediation. Verified by roundtrip: the four findings disappear after the
  fix; judgment findings remain untouched. The anti-overlay: no guessing, ever.
- **New tool `a11y_reflow`** (14th): reflow at 320px — WCAG 1.4.10 (AA) — with
  real horizontal-scroll measurement and the overflowing elements listed. axe
  and Lighthouse do not automate this. Method note embedded (browser zoom
  re-layouts at 320 CSS px; validated empirically against healthy and
  fixed-width pages after the first zoom-based attempt produced false
  positives and was removed).
- Broken Smithery badge removed (404 — listing not claimed yet).
- 14 MCP tools + 5 prompts. Visuals and docs re-synchronized.

## 3.5.0 — 2026-09-07 — "through the shadow boundary"

- **Shadow DOM traversal** in the rendered audit: open shadow roots (up to 20,
  depth 6) are scanned for text contrast (with effective-background compositing
  ACROSS the shadow boundary via host chaining), target size, accessible names,
  labels, images, iframes, tables, aria-hidden and focus states. Findings carry
  readable shadow paths (`mi-tarjeta ::slotted> button`). Closed roots are
  impossible by browser design and the report says how many roots were scanned
  (`shadow_roots`).
- **`list_structure` check (1.3.1)**: illegal direct children of `<ul>/<ol>`
  (axe's `list` rule) — only `<li>`, `<script>` and `<template>` allowed; legal
  flow content inside `<li>` is respected.
- Validated: web-component fixture (all inner failures detected), github.com
  (5 shadow roots) and m3.material.io (2) scanned clean. Regression fixtures
  added. Full triage in bench/README.md.

## 3.4.0 — 2026-09-07 — "validated against reality"

First benchmarked release: axe-core 4.10 run on the same real pages, same
Chromium (bench/compara.py + bench/README.md with full triage).

- **Found a real WCAG failure on gov.uk that axe does not report** (button text
  3.91:1 at 13px — axe leaves contrast as "incomplete"; we compute it).
- **Five false positives driven out**, each with a regression fixture:
  non-tabbable `aria-hidden` controls, honeypot containers, visually-hidden
  skip links reported as tiny targets, single-context generic links (now
  require ≥2), and inline links at 20-24px downgraded to "review" (the 2.5.8
  spacing exception is not measurable without full layout).
- DOM findings now carry the stable `senal` key (budget/SARIF join works for
  rendered reports too).
- Known limit documented: shadow DOM is not traversed yet.

## 3.3.3 — 2026-09-07 — "a command of one's own"

- **The CLI command is now `a11ytoolkit`** (was the generic `a11y` — a name any
  other package could claim, a real pip entry-point clash risk). Unique entry
  points only: `a11ytoolkit` (CLI) + `a11y-toolkit-mcp` (server); the redundant
  `a11y-audit` / `a11y-criterion` / `a11y-sarif` scripts are gone (the
  dispatcher covers them).
- All docs, skill, watch recipe and the demo GIF use the new name.

## 3.3.2 — 2026-09-07 — "one number everywhere"

- Docs homogeneity pass: 12 tools + 5 prompts stated consistently (README table
  title said "(10)", prompts line missed `conformance-wcagem`, server docstring
  missed the two newest tools). No functional changes.

## 3.3.1 — 2026-09-07 — "registry-ready"

- PyPI README now carries the `mcp-name: io.github.kinti/a11y-toolkit` ownership
  marker required by the official MCP Registry, plus a direct PyPI link.
- All version strings aligned (server.json, pyproject, server.VERSION).
- No functional changes.

## 3.3.0 — 2026-09-07 — "close the axe gap, open the ladder"

- **Same-origin iframes in the rendered audit**: the collector runs inside
  same-origin frames (up to 4) and merges findings with an `iframe:` prefix;
  cross-origin frames are skipped (impossible locally, honestly noted).
- **:focus/:hover state contrast** (1.4.3): real hover via Playwright on
  marked controls + computed focus-state contrast; disabled controls reported
  as exempt, per WCAG.
- **ARIA value validation** (static, 4.1.2): boolean tokens, integer/numeric
  attributes, closed token lists (aria-sort, aria-current, aria-live…), and
  aria-controls/aria-errormessage references checked against existing ids.
- **`conformance-wcagem` prompt (5th)** + skill reference `wcagem-guide.md`:
  the three-tier ladder — express screening → agent-verified guided evaluation
  on a WCAG-EM sample → conformance report with a human certifying. The
  automated/gentle bridge from free lint to paid consulting.
- 12 MCP tools + 5 prompts. Version strings everywhere.

## 3.2.0 — 2026-09-07 — "the roadmap: guardrails"

The distribution loop, closed: findings travel in standard formats, progress is
visible, and regressions — not history — are what block you.

- **SARIF 2.1.0 export** (`a11y sarif`, new module `a11ysarif.py`): findings in
  the OASIS standard GitHub accepts for code scanning — per-criterion rules
  with official WCAG Understanding helpUris, severity mapped error/warning/note.
  In PRs, only NEW alerts surface.
- **Accessibility error budget** (`a11y budget`, new module `a11ybudget.py`):
  accept today's baseline; only NEW blocking findings fail the check (exit 2).
  Baseline expiry (fecha_revision) forces periodic re-acceptance. The SRE error
  budget, for WCAG — kills the "40 findings, nobody starts" paralysis.
- **Honest badge** (`a11y_badge` MCP tool + `a11y badge` CLI, new module
  `a11ybadge.py`): accessible SVG with score, date and "automated screening"
  scope — it never says "conformant" (the accessiBe/FTC lesson).
- **Multi-page crawl** (`pages` parameter / `a11y audit --pages N`): light
  same-domain discovery by links, aggregated by mean/worst score and recurring
  signals. Max 20 pages, zero dependencies.
- **Stable signal keys** (`senal`) on every finding — the join key budgets and
  SARIF rules are built on.
- **Scheduled surveillance recipe**: `examples/a11y-watch.yml` — weekly GitHub
  Action: crawl audit → budget gate → SARIF upload → badge.
- 12 MCP tools + 4 prompts. New suite: `test_v32.py`.

## 3.1.0 — 2026-09-07 — "cover the gaps"

Competitive gap analysis (axe-core/Lighthouse, WAVE, Playwright MCP, wcag-mcp) →
everything they do that agents need, we now do too — plus what only we do.

- **Weighted 0-100 score** in both audits (high −12 / medium −6 / low −2),
  with an honest scope note. The Lighthouse adoption hook, on a fuller rule set.
- **ARIA validity** (axe-core core): unknown roles, broken aria-labelledby /
  aria-describedby references, role-mandated state missing (slider without
  aria-valuenow).
- **1.3.5 Identify Input Purpose**: user-data fields without autocomplete.
- **2.4.4 Link Purpose**: generic link texts ("more", "aquí"…) and same-name
  links to different destinations (the WAVE complaint).
- **1.4.2 Audio Control**: autoplay media. **Duplicate accesskeys**,
  multiple labels on one field, duplicated unnamed landmarks.
- **New tool `a11y_criterion`** (11th): plain-language explanation of any
  criterion — what it requires, typical failures, which tool verifies it.
  Covers the wcag-mcp knowledge gap, wired to the auditor's own criteria.
- **a11y_snapshot now captures the computed accessibility tree** (Playwright
  ariaSnapshot — what a screen reader announces) and a11y_diff reports
  tree changes. The Playwright-MCP gap.
- 11 MCP tools + 4 prompts. CLI gains `a11y criterion`. All suites updated.

## 3.0.0 — 2026-09-07 — "global readiness"

The accessibility layer for AI coding agents: audit → fix → document → watch.

- **New tool `a11y_audit_dom` — rendered audit** via local Playwright/Chromium:
  real computed text contrast against effective backgrounds with alpha
  compositing (1.4.3), minimum target size 24×24 (**2.5.8, new in WCAG 2.2**),
  visible focus-indicator heuristic (2.4.7), and the static checks on the live
  DOM. Same report shape as the static audit.
- **Static auditor 10 → 13 criteria**, every finding now includes a concrete
  `remediacion`: keyboard onclick on non-interactive elements (2.1.1), timed
  meta refresh (2.2.1), missing skip mechanism/main landmark (2.4.1), invalid
  BCP-47 lang, captions on video (1.2.2), tables without th (1.3.1),
  target=_blank without warning (3.2.5), empty headings, orphan labels, input
  type=image without alt, duplicate ids; select/textarea now audited for
  labels (they were not before).
- **`a11y_audit_url` accepts raw HTML** (`html` argument) — audit pages you
  already fetched; also `timeout`, gzip responses, non-HTML rejection,
  en/es output.
- **Contrast engine upgraded**: 148 CSS color names, `hsl()/hsla()`,
  `rgba()`/`#rrggbbaa` with alpha compositing, modern space-separated syntax
  (`rgb(255 0 0)`); color suggestions now minimize real RGB distance
  (400-step search).
- **4 MCP prompts**: `audit-page`, `fix-contrast`, `pre-deploy-check`,
  `declaration-eaa` (slash-commands in supporting clients).
- **English-first tool descriptions** and server `instructions` — what agents
  worldwide read; es/en still selectable per call.
- **Distribution**: PyPI-ready packaging (embedded `arialive_js` module — fixes
  data-files install location), official MCP Registry `server.json`, PyPI
  publish workflow (trusted publishing), CI adds package smoke test + build,
  new console script `a11y-audit`.
- **Skill rewritten** (standalone, EN-first, decision table + manual WCAG 2.2
  checklist reference) and bundled at `skill/` with an installer; works with or
  without the MCP via `uvx`.
- README rewritten EN-first with per-client install (Claude Code/Desktop,
  Cursor, Windsurf, VS Code) and an honest comparison vs axe/Lighthouse.
- 10 MCP tools + 4 prompts. Test suites: contrast, audit, dom (self-skipping),
  mcp.

## 2.3.0 — 2026-08-22
- **The toolkit is now ONE toolkit**: a11ydiff integrated into the MCP as `a11y_snapshot`,
  `a11y_diff` (inline JSON or file paths) and `a11y_diff_urls` (staging vs prod in one call).
- **Unified CLI `a11y`**: one command for everything — `a11y pair`, `a11y image`,
  `a11y audit`, `a11y declaration`, `a11y snapshot`, `a11y diff`.
- 9 MCP tools total. No new capabilities — pure integration of the existing four modules.

## 2.2.0 — 2026-08-22
- **New tool `a11y_audit_url`**: express WCAG audit of any URL (alt, accessible names,
  form labels, lang/title, heading skips, blocked zoom, tabindex>0, iframe titles),
  zero dependencies, with severity-ranked findings and honest scope note.
- **contrast image**: automatic hostile-zone detection (`zona_peor`, 3×3 grid) and
  auto-sampling guard for huge regions.
- Auditor hardening: names from inner text (incl. links inside headings), implicit
  `<label>` wrapping and explicit `for=` associations recognized.
- Tests: audit fixtures + grid test; CI runs the three suites.

## 2.1.0 — 2026-08-22
- Multilanguage es/en across all tools; EN declarations use Directive (EU) 2016/2102
  and EAA (2019/882) wording; aria-live monitor UI localized (window.ALM_LANG).

## 2.0.0 — 2026-08-22
- First public release: 5 MCP tools (contrast pair/image, suggest color, declaration
  generator, aria-live snippet) + a11ydiff CLI. Zero-dependency stdio server.
