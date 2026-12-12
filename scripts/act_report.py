#!/usr/bin/env python3
"""Informe de implementación ACT — a11y-toolkit contra los casos oficiales W3C.

El listado de implementaciones ACT (axe-core, Alfa, QualWeb…) exige: correr
la herramienta sobre los casos de prueba publicados, publicar un informe
EARL JSON-LD en URL permanente y proponer la entrada vía issue en
w3c/wcag-act-rules. Este script genera ese informe honestamente.

FUENTE LOCAL, CERO RED (lección 2026-10-25): los casos viven en el repo
GitHub w3c/wcag-act-rules — se clona una vez y todo corre desde disco:

    git clone --depth 1 https://github.com/w3c/wcag-act-rules.git /tmp/wcag-act-rules
    python3 scripts/act_report.py --repo /tmp/wcag-act-rules

El `source` de cada sujeto del informe sigue siendo la URL oficial de
w3.org (es la IDENTIDAD del caso), pero el HTML se lee del clon. El modo
--remote existe como respaldo explícito (rate-limited: 1 req/s, una sola
pasada, sin reintentos que re-armen el limitador).

Outcome por regla: alguna señal mapeada disparó → earl:failed; si no →
earl:passed si hay un objetivo en el DOM o en el parser estático (las demás
reglas usan _APLICA), earl:inapplicable si no. Las reglas semiautomáticas (qt1vmo,
c4a8a4, 0va7u6, b49b2e: exigen juzgar el contenido) nunca salen earl:passed por sí
solas: el motor pregunta (questions del informe estático) y el caso sale
earl:cantTell si preguntó, earl:inapplicable si no tenía nada que preguntar.
Con --answers, un registro sellado del oráculo (a11y_toolkit.a11yoracle) que
verifique mueve esos casos a earl:passed / earl:failed con mode
earl:semiAuto y la observación en result.info; el informe con respuestas se
escribe aparte (sufijo -semiauto). Consistencia W3C: esperado-failed no
puede ser passed/inapplicable; esperado passed/inapplicable no puede ser
failed. El resumen es honesto — incluye las reglas donde aún no somos
consistentes.

Uso:
  python3 scripts/act_report.py [--repo /tmp/wcag-act-rules] [--limit N]
  python3 scripts/act_report.py --answers respuestas.json [--out-dir /tmp/x]
"""

import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

from a11y_toolkit import a11yaudit as audit  # noqa: E402
from a11y_toolkit.a11yaudit import audit_html, completed_report_pages, QUESTION_RULES  # noqa: E402
from a11y_toolkit.a11yact import ACT_MAP, RENDERED_SUPPLEMENTS  # noqa: E402
from a11y_toolkit.a11yoracle import ORACLE_FORMAT, verify_record  # noqa: E402

TESTCASES_URL = 'https://www.w3.org/WAI/content-assets/wcag-act-rules/testcases.json'
CLON_DEFECTO = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'wcag-act-rules')
OUT_JSON = os.path.join(AQUI, 'docs', 'act-implementation-report.json')
OUT_SUM = os.path.join(AQUI, 'docs', 'act-report-summary.md')
OUT_MAP = os.path.join(AQUI, 'docs', 'act-implementation-mapping.json')

# regla ACT → señales del motor que la implementan (inverso de ACT_MAP)
REGLA_SEÑALES = defaultdict(list)
for señal, reglas in ACT_MAP.items():
    if señal in RENDERED_SUPPLEMENTS:
        continue
    for rid, _nombre in reglas:
        REGLA_SEÑALES[rid].append(señal)

# Aplicabilidad por señal: regex (sobre el HTML del caso) que dice si la
# página SIQUIERA tiene el constructo que la señal mira. Sin match → la
# señal no disparó porque no había nada que mirar → inapplicable. Las
# señales de página completa (title, lang, viewport…) aplican siempre.
_APLICA = {
    'img_no_alt': rb'<img[\s>]',
    'input_img_alt': rb'type=[\'"]?image',
    'object_no_name': rb'<object',
    'ctrl_name': rb'<(button|a[\s>]|summary|select|textarea|input|output|meter)',
    'field_label': rb'<(input|select|textarea)',
    'label_in_name': rb'<(a[\s>]|button|input)',
    'empty_heading': rb'<h[1-6]',
    'iframe_title': rb'<iframe',
    'aria_hidden_focusable': rb'aria-hidden=',
    'aria_value_invalid': rb'aria-(valuenow|valuemin|valuemax)=',
    'role_unknown': rb'role=',
    'aria_attr_unknown': rb'\baria-',
    'role_required_attr': rb'role\s*=',
    'aria_attr_not_permitted': rb'aria-(sort|orientation)\s*=',
    'decorative_exposed': rb'role\s*=\s*["\']?(?:none|presentation)\b|<img\b[^>]*\balt\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)',
    'presentational_children_focusable': rb'<button\b|role\s*=',
    'orientation_lock': rb'<style\b|style\s*=',
    'lang_missing': rb'<html',
    'lang_invalid': rb'<html[^>]*lang=',
    'element_lang_invalid': rb'lang=',
    'title_missing': rb'<html',
    'meta_refresh': rb'<meta[^>]+http-equiv',
    'meta_refresh_long': rb'<meta[^>]+http-equiv',
    'headers_attr_bad': rb'headers=',
    'text_spacing_important': rb'style=[^>]*!\s*important',
    'zoom_max': rb'<meta[^>]+name=[\'"]?viewport',
    'zoom_no': rb'<meta[^>]+name=[\'"]?viewport',
    'no_bypass': rb'<html',
    'dup_ids': rb'id=',
    'autocomplete_invalid': rb'<(input|select|textarea|form)',
    'contrast_fail': rb'<html',
    'contrast_image_fail': rb'<html',
    'focus_invisible': rb'<(a|area|button|input|select|textarea|summary|iframe|audio|video)\b(?![^>]*tabindex\s*=\s*["\']?-\d)|tabindex\s*=\s*(?!["\']?-\d)',
    'iframe_taborder_excluded': rb'<iframe[^>]*tabindex\s*=\s*["\']?-\d',
    'scroll_region_unfocusable': rb'overflow(-[xy])?\s*:\s*(auto|scroll)',
    'contrast_enhanced_fail': rb'<html',
    'text_clipped_zoom': rb'overflow(?:-x|-y)?\s*:\s*[a-z\s]*\b(hidden|clip)\b',
}
_POR_DEFECTO = rb'<html'


# Reuse the static parser's visibility, role, CSS, language and media logic.
# This layer selects targets only. Findings still come from the normal audit.
_SPACING_RULES = {'letter-spacing': '24afc2', 'line-height': '78fd32', 'word-spacing': '9e45ec'}
_ROLE_RULES = {'button': '97a4e1', 'link': 'c487ae', 'heading': 'ffd0e9',
               'menuitem': 'm6b1q3', 'menuitemcheckbox': 'm6b1q3', 'menuitemradio': 'm6b1q3'}
_FIELD_ROLES = {'checkbox', 'combobox', 'listbox', 'menuitemcheckbox', 'menuitemradio',
                'radio', 'searchbox', 'slider', 'spinbutton', 'switch', 'textbox'}
_STATIC_RULES = set(_ROLE_RULES.values()) | set(_SPACING_RULES.values()) | {
    'e086e5', '2t702h', '73f2c2', '59796f', '23a2a8', '7d6734', '8fc3b6', 'cae760',
    '674b10', '4e8ab6', '6a7281', '5c01ea', '6cfa84', 'bc659a', 'bisz58', 'b4f0c3',
    'a25f45', 'de46e4', 'b33eff', '2ee8b8',
}


class _ActTargets(audit._Auditor):
    """Recognize candidate constructs without consulting fixture metadata."""

    def __init__(self):
        super().__init__()
        self.targets = set()
        self.summaries = set()
        self.label_candidates = set()

    def _effective_lang_check(self):
        for tag, attrs, *_ in reversed(self._el_stack):
            if tag in ('html', 'head'):
                break
            if 'lang' in attrs:
                if attrs['lang']:
                    self.targets.add('de46e4')
                break
        super()._effective_lang_check()

    def handle_starttag(self, tag, attrs):
        parent = self._el_stack[-1] if self._el_stack else None
        a = dict(reversed(attrs))  # HTML keeps the first duplicate
        inherited = self._hidden_stack[-1][0] or self._in_template
        super().handle_starttag(tag, attrs)
        if self._in_template or tag == 'math' or any(t == 'math' for t, *_ in self._el_stack):
            return
        add = self.targets.add
        kind = (a.get('type') or 'text').strip().lower() if tag == 'input' else ''
        explicit = audit._explicit_role(a)
        implicit = audit._implicit_role(tag, a) or audit._IMPLICIT_ROLE_FIXED.get(tag)
        if tag in ('a', 'area') and 'href' in a:
            implicit = 'link'
        elif kind in audit._INPUT_TEXTUAL:
            implicit = implicit or ('searchbox' if kind == 'search' else 'textbox')
        role = explicit or implicit
        aria = audit._ARIA_ATTRS.intersection(a)
        if any(a[attr] for attr in aria):
            add('6a7281')
        if (a.get('aria-hidden') or '').strip().lower() == 'true':
            add('6cfa84')
        if tag == 'meta':
            content = a.get('content') or ''
            if (a.get('http-equiv') or '').lower() == 'refresh' and audit._refresh_delay(content):
                self.targets.update(('bc659a', 'bisz58'))
            if (a.get('name') or '').lower() == 'viewport' and re.search(
                    r'(?:^|[,;\s])(?:maximum-scale|user-scalable)\s*=', content, re.I):
                add('b4f0c3')
        summary = tag == 'summary' and parent and parent[0] == 'details'
        if summary:
            key = id(parent[1])
            summary = key not in self.summaries
            self.summaries.add(key)
        if (inherited or 'hidden' in a or 'inert' in a or kind == 'hidden'
                or (a.get('aria-hidden') or '').strip().lower() == 'true'
                or self._RE_RULE_DISPLAY.search((a.get('style') or '').lower())
                or self._focus_hidden_class()):
            return
        if aria:
            add('5c01ea')
        if (a.get('role') or '').strip():
            add('674b10')
        if explicit and explicit != implicit:
            add('4e8ab6')
        if summary and explicit in (None, 'presentation', 'none'):
            add('2t702h')
        if role in {'button', 'link', 'tab', 'option', 'treeitem', 'switch', 'checkbox', 'radio',
                    'menuitem', 'menuitemcheckbox', 'menuitemradio'} and (
                'aria-label' in a or 'aria-labelledby' in a):
            if tag == 'input' and kind in ('submit', 'button', 'reset') and a.get('value'):
                add('2ee8b8')
            elif tag not in audit.VOID_TAGS and self._el_stack:
                self.label_candidates.add(id(self._el_stack[-1][1]))
        if kind == 'image':
            add('59796f')
        elif role in _ROLE_RULES:
            add(_ROLE_RULES[role])
        if role in ('doc-biblioref', 'doc-glossref', 'doc-noteref', 'doc-backlink'):
            add('c487ae')
        if role in _FIELD_ROLES or (kind == 'color' and not explicit):
            add('e086e5')
        if tag in ('input', 'textarea', 'select') and (
                (a.get('autocomplete') or '').strip().lower() not in ('', 'on', 'off')
                and kind not in ('button', 'checkbox', 'file', 'image', 'radio', 'reset', 'submit')
                and 'disabled' not in a and (a.get('aria-disabled') or '').lower() != 'true'
                and not any(t == 'fieldset' and 'disabled' in at for t, at, *_ in self._el_stack)):
            add('73f2c2')
        if self._svg_depth:
            if explicit in ('img', 'graphics-document', 'graphics-symbol'):
                add('7d6734')
        elif tag == 'img' or role == 'img':
            add('23a2a8')
        if tag == 'object' and not explicit and audit._object_renders_nontext(a):
            add('8fc3b6')
        if tag == 'iframe' and role not in ('presentation', 'none') and not re.match(
                r'\s*-\d+', a.get('tabindex') or ''):
            add('cae760')
        if tag in ('th', 'td') and 'headers' in a:
            for t, at, *_ in reversed(self._el_stack):
                if t == 'table':
                    if audit._explicit_role(at) in (None, 'table', 'grid', 'treegrid'):
                        styles = [at.get('style') or '']
                        classes = {'.' + cls for cls in (at.get('class') or '').split()}
                        styles += [body for selector, body in self._RE_RULE.findall(self._styles_text)
                                   if selector.strip() in classes]
                        if not any(audit._CSS_OFFSCREEN_RX.search(x) and audit._CSS_FAR_RX.search(x)
                                   for x in styles):
                            add('a25f45')
                    break

    def handle_data(self, data):
        super().handle_data(data)
        if not data.strip() or getattr(self, '_in_script', False) or self._in_style or self._in_template:
            return
        if self._css_hidden_stack[-1] or self._svg_depth or self._focus_hidden_class():
            return
        if any(id(attrs) in self.label_candidates for _, attrs, *_ in self._el_stack):
            self.targets.add('2ee8b8')
        # A visible descendant can inherit the inline spacing. A nearer
        # declaration wins even if the parent's declaration was important.
        remaining = set(_SPACING_RULES)
        inherited = set()
        for i in range(len(self._el_stack) - 1, -1, -1):
            style = self._el_stack[i][1].get('style') or ''
            if audit._CSS_INVISIBLE_RX.search(style) or (audit._CSS_OFFSCREEN_RX.search(style)
                                                        and audit._CSS_FAR_RX.search(style)):
                return
            declared = audit._css_declarations(style)
            for prop in remaining.intersection(declared):
                remaining.remove(prop)
                if i < len(self._el_stack) - 1 and prop in audit._own_important_spacing(self._el_stack[:i + 1]):
                    inherited.add(_SPACING_RULES[prop])
        self.targets.update(inherited)

    def close(self):
        super().close()
        for _, prop, _, chain, fixed in self._spacing_pending:
            if fixed is not None:
                font, *_ = audit._font_size_px(chain, [], bool(self._icon_links))
                if font and fixed[0] * audit._TEXT_MIN_EM * font <= fixed[1]:
                    continue
            self.targets.add(_SPACING_RULES[prop])
        for _, declaration, orientation, _ in audit._css_rules(self._styles_text):
            if not orientation:
                continue
            props = audit._css_declarations(declaration)
            transform = props.get('transform', ('',))[0]
            if 'rotate' in props or (re.search(r'\b(?:rotate(?:z|3d)?|matrix(?:3d)?)\(', transform, re.I)
                                     and audit._css_transform_deg(transform) is not None):
                self.targets.add('b33eff')


def _static_applies(rule_id, html_bytes):
    parser = _ActTargets()
    parser.feed(html_bytes.decode('utf-8', 'replace'))
    parser.close()
    return rule_id in parser.targets


def _outcome(señales, disparadas, html_bytes, rule_id=None, targets=None):
    if rule_id in REGLAS_RENDERIZADAS and rule_id != 'oj04fd':
        count = (targets or {}).get(rule_id)
        if type(count) is not int or count < 0:
            raise ValueError(f'Missing rendered ACT measurement for {rule_id}')
    if any(s in disparadas for s in señales):
        fired = sorted(s for s in señales if s in disparadas)
        return 'earl:failed', 'signal fired: ' + ', '.join(fired)
    if rule_id in (targets or {}):
        aplica = targets[rule_id] > 0
    elif rule_id in _STATIC_RULES:
        aplica = _static_applies(rule_id, html_bytes)
    else:
        aplica = any(re.search(_APLICA.get(s, _POR_DEFECTO), html_bytes, re.I)
                     for s in señales)
    return ('earl:passed', 'applicable, no violation') if aplica else \
           ('earl:inapplicable', 'construct absent')


# reglas que SOLO se pueden decidir mirando el contenido: todas sus señales
# son preguntas del oráculo (audit_html → questions), ningún hallazgo
REGLAS_SEMIAUTO = {rid for señal, reglas in ACT_MAP.items() if señal in QUESTION_RULES
                   for rid, _nombre in reglas}


def _semiauto(señales):
    return bool(señales) and all(s in QUESTION_RULES for s in señales)


def _cargar_respuestas(ruta):
    """Index verified records by URL and source hash, keeping distinct reviews."""
    with open(ruta, encoding='utf-8') as f:
        datos = json.load(f)
    if isinstance(datos, list):
        candidatos = datos
    elif isinstance(datos, dict) and isinstance(datos.get('records'), list):
        candidatos = datos['records']
    elif isinstance(datos, dict):
        candidatos = list(datos.values())
    else:
        candidatos = []
    by_capture, rechazados = {}, []
    for registro in candidatos:
        if not isinstance(registro, dict) or registro.get('format') != ORACLE_FORMAT:
            continue
        capture = _capture_key(registro.get('subject'))
        if not capture or verify_record(registro)['status'] != 'verified':
            rechazados.append(registro.get('subject') or {})
            continue
        by_capture.setdefault(capture, {})[registro['sha256']] = registro
    return by_capture, rechazados


def _capture_key(subject):
    if not isinstance(subject, dict) or subject.get('mode') != 'static':
        return None
    url, sha = subject.get('url'), subject.get('source_sha256')
    if isinstance(url, str) and url and isinstance(sha, str) and re.fullmatch(r'[a-f0-9]{64}', sha):
        return url, sha
    return None


def _rule_questions(questions, signals):
    return [{k: v for k, v in q.items() if k != 'question'}
            for q in questions if isinstance(q, dict) and q.get('signal') in signals]


def _current_record(records, report, signals):
    # El prompt se traduce; los datos observados y los identificadores no.
    current_questions = _rule_questions(report['questions'], signals)
    if not current_questions:
        return None
    candidates = records.get(_capture_key(report), {})
    matches = [r for r in candidates.values()
               if _rule_questions(r['questions'], signals) == current_questions]
    return matches[0] if len(matches) == 1 else None


def _omitted_questions(report, signals):
    if 'heading_descriptive' in signals:
        return report.get('heading_questions_truncated', 0)
    return report.get('questions_truncated', 0) if 'image_no_text' in signals else 0


def _outcome_oraculo(registro, señales, omitted=0):
    """(outcome, info, mode) de un caso con registro del oráculo. Un solo
    failed basta para earl:failed; earl:passed exige que todas las preguntas
    de la regla pasaran; cualquier cantTell se arrastra."""
    entradas = [r for r in (registro.get('results') or [])
                if isinstance(r, dict) and r.get('signal') in señales]
    if not entradas:
        return 'earl:inapplicable', 'nothing to ask', 'earl:automatic'
    resultados = {r.get('result') for r in entradas}
    recorded_omissions = _omitted_questions(registro, señales)
    omitted = max(omitted, recorded_omissions if type(recorded_omissions) is int else 0)
    omitted = omitted if {'image_no_text', 'heading_descriptive'}.intersection(señales) else 0
    outcome = ('earl:failed' if 'failed' in resultados
               else 'earl:passed' if resultados == {'passed'} and not omitted else 'earl:cantTell')
    info = '; '.join('[{}] {}'.format(r.get('result'),
                                      r.get('observation') or r.get('reason'))
                     for r in entradas)
    if omitted:
        info += f'; {omitted} question(s) omitted'
    return outcome, info, 'earl:semiAuto'


def _outcome_preguntas(rep, señales):
    """(outcome, info) sin respuestas: el motor preguntó → cantTell; no había
    nada que preguntar → inapplicable. Nunca passed."""
    preguntadas = sum(1 for q in (rep.get('questions') or [])
                      if isinstance(q, dict) and q.get('signal') in señales)
    if preguntadas:
        return 'earl:cantTell', '{} question(s) asked, nobody answered'.format(preguntadas)
    return 'earl:inapplicable', 'nothing to ask'


def _declarados(principales):
    """Criterios WCAG (identificadores EARL) que declara nuestro procedimiento.
    Un procedimiento mapeado a una regla ACT declara exactamente lo que esa
    regla suspende en el clon oficial: es lo que exige el algoritmo del W3C
    (mapsAllRequirements) y lo que firma que implementamos la regla entera."""
    return list(principales)


def _test_case(rid, señales, isPartOf):
    """El TestCase EARL de un caso: el título une las señales (lectura) y el
    identifier lleva el id de regla ACT (máquina). La puerta de precisión y
    el cierre por caso casan por identifier: casar por título dejaba sin
    proteger las reglas de varias señales (revisión externa 11-dic)."""
    return {'@type': 'TestCase', 'title': ', '.join(señales),
            'identifier': rid, 'isPartOf': isPartOf}


def failure_breakdown(graph, cases):
    """Partition expected failures by evidence source, preserving every miss."""
    pending = {(c['ruleId'], c['url']) for c in cases
               if c['ruleId'] in REGLA_SEÑALES and c['expected'] == 'failed'}
    counts = dict(automatic=0, assisted=0, awaiting=0, missed=0)
    for subject in graph[1:]:
        for assertion in subject.get('assertions', []):
            rid = assertion['test']['identifier']
            pair = rid, subject['source']
            if pair not in pending:
                continue
            pending.remove(pair)
            outcome = assertion['result']['outcome']
            if outcome == 'earl:failed':
                key = {'earl:automatic': 'automatic', 'earl:semiAuto': 'assisted'}[assertion['mode']]
            elif outcome == 'earl:cantTell' and rid in REGLAS_SEMIAUTO:
                key = 'awaiting'
            else:
                key = 'missed'
            counts[key] += 1
    counts['missed'] += len(pending)
    return counts


def automatic_pairs(graph, cases):
    """Require one automatic decision per mapped case before scoring a run."""
    expected = {(c['ruleId'], c['url']) for c in cases if c['ruleId'] in REGLA_SEÑALES}
    if not expected or not graph or graph[0].get('@type') != 'Assertor':
        raise ValueError('Missing ACT cases or EARL assertor')
    observed = {}
    for subject in graph[1:]:
        assertions = subject.get('assertions') or []
        if len(assertions) != 1:
            raise ValueError('Expected exactly one assertion per ACT subject')
        assertion = assertions[0]
        rid = (assertion.get('test') or {}).get('identifier')
        pair = rid, subject.get('source')
        if pair not in expected or pair in observed:
            raise ValueError(f'Unexpected or duplicate ACT pair {pair}')
        result = (assertion.get('result') or {}).get('outcome')
        allowed = (('earl:cantTell', 'earl:inapplicable') if rid in REGLAS_SEMIAUTO
                   else ('earl:passed', 'earl:failed', 'earl:inapplicable'))
        if assertion.get('mode') != 'earl:automatic' or result not in allowed:
            raise ValueError(f'Invalid automatic ACT result for {pair} ({result})')
        observed[pair] = result.split(':')[1]
    missing = expected.difference(observed)
    if missing:
        raise ValueError(f'Missing {len(missing)} ACT pairs including {min(missing)}')
    return observed


def evaluar_pares(informe, casos):
    """Evalúa un grafo EARL contra los pares (ruleId, url) previstos.

    Devuelve (fp, perdidos, evaluados, detectados, sin_identifier): la
    puerta de precisión y el cierre por caso comparten ESTA lectura del
    informe. fp es la lista de pares acusados en un caso conforme; detectados
    el conjunto de pares (regla, url) confirmados hoy; sin_identifier cuenta
    aserciones que no dicen su regla (un informe viejo: regenerarlo)."""
    previsto = {(c['ruleId'], c['url']): c['expected'] for c in casos}
    fp, perdidos, evaluados, detectados, sin_id = [], 0, 0, set(), 0
    for sujeto in informe[1:] if len(informe) > 1 else []:
        url = sujeto.get('source', '')
        for a in sujeto.get('assertions', []):
            rid = (a.get('test') or {}).get('identifier')
            if not rid:
                sin_id += 1
                continue
            esperado = previsto.get((rid, url))
            if esperado is None:
                continue
            resultado = a['result']['outcome'].rsplit(':', 1)[-1]
            evaluados += 1
            if esperado != 'failed' and resultado == 'failed':
                # qué señales lo dispararon: sin esto, un FP en CI es un
                # misterio que en la máquina del autor no se reproduce
                fp.append('%s %s [%s]' % (rid, url.rsplit('/', 1)[-1],
                                          a['result'].get('info', '')))
            elif esperado == 'failed':
                if resultado == 'failed':
                    detectados.add((rid, url))
                else:
                    perdidos += 1
    return fp, perdidos, evaluados, detectados, sin_id


def _version():
    """Versión publicada del motor: el informe lleva la etiqueta de la release."""
    try:
        from a11y_toolkit.server import VERSION
        return VERSION
    except Exception:  # noqa: BLE001
        return 'sin-version'


def _tablas_w3c(repo):
    """Tablas oficiales leídas del clon: número de criterio → identificador
    EARL (requirements.json) y metadatos de cada regla (rules.json)."""
    scid = {}
    try:
        with open(os.path.join(repo, '_data', 'wcag-act-rules', 'requirements.json'),
                  encoding='utf-8') as f:
            for v in json.load(f).values():
                if isinstance(v, dict) and v.get('num') and v.get('scId'):
                    scid[v['num']] = v['scId']
    except (OSError, ValueError):
        pass
    reglas = {}
    try:
        with open(os.path.join(repo, '_data', 'wcag-act-rules', 'rules.json'),
                  encoding='utf-8') as f:
            for r in json.load(f)['act-rules']:
                reglas[r['frontmatter']['id']] = r
    except (OSError, ValueError, KeyError):
        pass
    return scid, reglas


def _criterios_de_regla(requisitos, scid):
    """Criterios WCAG que una regla afecta: (principales, secundarios).
    Principal: fallar la regla suspende el criterio («not satisfied»)."""
    principales, secundarios = [], []
    for clave, req in (requisitos or {}).items():
        m = re.match(r'^wcag2\d:(.*)$', clave, re.I)
        if not m or m.group(1) not in scid:
            continue  # técnicas, EN 301 549…: no son criterios WCAG
        destino = secundarios if req.get('failed') != 'not satisfied' else principales
        if scid[m.group(1)] not in destino:
            destino.append(scid[m.group(1)])
    return principales, secundarios


def _declara_todo(declarados, principales, secundarios):
    """Copia de mapsAllRequirements (act-tools): declaramos cada criterio
    principal de la regla y ninguno normativo que la regla no cubra."""
    if any(c not in declarados for c in principales):
        return False
    permitidos = set(principales) | set(secundarios)
    return all(c in permitidos for c in declarados if c.startswith('WCAG2:'))


def _nivel_w3c(resultados, declarados, principales, secundarios):
    """Copia del algoritmo con que el W3C clasifica una implementación
    (act-tools, getConsistency): completa, parcial, incoherente o sin probar.
    `resultados`: [{expected, outcomes, approved}] por caso de prueba."""
    if any(r['approved'] for r in resultados):
        resultados = [r for r in resultados if r['approved']]  # mandan los aprobados
    exp = [r['expected'] for r in resultados]
    outs = [r['outcomes'] for r in resultados]
    if any(e in ('passed', 'inapplicable') and 'failed' in o for e, o in zip(exp, outs)):
        return 'inconsistent'
    verdaderos = any(e == 'failed' and 'failed' in o for e, o in zip(exp, outs))
    sin_probar = any('untested' in o or not o for o in outs)
    falsos_negativos = any(
        e == 'failed' and all(x in ('passed', 'inapplicable', 'untested') for x in o)
        for e, o in zip(exp, outs))
    if (_declara_todo(declarados, principales, secundarios) and not sin_probar
            and not falsos_negativos and verdaderos):
        return 'complete'
    if verdaderos:
        return 'partial'
    if any('cantTell' in o for o in outs) and all(
            e != 'inapplicable' or all(x in ('passed', 'inapplicable') for x in o)
            for e, o in zip(exp, outs)):
        return 'partial'
    return 'untested'


NIVEL_ES = {'complete': 'completa', 'partial': 'parcial',
            'inconsistent': 'incoherente', 'untested': 'sin probar'}


# reglas que SOLO el motor renderizado puede decidir (contraste computado,
# foco visible, iframes, zonas desplazables): se corren con Playwright sobre el
# clon servido en 127.0.0.1 por _ServidorClon, con las mismas rutas que el W3C
# y sin red. El contraste (afw4f7) se volvió decisivo en la ola del 20/20:
# exclusiones de aplicabilidad + opacidad compuesta + sombra como fondo +
# muestreo por glifos. Los casos de oj04fd enlazan su hoja de estilo con ruta
# raíz (/WAI/content-assets/…): abiertos como file:// no la cargan y el único
# caso que falla sale «passed» por error del banco, no del motor (29/11/2026).
# 59br37 (texto recortado al 200 %) también se mide en este motor: reordena el
# viewport a 640×512 dentro del mismo pase y lo restaura.
REGLAS_RENDERIZADAS = {'a1b64e', 'afw4f7', 'oj04fd', 'akn7bn', '0ssw9k', '09o5cg', '59br37',
                        'ff89c9', 'bc4a75', 'kb1m8s', 'd0f69e'}

_RECURSO_EXTERNO = re.compile(
    r"(<(?:img|script|iframe|embed|audio|video|source|track|link)\b[^>]*?"
    r"\b(?:src|href)\s*=\s*[\"'])https?://(?!127\.0\.0\.1)[^\"']*([\"'])", re.I)


class _ServidorClon:
    """Sirve el clon en 127.0.0.1 tal como lo sirve el W3C: todo bajo
    /WAI/content-assets/. Así cada caso abre sus CSS, guiones e imágenes con la
    ruta absoluta con la que fue escrito. Sin red: un recurso de otro host se
    corta (un caso oficial incrusta w3.org y no lo tocamos)."""

    def __init__(self, repo):
        import http.server
        import threading
        self.raiz = os.path.abspath(os.path.join(repo, 'content-assets'))
        dueno = self

        class Manejador(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                _servir_seguro(self, dueno._servir)

            def log_message(self, *args):
                pass

        self.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Manejador)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.origen = 'http://127.0.0.1:%d' % self.httpd.server_address[1]

    def _servir(self, h):
        import mimetypes
        import urllib.parse
        ruta = urllib.parse.urlparse(h.path).path
        prefijo = '/WAI/content-assets/'
        fichero = (os.path.normpath(os.path.join(self.raiz, ruta[len(prefijo):]))
                   if ruta.startswith(prefijo) else '')
        if not fichero or not fichero.startswith(self.raiz) or not os.path.isfile(fichero):
            h.send_response(404)
            h.end_headers()
            return
        tipo = mimetypes.guess_type(fichero)[0] or 'application/octet-stream'
        if fichero.endswith('.html'):
            with open(fichero, encoding='utf-8') as f:
                cuerpo = _RECURSO_EXTERNO.sub(r'\1/bloqueado/\2', f.read())
            cuerpo = cuerpo.encode('utf-8')
            tipo = 'text/html; charset=utf-8'
        else:
            with open(fichero, 'rb') as f:
                cuerpo = f.read()
        h.send_response(200)
        # el tipo sale de la RUTA pedida: un nombre de fichero hostil no puede
        # colar saltos de línea en la cabecera (CodeQL py/http-response-splitting)
        tipo = re.sub(r'[\r\n]+', ' ', tipo).strip() or 'application/octet-stream'
        h.send_header('Content-Type', tipo)
        h.send_header('Content-Length', str(len(cuerpo)))
        h.end_headers()
        h.wfile.write(cuerpo)

    def url(self, relative_path):
        """Dirección local de un caso, en su ruta oficial."""
        return self.origen + '/WAI/content-assets/wcag-act-rules/' + relative_path

    def cerrar(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def _servir_seguro(handler, servir):
    try:
        servir(handler)
    except Exception:  # noqa: BLE001  un caso mal servido sale como error, nunca cuelga
        try:
            handler.send_response(500)
            handler.end_headers()
        except OSError:
            pass


def _commit_clon(repo):
    """Commit del clon leído del disco (sin subprocess): el resumen lleva sello."""
    git = os.path.join(repo, '.git')
    try:
        ref = open(os.path.join(git, 'HEAD'), encoding='utf-8').read().strip()
        if ref.startswith('ref: '):
            nombre = ref[5:]
            ruta = os.path.join(git, nombre)
            if os.path.exists(ruta):
                ref = open(ruta, encoding='utf-8').read().strip()
            else:
                ref = next((l.split()[0] for l in open(os.path.join(git, 'packed-refs'),
                                                        encoding='utf-8')
                            if l.strip().endswith(' ' + nombre)), '')
        return ref[:7] if len(ref) == 40 else 'commit-desconocido'
    except OSError:
        return 'commit-desconocido'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', default=CLON_DEFECTO,
                    help='clon local de w3c/wcag-act-rules (fuente por defecto)')
    ap.add_argument('--remote', action='store_true',
                    help='leer los casos de w3.org; los que requieren navegador quedan sin probar')
    ap.add_argument('--limit', type=int, default=0, help='solo N casos (humo)')
    ap.add_argument('--answers', help='JSON con registros a11y-oracle/1 del oráculo: los que '
                    'verifican mueven los casos de las reglas semiautomáticas a '
                    'earl:passed/earl:failed (mode earl:semiAuto, observación en result.info); '
                    'el informe se escribe con sufijo -semiauto')
    ap.add_argument('--scroll-browser', choices=('chromium', 'firefox', 'webkit'),
                    help='Use this browser for ACT 0ssw9k and Chromium for the other rendered rules')
    ap.add_argument('--lang', choices=('en', 'es'), default='es', help='Summary language')
    ap.add_argument('--development', action='store_true',
                    help='Identify a working tree build without claiming a published release')
    ap.add_argument('--out-dir', help='directorio de salida (por defecto docs/)')
    a = ap.parse_args()

    sufijo = '-semiauto' if a.answers else ''
    carpeta = a.out_dir or os.path.join(AQUI, 'docs')
    respuestas, rechazados = {}, []
    if a.answers:
        try:
            respuestas, rechazados = _cargar_respuestas(a.answers)
        except (OSError, ValueError) as e:
            print(f'error: no se pudo leer --answers: {e}', flush=True)
            return 2
        print(f'registros del oráculo: {len(respuestas)} capturas · '
              f'{len(rechazados)} rechazados por no verificar', flush=True)
    semi_stats = defaultdict(int)         # casos answered / asked / no_question
    semi_con_respuesta = set()            # reglas con al menos un caso respondido

    # ── casos: del clon si existe, si no del JSON ya cacheado/solo remoto ──
    tc_clon = os.path.join(a.repo, 'content-assets', 'wcag-act-rules', 'testcases.json')
    casos = None
    for fuente in (tc_clon, os.path.join('/tmp', 'act-testcases.json')):
        if os.path.exists(fuente):
            with open(fuente, encoding='utf-8') as f:
                casos = json.load(f)['testcases']
            print(f'casos desde {fuente}', flush=True)
            break
    if casos is None:
        import urllib.request
        print('descargando testcases.json (única petición)…', flush=True)
        casos = json.loads(urllib.request.urlopen(TESTCASES_URL, timeout=60).read())['testcases']

    nuestros = [c for c in casos if c['ruleId'] in REGLA_SEÑALES]
    if a.limit:
        nuestros = nuestros[:a.limit]
    print(f'{len(casos)} casos totales · {len(nuestros)} de nuestras '
          f'{len(REGLA_SEÑALES)} reglas mapeadas', flush=True)

    def _html_de(c):
        """HTML del caso: clon local (rápido) o w3.org (respaldo educado)."""
        if not a.remote:
            ruta = os.path.join(a.repo, 'content-assets', 'wcag-act-rules',
                                c['relativePath'])
            with open(ruta, 'rb') as f:
                return f.read()
        import urllib.request
        datos = urllib.request.urlopen(c['url'], timeout=25).read()
        time.sleep(1.0)  # UNA petición por segundo, sin reintentos
        return datos

    scid, metadatos = _tablas_w3c(a.repo)
    grafo, errores = [], []
    consist = defaultdict(lambda: defaultdict(int))
    resultados = defaultdict(list)     # regla → [{expected, outcomes, approved}]
    requisitos = {}                    # regla → (criterios principales, secundarios)
    nombres = {}                       # regla → título oficial
    browsers = defaultdict(set)
    _dom_disponible = True
    servidor = None
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        _dom_disponible = False
        print('⚠ sin Playwright: los casos renderizados quedan sin probar', flush=True)
    if _dom_disponible and not a.remote and any(c['ruleId'] in REGLAS_RENDERIZADAS
                                                for c in nuestros):
        servidor = _ServidorClon(a.repo)
    for i, c in enumerate(nuestros):
        esperado = {'passed': 'earl:passed', 'failed': 'earl:failed',
                    'inapplicable': 'earl:inapplicable'}[c['expected']]
        señales = REGLA_SEÑALES[c['ruleId']]
        nombres[c['ruleId']] = c['ruleName']
        requisitos[c['ruleId']] = _criterios_de_regla(
            c.get('ruleAccessibilityRequirements'), scid)
        prueba = _test_case(c['ruleId'], señales,
                            _declarados(requisitos[c['ruleId']][0]))
        try:
            html = _html_de(c)
            ruta_local = os.path.abspath(os.path.join(a.repo, 'content-assets',
                                                      'wcag-act-rules', c['relativePath']))
            if c['ruleId'] in REGLAS_RENDERIZADAS:
                if not servidor or not os.path.exists(ruta_local):
                    raise ValueError('rendered case requires a local clone and Playwright')
                # motor renderizado con el caso servido en 127.0.0.1
                from a11y_toolkit.a11ydom import audit_dom_url, audit_keyboard
                required = None
                if a.scroll_browser:
                    required = a.scroll_browser if c['ruleId'] == '0ssw9k' else 'chromium'
                run = audit_keyboard if c['ruleId'] == 'a1b64e' else audit_dom_url
                rep = run(servidor.url(c['relativePath']), timeout=25, lang='en',
                          browser=required or 'auto')
            else:
                rep = audit_html(html.decode('utf-8', 'replace'),
                                 url=c['url'], lang='en')
            _pages, failure = completed_report_pages(rep)
            if failure:
                raise ValueError(failure['error'])
            if c['ruleId'] in REGLAS_RENDERIZADAS:
                if rep.get('act_skipped', {}).get(c['ruleId']):
                    raise ValueError(f'{c["ruleId"]} has unresolved targets')
                actual = rep['browser']
                if required and actual != required:
                    raise ValueError(f'{c["ruleId"]} requires {required}; audit used {actual}')
                browsers[c['ruleId']].add(actual)
            disparadas = {f.get('signal') for f in rep['findings']}
            disparadas.update(f.get('signal') for f in rep.get('aaa', []))
            if not _semiauto(señales):
                outcome, info = _outcome(señales, disparadas, html, c['ruleId'], rep.get('act_targets'))
        except Exception as e:  # noqa: BLE001
            errores.append({'testcase': c['testcaseId'], 'error': str(e)})
            # un caso que no se pudo correr se declara sin probar: nunca cuenta
            consist[c['ruleId']][f'{esperado}→earl:untested'] += 1
            resultados[c['ruleId']].append({'expected': c['expected'], 'outcomes': [],
                                            'approved': bool(c.get('approved'))})
            grafo.append({'@type': 'TestSubject', 'source': c['url'], 'assertions': [{
                '@type': 'Assertion', 'mode': 'earl:automatic',
                'result': {'@type': 'TestResult', 'outcome': 'earl:untested', 'info': str(e)},
                'test': prueba}]})
            continue
        modo = 'earl:automatic'
        if _semiauto(señales):
            registro = _current_record(respuestas, rep, señales)
            if registro:
                outcome, info, modo = _outcome_oraculo(
                    registro, señales, omitted=_omitted_questions(rep, señales))
            else:
                outcome, info = _outcome_preguntas(rep, señales)
            if modo == 'earl:semiAuto':
                semi_stats['answered'] += 1
                semi_con_respuesta.add(c['ruleId'])
            else:
                semi_stats['asked' if outcome == 'earl:cantTell' else 'no_question'] += 1
        consist[c['ruleId']][f'{esperado}→{outcome}'] += 1
        resultados[c['ruleId']].append(
            {'expected': c['expected'], 'outcomes': [outcome.replace('earl:', '')],
             'approved': bool(c.get('approved'))})
        resultado = {'@type': 'TestResult', 'outcome': outcome,
                     'info': info}
        aserciones = [{
            '@type': 'Assertion',
            'mode': modo,
            'result': resultado,
            'test': prueba,
        }]
        grafo.append({'@type': 'TestSubject', 'source': c['url'],
                      'assertions': aserciones})
        if (i + 1) % 60 == 0:
            print(f'  {i + 1}/{len(nuestros)}…', flush=True)

    if servidor:
        servidor.cerrar()

    version = _version() + ('+dev' if a.development else '')
    project_url = 'https://github.com/kinti/achander'
    informe = {
        # contexto y forma oficiales (content/report/earl.md del clon): la
        # herramienta es un nodo Assertor y cada aserción nombra su
        # procedimiento y los criterios WCAG que suspende
        '@context': 'https://www.w3.org/WAI/content-assets/wcag-act-rules/earl-context.json',
        'name': 'a11y-toolkit',
        'website': 'https://github.com/kinti/achander',
        '@graph': [{
            '@id': project_url if a.development else f'{project_url}/releases/tag/v{version}',
            '@type': 'Assertor',
            'name': 'a11y-toolkit',
            'release': {'@type': 'Version', 'revision': version},
        }] + grafo,
    }
    os.makedirs(carpeta, exist_ok=True)
    out_json = os.path.join(carpeta, f'act-implementation-report{sufijo}.json')
    out_sum = os.path.join(carpeta, f'act-report-summary{sufijo}.md')
    out_map = os.path.join(carpeta, f'act-implementation-mapping{sufijo}.json')
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(informe, f, ensure_ascii=False, indent=1)
    print(f'informe: {out_json} ({len(grafo)} sujetos)', flush=True)

    # ── nivel por regla con el algoritmo del W3C (act-tools, getConsistency) ──
    nivel, declarado_por = {}, {}
    for rid in sorted(consist):
        señales = REGLA_SEÑALES[rid]
        declarado_por[rid] = _declarados(requisitos[rid][0])
        principales, secundarios = requisitos[rid]
        nivel[rid] = _nivel_w3c(resultados[rid], declarado_por[rid], principales, secundarios)

    def estado(rid):
        m = metadatos.get(rid, {})
        if a.lang == 'en':
            return 'retired' if m.get('deprecated') else 'proposed' if m.get('proposed') else 'approved'
        if m.get('deprecated'):
            return 'retirada'
        return 'propuesta' if m.get('proposed') else 'aprobada'

    atomicas = [r for r in metadatos.values()
                if r['frontmatter'].get('rule_type') == 'atomic' and not r['deprecated']]
    aprobadas = [r for r in atomicas if not r['proposed']]
    propuestas = [r for r in atomicas if r['proposed']]

    def resumen(conjunto):
        ids = [r['frontmatter']['id'] for r in conjunto]
        return {'total': len(ids), 'mapeadas': sum(1 for x in ids if x in nivel),
                **{k: sum(1 for x in ids if nivel.get(x) == k)
                   for k in ('complete', 'partial', 'inconsistent', 'untested')}}

    apr, pro = resumen(aprobadas), resumen(propuestas)
    lineas = ['# ACT implementation — a11y-toolkit', '',
              f'Casos corridos: {len(grafo)} · reglas con casos: {len(consist)} · '
              f'errores: {len(errores)}', '',
              'Fuente: clon local de w3c/wcag-act-rules (regenerable con '
              '`git clone --depth 1` + `scripts/act_report.py`); outcomes del '
              'motor sin lógica por caso. Las reglas renderizadas se miden con el '
              'motor RENDERIZADO sobre el clon servido en 127.0.0.1 con las rutas '
              'del W3C, sin red.', '',
              'Nivel por regla con el algoritmo del W3C (act-tools, `getConsistency`): '
              'completa (ningún falso positivo ni negativo, todo probado y los criterios '
              'declarados), parcial, incoherente o sin probar. El estado de la regla '
              '(aprobada, propuesta, retirada) es el del clon.', '']
    if browsers:
        groups = defaultdict(list)
        for rid, engines in sorted(browsers.items()):
            groups[', '.join(sorted(engines))].append(rid)
        lineas += ['Navegadores usados: ' + '; '.join(
            f'{engine} ({", ".join(rules)})' for engine, rules in sorted(groups.items())) + '.', '']
    semis = sorted(rid for rid in nivel if rid in REGLAS_SEMIAUTO)
    if semis:
        lineas += [f'Reglas semiautomáticas ({", ".join(semis)}): exigen juzgar el '
                   'contenido. El motor pregunta (questions del informe estático) y una '
                   'persona o un agente responde con evidencia (a11y_oracle, registro '
                   'sellado a11y-oracle/1). Sin respuestas sus casos salen earl:cantTell '
                   'si preguntó y earl:inapplicable si no había nada que preguntar; nunca '
                   'earl:passed por sí solas. El W3C no ha dicho si acepta respuestas de '
                   'un agente con visión.', '']
    marca_de = {'complete': '✓', 'partial': '◐', 'inconsistent': '✗', 'untested': '○'}
    for rid in sorted(nivel):
        detalle = '; '.join(f'{k}: {v}' for k, v in sorted(consist[rid].items()))
        lineas.append(f'- {marca_de[nivel[rid]]} `{rid}` ({estado(rid)}'
                      + ('; semiautomática: el motor pregunta, alguien responde'
                         if rid in REGLAS_SEMIAUTO else '')
                      + f'): {NIVEL_ES[nivel[rid]]}; declara '
                      f'{", ".join(declarado_por[rid]) or "ningún criterio"} · {detalle}')
    # cifras globales derivadas del informe: README y llms.txt las leen de
    # aquí, nunca tecleadas (lección 2026-11-29: la línea del 134/134 vivía
    # solo a mano y el informe llevaba 12 versiones sin regenerarse)
    total = fallos_esp = fallos_det = exactas = applicability = 0
    for d in consist.values():
        for clave, n in d.items():
            esperado, obtenido = [x.replace('earl:', '') for x in clave.split('→')]
            total += n
            exactas += n if esperado == obtenido else 0
            if {esperado, obtenido} == {'passed', 'inapplicable'}:
                applicability += n
            if esperado == 'failed':
                fallos_esp += n
                fallos_det += n if obtenido == 'failed' else 0
    breakdown = failure_breakdown(informe['@graph'], nuestros)
    assert sum(breakdown.values()) == fallos_esp
    assert breakdown['automatic'] + breakdown['assisted'] == fallos_det
    pct = f'{100 * exactas / total:.2f}' if total else '0.00'
    def frase(r):
        return (f'{r["complete"]} completas, {r["partial"]} parciales, '
                f'{r["inconsistent"]} incoherentes, de {r["total"]}')

    sin_implementar = apr['total'] - apr['mapeadas']
    rejected_count = len(rechazados)
    lineas += ['',
               f'**Reglas aprobadas del W3C: {frase(apr)}**'
               + (f' ({sin_implementar} sin implementar)' if sin_implementar else ''),
               f'**Reglas propuestas: {frase(pro)}**',
               f'**Fallos esperados detectados: {fallos_det}/{fallos_esp}**'
               + ' (automáticos {automatic}, asistidos {assisted}, pendientes de revisión {awaiting}, otros sin detectar {missed})'.format(**breakdown),
               f'**Coincidencia exacta de outcome: {exactas}/{total} ({pct}%)**. '
               f'De las {total - exactas} discrepancias, {applicability} son cambios entre '
               f'passed e inapplicable y {total - exactas - applicability} tienen otros resultados.']
    if semis:
        lineas.append(f'**Casos de reglas semiautomáticas: {semi_stats["answered"]} con respuesta '
                      f'verificada del oráculo (earl:semiAuto), {semi_stats["asked"]} preguntados '
                      f'sin respuesta (earl:cantTell), {semi_stats["no_question"]} sin pregunta '
                      f'(earl:inapplicable)'
                      + (f'; {rejected_count} registros rechazados por no verificar' if rejected_count else '')
                      + '**')
    lineas += [f'Generado el {time.strftime("%Y-%m-%d")} contra w3c/wcag-act-rules '
               f'{_commit_clon(a.repo)}.',
               '', 'Datos aportados por el proveedor; el W3C no los verifica',
               'ni respalda (alcance del listado oficial).', '']
    if a.lang == 'en':
        lineas = [
            '# ACT implementation — Achander ' + version, '',
            f'{len(grafo)} cases across {len(consist)} rules with {len(errores)} capture errors.', '',
            'The W3C consistency algorithm groups passing and inapplicable outcomes for '
            'its false-positive check. Exact agreement below distinguishes the two. '
            'Complete describes the tested cases on this revision of the corpus. '
            'See [scope and limitations](PRECISION.md#16-act-target-selection-and-structural-rules).', '',
            f'**Approved rules** · {apr["complete"]} complete, {apr["partial"]} partial, '
            f'{apr["inconsistent"]} inconsistent out of {apr["total"]}', '',
            f'**Proposed rules** · {pro["complete"]} complete, {pro["partial"]} partial, '
            f'{pro["inconsistent"]} inconsistent out of {pro["total"]}', '',
            f'**Expected failures detected** · {fallos_det}/{fallos_esp}', '',
            'Automatic detections {automatic} · Assisted detections {assisted} · '
            'Awaiting content review {awaiting} · Other missed failures {missed}'.format(**breakdown), '',
            f'**Exact outcomes** · {exactas}/{total} ({pct}%). '
            f'{applicability} differences between passed and inapplicable. '
            f'{total - exactas - applicability} other differences.', '']
        if browsers:
            for engine, rules in sorted(groups.items()):
                lineas += [f'- {engine} ran {", ".join(rules)}.']
            lineas.append('')
        if semis:
            lineas += [
                f'The content judgments for {", ".join(semis)} require evidence. '
                f'{semi_stats["answered"]} cases used verified answers (earl:semiAuto). '
                f'{semi_stats["asked"]} await answers (earl:cantTell). '
                f'{semi_stats["no_question"]} had no question (earl:inapplicable). '
                f'{rejected_count} records failed verification.', '']
        lineas += ['| Rule | State | Consistency | Declared WCAG requirements | Expected → observed (count) |',
                   '| --- | --- | --- | --- | --- |']
        for rid in sorted(nivel):
            url = 'https://www.w3.org/WAI/standards-guidelines/act/rules/' + rid + '/'
            if estado(rid) != 'approved':
                url += 'proposed/'
            results = ', '.join(f'{key.replace("earl:", "")} ({n})' for key, n in sorted(consist[rid].items()))
            criteria = ', '.join(declarado_por[rid]) or '—'
            lineas.append(f'| [{rid}]({url}) | {estado(rid)} | {nivel[rid]} | {criteria} | {results} |')
        lineas += ['', f'Generated on {time.strftime("%Y-%m-%d")} against w3c/wcag-act-rules '
                   f'{_commit_clon(a.repo)}.', '',
                   'Achander supplied these results. W3C has neither verified nor endorsed them.', '']
    with open(out_sum, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lineas))
    # mapa procedimiento → regla ACT: lo que pide el W3C para inscribir una
    # implementación (content/report/mapping.md). Las reglas semiautomáticas
    # con casos respondidos se declaran semiAuto: la máquina pregunta, alguien
    # responde, y el registro sellado es la evidencia
    with open(out_map, 'w', encoding='utf-8') as f:
        json.dump({
            'name': 'a11y-toolkit', 'version': version,
            'report': f'docs/act-implementation-report{sufijo}.json',
            'actRuleMapping': [
                {'ruleId': rid, 'ruleName': nombres.get(rid, ''),
                 'ruleState': estado(rid),
                 'procedureName': ', '.join(REGLA_SEÑALES[rid]),
                 'mode': 'semiAuto' if rid in semi_con_respuesta else 'automatic',
                 'failedAccessibilityRequirements': declarado_por[rid],
                 'consistency': nivel[rid]}
                for rid in sorted(nivel)],
        }, f, ensure_ascii=False, indent=1)
    print(f'resumen: {out_sum} · aprobadas: {frase(apr)}', flush=True)
    if errores:
        print(f'⚠ {len(errores)} casos con error (ver JSON/consola)', flush=True)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
