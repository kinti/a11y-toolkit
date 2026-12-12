#!/usr/bin/env python3
"""ACT Rules mapping + EARL export — interoperability with the W3C ecosystem.

- ACT_MAP: toolkit signal → published ACT rule(s) (act-rules.github.io), only
  where a rule directly corresponds. Partial by design and documented: signals
  without a published counterpart stay toolkit-specific (honest boundary,
  never invented rules).
- earl(informe): EARL 1.0 JSON-LD assertions (earl:failed / earl:cantTell) for
  findings whose signal has an ACT mapping. Automated findings only; the
  absence of findings is NEVER asserted as pass (the pack's not-flagged rule).

CLI:
  a11yact.py --url https://example.com -o earl.json     # audits first
  a11yact.py --from-audit audit.json -o earl.json       # from a report
  a11yact.py --list                                     # print the map
"""

import argparse
import json

from .a11yaudit import completed_report_pages, normalize_signal  # noqa: E402  (compat 5.10)
import sys
from datetime import datetime, timezone

# señal del toolkit → [(id ACT, nombre de la regla)] — curado, solo reglas
# publicadas en act-rules.github.io/rules/<id>/ que corresponden directamente.
# These rendered signals supplement two procedures exercised statically
# by the published implementation report. Keep EARL exports mode-specific.
RENDERED_SUPPLEMENTS = {
    'field_name_missing': [('e086e5', 'Form field has non-empty accessible name')],
    'orientation_rotation': [('b33eff', 'Orientation of the page is not restricted using CSS transforms')],
}

ACT_MAP = {
    **RENDERED_SUPPLEMENTS,
    'img_no_alt': [('23a2a8', 'Image has non-empty accessible name'),
                   ('7d6734', 'SVG element with explicit role has non-empty accessible name')],
    'object_no_name': [('8fc3b6', 'Object element rendering non-text content has non-empty accessible name')],
    'input_img_alt': [('59796f', 'Image button has non-empty accessible name')],
    'ctrl_name': [('97a4e1', 'Button has non-empty accessible name'),
                  ('c487ae', 'Link has non-empty accessible name'),
                  ('m6b1q3', 'Menuitem has non-empty accessible name'),
                  ('2t702h', 'Summary element has non-empty accessible name')],
    'field_label': [('e086e5', 'Form field has non-empty accessible name')],
    'text_spacing_important': [('24afc2', 'Important letter spacing in style attributes is wide enough'),
                               ('9e45ec', 'Important word spacing in style attributes is wide enough'),
                               ('78fd32', 'Important line height in style attributes is wide enough')],
    'headers_attr_bad': [('a25f45', 'Headers attribute specified on a cell refers to cells in the same table element')],
    'label_in_name': [('2ee8b8', 'Visible label is part of accessible name')],
    'empty_heading': [('ffd0e9', 'Heading has non-empty accessible name')],
    'iframe_title': [('cae760', 'Iframe element has non-empty accessible name')],
    'iframe_taborder_excluded': [('akn7bn', 'Iframe with interactive elements is not excluded from tab-order')],
    'focus_invisible': [('oj04fd', 'Element in sequential focus order has visible focus')],
    'aria_hidden_focusable': [('6cfa84', 'Element with aria-hidden has no content in sequential focus navigation')],
    'aria_value_invalid': [('6a7281', 'ARIA state or property has valid value')],
    'role_unknown': [('674b10', 'Role attribute has valid value')],
    'role_orphan': [('ff89c9', 'ARIA required context role')],
    'aria_owned_invalid': [('bc4a75', 'ARIA required owned elements')],
    'aria_global_prohibited': [('kb1m8s', 'ARIA global properties not used where prohibited')],
    'table_header_unassigned': [('d0f69e', 'Table header cell has assigned cells')],
    'aria_attr_unknown': [('5f99a7', 'ARIA attribute is defined in WAI-ARIA')],
    'role_required_attr': [('4e8ab6', 'Element with role attribute has required states and properties')],
    'aria_attr_not_permitted': [('5c01ea', 'ARIA state or property is permitted')],
    'decorative_exposed': [('46ca7f', 'Element marked as decorative is not exposed')],
    'presentational_children_focusable': [('307n5z', 'Element with presentational children has no focusable content')],
    'orientation_lock': [('b33eff', 'Orientation of the page is not restricted using CSS transforms')],
    'lang_missing': [('b5c3f8', 'HTML page has lang attribute')],
    'lang_invalid': [('bf051a', 'HTML page lang attribute has valid language tag')],
    'element_lang_invalid': [('de46e4', 'Element with lang attribute has valid language tag')],
    'title_missing': [('2779a5', 'HTML page has non-empty title')],
    # semiautomáticas: exigen juzgar el contenido. No son hallazgos: el motor
    # pregunta (informe['questions']) y una persona o un agente responde con
    # evidencia (a11yoracle); por eso su texto vive en <señal>_nota, sin _rem
    'alt_descriptive': [('qt1vmo', 'Image accessible name is descriptive')],
    'kbd_trap': [('a1b64e', 'Focusable element has no keyboard trap via standard navigation')],
    'heading_descriptive': [('b49b2e', 'Heading is descriptive')],
    'title_descriptive': [('c4a8a4', 'HTML page title is descriptive')],
    'image_no_text': [('0va7u6', 'HTML images contain no text')],
    'meta_refresh': [('bc659a', 'Meta element has no refresh delay'),
                     ('bisz58', 'Meta element has no refresh delay (no exception)')],
    'meta_refresh_long': [('bisz58', 'Meta element has no refresh delay (no exception)')],
    'zoom_max': [('b4f0c3', 'Meta viewport allows for zoom')],
    'zoom_no': [('b4f0c3', 'Meta viewport allows for zoom')],
    'no_bypass': [('3e12e1', 'Block of repeated content is collapsible')],
    'scroll_region_unfocusable': [('0ssw9k', 'Scrollable content can be reached with sequential focus navigation')],
    'dup_ids': [('3ea0c8', 'Id attribute value is unique')],
    'autocomplete_invalid': [('73f2c2', 'Autocomplete attribute has valid value')],
    'contrast_fail': [('afw4f7', 'Text has minimum contrast'), ('09o5cg', 'Text has enhanced contrast')],
    'contrast_image_fail': [('afw4f7', 'Text has minimum contrast'), ('09o5cg', 'Text has enhanced contrast')],
    'contrast_enhanced_fail': [('09o5cg', 'Text has enhanced contrast')],
    'text_clipped_zoom': [('59br37', 'Zoomed text node is not clipped with CSS overflow')],
}

# Reglas con estado "proposed" (no aún publicadas por el AG WG) en el canónico
# w3c/wcag-act-rules — verificado 29/11/2026 contra wcag-mapping.json (commit
# 1255390). Se citan con su estado, nunca como publicadas: la honestidad del
# toolkit incluye la del ecosistema que cita. Las propuestas viven bajo
# /proposed/; una retirada se cita como tal, nunca como propuesta vigente.
ACT_PROPOSED = {'a1b64e', 'b49b2e', '2ee8b8', '3e12e1', 'cae760', 'ffd0e9', '59br37', '5c01ea',
                'ff89c9', 'bc4a75', 'kb1m8s', 'd0f69e'}
ACT_RETIRED = {'3ea0c8'}

_ACT_URL = 'https://www.w3.org/WAI/standards-guidelines/act/rules/{rid}/'


def _state_and_url(rid):
    if rid in ACT_RETIRED:
        return 'retired', _ACT_URL.format(rid=rid) + 'proposed/'
    if rid in ACT_PROPOSED:
        return 'proposed', _ACT_URL.format(rid=rid) + 'proposed/'
    return 'published', _ACT_URL.format(rid=rid)


def act_rules_for(signal):
    """Señal → reglas ACT con id, título canónico, estado y URL oficial."""
    signal = normalize_signal(signal)
    return [{'id': rid, 'name': name, 'status': _state_and_url(rid)[0],
             'url': _state_and_url(rid)[1]}
            for rid, name in ACT_MAP.get(signal, [])]


# Notas de honestidad por señal (solapes aproximados declarados)
ACT_NOTES = {
    'field_label': 'Static label check. Missing visible instructions and a missing accessible name are distinct.',
    'field_name_missing': 'Rendered accessible names for native fields and ARIA widgets, including disabled fields.',
    'orientation_rotation': 'Measured net quarter-turn of html and body under orientation CSS. Essential use requires human review.',
    'role_orphan': 'Static checks cover a subset of roles. Rendered checks approximate accessibility parents including open shadow roots and aria-owns.',
    'aria_owned_invalid': 'Rendered child role checks cover lists, menus, tabs, trees and tables. Ambiguous ownership and busy containers are excluded.',
    'aria_global_prohibited': 'Checks naming properties on known name-prohibited roles and role descriptions on generic elements.',
    'table_header_unassigned': 'Rendered regular tables and grids only. Complex spans, virtual rows and group scopes can require manual inspection.',
    'ctrl_name': ('toolkit signal covers button/a/summary (only the first summary child of a details, '
                  '2t702h) plus elements with role button/link/menuitem; the ACT rules map by element role'),
    'dup_ids': 'ACT rule references WCAG 2.0/2.1 4.1.1 (removed in WCAG 2.2); kept as a parsing-quality signal',
    'contrast_fail': ('ACT rule assumes solid backgrounds; the toolkit measurement '
                      'composes effective backgrounds with alpha — approximate overlap'),
    'autocomplete_invalid': ('the ACT rule validates the attribute value; the toolkit '
                             'implements the WHATWG modifier grammar and flags invalid values'),
    'no_bypass': 'toolkit signal is a bypass-mechanism heuristic (skip link/main); the ACT rule verifies the technique',
    'aria_attr_not_permitted': ('narrower than ACT 5c01ea: only aria-sort and aria-orientation are checked, every '
                                'other state or property is left unchecked; elements whose implicit role depends '
                                'on the context (th, td, section, most input types) and an explicit '
                                'role="none"/"presentation" are never flagged'),
    'img_no_alt': 'svg elements with an explicit graphics-document/graphics-symbol role share the signal (7d6734); an svg without role is not flagged',
    'headers_attr_bad': ('stricter than ACT a25f45: every headers token must point to a th or a cell with a '
                         'columnheader/rowheader role in the same table, not to any cell'),
    'meta_refresh_long': ('delays over 20 hours are exempt under bc659a (2.2.1) and flagged low only '
                          'because bisz58 has no such exception (2.2.4 / 3.2.5, AAA)'),
    'text_clipped_zoom': ('stricter than ACT 59br37: only text lines PARTIALLY cut by an overflow '
                          'hidden/clip box are reported (a line entirely outside the box is hidden '
                          'content, e.g. an off-view carousel slide); the viewport (html/body overflow) '
                          'is not a clipping box, and a vertical cut is clean when it falls on a line '
                          'boundary (the rule only exempts boxes no taller than one line)'),
}

_EARL_CTX = {
    'earl': 'http://www.w3.org/ns/earl#',
    'dct': 'http://purl.org/dc/terms/',
    'url': 'dct:source',
    'title': 'dct:title',
    'date': 'dct:date',
}

_NOT_DEAD = {'rejected', 'not-rechecked'}


def act_ids(signal):
    """ACT rule ids para una señal (lista; vacía si no hay correspondencia publicada)."""
    return [rid for rid, _n in ACT_MAP.get(signal, [])]


def earl(report, url=None):
    """Informe de auditoría → EARL 1.0 JSON-LD (solo hallazgos con mapeo ACT)."""
    _, error = completed_report_pages(report)
    if error:
        return error
    assertions = []
    # site crawls anidan en reports[]: cada hallazgo pertenece a SU página —
    # aplanar sin más atribuía el fallo de /gallery a la PORTADA (revisión
    # externa, 3ª pasada). Se conserva el par (hallazgo, url de su página).
    pares = []
    if isinstance(report, dict):
        _hls = report.get('findings')
        # precedencia como a11yevidence: findings top-level NO VACÍOS son las
        # copias re-verificadas; una lista vacía es «sin hallazgos propios» y
        # los de las páginas anidadas siguen siendo del crawl
        if isinstance(_hls, list) and _hls:
            pares = [(h, url or report.get('url', '')) for h in _hls]
        elif isinstance(report.get('reports'), list):
            pares = [(h, (sub.get('url') or url or report.get('url', '')))
                     for sub in report['reports'] if isinstance(sub, dict)
                     for h in sub.get('findings', []) if isinstance(h, dict)]
    for h, _subj in pares:
        if not isinstance(h, dict):
            continue
        if h.get('status') in _NOT_DEAD or h.get('disprover_status') in _NOT_DEAD:
            continue
        rules = ACT_MAP.get(normalize_signal(h.get('signal', '')))
        if not rules:
            continue
        outcome = 'earl:failed' if h.get('severity') in ('high', 'medium') else 'earl:cantTell'
        for rid, name in rules:
            assertions.append({
                '@type': 'earl:Assertion',
                'earl:subject': {'@type': 'earl:TestSubject',
                                 'url': _subj},
                'earl:test': {'@type': 'earl:TestCase',
                              'url': _state_and_url(rid)[1],
                              'title': name},
                'earl:result': {'@type': 'earl:TestResult',
                                'outcome': outcome,
                                'date': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                                'description': (h.get('issue') or '')[:300]},
                'earl:mode': 'earl:automatic',
                'earl:assertedBy': {'@type': 'earl:Software', 'title': 'a11y-toolkit'},
            })
    return {
        '@context': _EARL_CTX,
        '@graph': assertions,
        'meta': {
            'tool': 'a11y-toolkit',
            'url': url or report.get('url', ''),
            'note': ('Only failed/cantTell findings are asserted; absence is never '
                     'asserted as pass. ACT coverage is partial by design — see ACT_MAP '
                     'and ACT_NOTES in a11yact.py.'),
            'coverage': {'mapped_signals': len(ACT_MAP),
                         'assertions': len(assertions)},
        },
    }


def main(argv):
    ap = argparse.ArgumentParser(description='ACT Rules mapping + EARL export')
    ap.add_argument('--url', help='URL to audit first (static pass)')
    ap.add_argument('--from-audit', help='existing audit report JSON')
    ap.add_argument('--list', action='store_true', help='print the signal → ACT rule map')
    ap.add_argument('-o', '--out', help='write EARL JSON here (default: stdout)')
    a = ap.parse_args(argv)
    if a.list:
        print(json.dumps({'act_map': ACT_MAP, 'act_notes': ACT_NOTES},
                         ensure_ascii=False, indent=1))
        return 0
    try:
        if a.from_audit:
            with open(a.from_audit, encoding='utf-8') as f:
                report = json.load(f)
        elif a.url:
            from .a11yaudit import audit_url
            report = audit_url(a.url)
        else:
            ap.print_help()
            return 2
    except (OSError, ValueError) as error:
        print(json.dumps({'error': str(error)}, ensure_ascii=False))
        return 1
    res = earl(report, url=a.url)
    if 'error' in res:
        print(json.dumps(res, ensure_ascii=False))
        return 1
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
        print(json.dumps({'earl': a.out, 'assertions': res['meta']['coverage']['assertions']}))
    else:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
