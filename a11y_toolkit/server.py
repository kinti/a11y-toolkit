#!/usr/bin/env python3
"""a11y-toolkit MCP v3 · stdio MCP server (JSON-RPC, zero dependencies).

The accessibility layer for AI coding agents: audit → fix → document → watch.

Tools:
  - a11y_audit_url(url | html, lang?, timeout?)   express static WCAG audit
  - a11y_audit_dom(url, lang?, timeout?)          rendered audit (Playwright):
                                                  real contrast, target size 2.5.8,
                                                  focus indicator
  - a11y_contrast_pair(fg, bg, lang?)             ratio + AA/AAA verdicts + fix
  - a11y_contrast_image(path, text_color, ...)    text over image, pixel sampling
  - a11y_suggest_color(fg, bg, target?)           nearest passing color
  - a11y_generate_declaration(...)                legal statement RD 1112/2018 / EAA
  - a11y_snapshot(url)                            interactive elements + tab order
  - a11y_locate(html, query, role?, multiple?)    element by accessible name →
                                                  deterministic route, honest refusal
  - a11y_patches(html, lang?)                    sealed patch-set of the
                                                  deterministic fixes (sha-keyed)
  - a11y_diff(a, b)                               regression diff between snapshots
  - a11y_diff_urls(url_a, url_b)                  staging vs production in one call
  - a11y_aria_live_snippet(lang?)                 injectable live-region monitor
  - a11y_criterion(code|signal, lang?)            criterion OR signal explained (+ACT rules)
  - a11y_badge(score, lang?, date?)               honest SVG badge (score+date+scope)
  - a11y_autofix(html, lang?, title?)             deterministic safe fixes
  - a11y_reflow(url, …)                           320px reflow check (1.4.10)
  - a11y_keyboard(url, …)                         keyboard-trap detection (2.1.2)
  - a11y_scroll(url, …)                           infinite-scroll audit
  - a11y_forms(url, …)                            form errors 3.3.1/3.3.3 (fill+submit)
  - a11y_hover(url, …)                             tooltip Escape dismissibility (1.4.13)
  - a11y_sr_transcript(url, …)                     what a blind user hears, linearized
  - a11y_journey_verdict(task, steps, outcome)    blindfold task verdict: friction log → scored evidence
                                                  (seal=true → the sha-sealed a11y-journey/1 record)
  - a11y_vtt_check(url, …)                         caption CONTENT quality (1.2.2)
  - a11y_audit_pdf(path)                           PDF structural screening — nobody automated it
  - a11y_docx_screen(path)                         DOCX structural screening (alt, fake headings, lang, table headers)
  - a11y_reduced_motion(url)                       does the site honor prefers-reduced-motion? (2.2.2)
  - a11y_forced_colors(url)                        SVG hardcoded fills vs forced-colors (Windows HCM)
  - a11y_generate_vpat(product, pack|reports, …)  VPAT 2.5 (WCAG) draft from the evidence pack
  - a11y_generate_openacr(product, pack|reports, …)  OpenACR YAML (GSA) — machine-readable ACR
  - a11y_contrast_dom(url, selector, …)           real text-over-anything contrast (auto-region sampling)
  - a11y_disprove(url, report?, …)                re-verify findings → confirmed/rejected
  - a11y_ledger(action, url?, report?, …)          persistent coverage ledger
  - a11y_html_validate(url|html, …)                W3C Nu parser view
  - a11y_evidence(reports, …)                   verifiable evidence pack
  - a11y_wcag3_preview(report, lang?)           re-group findings under the WCAG 3
                                                  Working Draft outcomes (no score)
  - a11y_route(goal, lang?)                     the router: goal → ordered tools (start here)
  - a11y_scope(reports, standard?, …)           applicability scope: machine proposes,
                                                  human confirms (EN 301 549 clauses)
  - a11y_oracle(report, answers, lang?)        semi-automatic oracle: the engine asks
                                                  (report.questions), someone answers with
                                                  evidence → sealed a11y-oracle/1 record


Prompts: audit-page, fix-contrast, pre-deploy-check, declaration-eaa,
         blindfold-task.

Register in an MCP client (no clone needed):

  { "mcpServers": { "a11y-toolkit": {
      "command": "uvx", "args": ["--from", "a11y-toolkit", "a11y-toolkit-mcp"] } } }
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

from .contrast import pair as pair_fn, image_contrast, suggest, parse_color  # noqa: E402
from .a11ystatement import generate as statement_fn  # noqa: E402
from .a11yaudit import audit_url as audit_url_fn, audit_html as audit_html_fn  # noqa: E402
from .a11ydom import audit_dom_url, audit_reflow, audit_keyboard, audit_forms, audit_hover, sr_transcript  # noqa: E402
from .a11yfix import autofix as autofix_fn  # noqa: E402
from .a11yscroll import audit_scroll  # noqa: E402
from .a11yvalidate import validate_url, validate_html  # noqa: E402
from .a11yevidence import build_pack as build_pack_fn  # noqa: E402
from .a11ydiff import snapshot as snapshot_fn, diff as diff_fn  # noqa: E402
from .a11ylocate import locate as locate_fn  # noqa: E402
from .a11ypatches import build as patches_build_fn, apply_patches as patches_apply_fn  # noqa: E402
from .a11ycrit import criterion as criterion_fn  # noqa: E402
from .a11yjourney import verdict as journey_verdict_fn, seal_record as journey_seal_fn, record_verify as journey_verify_fn  # noqa: E402
from .a11yvtt import vtt_check as vtt_check_fn  # noqa: E402
from .a11ypdf import pdf_screen as pdf_screen_fn  # noqa: E402
from .a11ydocx import docx_screen as docx_screen_fn  # noqa: E402
from .a11ydom import audit_reduced_motion as reduced_motion_fn, audit_forced_colors as forced_colors_fn  # noqa: E402
from .a11ydisprove import disprove as disprove_fn  # noqa: E402
from .a11yledger import record as ledger_record, gaps as ledger_gaps, summary as ledger_summary  # noqa: E402
from .a11ybadge import badge as badge_fn  # noqa: E402
from .a11yaudit import audit_site as audit_site_fn  # noqa: E402
from .a11yvpat import generate_vpat as vpat_fn  # noqa: E402
from .a11yopenacr import generate_openacr as openacr_fn  # noqa: E402
from .a11ydom import contrast_dom as contrast_dom_fn  # noqa: E402
from .a11ywcag3 import preview as wcag3_preview_fn  # noqa: E402
from .a11yroute import route as route_fn  # noqa: E402
from .a11yscope import build_scope as scope_fn  # noqa: E402
from .a11yoracle import oracle as oracle_fn  # noqa: E402

try:
    from .arialive_js import ARIALIVE_JS  # installed as a module (pip)
except ImportError:
    ARIALIVE_JS = None  # repo checkout: read the file

VERSION = '5.38.2'

# Params renombrados a inglés en 5.11.0; se aceptan los nombres previos.
PARAM_ALIASES = {
    'metodo': 'method',
    'fecha_evaluacion': 'evaluation_date',
    'reclamacion': 'complaints',
    'disponibilidad_alternativa': 'alternative_format',
    'fecha': 'date',
    'max_pasos': 'max_steps',
    'max_tandas': 'max_batches',
}

INSTRUCTIONS = (
    'Accessibility toolkit (WCAG 2.2), multilanguage es/en. '
    'Loop: AUDIT (a11y_audit_url for a fast static pass with a 0-100 score; '
    'a11y_audit_dom for a rendered audit with real computed contrast, 2.5.8 target '
    'size and focus indicator — needs local Playwright) → FIX (a11y_contrast_pair, '
    'a11y_contrast_image, a11y_suggest_color) → DOCUMENT (a11y_generate_declaration: '
    'RD 1112/2018 or European Accessibility Act wording) → WATCH (a11y_snapshot — '
    'includes the computed accessibility tree — + a11y_diff across deploys). '
    'Site sampling reads /sitemap.xml first (WCAG-EM enumeration, links as fallback); '
    'rendered tools accept auth_state (Playwright storage_state) to audit behind login; '
    'a11y_forms submits invalid data and judges error announcement (3.3.1/3.3.3). '
         'a11y_evidence records verified codes as agent-verified (automated-fail stays fail). '
    'a11y_criterion explains what any criterion means. Every tool returns es/en '
    'findings with concrete remediation. '
    'a11y_route(goal) tells you which tools solve a task — ask it instead of scanning descriptions. '
    'a11y_wcag3_preview re-groups audit findings under the WCAG 3 Working Draft '
    'outcomes (demo only, no score: WCAG 2.2 remains the audit target). '
    'Automation covers about one third of WCAG: pair audits with the manual checklist '
    'in the audit-page prompt (keyboard, screen reader, zoom). '
    'The evidence pack (a11y_evidence) is vendor-neutral and locally verifiable '
    '(hashes, criteria matrix, effort classes). '
    'a11y_oracle records, with its evidence, the answers to the questions a static '
    'report asks (what only a person or an agent with vision can judge); the record '
    'never enters the score.'
)

TOOLS = [
    {
        'name': 'a11y_audit_url',
        'description': ('Express WCAG 2.2 audit of a URL or an HTML string: 20+ automated '
                        'signals with a weighted 0-100 score — images without alt (1.1.1), low-quality alt text (filenames, generics, placeholders; also 1.1.1), '
                        'controls without accessible names (4.1.2), form fields without labels '
                        '(3.3.2), missing autocomplete on user-data fields (1.3.5), click '
                        'handlers on non-interactive elements (2.1.1), unknown ARIA roles and '
                        'broken aria-labelledby (4.1.2), duplicated unnamed landmarks, timed '
                        'meta refresh (2.2.1), missing skip mechanism (2.4.1), lang/title '
                        '(3.1.1, 2.4.2), heading structure (1.3.1), blocked zoom (1.4.4), '
                        'captions (1.2.2), autoplay audio (1.4.2), generic/duplicated link text '
                        '(2.4.4), target=_blank without warning (3.2.5), positive tabindex '
                        '(2.4.3), aria-hidden on focusable elements, tables without th, '
                        'duplicate ids, duplicate accesskeys, headings overridden by another '
                        'role (1.3.1), letter/line/word-spacing !important inline (1.4.12, '
                        'ACT 24afc2/78fd32/9e45ec), autocomplete purpose contradicting the '
                        'field type (1.3.5). Each finding includes concrete '
                        'remediation. Filter, not verdict: automation covers ~1/3 of WCAG; '
                        'query a11y_criterion for what a criterion means.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'URL to fetch and audit'},
            'html': {'type': 'string', 'description': 'raw HTML to audit directly (overrides url)'},
            'pages': {'type': 'integer', 'minimum': 1, 'maximum': 20, 'description': 'light same-domain crawl: audit up to N pages, aggregated by score and recurring signals (default 1, max 20)'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'output language (en default)'},
            'timeout': {'type': 'number', 'description': 'fetch timeout seconds (30 default)'},
            'standard': {'type': 'string', 'enum': ['en301549', 'rgaa'], 'description': 'en301549: EN clause per finding (EAA procurement, Canada ICT) · rgaa: French RGAA criterion per finding'},
            'target': {'type': 'string', 'enum': ['web', 'documents', 'software'], 'description': 'EN 301 549 target: web=9.x clauses (default), documents=10.x, software=11.x'},
        }},
    },
    {
        'name': 'a11y_locate',
        'description': ('Find an element by its accessible name and get its deterministic '
                        'route selector (the same tag:nth-of-type identity annotate() uses): '
                        'controls, headings, images with alt, iframes with title, fields '
                        'with an explicit name. High confidence only on exact unique '
                        'matches; when several elements share the name it refuses to pick '
                        'one and returns the full candidate list (ambiguous) — a match is '
                        'never invented. Feeds agents that edit code by selector and '
                        'panel deep-links.'),
        'inputSchema': {'type': 'object', 'properties': {
            'html': {'type': 'string', 'description': 'raw HTML to search'},
            'query': {'type': 'string', 'description': 'accessible name to find (e.g. "Submit")'},
            'role': {'type': 'string', 'description': 'filter by role: button, link, textbox, checkbox, radio, combobox, heading, h1-h6, image…'},
            'multiple': {'type': 'boolean', 'description': 'list every exact match instead of refusing (default false)'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'output language (en default)'},
        }, 'required': ['html', 'query']},
    },
    {
        'name': 'a11y_patches',
        'description': ('Sealed patch-set of the deterministic safe fixes: build runs '
                        'a11y_autofix once and records WHICH fixes were applied to WHICH '
                        'page (SHA-256-keyed, format a11y-patches/1, engine version '
                        'stamped); verify re-checks a set against a page — the same page '
                        'must reproduce the same fixes, a different page is stale (sets '
                        'never blind-apply). The artifact an agent or CI applies upstream: '
                        'fixing the original web is the client job, the engine hands over '
                        'the evidence.'),
        'inputSchema': {'type': 'object', 'properties': {
            'html': {'type': 'string', 'description': 'raw HTML'},
            'action': {'type': 'string', 'enum': ['build', 'verify'], 'description': 'build: run autofix and seal the record (default); verify: check patch_set against this html'},
            'patch_set': {'type': 'object', 'description': 'a11y-patches/1 artifact (verify only)'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'output language (en default)'},
            'title': {'type': 'string', 'description': 'title for the fixed copy (build only)'},
        }, 'required': ['html']},
    },
    {
        'name': 'a11y_audit_dom',
        'description': ('Deep RENDERED WCAG audit via local Playwright/Chromium: real computed '
                        'text contrast against effective backgrounds with alpha compositing '
                        '(1.4.3), pixel-sampled measurement of text over images/gradients '
                        '(background captured with the text transparent), minimum target size '
                        '24×24 (2.5.8, new in WCAG 2.2), visible '
                        'focus indicator heuristic (2.4.7), plus rendered versions of the '
                        'static checks (alt, accessible names, labels, headings, lang/title, '
                        'tabindex, aria-hidden, captions, tables). Findings include remediation. '
                        'HTTP contract: the report carries http_status, its url is the FINAL '
                        'page after redirects (requested_url keeps the original), and a 4xx/5xx '
                        'response is returned as an error — the audited content still rides '
                        'along, but no CI gate can pass on an error response. '
                        'Requires playwright: pip install playwright && playwright install '
                        'chromium.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string'},
            'lang': {'type': 'string', 'enum': ['es', 'en']},
            'timeout': {'type': 'number', 'description': 'page load timeout seconds (45 default)'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to audit behind login — local file, never uploaded'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
            'color_scheme': {'type': 'string', 'enum': ['light', 'dark'], 'description': 'Emulate prefers-color-scheme: run the contrast pass in dark mode too — dark themes fail where light passes (nobody audits both)'},
            'standard': {'type': 'string', 'enum': ['en301549'], 'description': 'add the EN 301 549 V4.1.1 (2026) clause to every finding plus a standard block'},
            'target': {'type': 'string', 'enum': ['web', 'documents', 'software'], 'description': 'EN 301 549 target: web=9.x clauses (default), documents=10.x, software=11.x'},
        },
'required': ['url']},
    },
    {
        'name': 'a11y_contrast_pair',
        'description': ('Exact WCAG contrast ratio for a color pair: per-criterion verdicts '
                        '1.4.3 (AA), 1.4.6 (AAA), 1.4.11 (non-text). Accepts #hex, rgb(), '
                        'hsl(), CSS color names; rgba/hsl with alpha is composited over the '
                        'background. If AA fails, suggests the nearest passing color.'),
        'inputSchema': {'type': 'object', 'properties': {
            'fg': {'type': 'string'}, 'bg': {'type': 'string'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'output language (en default)'},
        }, 'required': ['fg', 'bg']},
    },
    {
        'name': 'a11y_contrast_image',
        'description': ('TEXT OVER IMAGE contrast: pixel-level sampling of the real background '
                        'behind the text box → worst/median/p95 ratio, % of area passing AA, '
                        'and automatic hostile-zone detection on a 3×3 grid (worst_zone). What '
                        'pair-only checkers cannot do. region="x,y,w,h" recommended.'),
        'inputSchema': {'type': 'object', 'properties': {
            'path': {'type': 'string'}, 'text_color': {'type': 'string'},
            'region': {'type': 'string'},
            'sample': {'type': 'integer'},
            'lang': {'type': 'string', 'enum': ['es', 'en']},
        }, 'required': ['path', 'text_color']},
    },
    {
        'name': 'a11y_suggest_color',
        'description': ('Nearest opaque color (RGB distance) to fg that reaches the target '
                        'ratio against bg (4.5 default). Returns the color, its ratio and '
                        'whether it lightens or darkens.'),
        'inputSchema': {'type': 'object', 'properties': {
            'fg': {'type': 'string'}, 'bg': {'type': 'string'},
            'target': {'type': 'number'},
        }, 'required': ['fg', 'bg']},
    },
    {
        'name': 'a11y_generate_declaration',
        'description': ('Generates an Accessibility Statement in HTML: art. 10 RD 1112/2018 '
                        '(Spanish public sector, framework="rd1112") or European Accessibility Act '
                        'wording (Directive (EU) 2019/882 / Ley 11/2023, framework="eaa"; EN output '
                        'uses Directive (EU) 2016/2102 / EAA wording). The generated document '
                        'is itself accessible. Saves to output_path when given.'),
        'inputSchema': {'type': 'object', 'properties': {
            'entity': {'type': 'string', 'description': 'Legal entity name as it should appear in the statement'},
            'url': {'type': 'string', 'description': 'Website URL the statement covers'},
            'status': {'type': 'string', 'enum': ['full', 'partial', 'not_conformant'],
                       'description': 'Compliance state: full | partial | not_conformant (plena | parcial | no_conforme, pre-5.11, still accepted as aliases)'},
            'inaccessible_content': {'type': 'array', 'items': {'type': 'string'},
                                     'description': 'Non-accessible content list: one string per item, ideally criterion + reason + alternative'},
            'method': {'type': 'string', 'description': 'How conformance was evaluated (e.g. "self-evaluation: a11y-toolkit screening + manual review")'},
            'evaluation_date': {'type': 'string', 'description': 'ISO date of the last evaluation (YYYY-MM-DD)'},
            'review_date': {'type': 'string', 'description': 'ISO date of the next scheduled review'},
            'feedback': {'type': 'string', 'description': 'Contact channel for accessibility feedback (email or URL)'},
            'complaints': {'type': 'string', 'description': 'Claim/complaint procedure URL or address (legally required in several jurisdictions)'},
            'framework': {'type': 'string', 'enum': ['rd1112', 'eaa'],
                          'description': 'rd1112 (Spanish public sector, art. 10) or eaa (European Accessibility Act / private sector)'},
            'alternative_format': {'type': 'string', 'description': 'Where to get the content in an alternative accessible format'},
            'output_path': {'type': 'string', 'description': 'save the HTML here (optional)'},
            'lang': {'type': 'string', 'enum': ['es', 'en']},
        }, 'required': ['entity', 'url', 'status']},
    },
    {
        'name': 'a11y_snapshot',
        'description': ('Accessibility snapshot of a URL: interactive elements (tag, role, '
                        'accessible name, href) in DOM order, the REAL tab focus order, and '
                        'when Playwright ≥1.49 is available the computed ACCESSIBILITY TREE '
                        '(aria snapshot — what a screen reader announces). Save it before a '
                        'deploy and compare after with a11y_diff. Requires local Playwright.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'Page URL to snapshot (http/https or file://)'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to snapshot behind login'},
        }, 'required': ['url']},
    },
    {
        'name': 'a11y_diff',
        'description': ('Regression diff between two accessibility snapshots (before/after a '
                        'deploy): added/removed/renamed interactives and focus-order changes. '
                        'ok=false means a regression to review. Accepts inline JSON (starting '
                        'with "{") or file paths.'),
        'inputSchema': {'type': 'object', 'properties': {
            'a': {'type': 'string', 'description': 'BEFORE snapshot (inline JSON or path)'},
            'b': {'type': 'string', 'description': 'AFTER snapshot (inline JSON or path)'},
        }, 'required': ['a', 'b']},
    },
    {
        'name': 'a11y_diff_urls',
        'description': ('Snapshot two URLs and diff them in a single call (e.g. staging vs '
                        'production). Requires local Playwright.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url_a': {'type': 'string'}, 'url_b': {'type': 'string'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to audit behind login — stays local'},
        }, 'required': ['url_a', 'url_b']},
    },
    {
        'name': 'a11y_aria_live_snippet',
        'description': ('Returns injectable JavaScript for an aria-live announcement monitor '
                        '(bookmarklet or page.evaluate): logs every dynamic-region '
                        'announcement with time, politeness, role and text — what a screen '
                        'reader would say, visible on screen.'),
        'inputSchema': {'type': 'object', 'properties': {
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'monitor panel language (en default)'},
        }},
    },
    {
        'name': 'a11y_badge',
        'description': ('Returns an HONEST accessibility badge as accessible SVG: score, '
                        'date and scope (automated screening ≈ 1/3 of WCAG), color-coded '
                        'by score. Deliberately does NOT say "conformant" — the honest '
                        'seal. Embed it in audited sites or statements.'),
        'inputSchema': {'type': 'object', 'properties': {
            'score': {'type': 'number', 'description': '0-100 (from an audit result)'},
            'date': {'type': 'string', 'description': 'ISO date (today by default)'},
            'lang': {'type': 'string', 'enum': ['es', 'en']},
        }, 'required': ['score']},
    },
    {
        'name': 'a11y_autofix',
        'description': ('DETERMINISTIC safe auto-fixes applied to HTML — the honest '
                        'anti-overlay: a short closed list of fixes where the correct '
                        'answer is unique (unblock viewport zoom 1.4.4, add the exact '
                        'autocomplete token 1.3.5, fill missing html lang and empty title '
                        'when provided). Everything requiring judgment (alt text, '
                        'contrast, accessible names) is NOT touched — it returns '
                        'not_applied with the reason and remediation instead. Returns '
                        'fixed_html + applied + not_applied.'),
        'inputSchema': {'type': 'object', 'properties': {
            'html': {'type': 'string', 'description': 'raw HTML to fix'},
            'url': {'type': 'string', 'description': 'URL context for the report metadata (default: "(html)")'},
            'form_errors': {'type': 'boolean', 'description': 'inject the accessible form-error layer into forms without their own handling (default true)'},
            'lang': {'type': 'string', 'description': 'only if provided and <html> lacks lang'},
            'title': {'type': 'string', 'description': 'only if provided and <title> is empty'},
        }, 'required': ['html']},
    },
    {
        'name': 'a11y_reflow',
        'description': ('Reflow check at 320px — criterion 1.4.10 (AA), the check axe and '
                        'Lighthouse do not automate. Loads the URL at 1280px, then at '
                        '320px, and reports real horizontal scroll + the overflowing '
                        'elements. Method note: browser zoom RE-LAYS OUT at 320 CSS px '
                        '(that is the standard\'s own equivalence: 1280 @ 400% zoom = 320px), '
                        'so the correct measurement is a 320px viewport. Requires local '
                        'Playwright.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string'},
            'lang': {'type': 'string', 'enum': ['es', 'en']},
            'timeout': {'type': 'number'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to test behind login'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
        },
'required': ['url']},
    },
    {
        'name': 'a11y_keyboard',
        'description': ('Keyboard-trap detection (2.1.2) with REAL Tab walking in Chromium: '
                        'up to 60 real tab stops, cycle detection (the modal pattern), then '
                        'the decisive test — does ESCAPE release the cycle? A modal that '
                        'cycles and releases on Escape is correct and NOT reported; a cycle '
                        'Escape cannot leave is a trap (high severity). It also activates '
                        'the first real skip link once and reports skip_target_hidden '
                        '(medium, 2.4.1) when the target is still not exposed after '
                        'activation — focus landing on it is not required (browsers move '
                        'the sequential-focus start regardless of tabindex). Returns the '
                        'full tab stop list too. Requires local Playwright.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string'},
            'lang': {'type': 'string', 'enum': ['es', 'en']},
            'max_steps': {'type': 'integer', 'description': 'max real Tab presses (60 default)'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to Tab-walk behind login'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
        },
'required': ['url']},
    },
    {
        'name': 'a11y_scroll',
        'description': ('Infinite-scroll accessibility audit — the documented disaster nobody '
                        'automates (Deque guidance + ARIA APG Feed pattern; criteria 2.4.3, '
                        '4.1.3, 2.2.2). PASSIVE BY DEFAULT (external review round 5: the '
                        'load-more fallback clicked by substring match hit unrelated buttons — '
                        'the walk now scrolls only and never clicks). To ALSO test the '
                        'load-more alternative pass interactive=true together with '
                        'load_more="the exact visible text of the control" — that performs a '
                        'REAL click on that one control and nothing else. Real scrolling '
                        'batches in Chromium with a live-region '
                        'observer: does the focused element SURVIVE each batch (re-render '
                        'destroys it — the documented failure)? Is new content ANNOUNCED '
                        '(aria-live/status receives text, role=feed)? Does the feed END or '
                        'offer a load-more alternative (footer reachability)? APG feed pattern '
                        'as positive signal. Honest guard: if no standard items are detected '
                        '(login walls, non-standard markup) the unfounded signals are skipped '
                        'with a note. Requires local Playwright.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string'},
            'lang': {'type': 'string', 'enum': ['es', 'en']},
            'max_batches': {'type': 'integer', 'description': 'scroll batches (5 default)'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to audit an authenticated feed'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
            'interactive': {'type': 'boolean', 'description': 'passive walk by default (scroll only, NEVER clicks); true enables the load-more click test (a real action on the page)'},
            'load_more': {'type': 'string', 'description': 'with interactive=true: the EXACT visible text of the load-more control (full trimmed-text match, never substring)'},
        },
'required': ['url']},
    },
    {
        'name': 'a11y_evidence',
        'description': ('Builds the verifiable evidence pack: the machine→human '
                        'handoff object for WCAG conformance work. Takes one or more audit '
                        'reports (any mode — static, rendered, reflow, keyboard, scroll) and '
                        'returns: the full 55-criterion A/AA matrix (statuses: automated-fail / '
                        'automated-review / not-flagged / not-run / manual-only / agent-verified — '
                        'never a pass; not-flagged means an ACCEPTED report of a mode that can '
                        'signal that criterion ran and found nothing, not-run names the missing '
                        'tool, and reports carrying an error never count as coverage), '
                        'remaining human review by effort class, with counts per class; '
                        'every artifact SHA-256-'
                        'hashed with timestamps, an empty signature block (name, credential, '
                        'date) whose statement must reference the pack\'s own sha256, and the '
                        'tamper-evidence rule stated. Vendor-neutral: any qualified human can '
                        'review it. Evidence, never conformance.'),
        'inputSchema': {'type': 'object', 'properties': {
            'reports': {'type': 'array', 'items': {'type': 'object'},
                         'description': 'audit report objects (any mode)'},
            'snapshot': {'type': 'object', 'description': 'a11y_snapshot output (optional)'},
            'scope': {'type': 'object', 'description': 'a11y_scope output: human-confirmed exclusions become not-applicable rows with their reason (machine proposals never exclude)'},
            'reviewer': {'type': 'object', 'description': '{"name":…, "credential":…, "review_date":…} to prefill the signature block'},
            'verified': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Criterion codes an agent/human verified against this sample (manual checklist protocol) — they become agent-verified in the matrix; automated-fail stays fail'},
            'build': {'type': 'object', 'description': 'Build reference sealed into the pack sha — the claim→artifact chain: {"commit":…, "ci_url":…} or {"ref": "git:716d870"}'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'Pack language: matrix status labels and notes (en default)'},
        }, 'required': ['reports']},
    },
    {
        'name': 'a11y_scope',
        'description': ('Semi-automatic applicability scoping — the layer between the audit '
                        'and the conformance claim (the pattern of the Government of Canada '
                        'CIO wizard for EN 301 549, informed by the audit instead of 118 '
                        'hand-answered questions). Reads the features block of the reports '
                        '(media elements, form controls — positive evidence of what the audit '
                        'SAW) and proposes the structural exclusions: no video anywhere → '
                        '1.2.x proposed-excluded, no form controls → 3.3.x proposed-excluded. '
                        'The machine PROPOSES, the human CONFIRMS via answers '
                        '{"1.2.4": {"status": "excluded", "reason": "…"}} — only confirmed '
                        'exclusions may become not-applicable downstream (a11y_evidence, '
                        'a11y_generate_vpat, a11y_generate_openacr); a proposal never '
                        'excludes. standard=en301549 adds the EN 301 549 V4.1.1 (2026) '
                        'clause to every row (9.x web / 10.x documents / 11.x software — '
                        'numbering verified 55/55 A/AA) and the EN-only families (5, 6, 7, '
                        '8, 12, 13) as honest applicability rows this toolkit does not '
                        'evaluate. Live counter: N of 55 criteria in scope.'),
        'inputSchema': {'type': 'object', 'properties': {
            'reports': {'type': 'array', 'items': {'type': 'object'},
                         'description': 'audit report objects (any mode; reports carrying the features block power the machine proposals)'},
            'standard': {'type': 'string', 'enum': ['wcag22', 'en301549', 'rgaa'], 'description': 'wcag22 (default), en301549 (clause refs + EN families) or rgaa (French 106-criterion checklist)'},
            'target': {'type': 'string', 'enum': ['web', 'documents', 'software'], 'description': 'ICT target: web=9.x clauses (default), documents=10.x, software=11.x'},
            'targets': {'type': 'array', 'items': {'type': 'string', 'enum': ['web', 'documents', 'software']}, 'description': 'combined scope across ICT targets (like GSA ART multi-item); rows carry a clauses dict per target'},
            'answers': {'type': 'object', 'description': 'human confirmations keyed by criterion code: status in-scope|proposed-excluded|excluded'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'output language (en default)'},
        }, 'required': ['reports']},
    },
    {
        'name': 'a11y_forms',
        'description': ('Form error testing (3.3.1 Error Identification, 3.3.3 Error Suggestion) — '
                        'the guided flow no competitor automates: fills every validatable field '
                        'with INVALID data, really submits, and judges the post-submit DOM — are '
                        'errors identified in text and associated with the field (aria-invalid + '
                        'aria-describedby, error summary, role=alert), or does the form swallow '
                        'them? Native browser validation counts as identification (unless the '
                        'form has novalidate); forms that navigate on submit are honestly noted '
                        'as not measurable in-page. Requires local Playwright.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'Page URL with the form(s) to test'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Output language (en default)'},
            'timeout': {'type': 'number', 'description': 'Page load timeout seconds (45 default)'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON to test forms behind login'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
        },
'required': ['url']},
    },
    {
        'name': 'a11y_html_validate',
        'description': ('The W3C\'s own parser as a toolkit mode: checks a URL or raw HTML '
                        'against the Nu Html Checker (validator.w3.org/nu) — doctype, encoding, '
                        'structural validity, plus alt/lang/role issues from the authoritative '
                        'source, mapped to WCAG criteria where they overlap. PRIVACY: html mode '
                        'POSTs the document to the W3C service (url mode shares only the URL, '
                        'like a11y_audit_url); self-hosted vnu instances supported via base_url '
                        'for sensitive content.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'Page URL to validate (shares the URL with the W3C service)'},
            'html': {'type': 'string', 'description': 'Raw HTML to validate — POSTs the content to validator.w3.org/nu; use url or a self-hosted instance for sensitive pages'},
            'base_url': {'type': 'string', 'description': 'Base URL of a self-hosted vnu instance (docker ghcr.io/validator/validator) instead of the public W3C service'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Output language (en default)'},
        }},
    },
    {
        'name': 'a11y_hover',
        'description': ('Content on Hover or Focus (1.4.13): finds tooltip/overlay '
                        'candidates, hovers each, and tests whether Escape dismisses '
                        'the result — tooltips that do not dismiss are flagged. '
                        'Requires local Playwright. — Scope: tooltips only; full audit '
                        'is a11y_audit_dom, keyboard traps are a11y_keyboard.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'Page URL to test'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Output language (en default)'},
            'timeout': {'type': 'number', 'description': 'Page load timeout (45 default)'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to audit behind login — stays local'},
        'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
            }, 'required': ['url']},
    },
    {
        'name': 'a11y_sr_transcript',
        'description': ('Screen reader TRANSCRIPT: what a blind user HEARS on this page. '
                        'Walks the accessibility tree linearly and returns announcements '
                        'as a LIST OF STRINGS (the linearized reading order — roles and '
                        'names embedded in the text, e.g. "button \"Search\"") plus '
                        'arbol_raw, the raw accessibility-tree snapshot it was read from '
                        '(external review round 6: the contract published objects with '
                        'time/politeneness/role/text — the real shape was strings; the '
                        'contract now matches reality and existing clients keep working). '
                        'Prose an agent can READ to understand the page from a blind '
                        'user\'s perspective. — Read-only: for structure '
                        'use a11y_snapshot, for keyboard traps use a11y_keyboard. '
                        'Requires Playwright.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'Page URL to transcribe'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Output language (en default)'},
            'timeout': {'type': 'number', 'description': 'Page load timeout (45 default)'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to audit behind login — stays local'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
        }, 'required': ['url']},
    },
    {
        'name': 'a11y_disprove',
        'description': ('Re-audits the original live page and returns its current findings, '
                        'score and coverage. Rendered reports are rechecked under their '
                        'recorded browser, color scheme and session type. Matching findings are confirmed, disappeared '
                        'findings are rejected, and ambiguous historical matches are kept '
                        'for review. — Use a11y_evidence to seal the fresh measurement.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'URL to re-verify against'},
            'report': {'type': 'object', 'description': 'existing audit report (optional; if absent, audits first)'},
            'auth_state': {'type': 'string', 'description': 'Local Playwright session for the original authenticated capture'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Output language (en default)'},
            'timeout': {'type': 'number', 'description': 'Timeout seconds (30 default)'},
        }, 'required': ['url']},
    },
    {
        'name': 'a11y_ledger',
        'description': ('Coverage ledger (from Cloudflare\'s security-audit-skill): '
                        'persistent record of what has been audited, when, and with what '
                        'result. Actions: record (add audit result), gaps (what has never '
                        'been checked on a URL), summary (portfolio overview). Accumulates '
                        'across runs — second audits show resolved findings.'),
        'inputSchema': {'type': 'object', 'properties': {
            'action': {'type': 'string', 'enum': ['record', 'gaps', 'summary'],
                       'description': 'What to do'},
            'url': {'type': 'string', 'description': 'URL (for record/gaps)'},
            'report': {'type': 'object', 'description': 'audit report object (for record)'},
            'ledger_path': {'type': 'string', 'description': 'ledger file path (default: a11y-ledger.json)'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'Notes language (en default)'},
        }, 'required': ['action']},
    },
    {
        'name': 'a11y_criterion',
        'description': ('Explains a WCAG 2.2 success criterion in plain language (es/en): '
                        'what it requires, typical failures, and how to verify it with this '
                        'toolkit (which tool automates which part). Codes like "1.4.3", '
                        '"2.5.8", "4.1.2". Give a finding SIGNAL instead (e.g. img_no_alt, '
                        'kbd_trap — the id in every audit finding) and it resolves to its '
                        'criterion AND its published ACT rule(s) with official w3.org links. '
                        'Use it whenever you need to explain WHY a finding matters or what '
                        'the criterion actually says.'),
        'inputSchema': {'type': 'object', 'properties': {
            'code': {'type': 'string', 'description': 'criterion number, e.g. 1.4.3 (or give signal)'},
            'signal': {'type': 'string', 'description': 'engine signal id from a finding (e.g. img_no_alt, kbd_trap) — resolves criterion + ACT rules with w3.org links'},
            'lang': {'type': 'string', 'enum': ['es', 'en']},
        }, 'required': []},
    },
    {
        'name': 'a11y_journey_verdict',
        'description': ('Blindfold journey verdict — the capability no other accessibility tool '
                        'has: the agent attempted a REAL task (sign up, checkout, password reset) '
                        'perceiving only the accessibility tree and acting by accessible name and '
                        'keyboard; perceive via your browser accessibility snapshot (state-preserving). ''This turns its friction log into a deterministic scored verdict. '
                        'Pass = task completable non-visually by the agent; friction items map to '
                        'WCAG criteria and flow into the evidence pack (report:journey). Use with '
                        'the blindfold-task prompt: act by '
                        'accessible name, log friction per step, then call this. Task usability '
                        'evidence, never conformance.'),
        'inputSchema': {'type': 'object', 'properties': {
            'task': {'type': 'object', 'description': '{"goal": what the agent attempted, "kind": sign-up|checkout|password-reset|search|onboarding|settings|data-export|custom}'},
            'steps': {'type': 'array', 'items': {'type': 'object'}, 'description': 'journey steps: {action, target (accessible name), perceived, friction?} — friction is {pattern: journey_* key} or {criterion, severity, issue, remediation?}'},
            'outcome': {'type': 'object', 'description': '{"completed": bool, "gave_up": bool, "workaround_used": bool, "notes"}'},
            'url': {'type': 'string', 'description': 'page(s) where the journey ran'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'output language'},
            'output_path': {'type': 'string', 'description': 'write the full verdict JSON here instead of returning it inline'},
            'seal': {'type': 'boolean', 'description': 'return the sealed a11y-journey/1 record instead: the walk + judgment + steps, sha-sealed (record_verify re-derives the verdict from the steps)'},
            'verify_record': {'type': 'object', 'description': 'an a11y-journey/1 record to verify instead of judging: returns verified or tampered (sha + deterministic re-scoring)'},
        }, 'required': []},
    },
    {
        'name': 'a11y_generate_vpat',
        'description': ('Generates a VPAT 2.5 (WCAG edition) accessibility conformance report '
                        'in accessible HTML from an a11y_evidence pack (or raw audit reports): '
                        'the full 55-criterion WCAG 2.2 A/AA table with Remarks auto-filled from '
                        'the pack (status, measured values, examples, remaining human effort) and '
                        'every Conformance Level starting at Not Evaluated — automated fails force '
                        'Does Not Support, review-level signals stay Not Evaluated with the '
                        'evidence in Remarks, and a qualified human sets the rest via overrides '
                        '(supports, partially_supports, does_not_support, not_applicable, '
                        'not_evaluated). The document is a DRAFT until the signature block, which '
                        'must reference the pack sha256, is completed. VPAT is the US/ADA '
                        'counterpart of a11y_generate_declaration (EU/EAA): the machine fills '
                        'Remarks, the human signs the claim.'),
        'inputSchema': {'type': 'object', 'properties': {
            'product': {'type': 'string', 'description': 'Product name as it must appear in the VPAT'},
            'pack': {'type': 'object', 'description': 'a11y_evidence output (evidence pack); alternative to reports'},
            'reports': {'type': 'array', 'items': {'type': 'object'}, 'description': 'Audit report objects to bundle (when pack is not given, the pack is built here first)'},
            'report_date': {'type': 'string', 'description': 'VPAT report date ISO (default: today)'},
            'product_description': {'type': 'string', 'description': 'Product description paragraph'},
            'contact': {'type': 'string', 'description': 'Contact information for questions about this VPAT'},
            'methods': {'type': 'string', 'description': 'Evaluation methods used (default: honest automated-screening note)'},
            'notes': {'type': 'string', 'description': 'Additional notes to include'},
            'overrides': {'type': 'object', 'description': 'Criterion → conformance level set by a qualified human: {"1.1.1": "supports", "1.2.2": "not_applicable", …}'},
            'reviewer': {'type': 'object', 'description': '{"name":…, "credential":…, "review_date":…} to prefill the signature block'},
            'scope': {'type': 'object', 'description': 'a11y_scope output: human-confirmed exclusions become Not Applicable with their reason (machine proposals never); overrides still win'},
            'output_path': {'type': 'string', 'description': 'save the VPAT HTML here (optional)'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Document language (default en)'},
        },
            'required': ['product']},
    },
    {
        'name': 'a11y_generate_openacr',
        'description': ('Generates an OpenACR (the GSA open standard, VPAT-derived) '
                        'accessibility conformance report in machine-readable YAML from an '
                        'a11y_evidence pack (or raw audit reports): the full 55-criterion '
                        'WCAG 2.2 A/AA matrix as chapters with one web component per '
                        'criterion, adherence levels starting at not-evaluated (automated '
                        'fails force does-not-support; review-level signals stay not-evaluated '
                        'with the evidence in notes) and notes auto-filled from the pack (status, '
                        'measured values, remaining human effort, sha256). Same honesty '
                        'rule as a11y_generate_vpat: the machine fills notes, a qualified '
                        'human sets levels via overrides (supports, partially_supports, …; '
                        'hyphenated OpenACR forms accepted). OpenACR is what US federal '
                        'procurement and GSA buyers parse — emit it from the same pack as '
                        'the human-readable VPAT.'),
        'inputSchema': {'type': 'object', 'properties': {
            'product': {'type': 'string', 'description': 'Product name as it must appear in the OpenACR'},
            'pack': {'type': 'object', 'description': 'a11y_evidence output (evidence pack); alternative to reports'},
            'reports': {'type': 'array', 'items': {'type': 'object'}, 'description': 'Audit report objects to bundle (when pack is not given, the pack is built here first)'},
            'product_version': {'type': 'string', 'description': 'Product version'},
            'report_date': {'type': 'string', 'description': 'ACR report date ISO (default: today)'},
            'product_description': {'type': 'string', 'description': 'Product description paragraph'},
            'author': {'type': 'object', 'description': '{"name":…, "company":…, "email":…, "website":…} — the ACR author block'},
            'contact': {'type': 'string', 'description': 'Contact email (author.email fallback)'},
            'methods': {'type': 'string', 'description': 'Evaluation methods used (default: honest automated-screening note)'},
            'notes': {'type': 'string', 'description': 'Additional notes to include'},
            'overrides': {'type': 'object', 'description': 'Criterion → adherence level set by a qualified human: {"1.1.1": "supports", "1.2.2": "not_applicable", …} (hyphenated forms accepted)'},
            'scope': {'type': 'object', 'description': 'a11y_scope output: human-confirmed exclusions become not-applicable with their reason (machine proposals never); overrides still win'},
            'output_path': {'type': 'string', 'description': 'save the OpenACR YAML here (optional)'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Document language (default en)'},
        },
            'required': ['product']},
    },
    {
        'name': 'a11y_contrast_dom',
        'description': ('REAL contrast of an element against whatever is behind it (image, '
                        'gradient, video, photo): loads the page in Chromium, screenshots the '
                        'element matched by selector with its text turned transparent — so only '
                        'the real background is sampled, no text pixels, no antialiasing edges — '
                        'and contrasts the pixels with the text color (computed from the element '
                        'when not given). The automated version of a11y_contrast_image: no '
                        'manual screenshot, no region math. Requires local Playwright.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'Page URL where the element lives (http/https or file://)'},
            'selector': {'type': 'string', 'description': 'CSS selector of the text element to measure'},
            'text_color': {'type': 'string', 'description': 'Text color (default: computed from the element)'},
            'sample': {'type': 'integer', 'description': 'Pixel step (default 4)'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Output language (default en)'},
            'timeout': {'type': 'number', 'description': 'Page load timeout seconds (default 45)'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON to measure behind login — stays local'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
        }, 'required': ['url', 'selector']},
    },
    {
        'name': 'a11y_vtt_check',
        'description': ('WebVTT caption QUALITY (1.2.2) — the substance, not the presence. '
                        'Everyone stops at "<track> exists"; this downloads and parses the actual '
                        '.vtt and judges what viewers get: malformed timing lines, empty cues, '
                        'overlaps, impossible reading speed (>21 chars/second, BBC/Netflix '
                        'standard) and coverage vs the media duration when given. Pass the .vtt '
                        'URL (same http/https guard as the audits). An invalid header or incomplete '
                        'download returns an error. Not a substitute for human '
                        'review of accuracy or speaker identification. '
                        'Returns JSON: {mode: "vtt", cues, characters, captioned_seconds, '
                        'findings [{criterion, severity, signal, issue, remediation}], summary, limits}.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'URL of the .vtt caption file'},
            'duration': {'type': 'number', 'minimum': 1, 'description': 'media duration in seconds — enables the coverage check (1.2.2 completeness)'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'output language'},
        }, 'required': ['url']},
    },
    {
        'name': 'a11y_audit_pdf',
        'description': ('PDF accessibility screening — the space nobody automated (axe, pa11y, '
                        'Lighthouse: HTML only). Zero-dep structural first pass on a LOCAL file: '
                        'tagged tree (/StructTreeRoot — the root failure), title, language, '
                        'outline, /Alt entries, text layer (scanned detection), encryption, and '
                        'AcroForm fields without accessible labels (/TU — what a screen reader '
                        'announces; 3.3.2 inputs, 4.1.2 buttons). '
                        'Full PDF/UA conformance needs a spec validator (veraPDF); this finds '
                        'the failures that make full validation pointless. Use for enterprise '
                        'document pipelines and PDFs linked from the audited site. Inputs over '
                        '30 MB return an error before scoring. '
                        'Returns JSON: {mode: "pdf", pages, tagged, lang, title, images, '
                        'alt_entries, form_fields, form_labels, findings, summary, limits}.'),
        'inputSchema': {'type': 'object', 'properties': {
            'path': {'type': 'string', 'description': 'local PDF file path (never fetched remotely — download it yourself first)'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'output language'},
        }, 'required': ['path']},
    },
    {
        'name': 'a11y_docx_screen',
        'description': ('DOCX accessibility screening — the other half of enterprise paperwork. '
                        'Zero-dep structural pass on a LOCAL .docx with namespace-aware XML: images with no alt text '
                        '(docPr without descr), fake headings (bold+big paragraphs with no Heading '
                        'style — invisible to navigation pane and TOC), document language, tables '
                        'without marked header row. Full review needs a human; this finds what '
                        'makes it pointless. Returns JSON: {mode: "docx", language, images, tables, '
                        'findings, summary, limits}.'),
        'inputSchema': {'type': 'object', 'properties': {
            'path': {'type': 'string', 'description': 'local .docx file path'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'output language'},
        }, 'required': ['path']},
    },
    {
        'name': 'a11y_reduced_motion',
        'description': ('Does the site HONOR prefers-reduced-motion? Loads the page normally, '
                        'counts looping CSS animations (>0.15s infinite), then reloads emulating '
                        'prefers-reduced-motion: reduce and counts again. If the number does not '
                        'drop, the site ignores the user\'s preference (2.2.2; 2.3.3 AAA). '
                        'Nobody else automates this — axe leaves it as manual review. Covers CSS '
                        'animations and video[autoplay]; JS/WebGL/scroll-parallax remain manual. '
                        'Returns JSON: {mode, normal, reduced, respects, score, findings, limits}.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'Page URL to test'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to test behind login — stays local'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'output language'},
            'timeout': {'type': 'number', 'description': 'page load timeout seconds (45 default)'},
        }, 'required': ['url']},
    },
    {
        'name': 'a11y_forced_colors',
        'description': ('Does content survive forced-colors: active (Windows High Contrast)? '
                        'Loads the page normally, flags SVGs with hardcoded colored fills (they '
                        'fall back to inherited and icons can vanish), then emulates '
                        'forced-colors and compares. Review-grade heuristic — the definitive '
                        'check is visual on Windows HCM; this prepares it. Heuristic rev '
                        '1: SVG fills only, images queued for the next rev. '
                        'Returns JSON: {mode, normal, forced, score, findings, limits}.'),
        'inputSchema': {'type': 'object', 'properties': {
            'url': {'type': 'string', 'description': 'Page URL to test'},
            'auth_state': {'type': 'string', 'description': 'Path to a Playwright storage_state JSON (exported session) to test behind login — stays local'},
            'browser': {'type': 'string', 'enum': ['auto', 'chromium', 'firefox', 'webkit', 'chrome', 'msedge'], 'description': 'Browser engine (auto = detect the first available)'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'output language'},
            'timeout': {'type': 'number', 'description': 'page load timeout seconds (45 default)'},
        }, 'required': ['url']},
    },
    {
        'name': 'a11y_wcag3_preview',
        'description': ('WCAG 3 demo — the view layer nobody ships: takes an audit report '
                        'and re-groups its WCAG 2.2 findings under the outcomes of the WCAG 3 '
                        'Working Draft (10 September 2026). Informative only: WCAG 3 is not a '
                        'completed standard, the W3C has published no official WCAG 2 to WCAG 3 '
                        'mapping (this one is curated and labeled as such), and NO score, tier '
                        'or conformance claim is produced — the draft\'s tier thresholds are '
                        'still TBD. Use it to show teams where today\'s 2.2 findings will land '
                        'tomorrow; keep auditing against WCAG 2.2. Criteria the draft has no '
                        'provision for (target size, multiple ways, change of context on input) '
                        'are listed apart in `no_equivalent`, never grouped under an unrelated '
                        'outcome.'),
        'inputSchema': {'type': 'object', 'properties': {
            'report': {'type': 'object', 'description': 'audit report object with a findings list (from a11y_audit_url, a11y_audit_dom, a11y_disprove, …)'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Output language (en default)'},
        }, 'required': ['report']},
    },
    {
        'name': 'a11y_route',
        'description': ('The router — start here when unsure which tool solves a task: '
                        'state the goal in plain language ("gate my PR", "fix the contrast '
                        'of my hero", "generate the legal statement") and get the ordered '
                        'tool sequence with the why of each step. Deterministic keyword '
                        'index over the toolkit map, not an LLM guessing; when nothing '
                        'matches, the honest fallback route says where everyone begins. '
                        'Makes 33 specialized tools an O(1) choice — ask once instead of '
                        'scanning descriptions. Optional sequential-diagnosis mode: pass '
                        'url or html and the router takes the page\'s cheap vitals (static '
                        'pass) and orders the next exams by expected yield — the evidence '
                        'decides (forms → form error testing, menus → keyboard, video → '
                        'caption content), severity only breaks ties; the ordered plan '
                        'never replaces the full catalog.'),
        'inputSchema': {'type': 'object', 'properties': {
            'goal': {'type': 'string', 'description': 'the task in plain language (es or en)'},
            'url': {'type': 'string', 'description': 'optional diagnosis mode: page URL — its cheap signals (static pass) order the next exams by expected yield'},
            'html': {'type': 'string', 'description': 'optional diagnosis mode: inline HTML instead of a URL'},
            'lang': {'type': 'string', 'enum': ['es', 'en'], 'description': 'Output language (en default)'},
        }},
    },
    {
        'name': 'a11y_oracle',
        'description': ('Semi-automatic oracle: the engine asks, someone answers with '
                        'evidence. Takes an audit report with `questions` (the three '
                        'approved ACT rules no automatic engine can decide because they '
                        'require judging the content: qt1vmo image name is descriptive, '
                        'c4a8a4 page title is descriptive, 0va7u6 images contain no '
                        'text) plus `answers` [{question_id, answer yes|no, observation}] '
                        'and returns the sealed a11y-oracle/1 record. A result is passed '
                        'or failed ONLY when the answer cites a question_id of the report '
                        'and brings an observation of its own (a repeat of the accessible '
                        'name does not count); anything else is cantTell. An answer '
                        'carrying an `expected` key is rejected (it would come from the '
                        'official test-case file). The record is evidence under a seal: it '
                        'never decides alone, never signs conformance and never enters the '
                        'score. Verify it with a11yoracle.verify_record (Python). '
                        'ACT import matches the current URL, HTML hash and rule questions. '
                        'An omitted image question keeps the case inconclusive unless a '
                        'reviewed image already fails.'),
        'inputSchema': {'type': 'object', 'properties': {
            'report': {'type': 'object', 'description': 'audit report object carrying a questions list (from a11y_audit_url on HTML: the static pass asks, the rendered pass does not)'},
            'answers': {'type': 'array', 'items': {'type': 'object'}, 'description': 'one entry per question: {question_id (from the report), answer: yes|no, observation: what you saw that justifies it}; an answer carrying an expected key is rejected'},
            'answered_by': {'type': 'string', 'description': 'who looked at the content and answered: human (default), agent (an agent with vision must say so) or a name'},
            'lang': {'type': 'string', 'enum': ['en', 'es'], 'description': 'output language'},
        }, 'required': ['report']},
    },
]

_PROMPTS = [
    {
        'name': 'audit-page',
        'description': 'Full accessibility audit workflow for a URL: automated tools + what to verify manually (keyboard, screen reader, zoom).',
        'arguments': [
            {'name': 'url', 'description': 'page to audit', 'required': True},
            {'name': 'language', 'description': 'es or en (default: match the user)', 'required': False},
        ],
    },
    {
        'name': 'fix-contrast',
        'description': 'Guided contrast fix: verify the pair (or the text-over-image region), get the nearest passing color, apply it to the code.',
        'arguments': [
            {'name': 'fg', 'description': 'foreground/text color', 'required': True},
            {'name': 'bg', 'description': 'background color', 'required': True},
            {'name': 'context', 'description': 'file(s) or component where the colors live', 'required': False},
        ],
    },
    {
        'name': 'pre-deploy-check',
        'description': 'Pre-deploy regression check: express audit of the URL plus snapshot diff against a baseline snapshot.',
        'arguments': [
            {'name': 'url', 'description': 'staging URL to check', 'required': True},
            {'name': 'baseline', 'description': 'path or URL of the before snapshot', 'required': False},
        ],
    },
    {
        'name': 'declaration-eaa',
        'description': 'Generate a European Accessibility Act / RD 1112/2018 accessibility statement, collecting any missing legal fields from the user.',
        'arguments': [
            {'name': 'entity', 'description': 'organization name', 'required': True},
            {'name': 'url', 'description': 'website URL', 'required': True},
            {'name': 'status', 'description': 'plena | parcial | no_conforme', 'required': False},
        ],
    },
    {
        'name': 'blindfold-task',
        'description': ('Blindfold usability test — the agent attempts a real task perceiving '
                        'ONLY the accessibility tree and acting only by accessible name and '
                        'keyboard, logging friction per step; closes with a11y_journey_verdict. '
                        'The capability no other accessibility tool has: task-based non-visual '
                        'testing where the agent IS the screen-reader user.'),
        'arguments': [
            {'name': 'url', 'description': 'page where the task lives', 'required': True},
            {'name': 'goal', 'description': 'the task in user terms ("sign up for the newsletter")', 'required': True},
            {'name': 'kind', 'description': 'sign-up | checkout | password-reset | search | onboarding | settings | data-export | custom', 'required': False},
            {'name': 'language', 'description': 'es or en', 'required': False},
        ],
    },
]


def _prompt(name, args):
    L = (args.get('language') or 'en').lower()
    if L not in ('es', 'en'):
        L = 'en'
    t = {
        'audit-page': {
            'en': f"Run a full accessibility audit of {args.get('url','the URL')} and report in the user's language:\n"
                  "1. Call a11y_audit_url (static express pass). If Playwright is available, also call a11y_audit_dom for real computed contrast, 2.5.8 target size and focus indicator.\n"
                  "2. Group findings by severity; for each, cite the WCAG criterion, the evidence, and the remediation the tool returned.\n"
                  "3. State clearly what automation CANNOT check, and verify what you can: keyboard operability (Tab/Shift+Tab/Enter/Esc, focus visible), heading landmarks, form flow, 200% zoom reflow.\n"
                  "4. End with a prioritized fix list (high/medium/low) and the honest scope note: automation ≈ 1/3 of WCAG; recommend screen-reader testing for the rest.",
            'es': f"Ejecuta una auditoría de accesibilidad completa de {args.get('url','la URL')} e informa en el idioma de la persona usuaria:\n"
                  "1. Llama a a11y_audit_url (pase estático exprés). Si hay Playwright, llama también a a11y_audit_dom para contraste real computado, tamaño de objetivo 2.5.8 e indicador de foco.\n"
                  "2. Agrupa por severidad; para cada hallazgo cita el criterio WCAG, la evidencia y la remediación devuelta por la herramienta.\n"
                  "3. Deja claro lo que la automatización NO puede revisar y verifica lo que puedas: operabilidad por teclado (Tab/Shift+Tab/Enter/Esc, foco visible), landmarks, flujo de formularios, reflujo al 200%.\n"
                  "4. Cierra con una lista priorizada de arreglo (alta/media/baja) y la nota honesta: automatización ≈ 1/3 de WCAG; recomienda prueba con lector de pantalla para el resto.",
        },
        'fix-contrast': {
            'en': f"Fix the contrast of {args.get('fg','fg')} on {args.get('bg','bg')}"
                  + (f" in {args.get('context','')}" if args.get('context') else '') + ":\n"
                  "1. Call a11y_contrast_pair to get the exact ratio and per-criterion verdicts.\n"
                  "2. If AA fails, take sugerencia_aa (or call a11y_suggest_color with the needed level: 4.5 normal text, 3.0 large text, 3.0 UI components).\n"
                  "3. Locate the color in the code" + (f" ({args.get('context','')})" if args.get('context') else '')
                  + ", replace it with the suggested value, and re-verify with a11y_contrast_pair.\n"
                  "4. If the text sits over an image or gradient, use a11y_contrast_image with a screenshot region instead — pixel sampling is the only honest check there.",
            'es': f"Corrige el contraste de {args.get('fg','fg')} sobre {args.get('bg','bg')}"
                  + (f" en {args.get('context','')}" if args.get('context') else '') + ":\n"
                  "1. Llama a a11y_contrast_pair para el ratio exacto y los veredictos por criterio.\n"
                  "2. Si no pasa AA, toma sugerencia_aa (o llama a a11y_suggest_color con el nivel necesario: 4.5 texto normal, 3.0 texto grande, 3.0 componentes UI).\n"
                  "3. Localiza el color en el código" + (f" ({args.get('context','')})" if args.get('context') else '')
                  + ", sustitúyelo por el valor sugerido y reverifica con a11y_contrast_pair.\n"
                  "4. Si el texto va sobre imagen o degradado, usa a11y_contrast_image con la región de una captura — el muestreo píxel a píxel es la única verificación honesta ahí.",
        },
        'pre-deploy-check': {
            'en': f"Pre-deploy accessibility regression check for {args.get('url','the URL')}:\n"
                  "1. Call a11y_audit_url on the staging URL (and a11y_audit_dom if Playwright is available).\n"
                  + (f"2. Compare against baseline {args.get('baseline','')} with a11y_diff (if the baseline is a URL, snapshot it first with a11y_snapshot).\n"
                     if args.get('baseline') else
                     "2. If a baseline snapshot exists, diff it with a11y_diff; if not, create one with a11y_snapshot for the next deploy.\n")
                  + "3. Report: new findings (blockers), resolved findings (good news), interactive elements added/removed/renamed, focus-order changes.\n"
                  "4. Verdict: GO (no new high findings and no focus regressions) / NO-GO (otherwise) with the evidence.",
            'es': f"Comprobación de regresión de accesibilidad antes de desplegar {args.get('url','la URL')}:\n"
                  "1. Llama a a11y_audit_url sobre la URL de staging (y a11y_audit_dom si hay Playwright).\n"
                  + (f"2. Compara con la referencia {args.get('baseline','')} mediante a11y_diff (si la referencia es una URL, captúrala antes con a11y_snapshot).\n"
                     if args.get('baseline') else
                     "2. Si existe un snapshot de referencia, compara con a11y_diff; si no, créalo con a11y_snapshot para el próximo despliegue.\n")
                  + "3. Informa: hallazgos nuevos (bloqueantes), hallazgos resueltos (buenas noticias), interactivos añadidos/eliminados/renombrados, cambios de orden de foco.\n"
                  "4. Veredicto: GO (sin hallazgos altos nuevos ni regresiones de foco) / NO-GO (en caso contrario) con la evidencia.",
        },
        'declaration-eaa': {
            'en': f"Generate an accessibility statement for {args.get('entity','the entity')} ({args.get('url','URL')}):\n"
                  "1. Establish the compliance state with a11y_audit_url (parcial is the honest default when findings exist).\n"
                  f"2. Current estado argument: {args.get('status','(missing)')}. If missing, infer from the audit and confirm with the user.\n"
                  "3. Collect what is missing: feedback contact, claim procedure (reclamación), evaluation method and dates. Ask the user only for what you cannot infer.\n"
                  "4. List inaccessible_content from the audit findings with reasons and alternatives.\n"
                  "5. Call a11y_generate_declaration (marco='eaa' for private sector / EAA; 'rd1112' for Spanish public sector), lang matching the site, and save with output_path.\n"
                  "6. Remind: the statement must be linked from every page (typically the footer) and reviewed after significant changes.",
            'es': f"Genera la declaración de accesibilidad de {args.get('entity','la entidad')} ({args.get('url','URL')}):\n"
                  "1. Establece el estado de conformidad con a11y_audit_url (parcial es lo honesto por defecto si hay hallazgos).\n"
                  f"2. Argumento estado actual: {args.get('status','(falta)')}. Si falta, infiérelo de la auditoría y confírmalo con la persona usuaria.\n"
                  "3. Recoge lo que falte: contacto de feedback, procedimiento de reclamación, método y fechas de evaluación. Pregunta solo lo que no puedas inferir.\n"
                  "4. Enumera inaccessible_content a partir de los hallazgos, con razón y alternativa.\n"
                  "5. Llama a a11y_generate_declaration (marco='eaa' para sector privado / EAA; 'rd1112' para sector público español), lang del sitio, y guarda con output_path.\n"
                  "6. Recuerda: la declaración debe enlazarse desde todas las páginas (típico en el pie) y revisarse tras cambios significativos.",
        },
        'blindfold-task': {
            'en': f"BLINDFOLD TEST of the task “{args.get('goal','the task')}” on {args.get('url','the URL')}:\n"
                  "1. PERCEIVE through the accessibility tree only: your browser's accessibility snapshot (browser_snapshot) at EVERY step — it preserves session state (filled forms, open dialogs); optionally a11y_sr_transcript ONCE at journey start for the linearized “what a screen reader says” prose. Reading HTML, screenshots or CSS is FORBIDDEN: what is not in the tree does not exist for you.\n"
                  "2. ACT only by accessible name and keyboard: click by role+name, Tab/Enter/Escape. Never coordinates or CSS selectors.\n"
                  "3. NAVIGATE LIKE A SCREEN-READER USER, not like a Tab machine: real users move by HEADINGS and LANDMARKS first, Tab second. From each snapshot, list the headings and landmarks explicitly and jump by them; if the headings are missing, mis-leveled or the page has no main landmark, that is friction (journey_heading_nav_broken 2.4.6, journey_landmark_missing 2.4.1) — navigation itself is under test. AFTER EVERY ACTION: re-perceive and log friction with a journey_* pattern (unnamed control 4.1.2, focus lost 2.4.3, silent error 3.3.1, unannounced status 4.1.3, no instructions 3.3.2, unreachable 2.1.1, dialog trap 2.1.2, generic link 2.4.4, hidden from tree 1.3.1, unextendable timeout 2.2.1, headings broken 2.4.6, no landmarks 2.4.1, keyboard-swallowing widget 4.1.2, duplicate accessible names 4.1.2, stale tree after action 4.1.3) or criterion+issue if rarer. Describe STRUCTURE; never quote page content.\n"
                  "4. NO CHEATING: if you only completed the task through a path a real screen reader would not offer, mark workaround_used. If after three reasonable attempts you cannot advance, log gave_up (a paid outcome, not an agent failure).\n"
                  "5. CLOSE with a11y_journey_verdict (task, steps, outcome). Report verdict + score + friction with criterion and remediation, grouped by severity, plus the score_note: usability evidence, never conformance.",
            'es': f"PRUEBA A CIEGAS de la tarea «{args.get('goal','la tarea')}» en {args.get('url','la URL')}:\n"
                  "1. PERCIBE solo por el árbol de accesibilidad: el snapshot de accesibilidad de TU navegador (browser_snapshot) en CADA paso — conserva el estado de la sesión (formularios rellenos, diálogos abiertos); opcionalmente a11y_sr_transcript UNA vez al inicio para la prosa linealizada de lo que diría un lector. PROHIBIDO leer el HTML, capturas o CSS: si no está en el árbol, para ti no existe.\n"
                  "2. ACTÚA solo por nombre accesible y teclado: clic por rol+nombre, Tab/Enter/Escape. Nunca coordenadas ni selectores CSS.\n"
                  "3. NAVEGA COMO UNA PERSONA USUARIA DE LECTOR DE PANTALLA, no como una máquina de Tab: los usuarios reales se mueven primero por ENCABEZADOS y LANDMARKS, y Tab es el plan B. En cada snapshot, lista explícitamente los encabezados y landmarks y salta por ellos; si los encabezados faltan, rompen la jerarquía o no hay main, eso ES fricción (journey_heading_nav_broken 2.4.6, journey_landmark_missing 2.4.1) — la navegación misma está bajo prueba. TRAS CADA ACCIÓN: vuelve a percibir y registra la fricción con un patrón journey_* (control sin nombre 4.1.2, foco perdido 2.4.3, error silencioso 3.3.1, estado sin anunciar 4.1.3, sin instrucciones 3.3.2, no alcanzable 2.1.1, diálogo-trampa 2.1.2, enlace genérico 2.4.4, oculto al árbol 1.3.1, tiempo sin prórroga 2.2.1, encabezados rotos 2.4.6, sin landmarks 2.4.1, widget que se traga teclas 4.1.2, nombres duplicados 4.1.2, árbol obsoleto 4.1.3) o criterio+issue si es más raro. Describe ESTRUCTURA; nunca cites contenido de la página.\n"
                  "4. SIN ATAJOS: si solo completaste la tarea por una vía que un lector real no ofrecería, marca workaround_used. Si tras 3 intentos razonables no avanzas, registra gave_up (resultado pagado, no fallo del agente).\n"
                  "5. CIERRA con a11y_journey_verdict (task, steps, outcome). Comunica veredicto + score + fricción con criterio y remediation, agrupado por severidad, y el score_note: evidencia de usabilidad, nunca conformidad.",
        },
    }
    txt = t[name][L]
    return {'description': next(p['description'] for p in _PROMPTS if p['name'] == name),
            'messages': [{'role': 'user', 'content': {'type': 'text', 'text': txt}}]}


# ── Parameter documentation (100% coverage, pinned by test_solido) ──────────
# TDQS/Glama's top penalty was undocumented params; this table is the single
# source, injected at import time so the literals above stay readable.
_PARAM_DOCS = {
 ('a11y_audit_url', 'url'): 'Page URL to fetch and audit (http/https only; local HTML goes in the html argument)',
 ('a11y_audit_url', 'html'): 'Raw HTML string to audit directly (overrides url — use for pages you already fetched or local files)',
 ('a11y_audit_url', 'pages'): 'Light same-domain crawl: audit up to N pages discovered by links, aggregated by mean/worst score and recurring signals (1 = single page)',
 ('a11y_audit_url', 'timeout'): 'Fetch timeout in seconds per page (default 30)',
 ('a11y_audit_dom', 'url'): 'Page URL to load in Chromium (http/https or file:// for local fixtures)',
 ('a11y_audit_dom', 'timeout'): 'Page load timeout in seconds (default 45)',
 ('a11y_audit_url', 'lang'): 'Output language for findings and remediation (default en)',
 ('a11y_audit_dom', 'lang'): 'Output language for findings and remediation (default en)',
 ('a11y_reflow', 'url'): 'Page URL to test at 320px (http/https or file://)',
 ('a11y_forms', 'url'): 'Page URL containing the form(s) to fill and submit with invalid data',
 ('a11y_hover', 'url'): 'Page URL to test tooltip dismissibility on',
 ('a11y_hover', 'timeout'): 'Page load timeout in seconds (default 45)',
 ('a11y_hover', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_sr_transcript', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_audit_dom', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_reflow', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_keyboard', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_scroll', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_forms', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_sr_transcript', 'url'): 'Page URL to get the screen reader announcement transcript',
 ('a11y_sr_transcript', 'timeout'): 'Page load timeout in seconds (default 45)',
 ('a11y_journey_verdict', 'task'): 'Task the agent attempted blindfolded: {"goal": …, "kind": sign-up|checkout|password-reset|search|onboarding|settings|data-export|custom}',
 ('a11y_journey_verdict', 'steps'): 'Journey steps in order; each friction item is a journey_* pattern key or a raw {criterion, severity, issue}',
 ('a11y_journey_verdict', 'outcome'): 'How the journey ended: completed / gave_up / workaround_used + notes',
 ('a11y_journey_verdict', 'url'): 'Where the journey ran',
 ('a11y_journey_verdict', 'lang'): 'Output language (en|es)',
 ('a11y_journey_verdict', 'output_path'): 'File to write the full verdict JSON (optional)',
 ('a11y_vtt_check', 'url'): 'URL of the .vtt caption file to download and judge',
 ('a11y_vtt_check', 'duration'): 'Media duration in seconds — enables coverage (1.2.2 completeness)',
 ('a11y_audit_pdf', 'path'): 'Local PDF file path to screen (structural pass)',
 ('a11y_docx_screen', 'path'): 'Local .docx file path to screen (structural pass)',
 ('a11y_docx_screen', 'lang'): 'Output language (en|es)',
 ('a11y_reduced_motion', 'url'): 'Page URL to test with and without prefers-reduced-motion',
 ('a11y_reduced_motion', 'auth_state'): 'Playwright storage_state JSON path (behind-login testing)',
 ('a11y_reduced_motion', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_reduced_motion', 'lang'): 'Output language (en|es)',
 ('a11y_reduced_motion', 'timeout'): 'Page load timeout seconds (45 default)',
 ('a11y_forced_colors', 'url'): 'Page URL to test under forced-colors emulation',
 ('a11y_forced_colors', 'auth_state'): 'Playwright storage_state JSON path (behind-login testing)',
 ('a11y_forced_colors', 'browser'): 'Browser engine (auto = detect the first available)',
 ('a11y_forced_colors', 'lang'): 'Output language (en|es)',
 ('a11y_forced_colors', 'timeout'): 'Page load timeout seconds (45 default)',
 ('a11y_disprove', 'url'): 'URL to re-verify findings against',
 ('a11y_disprove', 'report'): 'Existing audit report to verify (optional; audits first if absent)',
 ('a11y_disprove', 'auth_state'): 'Local Playwright session file for the original authenticated capture',
 ('a11y_disprove', 'timeout'): 'Fetch timeout seconds (default 30)',
 ('a11y_ledger', 'action'): 'record (add audit), gaps (what is missing), or summary (overview)',
 ('a11y_ledger', 'url'): 'URL being audited (for record/gaps)',
 ('a11y_ledger', 'report'): 'Audit report object (for record action)',
 ('a11y_ledger', 'ledger_path'): 'Path to the ledger JSON file (default: a11y-ledger.json)',


 ('a11y_autofix', 'form_errors'): 'Inject the accessible error layer into forms without their own handling (default true)',
 ('a11y_forms', 'timeout'): 'Page load timeout in seconds (default 45)',
 ('a11y_html_validate', 'url'): 'Page URL to validate via the W3C Nu service',
 ('a11y_html_validate', 'html'): 'Raw HTML — its CONTENT is sent to validator.w3.org/nu',
 ('a11y_html_validate', 'base_url'): 'Self-hosted vnu instance base URL for sensitive content',


 ('a11y_reflow', 'timeout'): 'Page load timeout in seconds (default 45)',
 ('a11y_reflow', 'lang'): 'Output language (default en)',
 ('a11y_keyboard', 'url'): 'Page URL to Tab-walk (http/https or file://)',
 ('a11y_keyboard', 'lang'): 'Output language (default en)',
 ('a11y_keyboard', 'max_steps'): 'Maximum real Tab presses before giving up (default 60)',
 ('a11y_scroll', 'url'): 'Feed URL to audit (best on feeds you own or can authenticate into)',
 ('a11y_scroll', 'lang'): 'Output language (default en)',
 ('a11y_scroll', 'max_batches'): 'Scroll batches to load and evaluate (default 5)',
 ('a11y_contrast_pair', 'fg'): 'Foreground/text color: #hex, rgb(), hsl() or a CSS color name; alpha composites over bg',
 ('a11y_contrast_pair', 'bg'): 'Background color: same formats; alpha composites over white',
 ('a11y_contrast_image', 'path'): 'Local path to the screenshot/image the text sits on (PNG/JPG/PPM)',
 ('a11y_contrast_image', 'text_color'): 'The text color as rendered over the image (must be opaque)',
 ('a11y_contrast_image', 'region'): 'Text bounding box as "x,y,width,height" in pixels (strongly recommended: defines what to sample)',
 ('a11y_contrast_image', 'sample'): 'Pixel step: 4 samples every 4px (auto-raised for huge regions)',
 ('a11y_contrast_image', 'lang'): 'Output language (default en)',
 ('a11y_suggest_color', 'fg'): 'The failing foreground color to fix',
 ('a11y_suggest_color', 'bg'): 'The background it must pass against',
 ('a11y_suggest_color', 'target'): 'Ratio to reach: 4.5 normal text, 3.0 large text/UI, 7.0 AAA (default 4.5)',
 ('a11y_generate_declaration', 'entity'): 'Legal entity name as it should appear in the statement (company, body…)',
 ('a11y_generate_declaration', 'url'): 'Website URL the statement covers',
 ('a11y_generate_declaration', 'status'): 'Compliance state: full | partial | not_conformant (partial is the honest default when findings exist)',
 ('a11y_generate_declaration', 'inaccessible_content'): 'Non-accessible content list: one string per item, ideally criterion + reason + alternative',
 ('a11y_generate_declaration', 'review_date'): 'ISO date of the next scheduled review',
 ('a11y_generate_declaration', 'feedback'): 'Contact channel for accessibility feedback (email or URL)',
 ('a11y_generate_declaration', 'framework'): 'Legal framework: rd1112 (Spanish public sector, art. 10) or eaa (European Accessibility Act / private sector)',
 ('a11y_generate_declaration', 'output_path'): 'Local path to save the statement HTML (omit to receive it inline)',
 ('a11y_generate_declaration', 'lang'): 'Statement language (default en; es uses the Spanish legal wording)',
 ('a11y_snapshot', 'url'): 'Page URL to snapshot (http/https or file://)',
 ('a11y_diff', 'a'): 'BEFORE snapshot: inline JSON (starts with {) or path to the snapshot file',
 ('a11y_diff', 'b'): 'AFTER snapshot: inline JSON or file path',
 ('a11y_diff_urls', 'url_a'): 'First URL (usually staging)',
 ('a11y_diff_urls', 'url_b'): 'Second URL (usually production)',
 ('a11y_autofix', 'html'): 'Raw HTML to apply the closed allowlist of deterministic fixes to',
 ('a11y_autofix', 'lang'): 'BCP-47 language to set on <html> ONLY if it is missing (e.g. "es")',
 ('a11y_autofix', 'title'): 'Page title to set ONLY if <title> is empty',
 ('a11y_badge', 'score'): '0-100 score from an audit result (int/float)',
 ('a11y_badge', 'date'): 'ISO date shown on the badge (today by default)',
 ('a11y_badge', 'lang'): 'Badge language (default en)',
 ('a11y_criterion', 'code'): 'WCAG criterion number, e.g. "1.4.3", "2.5.8" — or pass signal instead',
 ('a11y_criterion', 'signal'): 'Signal id from any finding (e.g. img_no_alt): resolves its criterion and published ACT rules with w3.org links',
 ('a11y_criterion', 'lang'): 'Explanation language (default en)',
 ('a11y_evidence', 'reports'): 'Audit report objects to bundle (any mode: static, rendered, reflow, keyboard, scroll)',
 ('a11y_evidence', 'build'): 'Build reference sealed into the sha: {"commit":…, "ci_url":…} or {"ref": "git:sha"} — the claim→artifact chain',
 ('a11y_evidence', 'snapshot'): 'Optional a11y_snapshot output to include as an artifact',
 ('a11y_evidence', 'reviewer'): 'Optional prefill for the signature block: {"name":…, "credential":…, "review_date":…}',
 ('a11y_aria_live_snippet', 'lang'): 'Monitor panel language (default en)',
 ('a11y_generate_vpat', 'product'): 'Product name as it must appear in the VPAT title and header',
 ('a11y_generate_vpat', 'pack'): 'a11y_evidence output (evidence pack); alternative to reports',
 ('a11y_generate_vpat', 'reports'): 'Audit report objects to bundle (when pack is not given, the pack is built here first)',
 ('a11y_generate_vpat', 'report_date'): 'VPAT report date ISO (default: today)',
 ('a11y_generate_vpat', 'product_description'): 'Product description paragraph',
 ('a11y_generate_vpat', 'contact'): 'Contact information for questions about this VPAT',
 ('a11y_generate_vpat', 'methods'): 'Evaluation methods used (default: honest automated-screening note)',
 ('a11y_generate_vpat', 'notes'): 'Additional notes to include',
 ('a11y_generate_vpat', 'overrides'): 'Criterion → conformance level set by a qualified human: {"1.1.1": "supports", "1.2.2": "not_applicable", …}',
 ('a11y_generate_vpat', 'scope'): 'a11y_scope output: human-confirmed exclusions become Not Applicable with their reason (proposals never)',
 ('a11y_scope', 'reports'): 'Audit report objects (any mode; the features block powers machine proposals)',
 ('a11y_scope', 'standard'): 'wcag22 (default) or en301549: clause refs + EN families (5, 6, 7, 8, 12, 13)',
 ('a11y_scope', 'target'): 'ICT target: web=9.x clauses (default), documents=10.x, software=11.x',
 ('a11y_scope', 'answers'): 'Human confirmations keyed by criterion code: {"1.2.4": {"status": "excluded", "reason": "no live media"}}',
 ('a11y_audit_url', 'standard'): 'Add the EN 301 549 V4.1.1 (2026) clause to every finding (EAA procurement, Canada ICT)',
 ('a11y_audit_url', 'target'): 'EN 301 549 target: web=9.x (default), documents=10.x, software=11.x',
 ('a11y_audit_dom', 'standard'): 'Add the EN 301 549 V4.1.1 (2026) clause to every finding',
 ('a11y_audit_dom', 'target'): 'EN 301 549 target: web=9.x (default), documents=10.x, software=11.x',
 ('a11y_evidence', 'scope'): 'a11y_scope output: human-confirmed exclusions become not-applicable rows (proposals never)',
 ('a11y_generate_vpat', 'reviewer'): '{"name":…, "credential":…, "review_date":…} to prefill the signature block',
 ('a11y_generate_vpat', 'output_path'): 'Local path to save the VPAT HTML (omit to receive it inline)',
 ('a11y_generate_vpat', 'lang'): 'Document language (default en)',
 ('a11y_generate_openacr', 'product'): 'Product name as it must appear in the OpenACR',
 ('a11y_generate_openacr', 'pack'): 'a11y_evidence output (evidence pack); alternative to reports',
 ('a11y_generate_openacr', 'reports'): 'Audit report objects to bundle (when pack is not given, the pack is built here first)',
 ('a11y_generate_openacr', 'product_version'): 'Product version',
 ('a11y_generate_openacr', 'report_date'): 'ACR report date ISO (default: today)',
 ('a11y_generate_openacr', 'product_description'): 'Product description paragraph',
 ('a11y_generate_openacr', 'author'): '{"name":…, "company":…, "email":…, "website":…} — the ACR author block',
 ('a11y_generate_openacr', 'contact'): 'Contact email (author.email fallback)',
 ('a11y_generate_openacr', 'methods'): 'Evaluation methods used (default: honest automated-screening note)',
 ('a11y_generate_openacr', 'notes'): 'Additional notes to include',
 ('a11y_generate_openacr', 'overrides'): 'Criterion → adherence level set by a qualified human: {"1.1.1": "supports", "1.2.2": "not_applicable", …} (hyphenated forms accepted)',
 ('a11y_generate_openacr', 'output_path'): 'Local path to save the OpenACR YAML (omit to receive it inline)',
 ('a11y_generate_openacr', 'lang'): 'Document language (default en)',
 ('a11y_contrast_dom', 'url'): 'Page URL where the element lives (http/https or file://)',
 ('a11y_contrast_dom', 'selector'): 'CSS selector of the text element to measure',
 ('a11y_contrast_dom', 'text_color'): 'Text color (default: computed from the element)',
 ('a11y_contrast_dom', 'sample'): 'Pixel step (default 4)',
 ('a11y_contrast_dom', 'lang'): 'Output language (default en)',
 ('a11y_contrast_dom', 'timeout'): 'Page load timeout in seconds (default 45)',
 ('a11y_contrast_dom', 'auth_state'): 'Path to a Playwright storage_state JSON to measure behind login — stays local',
 ('a11y_contrast_dom', 'browser'): 'Browser engine (auto = detect the first available)',
}

# Routing guidance: one "prefer sibling X" sentence per tool (TDQS dimension).
_ROUTING = {
 'a11y_audit_url': 'Prefer a11y_audit_dom when JS renders the content or contrast/2.5.8/focus matter; use pages for light multi-page sampling. Static CANNOT measure class/var() CSS contrast (1.4.3): the report\'s not_measured says so — a 100 is never \'contrast is fine\'.',
 'a11y_audit_dom': 'Use instead of a11y_audit_url on JS-heavy pages; needs local Playwright.',
 'a11y_reflow': 'Scope: 320px reflow only (1.4.10); for the full rendered pass use a11y_audit_dom.',
 'a11y_keyboard': 'Scope: keyboard traps (2.1.2) + rendered bypass landing; focus visibility is part of a11y_audit_dom.',
 'a11y_scroll': 'For paginated feeds only; general page audit is a11y_audit_url/dom.',
 'a11y_contrast_pair': 'For flat pairs; text over images needs a11y_contrast_image.',
 'a11y_contrast_image': 'Use instead of a11y_contrast_pair whenever the background is a photo/gradient.',
 'a11y_suggest_color': 'The fixer companion to a11y_contrast_pair failures.',
 'a11y_snapshot': 'Capture half of the watch loop; compare with a11y_diff (or a11y_diff_urls for two live URLs).',
 'a11y_diff': 'Compares two existing snapshots; a11y_diff_urls snapshots both for you.',
 'a11y_diff_urls': 'Convenience for staging-vs-production; manual control is snapshot + a11y_diff.',
 'a11y_autofix': 'Only the closed allowlist of provably safe fixes; judgment fixes come back as not_applied with remediation.',
 'a11y_badge': 'Scope: the honest SVG seal for audited sites; the machine-readable bundle is a11y_evidence.',
 'a11y_criterion': 'Knowledge lookup; does not fetch or audit anything — includes the official Understanding WCAG 2.2 link for the criterion.',
 'a11y_evidence': 'The tier-3 handoff object; feed it every audit report you have.',
 'a11y_scope': 'The applicability layer before conformance: run after the audits, confirm the machine proposals via answers, then feed the scope here — a11y_evidence/vpat/openacr turn confirmed exclusions into not-applicable with their reason.',
 'a11y_oracle': 'Run after a static audit that came back with questions; answer only what you actually looked at (the image, the page). The record is sealed evidence of who answered and what they saw: verify it with a11yoracle.verify_record, feed it to scripts/act_report.py --answers, and never read it as a score or a conformance claim.',
 'a11y_aria_live_snippet': 'Diagnostics aid to inject in a browser; not an audit by itself.',
 'a11y_generate_declaration': 'Legal statement generator; drive inaccessible_content from audit findings and a11y_evidence.',
 'a11y_generate_vpat': 'The US/ADA counterpart of a11y_generate_declaration; feed it the a11y_evidence pack — levels stay Not Evaluated until a qualified human sets them.',
 'a11y_generate_openacr': 'The machine-readable (GSA OpenACR YAML) sibling of a11y_generate_vpat — emit both from the same pack: humans read the VPAT, procurement systems parse the OpenACR.',
 'a11y_contrast_dom': 'Use instead of a11y_contrast_image when the text lives in a live page (captures and measures it automatically); for flat pairs use a11y_contrast_pair.',
}

for _t in TOOLS:
    _props = _t['inputSchema'].get('properties', {})
    for _p, _desc in _PARAM_DOCS.items():
        if _p[0] == _t['name'] and _p[1] in _props:
            _props[_p[1]].setdefault('description', _desc)
    if _t['name'] in _ROUTING and _ROUTING[_t['name']] not in _t['description']:
        _t['description'] += ' — ' + _ROUTING[_t['name']]

# Títulos UI + annotations (MCP spec 2025-11-25): los clientes pueden aprobar
# automáticamente las tools de solo lectura → menos fricción en cada uso.
_ANN = {
    'a11y_audit_url':        ('Express WCAG audit', True, True),
    'a11y_audit_dom':        ('Rendered WCAG audit', True, True),
    'a11y_reflow':           ('320px reflow check', True, True),
    'a11y_keyboard':         ('Keyboard-trap + skip-link landing detector', True, True),
    'a11y_html_validate':    ('W3C Nu validation', True, True),
    'a11y_forms':            ('Form error testing', True, True),
    'a11y_snapshot':         ('A11y snapshot + tab order', True, True),
    'a11y_locate':           ('Locate element by accessible name', True, True),
    'a11y_patches':          ('Sealed patch-set (sha-keyed)', True, False),
    'a11y_diff':             ('Snapshot regression diff', True, False),
    'a11y_diff_urls':        ('Staging vs production diff', True, True),
    'a11y_contrast_pair':    ('Contrast ratio + verdicts', True, False),
    'a11y_contrast_image':   ('Text-over-image contrast', True, False),
    'a11y_suggest_color':    ('Nearest passing color', True, False),
    'a11y_generate_declaration': ('Accessibility statement (EAA/RD 1112)', False, False),
    'a11y_autofix':          ('Deterministic safe auto-fixes', True, False),
    'a11y_aria_live_snippet': ('aria-live monitor snippet', True, False),
    'a11y_badge':            ('Honest SVG badge', True, False),
    'a11y_evidence':         ('Evidence pack (verifiable handoff)', True, False),
    'a11y_hover':            ('Hover dismissibility (1.4.13)', True, True),
    'a11y_sr_transcript':    ('Screen reader transcript', True, True),
    'a11y_disprove':         ('Disprover: re-verify findings', True, True),
    'a11y_ledger':           ('Coverage ledger (persistent)', True, False),
    'a11y_criterion':        ('WCAG criterion explained', True, False),
    'a11y_journey_verdict':  ('Blindfold journey verdict', True, False),
    'a11y_generate_vpat':    ('VPAT 2.5 report (WCAG edition)', False, False),
    'a11y_generate_openacr': ('OpenACR YAML report (GSA)', False, False),
    'a11y_contrast_dom':     ('Live-element contrast sampling', True, True),
    'a11y_vtt_check':        ('WebVTT caption quality', True, True),
    'a11y_audit_pdf':        ('PDF accessibility screening', True, False),
    'a11y_docx_screen':      ('DOCX accessibility screening', True, False),
    'a11y_reduced_motion':   ('prefers-reduced-motion honored?', True, True),
    'a11y_forced_colors':    ('forced-colors survival heuristic', True, True),
    'a11y_wcag3_preview':    ('WCAG 3 draft preview (no score)', True, False),
    'a11y_route':            ('Tool router (goal or page to steps)', True, True),
    'a11y_scope':            ('Applicability scope (semi-automatic)', True, False),
    'a11y_oracle':           ('Oracle record (engine asks, someone answers)', True, False),
    # (5ª pasada) el scroll declaraba readOnlyHint=true mientras clicaba por
    # subcadena; ahora pasivo por defecto y la prueba activa exige control
    # explícito — la anotación dice la verdad: PUEDE actuar cuando se le pide
    'a11y_scroll':           ('Infinite-scroll audit (passive by default; interactive=true clicks the exact control you name)', False, True),
}
# TDQS hygiene: annotations must match reality, and every description states
# its return shape and when (not) to use the tool. a11y_ledger.record mutates
# a persistent file and a11y_forms really submits forms — neither is
# read-only, and neither is idempotent.
_RO_OVERRIDE = {'a11y_ledger': False, 'a11y_forms': False}
_IDEM_OVERRIDE = {'a11y_ledger': False, 'a11y_forms': False}
_RETURNS = {
    'a11y_audit_url': 'Returns JSON: {mode, url|file, score 0-100, findings [{criterion, severity, signal, issue, remediation}], summary {high, medium, low}, limits, score_note, overlay_widgets? (detected third-party overlay scripts — data, not a WCAG finding)}.',
    'a11y_audit_dom': 'Returns JSON: {mode, url, score 0-100, findings [{criterion, severity, signal, issue, remediation}], summary, score_note} — same shape as the static audit.',
    'a11y_contrast_pair': 'Returns JSON: {text, background, ratio, verdicts [{criterion, level, threshold, passes}], aa_suggestion?}.',
    'a11y_contrast_image': 'Returns JSON: {worst_ratio, median_ratio, p95_ratio, area_passes_aa_normal_text_4_5, worst_zone, sampled_pixels}.',
    'a11y_suggest_color': 'Returns JSON: {color, ratio, action} — the nearest opaque color reaching the target.',
    'a11y_snapshot': 'Returns JSON: {url, ts, elements [{tag, role, name, ref…}], focus_order}.',
    'a11y_diff': 'Returns JSON: {ok, added, removed, renamed, focus_order_changed, first_differences} — ok:false means a regression to review.',
    'a11y_diff_urls': 'Returns the same diff shape as a11y_diff, for two live URLs.',
    'a11y_aria_live_snippet': 'Returns the injectable JavaScript as text (bookmarklet or page.evaluate).',
    'a11y_badge': 'Returns the honest SVG badge as text content (the agent writes the file).',
    'a11y_autofix': 'Returns JSON: {fixed_html, applied [{fix, …}], not_applied [{issue, remediation}]} as text content (the agent writes the file).',
    'a11y_reflow': 'Returns JSON: {url, viewport, horizontal_scroll, offenders [{selector, width}]}.',
    'a11y_keyboard': 'Returns JSON: {tab_stops, trap_detected, escape_releases, findings}.',
    'a11y_scroll': 'Returns JSON: {mode, url, score, findings [{criterion, severity, signal, issue, remediation}], summary} — same shape as the audits.',
    'a11y_forms': 'Returns JSON: per-field error judgments {field, submitted_value_class, error_identified, announced, suggestion_present} plus an overall 3.3.1/3.3.3 verdict.',
    'a11y_html_validate': 'Returns JSON: Nu validator messages mapped to WCAG criteria where they overlap.',
    'a11y_hover': 'Returns JSON: {candidates, dismissed_on_escape, findings}.',
    'a11y_sr_transcript': 'Returns JSON: {url, total, announcements [{time, politeness, role, text}] — the linearized reading order}.',
    'a11y_disprove': 'Returns the fresh audit JSON with score_original and disprover {executed, confirmed, rejected, previous_findings} when re-audited.',
    'a11y_ledger': 'record returns the stored entry; gaps returns criteria never checked; summary returns {entries, active_signals, resolved, mean_score}.',
    'a11y_criterion': 'Returns JSON: {criterion, level, understanding, toolkit_signals, requires, typical_failures, how_to_check} — signal mode adds {signal, act_rules [{id, name, status, url}]}; {error, …} for unknown codes.',
    'a11y_evidence': 'Returns the pack JSON (a11y-evidence-pack/3) as text content (the agent writes the file).',
    'a11y_journey_verdict': 'Returns JSON: {verdict pass|partial|fail|blocked, score 0-100, findings [{criterion, severity, signal, issue, remediation, step}], summary, rules} — writes a file only when output_path is given.',
    'a11y_generate_declaration': 'Returns {html, summary} — the accessible legal statement; writes a file only when output_path is given.',
    'a11y_generate_vpat': 'Returns {html, summary {level: count}, levels {code: level}, pack_sha256, draft} — the VPAT draft; writes a file only when output_path is given.',
    'a11y_generate_openacr': 'Returns {yaml, summary {level: count}, levels {code: level}, pack_sha256, format, draft} — the OpenACR YAML draft; writes a file only when output_path is given.',
    'a11y_contrast_dom': 'Returns JSON: {url, selector, text_color, worst_ratio, median_ratio, p95_ratio, area_passes_aa_normal_text_4_5, worst_zone?, sampled_pixels, interpretation}.',
    'a11y_wcag3_preview': 'Returns JSON: {mode, draft, disclaimer, mapping_note, no_equivalent_note, no_score, conformance_model, outcomes [{outcome, draft_url, findings, severity, signals, criteria_22}], no_equivalent [{criterion_22, criterion_name, findings, severity, signals}], counts, unmapped} — never a score.',
    'a11y_route': 'Returns JSON: {route, steps [{step, tool, why}], alternates, prompts, cli, note} — the ordered tool sequence for the goal. Diagnosis mode (url/html passed): {mode: diagnose, vitals {score, summary, signals}, symptoms [{symptom, evidence}], steps [...], guarantee} — evidence orders the exams, severity breaks ties.',
    'a11y_scope': 'Returns JSON: {format: a11y-scope/1, standard, target, criteria [{criterion, level, status, clause?, evidence?, reason?}], counters, en301549_families?, sha256} — statuses in-scope|proposed-excluded|excluded; only human-confirmed exclusions count downstream.',
    'a11y_oracle': 'Returns JSON: {format: a11y-oracle/1, mode: semiAuto, answered_by, subject, questions, questions_truncated? (omitted image questions), answers, results [{question_id, rule, criterion, signal, selector, result passed|failed|cantTell, reason, answer, observation, mode, answered_by, question}], summary {passed, failed, cantTell}, rejected_answers, unmatched_answers, note, sha256}.',
}
_USAGE = {
    'a11y_forms': 'Use on test/staging forms, or forms you own: invalid data is REALLY submitted. Do not run against production forms that trigger real emails, orders or leads.',
    'a11y_oracle': 'A result is passed or failed only for an answer that cites a question_id of the report and brings its own observation; an answer carrying an expected key is rejected, and an unanswered question stays cantTell. Say agent in answered_by when an agent with vision looked at the content: the W3C has not said whether it accepts such answers.',
    'a11y_ledger': 'record after every audit run; gaps before planning the next pass. The ledger file accumulates across runs — give each project its own ledger_path.',
    'a11y_keyboard': 'Run on pages with modals, dialogs or embedded apps; a plain content page has nothing to trap.',
    'a11y_reflow': 'Run once per template, not per page: fixed-width layouts are a property of the template.',
    'a11y_journey_verdict': 'Run only after a real blindfold attempt (the blindfold-task prompt): the verdict prices the walk, it does not replace it.',
    'a11y_evidence': 'Run after the audits you trust, and pass verified codes from the manual checklist — agent-verified never erases an automated-fail.',
    'a11y_generate_vpat': 'Run after the audits you trust; a qualified human must set the final levels (overrides) and sign before publishing — the machine fills Remarks, never the claim.',
    'a11y_generate_openacr': 'Run after the audits you trust; validate and render in the GSA OpenACR editor (gsa.github.io/openacr-editor) — a qualified human must set the final adherence levels before publishing.',
    'a11y_wcag3_preview': 'Run after any audit when the team asks "what about WCAG 3?"; re-baseline on each W3C draft publication (roughly March/September).',
    'a11y_scope': 'Run after the audits, before any conformance artifact: confirm the machine proposals via answers, then pass the scope to a11y_evidence — only human-confirmed exclusions become not-applicable, and each exclusion carries its reason.',
}
for _t in TOOLS:
    _title, _ro, _ow = _ANN[_t['name']]
    _title_ro = _RO_OVERRIDE.get(_t['name'], _ro)
    _title_same = _IDEM_OVERRIDE.get(_t['name'], True)
    _t['title'] = 'a11y-toolkit: ' + _title
    # destructiveHint honrado (semántica MCP): «no-read-only» NO equivale a
    # destructivo. Escribir el fichero que te piden es un efecto normal; lo
    # genuinamente irreversible es a11y_forms (ENVÍA datos reales a la web
    # auditada) — el resto son cómputo + guardado dirigido por el usuario
    _t['annotations'] = {'readOnlyHint': _title_ro,
                         'destructiveHint': _t['name'] in ('a11y_forms',),
                         'idempotentHint': _title_same, 'openWorldHint': _ow}
    if _t['name'] in _RETURNS:
        _t['description'] += ' ' + _RETURNS[_t['name']]
    if _t['name'] in _USAGE:
        _t['description'] += ' ' + _USAGE[_t['name']]



def _content(obj):
    r = {'content': [{'type': 'text', 'text': json.dumps(obj, ensure_ascii=False, indent=1)}]}
    if isinstance(obj, dict) and 'error' in obj:
        r['isError'] = True
    return r


def _enrich_standard(res, standard, target, lang):
    """Post-hoc EN 301 549 enrichment for report shapes that don't pass
    through audit_html (site crawl, rendered): adds the standard block and a
    clause ref to every finding. standard=None → res unchanged."""
    if standard != 'en301549' or not isinstance(res, dict) or 'error' in res:
        return res
    from . import a11yen301549 as _enstd
    pages = res.get('reports') if 'reports' in res else [res]
    tgt = target or _enstd.target_for_mode(res.get('mode', 'static'))
    res['standard'] = _enstd.standard_block(tgt, lang)
    for pg in pages:
        for h in pg.get('findings', []):
            cl = _enstd.clause_for(h.get('criterion', '').split(' ')[0], tgt)
            if cl:
                h['clause'] = cl
    return res


def invoke(name, args):
    args = {PARAM_ALIASES.get(k, k): v for k, v in (args or {}).items()}
    if name == 'a11y_contrast_pair':
        return _content(pair_fn(args['fg'], args['bg'], lang=args.get('lang', 'en')))
    if name == 'a11y_contrast_image':
        return _content(image_contrast(args['path'], args['text_color'],
                                     region=args.get('region'), sample=args.get('sample', 4), lang=args.get('lang', 'en')))
    if name == 'a11y_suggest_color':
        fg, bg = parse_color(args['fg']), parse_color(args['bg'])
        if not fg or not bg:
            return _content({'error': 'invalid color'})
        return _content(suggest(fg, bg, float(args.get('target', 4.5)), args.get('lang', 'en')) or {'result': None})
    if name == 'a11y_generate_declaration':
        res = statement_fn(
            args['entity'], args['url'], args['status'],
            inaccessible_content=args.get('inaccessible_content'),
            method=args.get('method'), evaluation_date=args.get('evaluation_date'),
            review_date=args.get('review_date'), feedback=args.get('feedback'),
            complaints=args.get('complaints'), framework=args.get('framework', 'rd1112'),
            alternative_format=args.get('alternative_format'),
            lang=args.get('lang', 'en'))
        if 'error' in res:
            return {'content': [{'type': 'text', 'text': res['error']}], 'isError': True}
        output = args.get('output_path')
        if output:
            with open(output, 'w', encoding='utf-8') as f:
                f.write(res['html'])
            return _content({'saved_to': output, 'summary': res['summary']})
        return {'content': [{'type': 'text', 'text': res['html']}]}
    if name == 'a11y_audit_url':
        try:
            if args.get('html'):
                return _content(audit_html_fn(args['html'], args.get('url') or '(html)',
                                            lang=args.get('lang', 'en'),
                                            standard=args.get('standard'),
                                            target=args.get('target')))
            if args.get('pages', 1) > 1:
                res = audit_site_fn(args['url'], max_pages=args['pages'],
                                    timeout=args.get('timeout', 30),
                                    lang=args.get('lang', 'en'))
                res = _enrich_standard(res, args.get('standard'),
                                       args.get('target'), args.get('lang', 'en'))
                return _content(res)
            return _content(audit_url_fn(args['url'], timeout=args.get('timeout', 30),
                                       lang=args.get('lang', 'en'),
                                       standard=args.get('standard'),
                                       target=args.get('target')))
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_audit_dom':
        try:
            res = audit_dom_url(args['url'], timeout=args.get('timeout', 45),
                                lang=args.get('lang', 'en'),
                                auth_state=args.get('auth_state'),
                                browser=args.get('browser', 'auto'),
                                color_scheme=args.get('color_scheme', 'light'))
            return _content(_enrich_standard(res, args.get('standard'),
                                             args.get('target'), args.get('lang', 'en')))
        except ImportError:
            return {'content': [{'type': 'text',
                                 'text': 'Playwright not installed: pip install playwright && playwright install chromium (or use a11y_audit_url for the zero-dependency static audit)'}],
                    'isError': True}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_snapshot':
        try:
            return _content(snapshot_fn(args['url'], auth_state=args.get('auth_state')))
        except ImportError:
            return {'content': [{'type': 'text',
                                 'text': 'Playwright not installed: pip install playwright && playwright install chromium'}],
                    'isError': True}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_locate':
        return _content(locate_fn(args['html'], args['query'],
                                  role=args.get('role'),
                                  multiple=bool(args.get('multiple', False)),
                                  lang=args.get('lang', 'en')))
    if name == 'a11y_patches':
        if args.get('action') == 'verify':
            return _content(patches_apply_fn(args['html'], args.get('patch_set'),
                                             lang=args.get('lang', 'en')))
        return _content(patches_build_fn(args['html'], lang=args.get('lang', 'en'),
                                         title=args.get('title')))
    if name == 'a11y_diff':
        def _load(v):
            if isinstance(v, dict):
                return v
            if not isinstance(v, str):
                raise ValueError('a and b must be snapshot objects, inline JSON strings, or file paths')
            v = v.strip()
            if v.startswith('{'):
                return json.loads(v)
            with open(v, encoding='utf-8') as f:
                return json.load(f)
        try:
            return _content(diff_fn(_load(args['a']), _load(args['b'])))
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_diff_urls':
        try:
            return _content(diff_fn(snapshot_fn(args['url_a'], auth_state=args.get('auth_state')),
                                  snapshot_fn(args['url_b'], auth_state=args.get('auth_state'))))
        except ImportError:
            return {'content': [{'type': 'text',
                                 'text': 'Playwright not installed: pip install playwright && playwright install chromium'}],
                    'isError': True}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_scroll':
        try:
            return _content(audit_scroll(args['url'], max_batches=args.get('max_batches', 5),
                                       lang=args.get('lang', 'en'),
                                       auth_state=args.get('auth_state'),
                                       browser=args.get('browser', 'auto'),
                                       interactive=bool(args.get('interactive', False)),
                                       load_more=args.get('load_more')))
        except ImportError:
            return {'content': [{'type': 'text',
                                 'text': 'Playwright not installed: pip install playwright && playwright install chromium'}],
                    'isError': True}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_keyboard':
        try:
            return _content(audit_keyboard(args['url'], max_steps=args.get('max_steps', 60),
                                         lang=args.get('lang', 'en'),
                                         auth_state=args.get('auth_state'),
                                         browser=args.get('browser', 'auto')))
        except ImportError:
            return {'content': [{'type': 'text',
                                 'text': 'Playwright not installed: pip install playwright && playwright install chromium'}],
                    'isError': True}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_forms':
        try:
            return _content(audit_forms(args['url'], timeout=args.get('timeout', 45), browser=args.get('browser', 'auto'),
                                      lang=args.get('lang', 'en'),
                                      auth_state=args.get('auth_state')))
        except ImportError:
            return {'content': [{'type': 'text',
                                 'text': 'Playwright not installed: pip install playwright && playwright install chromium'}],
                    'isError': True}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_evidence':
        try:
            return _content(build_pack_fn(args['reports'], snapshot=args.get('snapshot'),
                                        reviewer=args.get('reviewer'),
                                        verified=args.get('verified'),
                                        scope=args.get('scope'),
                                        build=args.get('build'),
                                        lang=args.get('lang', 'en')))
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_scope':
        try:
            return _content(scope_fn(args['reports'], standard=args.get('standard', 'wcag22'),
                                     target=args.get('target', 'web'),
                                     answers=args.get('answers'),
                                     targets=args.get('targets'),
                                     lang=args.get('lang', 'en')))
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_oracle':
        try:
            return _content(oracle_fn(args['report'], args.get('answers') or [],
                                      lang=args.get('lang', 'en'),
                                      answered_by=args.get('answered_by', 'human')))
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_autofix':
        return _content(autofix_fn(args['html'], lang=args.get('lang'),
                                 title=args.get('title'), url=args.get('url') or '(html)',
                                 form_errors=args.get('form_errors', True)))
    if name == 'a11y_reflow':
        try:
            return _content(audit_reflow(args['url'], timeout=args.get('timeout', 45),
                                       lang=args.get('lang', 'en'),
                                       auth_state=args.get('auth_state'),
                                       browser=args.get('browser', 'auto')))
        except ImportError:
            return {'content': [{'type': 'text',
                                 'text': 'Playwright not installed: pip install playwright && playwright install chromium'}],
                    'isError': True}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_html_validate':
        try:
            if args.get('html'):
                return _content(validate_html(args['html'], lang=args.get('lang', 'en'),
                                           base_url=args.get('base_url')))
            return _content(validate_url(args['url'], lang=args.get('lang', 'en'),
                                      base_url=args.get('base_url')))
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_hover':
        try:
            return _content(audit_hover(args['url'], timeout=args.get('timeout', 45), browser=args.get('browser', 'auto'),
                                       lang=args.get('lang', 'en'),
                                       auth_state=args.get('auth_state')))
        except ImportError:
            return {'content': [{'type': 'text', 'text': 'Playwright not installed'}], 'isError': True}
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_sr_transcript':
        try:
            return _content(sr_transcript(args['url'], timeout=args.get('timeout', 45),
                                        lang=args.get('lang', 'en'),
                                        auth_state=args.get('auth_state'),
                                        browser=args.get('browser', 'auto')))
        except ImportError:
            return {'content': [{'type': 'text', 'text': 'Playwright not installed'}], 'isError': True}
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_disprove':
        try:
            return _content(disprove_fn(args['url'], report=args.get('report'),
                                       timeout=args.get('timeout', 30),
                                       lang=args.get('lang', 'en'), auth_state=args.get('auth_state')))
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_ledger':
        try:
            path = args.get('ledger_path', 'a11y-ledger.json')
            action = args['action']
            if action == 'record':
                if not args.get('url') or not args.get('report'):
                    return _content({'error': 'record requires url + report'})
                from .a11yledger import record as _rec
                return _content(_rec(args['url'], args['report'], path=path, lang=args.get('lang', 'en')))
            if action == 'gaps':
                if not args.get('url'):
                    return _content({'error': 'gaps requires url'})
                from .a11yledger import gaps as _gaps
                return _content(_gaps(args['url'], path=path, lang=args.get('lang', 'en')))
            if action == 'summary':
                from .a11yledger import summary as _sum
                return _content(_sum(path=path, lang=args.get('lang', 'en')))
            # enum inválido: error de tool-result nombrando la action y las
            # válidas — no caer al 'unknown tool' del dispatcher
            return _content({'error': f'invalid action: {action}',
                             'valid_actions': ['record', 'gaps', 'summary']})
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_criterion':
        if not args.get('code') and not args.get('signal'):
            return _content({'error': 'give a criterion code or a finding signal'})
        return _content(criterion_fn(args.get('code'), lang=args.get('lang', 'en'),
                                     signal=args.get('signal')))
    if name == 'a11y_journey_verdict':
        if args.get('verify_record') is not None:
            return _content(journey_verify_fn(args['verify_record'],
                                              lang=args.get('lang', 'en')))
        # verify-only calls need just verify_record; the judge/seal path
        # (schema-optional since 5.26.1) still requires the walk itself
        _missing = [k for k in ('task', 'steps', 'outcome') if not args.get(k)]
        if _missing:
            return _content({'error': f'{", ".join(_missing)} required '
                                      '(only verify_record calls omit task/steps/outcome)'})
        if args.get('seal'):
            rec = journey_seal_fn(args['task'], args['steps'], args['outcome'],
                                  url=args.get('url', ''),
                                  lang=args.get('lang', 'en'))
            if args.get('output_path') and 'error' not in rec:
                with open(args['output_path'], 'w', encoding='utf-8') as f:
                    f.write(json.dumps(rec, ensure_ascii=False, indent=1) + '\n')
                return _content({'out': args['output_path'],
                                 'sha256': rec['sha256'],
                                 'verdict': rec['verdict']['verdict'],
                                 'score': rec['verdict']['score']})
            return _content(rec)
        res = journey_verdict_fn(args['task'], args['steps'], args['outcome'],
                                 url=args.get('url', ''), lang=args.get('lang', 'en'))
        if args.get('output_path') and 'error' not in res:
            with open(args['output_path'], 'w', encoding='utf-8') as f:
                f.write(json.dumps(res, ensure_ascii=False, indent=1) + '\n')
            return _content({'out': args['output_path'], 'verdict': res['verdict'],
                           'score': res['score'], 'high': res['summary']['high'],
                           'medium': res['summary']['medium'], 'low': res['summary']['low']})
        return _content(res)
    if name == 'a11y_vtt_check':
        try:
            return _content(vtt_check_fn(args['url'], duration=args.get('duration'),
                                       lang=args.get('lang', 'en')))
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_docx_screen':
        try:
            return _content(docx_screen_fn(args['path'], lang=args.get('lang', 'en')))
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_reduced_motion':
        try:
            return _content(reduced_motion_fn(args['url'], timeout=args.get('timeout', 45),
                                            lang=args.get('lang', 'en'),
                                            auth_state=args.get('auth_state'),
                                            browser=args.get('browser', 'auto')))
        except ImportError:
            return {'content': [{'type': 'text', 'text': 'Playwright not installed'}], 'isError': True}
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_forced_colors':
        try:
            return _content(forced_colors_fn(args['url'], timeout=args.get('timeout', 45),
                                           lang=args.get('lang', 'en'),
                                           auth_state=args.get('auth_state'),
                                           browser=args.get('browser', 'auto')))
        except ImportError:
            return {'content': [{'type': 'text', 'text': 'Playwright not installed'}], 'isError': True}
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_audit_pdf':
        try:
            return _content(pdf_screen_fn(args['path'], lang=args.get('lang', 'en')))
        except Exception as e:
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_generate_vpat':
        try:
            res = vpat_fn(pack=args.get('pack'), reports=args.get('reports'),
                          product=args['product'], report_date=args.get('report_date'),
                          description=args.get('product_description'),
                          contact=args.get('contact'), methods=args.get('methods'),
                          notes=args.get('notes'), overrides=args.get('overrides'),
                          reviewer=args.get('reviewer'), scope=args.get('scope'),
                          lang=args.get('lang', 'en'),
                          output_path=args.get('output_path'))
            if 'error' in res:
                return {'content': [{'type': 'text', 'text': res['error']}], 'isError': True}
            if args.get('output_path'):
                return _content({'saved_to': args['output_path'],
                               'summary': res['summary'],
                               'pack_sha256': res['pack_sha256'], 'draft': True})
            return {'content': [{'type': 'text', 'text': res['html']}]}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_generate_openacr':
        try:
            res = openacr_fn(pack=args.get('pack'), reports=args.get('reports'),
                             product=args['product'],
                             product_version=args.get('product_version'),
                             report_date=args.get('report_date'),
                             description=args.get('product_description'),
                             author=args.get('author'), contact=args.get('contact'),
                             methods=args.get('methods'), notes=args.get('notes'),
                             overrides=args.get('overrides'), scope=args.get('scope'),
                             lang=args.get('lang', 'en'),
                             output_path=args.get('output_path'))
            if 'error' in res:
                return {'content': [{'type': 'text', 'text': res['error']}], 'isError': True}
            if args.get('output_path'):
                return _content({'saved_to': args['output_path'],
                               'summary': res['summary'],
                               'pack_sha256': res['pack_sha256'], 'draft': True})
            return {'content': [{'type': 'text', 'text': res['yaml']}]}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_contrast_dom':
        try:
            return _content(contrast_dom_fn(args['url'], args['selector'],
                                          text_color=args.get('text_color'),
                                          sample=args.get('sample', 4),
                                          lang=args.get('lang', 'en'),
                                          timeout=args.get('timeout', 45),
                                          auth_state=args.get('auth_state'),
                                          browser=args.get('browser', 'auto')))
        except ImportError:
            return {'content': [{'type': 'text',
                                 'text': 'Playwright not installed: pip install playwright && playwright install chromium'}],
                    'isError': True}
        except Exception as e:  # noqa: BLE001
            return {'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}
    if name == 'a11y_route':
        return _content(route_fn(args.get('goal') or '', lang=args.get('lang', 'en'),
                                 url=args.get('url'), html=args.get('html')))
    if name == 'a11y_wcag3_preview':
        if not isinstance(args.get('report'), dict):
            return _content({'error': 'report must be an audit report object '
                                      '(from a11y_audit_url, a11y_audit_dom, …)'})
        return _content(wcag3_preview_fn(args['report'], lang=args.get('lang', 'en')))
    if name == 'a11y_badge':
        svg = badge_fn(args['score'], date=args.get('date'),
                       lang=args.get('lang', 'en'))
        return {'content': [{'type': 'text', 'text': svg}]}
    if name == 'a11y_aria_live_snippet':
        if ARIALIVE_JS is not None:
            js = ARIALIVE_JS
        else:
            with open(os.path.join(HERE, 'arialive.js'), encoding='utf-8') as f:
                js = f.read()
        if (args.get('lang') or 'en') != 'es':
            # the snippet's built-in labels are Spanish; the schema documents
            # en as the default, so only an explicit lang='es' keeps them
            js = "window.ALM_LANG='en';\n" + js
        return {'content': [{'type': 'text', 'text': js}]}
    raise ValueError(f'unknown tool: {name}')


def main():
    # stdio MCP is UTF-8 by spec, but the process locale decides the pipe
    # encoding (cp1252 on Windows): one CJK/emoji finding would raise
    # UnicodeEncodeError OUTSIDE any try and kill the server mid-protocol.
    # stdin decodes with errors='replace' so a hostile line can never crash
    # the read either; stdout must encode everything we emit.
    for _stream, _kw in ((sys.stdin, {'encoding': 'utf-8', 'errors': 'replace'}),
                         (sys.stdout, {'encoding': 'utf-8'})):
        if hasattr(_stream, 'reconfigure'):
            try:
                _stream.reconfigure(**_kw)
            except (ValueError, OSError, AttributeError):
                pass  # exotic/closed streams: keep their default encoding
    # versiones que este servidor soporta DE VERDAD (batching no está
    # implementado, así que las 2025-* se sirven sin esa característica y
    # el cliente lo sabe por las capabilities). La negociación es por
    # spec: si el cliente pide una soportada se responde ESA; si pide una
    # desconocida, se responde la última nuestra.
    _SUPPORTED = ('2024-11-05', '2025-06-18', '2025-11-25')
    _session = {'proto': '2024-11-05'}
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            # JSON-RPC 2.0: parse error con id null (nunca silencio)
            print(json.dumps({'jsonrpc': '2.0', 'id': None,
                              'error': {'code': -32700, 'message': 'Parse error'}}), flush=True)
            continue
        if not isinstance(msg, dict):
            print(json.dumps({'jsonrpc': '2.0', 'id': None,
                              'error': {'code': -32600, 'message': 'Invalid Request'}}), flush=True)
            continue
        method = msg.get('method', '')
        mid = msg.get('id')
        if mid is None:
            continue  # notificación: sin respuesta
        try:
            if method == 'initialize':
                _requested = (msg.get('params') or {}).get('protocolVersion', '')
                _session['proto'] = (_requested if _requested in _SUPPORTED
                                     else _SUPPORTED[-1])
                resp = {'jsonrpc': '2.0', 'id': mid, 'result': {
                    'protocolVersion': _session['proto'],
                    'capabilities': {'tools': {}, 'prompts': {}},
                    'serverInfo': {'name': 'a11y-toolkit', 'version': VERSION},
                    'instructions': INSTRUCTIONS,
                }}
            elif method == 'ping':
                resp = {'jsonrpc': '2.0', 'id': mid, 'result': {}}
            elif method == 'tools/list':
                resp = {'jsonrpc': '2.0', 'id': mid, 'result': {'tools': TOOLS}}
            elif method == 'tools/call':
                p = msg.get('params', {})
                _r = invoke(p.get('name'), p.get('arguments') or {})
                if _session['proto'] >= '2025-06-18':
                    # structuredContent (MCP 2025-06-18): el MISMO objeto que
                    # viaja como texto, también como JSON nativo — el cliente
                    # moderno no tiene que re-parsear; el texto sigue para los
                    # antiguos. Es la pieza que la comparativa externa echaba
                    # en falta (JSON-as-text en pleno 2026).
                    try:
                        _r['structuredContent'] = json.loads(
                            _r['content'][0]['text'])
                    except Exception:  # noqa: BLE001 — texto no-JSON: sin nativo
                        pass
                resp = {'jsonrpc': '2.0', 'id': mid, 'result': _r}
            elif method == 'prompts/list':
                resp = {'jsonrpc': '2.0', 'id': mid, 'result': {'prompts': _PROMPTS}}
            elif method in ('prompts/get', 'prompts/call'):  # get = spec method (2024-11-05); call kept as alias
                p = msg.get('params', {})
                resp = {'jsonrpc': '2.0', 'id': mid, 'result': _prompt(p.get('name'), p.get('arguments') or {})}
            else:
                resp = {'jsonrpc': '2.0', 'id': mid,
                        'error': {'code': -32601, 'message': f'unknown method: {method}'}}
        except Exception as e:  # noqa: BLE001
            resp = {'jsonrpc': '2.0', 'id': mid, 'result': {
                'content': [{'type': 'text', 'text': f'error: {e}'}], 'isError': True}}
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + '\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
