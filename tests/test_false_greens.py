#!/usr/bin/env python3
"""Tanda 2 (revisión externa 11-dic): nada puede darse por verde sin cobertura.

Los 4 huecos, cada uno con su caso reproducido ANTES de tocar código:
  B. el rastreador resolvía href="intro" desde /docs/ contra la ruta sin
     barra: /intro en vez de /docs/intro (la URL final conserva su barra y
     el dedupe va por identidad de página);
  C. la puerta de precisión casa las aserciones por el TÍTULO del caso, y
     el generador une varias señales con comas: 98 pares de 4 reglas
     quedaban sin proteger. El caso lleva su id de regla y la puerta casa
     por él;
  D. scope proponía excluir 3.3.2 con una muestra donde un informe VIEJO
     sin bloque features está callado: la ausencia exige la muestra ENTERA.

La parte renderizada del caso A (iframes fuera de presupuesto) vive en
test_rendered_fixes.py, grupo F: necesita navegador.
"""
import importlib.util
import json
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_site, audit_url, page_identity  # noqa: E402
from a11y_toolkit.a11ydisprove import disprove
from a11y_toolkit.a11yscope import build_scope                # noqa: E402

failures = []


def check(name, ok):
    print(('  ✓ ' if ok else '  ✗ ') + name)
    if not ok:
        failures.append(name)


# ── B: enlaces relativos desde un directorio ────────────────────────────────
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402

PAGES = {
    '/': '<a href="/docs">Redirect</a><a href="/docs/">Canonical</a>',
    '/broken': '<a href="http://[">Bad</a><a href="/top">Valid</a>',
    '/child': '<a href="/broken">More</a>',
    '/shop': '<img src="bad.png">',
    '/shop/': '<img alt="Good" src="good.png"><a href="/top">More</a>',
    '/docs/': ('<!doctype html><html lang="en"><title>Docs</title><body>'
               '<a href="intro">intro</a> <a href="/top">top</a></body></html>'),
    '/docs/intro': '<!doctype html><html lang="en"><title>Intro</title><body><h1>Intro</h1></body></html>',
    '/top': '<!doctype html><html lang="en"><title>Top</title><body><h1>Top</h1></body></html>',
}


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/docs':
            self.send_response(301)
            self.send_header('Location', '/docs/')
            self.end_headers()
            return
        body = PAGES.get(self.path)
        if body is None:
            self.send_response(404)
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        raw = body.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


_srv = ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
_srv.daemon_threads = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % _srv.server_address[1]

# el rastreador es determinista aquí (sitemap ausente → descubrimiento por
# enlaces); from_sitemap=False evita la consulta a /sitemap.xml
site = audit_site(BASE + '/docs/', max_pages=3, timeout=10, lang='en', from_sitemap=False)
crawled = sorted(r.get('url', '') for r in site.get('reports', []))
check('B: /docs/ + href="intro" → /docs/intro (no /intro)',
      crawled == [BASE + '/docs/', BASE + '/docs/intro', BASE + '/top'])
check('B: ninguna página con error', not site.get('page_errors'))

check('B: preserve paths, normalize only the empty root and fragments',
      page_identity(BASE + '/shop') != page_identity(BASE + '/shop/')
      and page_identity(BASE) == page_identity(BASE + '/#top'))
redirected = audit_site(BASE + '/', max_pages=5, from_sitemap=False)
check('B: destination measured once and followed after a directory redirect',
      sorted(r['url'] for r in redirected['reports']) == sorted(crawled + [BASE + '/'])
      and not redirected['page_errors'])
original = audit_url(BASE + '/shop')
check('B: independent HTTP 200 paths cannot disprove each other',
      not disprove(BASE + '/shop/', report=original)['disprover']['executed'])
for entry in ('/broken', '/child'):
    broken = audit_site(BASE + entry, max_pages=4, from_sitemap=False)
    check('B: malformed link isolated at ' + entry,
          broken['reports'][-1]['url'] == BASE + '/top'
          and len(broken['page_errors']) == 1 and broken['page_errors'][0]['url'] == BASE + '/broken')
PAGES['/sitemap.xml'] = '<loc>http://[</loc><loc>' + BASE + '/shop/</loc>'
mapped = audit_site(BASE + '/', lang='es')
check('B: malformed sitemap entry isolated and exact path retained',
      mapped['reports'][-1]['url'] == BASE + '/shop/' and mapped['discovery'] == 'sitemap'
      and 'Se omitió 1 URL mal formada' in mapped['page_errors'][0]['error'])

# ── C: la aserción lleva el id de regla y la puerta casa por él ─────────────
_spec = importlib.util.spec_from_file_location(
    'act_report_fg', os.path.join(ROOT, 'scripts', 'act_report.py'))
_ar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ar)

_tc = _ar._test_case('afw4f7', ['contrast_fail', 'contrast_image_fail'],
                         ['WCAG21:1.4.3'])
check('C: el TestCase lleva identifier=regla',
      _tc.get('identifier') == 'afw4f7'
      and _tc.get('title') == 'contrast_fail, contrast_image_fail')

# un falso positivo de una regla de VARIAS señales debe caer: antes el
# título unido no casaba con ninguna señal y el par quedaba sin proteger
_graph = [{'@type': 'Software'},
          {'@type': 'TestSubject', 'source': 'u1', 'assertions': [
              {'@type': 'Assertion', 'mode': 'earl:automatic',
               'result': {'@type': 'TestResult', 'outcome': 'earl:failed'},
               'test': dict(_tc)}]}]
_fp, _perdidos, _evaluados, _detectados, _no_id = _ar.evaluar_pares(
    _graph, [{'ruleId': 'afw4f7', 'url': 'u1', 'expected': 'passed'}])
check('C: la regla de 2 señales evalúa su par (98 pares vuelven a la puerta)',
      _evaluados == 1 and len(_fp) == 1 and not _no_id)
_graph_ok = [{'@type': 'Software'},
             {'@type': 'TestSubject', 'source': 'u1', 'assertions': [
                 {'@type': 'Assertion', 'mode': 'earl:automatic',
                  'result': {'@type': 'TestResult', 'outcome': 'earl:failed'},
                  'test': dict(_tc)}]}]
_fp2, _p2, _ev2, _det2, _si2 = _ar.evaluar_pares(
    _graph_ok, [{'ruleId': 'afw4f7', 'url': 'u1', 'expected': 'failed'}])
check('C: la detección confirmada queda contada como tal',
      _ev2 == 1 and not _fp2 and ('afw4f7', 'u1') in _det2)

# ── D: la ausencia exige la muestra ENTERA ──────────────────────────────────
_FEATS0 = {'video': 0, 'audio': 0, 'track': 0, 'embed': 0, 'iframe': 0,
           'object': 0, 'form': 0, 'input': 0, 'select': 0, 'textarea': 0, 'table': 0}
_new_report = {'url': 'https://x/landing', 'mode': 'static',
          'findings': [{'signal': 'img_no_alt', 'criterion': '1.1.1', 'severity': 'high'}],
          'features': dict(_FEATS0)}
_old_report = {'url': 'https://x/contacto', 'mode': 'static', 'findings': []}   # sin features
_sc = build_scope([_new_report, _old_report], lang='en')
_est = {r['criterion'].split(' ')[0]: (r['status'], r.get('evidence', '')) for r in _sc['criteria']}
check('D: 3.3.2 queda in-scope con un informe callado en la muestra',
      _est['3.3.2'][0] == 'in-scope' and 'features block' in _est['3.3.2'][1])
check('D: 1.2.2 también (la muestra no prueba ausencia de medios)',
      _est['1.2.2'][0] == 'in-scope' and 'features block' in _est['1.2.2'][1])
check('D: el scope declara cuántos informes están callados',
      _sc.get('features_coverage', {}).get('without_block') == 1)
# con la muestra entera hablando, la propuesta sigue (conducta intacta)
_sc2 = build_scope([_new_report], lang='en')
_est2 = {r['criterion'].split(' ')[0]: r['status'] for r in _sc2['criteria']}
check('D: muestra completa sin formularios sigue PROPONIENDO excluir 3.3.2',
      _est2['3.3.2'] == 'proposed-excluded')
# y en español la nota también existe (catálogos es/en idénticos lo vela solido)
_sc_es = build_scope([_new_report, _old_report], lang='es')
_est_es = {r['criterion'].split(' ')[0]: (r['status'], r.get('evidence', ''))
           for r in _sc_es['criteria']}
check('D: la nota de muestra incompleta existe en español',
      _est_es['3.3.2'][0] == 'in-scope' and 'bloque features' in _est_es['3.3.2'][1])

_srv.shutdown()

if failures:
    print('FALSE GREENS: %d fallos — %s' % (len(failures), failures))
    sys.exit(1)
print('FALSE GREENS OK ✓ (rastreador resuelve contra el directorio, la puerta '
      'casa por id de regla, la ausencia en scope exige la muestra entera)')
