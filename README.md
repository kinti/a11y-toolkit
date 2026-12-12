# Achander (formerly a11y-toolkit)

**Web accessibility engine for coding agents, developers and CI.**

Audit an HTML file or a live page against WCAG 2.2, see how to fix each finding,
and check what changed before you ship. Export a verifiable evidence pack for
human review and watch for regressions in CI.

Built in Galicia, Spain, by accessibility specialists. The project draws on
the work of [Jesús Quintana Fernández](https://jquin.net/), who has been
auditing websites since 2003. Spanish is our working language, and we want to
extend the engine to more Romance languages. Run it yourself under the MIT
license. [achander.com](https://achander.com) uses it for hosted monitoring.

[English](README.md) · [Español](README.es.md)

Prefer auditing in the browser? The free Lince extension works in Chrome and Firefox:

[![Install Lince from the Chrome Web Store](https://img.shields.io/badge/Lince-Chrome_Web_Store-4285F4?logo=googlechrome&logoColor=white)](https://chromewebstore.google.com/detail/lince-%C2%B7-accessibility-aud/jeondfjhnmbjhpknofdioibhbhpophno) · [![Install Lince from Firefox Add-ons](https://img.shields.io/badge/Lince-Firefox_Add--ons-FF7139?logo=firefoxbrowser&logoColor=white)](https://addons.mozilla.org/firefox/addon/lince-accessibility-audit/)

[![CI](https://github.com/kinti/achander/actions/workflows/ci.yml/badge.svg)](https://github.com/kinti/achander/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/a11y-toolkit)](https://pypi.org/project/a11y-toolkit/)
[![npm](https://img.shields.io/npm/v/%40kinti%2Fa11y-toolkit)](https://www.npmjs.com/package/@kinti/a11y-toolkit)
[![Downloads](https://img.shields.io/pypi/dm/a11y-toolkit)](https://pypistats.org/packages/a11y-toolkit)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/Model%20Context%20Protocol-server-purple)](https://modelcontextprotocol.io)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-pink)](https://github.com/sponsors/kinti)
[![Socket score](https://socket.dev/api/badge/pypi/package/a11y-toolkit)](https://socket.dev/pypi/package/a11y-toolkit/overview)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/kinti/achander/badge)](https://scorecard.dev/viewer/?uri=github.com/kinti/achander)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/16107/badge)](https://www.bestpractices.dev/en/projects/16107)
[![ACT assisted: 37 of 37 approved rules complete](https://img.shields.io/badge/ACT%20assisted-37%2F37%20approved%20rules%20complete-brightgreen)](https://github.com/kinti/achander/blob/main/docs/act-oracle-review.md)
[![Releases](https://img.shields.io/badge/releases-OIDC%20provenance%20signed-blue)](.github/workflows/publish.yml)
[![Dependencies](https://img.shields.io/badge/core%20dependencies-zero-blue)](pyproject.toml)
[![Python Versions](https://img.shields.io/pypi/pyversions/a11y-toolkit)](https://pypi.org/project/a11y-toolkit/)
[![GitHub Release](https://img.shields.io/github/v/release/kinti/achander)](https://github.com/kinti/achander/releases)

<p align="center">
  <a href="https://madebyhuman.iamjarl.com"><img src="https://madebyhuman.iamjarl.com/badges/loop-white.svg" alt="Human in the Loop" height="34"></a>
</p>

Python 3.9+ · Zero dependencies at the core · Zero telemetry · No language model decides any result · English and Spanish output

## ⚡ Quickstart

### Try the CLI

Run a local contrast check with `uvx`. The expected ratio is **4.54:1**.
[uv tool guide](https://docs.astral.sh/uv/guides/tools/)

```sh
uvx --from a11y-toolkit achander pair "#767676" "#ffffff"
```

Install the CLI with `uv tool install a11y-toolkit` or run
`python -m pip install a11y-toolkit` in your project's Python environment.
Then audit a public page or pass `--file page.html` to audit local HTML.

```sh
achander audit --url https://example.com
```

If Python reports a TLS certificate verification error, check the site's
certificate chain and the trust store used by that interpreter. With `uvx`,
choose an installed Python configured to trust the site's certificate chain.
Replace the example path with the path to your Python executable.

```sh
uvx --python /path/to/python3 --from a11y-toolkit achander audit --url https://example.com
```

For reports that need European or French references, add the matching profile.
The standards guide also covers the EAA and the evidence and draft reporting
available for Section 508. [Standards and mappings](docs/standards-coverage.md)

```sh
achander audit --url https://example.com --standard en301549
achander audit --url https://example.com --standard rgaa
```

Already using a11y-toolkit? Your installations, MCP configurations and
`a11ytoolkit` scripts keep working. `achander` is included when you upgrade.
[Migration and compatibility](docs/migration-achander.md)

Each finding includes a WCAG criterion, severity and remediation. Check
`not_measured` for the criteria that this audit did not measure. Run
`achander route --url https://example.com` to see what to check next.
The CLI writes UTF-8 on every platform, so a report sent to a file or a pipe
(`> report.json`) is a valid file on Windows too.

<details open>
<summary>Audit, contrast fix and re-audit (animated GIF)</summary>

![An audit flags an image without alt text and a form field without a label. A contrast check suggests a darker text color, and the re-audit after the fixes shows the improvement.](docs/demo.gif)

</details>

### Connect your coding agent

> mcp-name: io.github.kinti/a11y-toolkit

Register a **stdio** MCP server with the command and arguments below. Use
the configuration format supported by your client. [Client setup guide](docs/clients.md)

```text
command: uvx
args: --from a11y-toolkit a11y-toolkit-mcp
```

For the npm launcher, use `npx -y -p @kinti/a11y-toolkit a11y-toolkit-mcp`.
It bundles the engine and uses a local Python 3.9+ interpreter. [Install options](llms-install.md)

npm releases use GitHub OIDC. The official MCP registry entry is published
once PyPI and npm serve the version. [Release workflow](docs/ARCHITECTURE.md#release-workflow)

Once connected, ask your agent to call `a11y_contrast_pair` for `#767676` on
`#ffffff`. The expected contrast ratio is **4.54:1**.

### Enable browser checks

Use the same Python environment for Playwright and the CLI or MCP server.
Install Chromium for browser checks and Pillow for image decoding in
pixel-based contrast checks.

```sh
python -m pip install a11y-toolkit playwright pillow
python -m playwright install chromium
# Checks keyboard scrolling and captures focus evidence with background animations paused.
achander kbd https://example.com > keyboard.json  # inspect cycle, reverse exits and act_skipped (a1b64e)
# Chromium matched 11/11 examples. Local WebKit left 5 unresolved, including all 3 traps.
achander dom https://example.com > rendered.json  # includes keyboard focus under CSS masks
achander dom https://example.com/catalog > catalog.json  # ACT checks for ARIA roles and table headers
achander dom https://example.com/booking > booking.json  # field names and page rotation
# Rendered baselines now use field_name_missing (4.1.2) in place of field_label (3.3.2).
# orientation_rotation (1.3.4) records a measured quarter-turn. Check essential use manually.
achander earl --from-audit catalog.json -o findings.json  # links to the ACT proposals
achander evidence rendered.json -o pack.json      # check report_status before using the score
achander snapshot https://example.com --out before.json
# Repeat after the change with --out after.json
achander diff before.json after.json             # exit 1 if the focus walk was incomplete
achander audit --url https://example.com/docs/ --pages 5 --no-sitemap
achander audit --url https://example.com/schedule  # includes multilevel header review
```

The browser audit checks required ARIA parents and children, prohibited
global ARIA properties and table headers with no associated cell.
`act_targets` counts candidates for selected checks. `act_skipped` identifies
unresolved structural checks.
[Scope, examples and limitations](docs/PRECISION.md#16-act-target-selection-and-structural-rules)

The CLI has no browser option and uses the first engine it finds. Choose the
engine with the `browser` argument of the MCP tools. If your MCP client uses
an isolated `uvx` environment, launch it from the
browser-enabled environment instead. Set its command to that environment's
`a11y-toolkit-mcp` executable. Rendered checks also support installed Firefox,
WebKit, Chrome and Edge.

Closed `<details>` content is not reported as unnamed or unfocusable.
`a11y_snapshot` runs right after a browser audit in the same session, and
`a11y_contrast_dom` returns a load timeout as an error object. When `load`
exceeds the timeout but the DOM is complete, `a11y_audit_dom` audits the
rendered page and lists it in `page_errors`; raise `timeout` for slow sites.
Same-origin iframes beyond the frame budget (or unreachable ones) are listed
there too: findings stand, and budgets, evidence packs and `a11y_disprove`
treat the measurement as not complete.
When `coverage_truncated` is true, the score describes only what was
measured. Budgets, the ledger, SARIF and rechecks reject incomplete
reports, including pages inside a batch. Evidence packs mark them
`partial`. Showing up to six examples is safe when `count` covers the
full measurement.

The rendered audit checks up to eight masked controls per scanned
document at keyboard focus. It compares their pixels with and without
the mask. Complete loss is high severity. Partial loss prompts a low
severity review. Skipped or unstable probes appear in `coverage`.
The MCP tool `a11y_forced_colors` compares up to eight controls by node
identity. Verify focus indicators with a keyboard in Windows High Contrast.

Snapshots include interactive elements in open shadow roots. Check
`focus_coverage` for `identity-incomplete` or `limit-incomplete`. In
either case the diff returns `ok=false` and `focus_inconclusive=true`.
Recapture both sides after upgrading if an old snapshot omitted shadow
controls. [Measurement details and regression tests](docs/PRECISION.md#15-stability-checks)

`scroll_region_native_focus` flags scroll regions that rely on the current
browser to supply focus. The low-severity finding asks for a Tab and arrow-key
check in supported browsers. Use `a11y_audit_dom` with `browser: "webkit"` to
inspect WebKit when it is installed. Regions with no focus stop in the engine
under audit still generate `scroll_region_unfocusable` (2.1.1).

`computed_names` shows up to 200 non-empty names for visible elements, with
controls first. A field uses its label, and a control referenced by another
widget's label can contribute its value. `line_clamp_truncation` asks you to
review clipped text. A visible, keyboard-reachable disclosure associated via
`aria-controls` is exempt from this heuristic. The static table review
applies to visible tables with multiple header levels and missing explicit
associations.

## 🔧 From a finding to a verified fix

### Locate the issue and recheck it

Run these commands on the same local HTML file. The annotated copy marks
the elements the report can locate in the original source, and
`marks.json` lists the path of each marked element.

```sh
achander audit --file page.html > audit.json
achander annotate page.html --report audit.json -o annotated.html --marks marks.json
```

![The demo email field is outlined and tagged m1. The marks.json panel shows two findings with the same tag.](docs/annotated-page.png)

In the demo, mark `m1` locates both findings on the email field. The field
uses only a placeholder as its label and has no `autocomplete` attribute.

Apply the remediation in `page.html`, then repeat the audit. For text contrast,
`achander pair "#767676" "#ffffff"` measures the color pair and reports the
thresholds. Use a rendered check for text over images and gradients.

### Check text contrast over a photo

Measure white text against the pixels in its headline box. `worst_zone`
identifies the cell with the lowest share of pixels reaching the 4.5:1
threshold for normal text.

```sh
achander image docs/contrast-demo-photo.jpg --text "#ffffff" --region 40,108,720,126
```

![White text crosses a dark cliff and bright sky. The top-right cell of the headline box is highlighted.](docs/photo-contrast.png)

In this sample, 50.5% of the measured pixels reach 4.5:1. The highlighted
cell reaches 0%. The lowest measured contrast in the box is 1.01:1.

### Block regressions in CI

Start with an audit of the page you want to track. The budget records the
findings you have already accepted. Commit the budget so CI can use it as a
baseline.

```sh
achander budget --init --audit audit.json > budget.json
```

After the next change, audit the **same** file again and compare it with the saved budget.

```sh
achander audit --file page.html > next.json
achander budget --budget budget.json --audit next.json
```

| Exit | Result |
| --- | --- |
| `0` | The measured changes are within budget. |
| `1` | The capture failed or the reports could not be compared. |
| `2` | At least one finding exceeded the budget. |

Keep browser, color scheme and session type consistent when comparing live
captures. To check changed HTML in a Git branch, use
`achander audit --changed --base origin/main`. To compare focus order in a
scripted journey, use `trace`. A script action may declare `expect_announcement`, the live
region that must announce after it (4.1.3): `trace` exits 2 when the announcement
does not reach that region and 1 when the step cannot be concluded. The verdict
matches by node identity (two equivalent selectors are the same region), a
hidden, inert or `aria-live="off"` region can never satisfy it, a region still
`aria-busy` stays inconclusive, and `document.ariaNotify()` is recorded as a
document announcement. [CI and
keyboard recipes](docs/cookbook.md)

In VS Code, **a11y: Audit what changed** shows findings by file in the Problems
panel and reports whether the audit gate passed. [VS Code extension](vscode/README.md)

```sh
# Includes live-region diagnostics in after.json.
achander trace https://mysite --script journey.json --capture-dialog-state -o after.json
achander trace diff before.json after.json --gate-dialog-state
achander trace https://mysite --script publish.json   # with expect_announcement: exit 2 = missed, 1 = review
```

`--capture-dialog-state` records, after each step, whether a dialog is open
and whether focus is inside it. Capture both runs with the same script and
test inputs. `trace diff` exits 1 when the recorded action sequences differ
or a requested dialog check lacks evidence. Keep the same
`expect_announcement` selectors on the same steps in both scripts.
Only eligible updates with exposed content or eligible nonempty
notifications count. A pass records browser evidence and cannot confirm
what a screen reader spoke. In a valid comparison, a
measured focus or dialog regression exits 2. The JSON keeps the focus
details. Add `--lang es` for Spanish diagnostics.

The JSON includes an `announcement_storm` diagnostic when the same live
region produces at least eight eligible updates during a journey. It groups
updates by the actual region within its document.

Budgets match instances by `stable_paths` (id, `data-testid`, ARIA name)
before positional paths. In a crawl, failed URLs do not spend the page
quota; the crawl stops after failures reach twice the quota and the report
says so with `failed_pages_capped`. Paths such as `/shop` and `/shop/`
stay distinct. Redirects are deduplicated by destination. Malformed
links are recorded in `page_errors` while valid siblings are still audited.

`achander init` also installs a write-time gate in `.claude/settings.json`.
`guard` fails closed: a save the engine cannot audit (over 3 MB,
unparseable) returns `decision: "error"` and exit 1 instead of `allow`;
`A11Y_GATE=off` bypasses the hook and `--lang es` answers in Spanish.

<details open>
<summary>Save blocked, fixes applied, save allowed (animated GIF)</summary>

![The write-time gate blocks a save with two new findings, explains each fix and allows the corrected file to be saved.](docs/gate-demo.gif)

</details>

`fix` returns `error` when its final audit fails. To re-verify a report,
`a11y_disprove` checks each earlier finding on the live page. With fewer
saved paths than instances, it confirms only that a signal is still on the
same page, and it rejects only with complete proof. A re-audit with incomplete
coverage (skipped iframes, a page that never finished loading) verifies
nothing: findings stay unreviewed.

### Hand off the evidence

```sh
achander evidence next.json -o evidence-pack.json
```

An evidence pack includes the source reports, a 55-criterion matrix and the
review still required on the sample. From a checkout of this repository,
run `python3 scripts/verify_pack.py /path/to/evidence-pack.json` to check
the SHA-256 seal and embedded reports. An auditor can review the pack and take
responsibility for the conformance decision. [Pack format and verifier](docs/evidence-pack-schema.md)

`a11y_badge` shows the date, score and screening scope. These badges come
from audits of the CLI demo before any fixes, after adding the image's alt
text, and after applying the rest of the demo fixes.

![Before fixes, 64 out of 100, automated screening](docs/badges/demo-before.en.svg) ![After adding alt text, 76 out of 100, automated screening](docs/badges/demo-partial.en.svg) ![After the demo fixes, 94 out of 100, automated screening](docs/badges/demo-after.en.svg)

## 🙈 Test a real task blindfolded

Scanners check what a page is made of. This checks what a person can do with
it. Your coding agent attempts a real task ("subscribe to the newsletter",
"reset the password") perceiving only the accessibility tree, which is what a
screen reader exposes, and acting only by accessible name and keyboard. Every
point of friction it meets is logged against a WCAG criterion.

![The Acme Weekly signup form beside its Chromium accessibility tree, with the arrow button highlighted in both.](docs/blindfold-snapshot.png)

Chromium exposes the signup button as `button "→"`. The accessible name is
just the arrow, so the button's purpose is unclear to the agent. The demo
page is authored to fail.
[Watch the signup attempt and its recorded blocked verdict (animated GIF)](docs/blindfold.gif)

`a11y_sr_transcript` presents that same page's accessibility tree in reading
order. In the demo, the heading and description lead to the email field
`Your email` and the button `→`.

![The reading order from a11y_sr_transcript ends with textbox Your email and button arrow.](docs/sr-transcript.png)

Ask your agent to run the `blindfold-task` prompt with a URL and the task.
When it finishes, it closes with `a11y_journey_verdict`, which turns the
friction log into a deterministic verdict: `pass`, `partial`, `fail` or
`blocked`, a score, and each finding with its criterion and remediation. To
price a log by hand, run `python3 -m a11y_toolkit.a11yjourney friction.json`.
The verdict is a report like the audits, so `a11y_evidence` accepts it and the
friction list reaches the person who reviews.

A pass means one task was completable non-visually by an AI agent on one
page. That is usability evidence. It is not a conformance claim and it does
not replace testing with a human screen-reader user. The
[worked example](docs/journey-example.md) shows the whole loop, on a failing
fixture and on two live sites.

## 🧭 Choose the right check

| If you need to… | Start with… |
| --- | --- |
| Scan a page, local HTML or a small site | `audit --url`, `audit --file` or `audit --url … --pages 5` |
| Check rendered contrast, focus or small targets | `dom` or `contrast-dom` |
| Walk a keyboard route or check a layout at 320 CSS pixels | `kbd`, `trace` or `reflow` |
| Check interactive behavior such as errors, hover or infinite scroll | `forms`, `hover`, `scroll` or `patterns` |
| Find out whether a task can be completed without seeing the page | Prompt `blindfold-task`, then `a11y_journey_verdict` |
| Inspect what a browser exposes to assistive technology | MCP tool `a11y_sr_transcript` or prompt `blindfold-task` |
| Screen documents or captions | `pdf`, `python -m a11y_toolkit.a11ydocx` or `vtt` |
| Prepare a human review or an interoperability export | `evidence`, `scope`, `sarif`, `earl`, `vpat` or `openacr` |

Form checks can submit test data. Run them against a test site or an
environment where submissions are expected. [Examples and command options](docs/cookbook.md)

## 📊 Coverage and validation

**50 of 55 A/AA criteria carry at least one automated signal (91%)** in
the supported WCAG 2.2 check modes. A signal covers a specific condition
within a criterion. Any signal counts, even a partial one: a criterion
appears in this count as soon as one of its conditions is checked, which
says nothing about the others. The sample, the selected checks and the
manual review determine what a reviewer can conclude about conformance.
The evidence pack
shows those distinctions criterion by criterion. [Manual review checklist](skills/a11y-toolkit/references/wcag22-manual-checklist.md) · [Standards and mappings](docs/standards-coverage.md)

| Evidence | What it measures |
| --- | --- |
| [Automatic ACT implementation report](docs/act-report-summary.md) | 34 of 37 approved rules and 11 of 42 proposed rules complete by the W3C consistency algorithm. The development build detected 238 of 253 expected failures and matched 746 of 781 outcomes exactly at `1255390`. All 35 unresolved outcomes need content review. Scroll-region keyboard access uses WebKit. The other rendered rules use Chromium. |
| [Precision against axe-core](docs/PRECISION.md) | Behavioral comparisons with axe-core 4.14.1: on three public pages (candidate coverage, real totals, description lists, target size geometry, focus occlusion), and against its 93 published rule suites, where audits now report 334 of 748 expected failures on the same element (227 before) and 231 by the rule's criterion (124 before). |
| [Assisted ACT review](docs/act-oracle-review.md) | 37 approved and 12 proposed rules complete with 35 verified records. Of 253 failures, 238 were automatic and 15 assisted. Exact agreement was 781/781. The review was not blind. [Remaining 430 examples](docs/ACT-COVERAGE.md). |
| [WPT role mapping](docs/PRECISION.md#11-computed-roles-from-html-aam-and-core-aam) | The engine matched 219 of 219 HTML-AAM role subtests in WebKit, 212 in Chromium, and all 8 Core-AAM role subtests in both. The rendered audit includes a `computed_roles` sample. |
| [ARIA spec sync](corpus/aria/README.md) | The engine's ARIA tables are pinned against the official `roleInfo.js` and `html-aria` at exact commits; a weekly workflow fails when the W3C sources move. Measured divergences are documented exceptions (2 draft-1.3 roles accepted, 3 deliberately stricter required attributes). |
| [Precision gate](.github/workflows/precision.yml) | The official W3C ACT cases run on every change to main and weekly. The gate requires exactly one automatic result for each of the 781 rule-case pairs. It rejects false positives on 779 pairs (two documented exceptions depend on layout) and enforces 237 confirmed detections from `tests/act_failures_locked.json`, including the 2 WebKit scroll-region ones. Browser regressions exercise the focus rule separately. The job also detects changes to the pinned W3C corpus. |
| [Frozen corpus](corpus/README.md) | The engine detected all 18 injected faults and flagged none of the three controls. These cases come from the engine's own mutation bank. Other engines can submit results to the same scorer. |
| [Live axe-core benchmark](bench/README.md) | Four public pages compared across static, rendered and axe passes. Differences identify cases for manual review. Raw results and the validation procedure are public. |

The score is 100 minus 12, 6 or 2 points for each high, medium or low finding.
It reflects what the automated checks saw; it is not a share of WCAG. Python
callers can turn it into a level with `compute_verdict(findings, score)`: one
of `serious_findings`, `clean`, `high_score` or `needs_improvement`, where
`clean` only means no automated findings. What requires judging the content
comes out as a question; `a11y_oracle` records the answer with its evidence.

### Review ACT questions

```sh
achander audit --url https://example.com > audit.json
# Review heading_descriptive questions (b49b2e) against the next meaningful content.
# Check heading_questions_truncated when more than 50 headings need review.
# Omit --answers for automatic results. The summary separates detections by source.
python3 scripts/act_report.py --repo /path/to/wcag-act-rules --lang en --development --scroll-browser webkit \
  --answers docs/act-oracle-review-records.json --out-dir /tmp/act-assisted
```

Pass the static report to the MCP tool `a11y_oracle` with `answers` containing
`question_id`, `answer` (`yes` or `no`) and an `observation` of the content.
Image questions cover images with `src`, image buttons, inline CSS background
URLs, SVG `image` references and HTML `object` resources identified as images.
They stay outside the score. Visual inspection remains the reviewer's job.

`scripts/act_report.py --answers` imports sealed answers for the same URL,
source hash and questions. Unanswered or omitted image questions keep a
case at `cantTell` unless a reviewed image already fails. Failed captures
are `untested` and the generator exits 1. [MCP reference](docs/tools.md#a11y_oracle)

### Check role mappings against Web Platform Tests

```sh
achander dom https://example.com > rendered.json
python3 scripts/wpt_aam.py --repo /path/to/wpt --toolkit-browser webkit --output /tmp/wpt-aam.json
```

The audit's `computed_roles` field samples up to 200 elements with specific
roles. The test runner uses a local WPT checkout and Playwright's Chromium
and WebKit. [Pinned fixtures and results](docs/PRECISION.md#11-computed-roles-from-html-aam-and-core-aam)

For browser-based transcripts, the browser's accessibility tree is the
source. Use a real screen reader for spoken-output verification. [Screen-reader cross-check](docs/sr-crosscheck.md)

## 🧰 MCP tools and prompts

The project ships 38 MCP tools, 5 prompts and a skill for repeatable
audits and review. The CLI also includes regression and corpus commands.
[Agent skill](skills/a11y-toolkit/SKILL.md) · [Agent documentation index](llms.txt)

<details>
<summary>Browse the 38-tool catalog</summary>

<!-- TOOLS:BEGIN -->
## The tools (38)

Full reference: descriptions, arguments, return shapes and behavior in [docs/tools.md](docs/tools.md). All tools accept `lang` (`en`|`es`) unless noted; output is JSON unless noted. Generated from `server.TOOLS` by `scripts/gen_readme.py`.

| Tool | Category | What it does |
|---|---|---|
| [`a11y_audit_url`](docs/tools.md#a11y_audit_url) | Audit | Express WCAG audit |
| [`a11y_audit_dom`](docs/tools.md#a11y_audit_dom) | Audit | Rendered WCAG audit |
| [`a11y_audit_pdf`](docs/tools.md#a11y_audit_pdf) | Audit | PDF accessibility screening |
| [`a11y_docx_screen`](docs/tools.md#a11y_docx_screen) | Audit | DOCX accessibility screening |
| [`a11y_locate`](docs/tools.md#a11y_locate) | Locate | Locate element by accessible name |
| [`a11y_journey_verdict`](docs/tools.md#a11y_journey_verdict) | Blindfold testing | Blindfold journey verdict |
| [`a11y_autofix`](docs/tools.md#a11y_autofix) | Fix & contrast | Deterministic safe auto-fixes |
| [`a11y_patches`](docs/tools.md#a11y_patches) | Fix & contrast | Sealed patch-set (sha-keyed) |
| [`a11y_contrast_pair`](docs/tools.md#a11y_contrast_pair) | Fix & contrast | Contrast ratio + verdicts |
| [`a11y_contrast_image`](docs/tools.md#a11y_contrast_image) | Fix & contrast | Text-over-image contrast |
| [`a11y_contrast_dom`](docs/tools.md#a11y_contrast_dom) | Fix & contrast | Live-element contrast sampling |
| [`a11y_suggest_color`](docs/tools.md#a11y_suggest_color) | Fix & contrast | Nearest passing color |
| [`a11y_generate_declaration`](docs/tools.md#a11y_generate_declaration) | Document | Accessibility statement (EAA/RD 1112) |
| [`a11y_generate_vpat`](docs/tools.md#a11y_generate_vpat) | Document | VPAT 2.5 report (WCAG edition) |
| [`a11y_generate_openacr`](docs/tools.md#a11y_generate_openacr) | Document | OpenACR YAML report (GSA) |
| [`a11y_badge`](docs/tools.md#a11y_badge) | Document | Honest SVG badge |
| [`a11y_snapshot`](docs/tools.md#a11y_snapshot) | Watch (regressions) | A11y snapshot + tab order |
| [`a11y_diff`](docs/tools.md#a11y_diff) | Watch (regressions) | Snapshot regression diff |
| [`a11y_diff_urls`](docs/tools.md#a11y_diff_urls) | Watch (regressions) | Staging vs production diff |
| [`a11y_aria_live_snippet`](docs/tools.md#a11y_aria_live_snippet) | Watch (regressions) | aria-live monitor snippet |
| [`a11y_criterion`](docs/tools.md#a11y_criterion) | Knowledge & context | WCAG criterion explained |
| [`a11y_html_validate`](docs/tools.md#a11y_html_validate) | Knowledge & context | W3C Nu validation |
| [`a11y_keyboard`](docs/tools.md#a11y_keyboard) | Interactions | Keyboard-trap + skip-link landing detector |
| [`a11y_forms`](docs/tools.md#a11y_forms) | Interactions | Form error testing |
| [`a11y_hover`](docs/tools.md#a11y_hover) | Interactions | Hover dismissibility (1.4.13) |
| [`a11y_reflow`](docs/tools.md#a11y_reflow) | Interactions | 320px reflow check |
| [`a11y_scroll`](docs/tools.md#a11y_scroll) | Interactions | Infinite-scroll audit (passive by default; interactive=true clicks the exact control you name) |
| [`a11y_sr_transcript`](docs/tools.md#a11y_sr_transcript) | Interactions | Screen reader transcript |
| [`a11y_reduced_motion`](docs/tools.md#a11y_reduced_motion) | Interactions | prefers-reduced-motion honored? |
| [`a11y_forced_colors`](docs/tools.md#a11y_forced_colors) | Interactions | forced-colors survival + shadow-only focus |
| [`a11y_vtt_check`](docs/tools.md#a11y_vtt_check) | Interactions | WebVTT caption quality |
| [`a11y_evidence`](docs/tools.md#a11y_evidence) | Coverage & evidence | Evidence pack (verifiable handoff) |
| [`a11y_disprove`](docs/tools.md#a11y_disprove) | Coverage & evidence | Disprover: re-verify findings |
| [`a11y_ledger`](docs/tools.md#a11y_ledger) | Coverage & evidence | Coverage ledger (persistent) |
| [`a11y_wcag3_preview`](docs/tools.md#a11y_wcag3_preview) | Coverage & evidence | WCAG 3 draft preview (no score) |
| [`a11y_scope`](docs/tools.md#a11y_scope) | Coverage & evidence | Applicability scope (semi-automatic) |
| [`a11y_oracle`](docs/tools.md#a11y_oracle) | Coverage & evidence | Oracle record (engine asks, someone answers) |
| [`a11y_route`](docs/tools.md#a11y_route) | Routing | Tool router (goal or page to steps) |
<!-- TOOLS:END -->

</details>

### The 5 prompts

| Prompt | Use it to… |
| --- | --- |
| `audit-page` | Audit a page and plan keyboard, screen-reader and zoom checks. |
| `fix-contrast` | Find and apply a passing text color for the measured background. |
| `pre-deploy-check` | Audit a URL and compare it with a saved accessibility snapshot. |
| `declaration-eaa` | Draft an accessibility statement for human review. |
| `blindfold-task` | Attempt a task using accessible names and keyboard actions, then record the friction. |

## 🔒 Data and security

The engine runs as your local user. Local file arguments can read or write
files that user can access. URL and browser checks contact the pages you
specify. The optional Nu HTML validation tool sends the selected URL or
HTML to its configured validator. Keep authenticated browser session
files local. [Security policy and private reporting](SECURITY.md)

## 🤝 Contribute

Run `make test` from the repository root. Install Playwright and Chromium
to exercise the browser suites. The tool inventory and agent index derive
from the MCP definitions, and CI checks that they stay in sync.
[Architecture](docs/ARCHITECTURE.md) · [Changelog](CHANGELOG.md)

Fix a bug, improve a recipe or add a locale. Locale packs can be validated
with `python3 tests/test_locales.py`. [Translation guide](docs/i18n.md) ·
[Good first issues](https://github.com/kinti/achander/issues?q=is%3Aissue+is%3Aopen+label%3A%22good%20first%20issue%22) ·
[Discussions](https://github.com/kinti/achander/discussions)

## About

I have been auditing websites for accessibility since 2003. I built this
engine so the person fixing an issue can find it and the person reviewing
the fix can check the evidence. If a result surprises you, share the smallest
page that reproduces it. [Jesús Quintana Fernández](https://jquin.net/) ·
[Report an issue](https://github.com/kinti/achander/issues/new/choose)

achander.com uses the engine for its hosted accessibility monitoring service. [achander.com](https://achander.com)

The code is MIT-licensed. Modified distributions use their own name and
branding. [License](LICENSE)
