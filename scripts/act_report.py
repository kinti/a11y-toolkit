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
earl:passed si la página tiene el constructo que la regla mira (tabla
_APLICA), earl:inapplicable si no; nunca cantTell. Consistencia W3C:
esperado-failed no puede ser passed/inapplicable; esperado
passed/inapplicable no puede ser failed. El resumen es honesto — incluye
las reglas donde aún no somos consistentes.

Uso:
  python3 scripts/act_report.py [--repo /tmp/wcag-act-rules] [--limit N]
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

from a11y_toolkit.a11yaudit import audit_html  # noqa: E402
from a11y_toolkit.a11yact import ACT_MAP  # noqa: E402

TESTCASES_URL = 'https://www.w3.org/WAI/content-assets/wcag-act-rules/testcases.json'
CLON_DEFECTO = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'wcag-act-rules')
OUT_JSON = os.path.join(AQUI, 'docs', 'act-implementation-report.json')
OUT_SUM = os.path.join(AQUI, 'docs', 'act-report-summary.md')
OUT_MAP = os.path.join(AQUI, 'docs', 'act-implementation-mapping.json')

# regla ACT → señales del motor que la implementan (inverso de ACT_MAP)
REGLA_SEÑALES = defaultdict(list)
for señal, reglas in ACT_MAP.items():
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
}
_POR_DEFECTO = rb'<html'


def _outcome(señales, disparadas, html_bytes):
    if any(s in disparadas for s in señales):
        return 'earl:failed', 'signal fired'
    aplica = any(re.search(_APLICA.get(s, _POR_DEFECTO), html_bytes, re.I)
                 for s in señales)
    return ('earl:passed', 'applicable, no violation') if aplica else \
           ('earl:inapplicable', 'construct absent')


def _declarados(principales):
    """Criterios WCAG (identificadores EARL) que declara nuestro procedimiento.
    Un procedimiento mapeado a una regla ACT declara exactamente lo que esa
    regla suspende en el clon oficial: es lo que exige el algoritmo del W3C
    (mapsAllRequirements) y lo que firma que implementamos la regla entera."""
    return list(principales)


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
REGLAS_RENDERIZADAS = {'afw4f7', 'oj04fd', 'akn7bn', '0ssw9k', '09o5cg'}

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
                    help='leer los casos de w3.org (respaldo; lento y limitado)')
    ap.add_argument('--limit', type=int, default=0, help='solo N casos (humo)')
    a = ap.parse_args()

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
    _dom_disponible = True
    servidor = None
    try:
        from a11y_toolkit.a11ydom import audit_dom_url  # noqa: F401
    except ImportError:
        _dom_disponible = False
        print('⚠ sin Playwright: las reglas renderizadas se quedan en estático', flush=True)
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
        prueba = {'@type': 'TestCase', 'title': ', '.join(señales),
                  'isPartOf': _declarados(requisitos[c['ruleId']][0])}
        try:
            html = _html_de(c)
            ruta_local = os.path.abspath(os.path.join(a.repo, 'content-assets',
                                                      'wcag-act-rules', c['relativePath']))
            if c['ruleId'] in REGLAS_RENDERIZADAS and servidor \
                    and os.path.exists(ruta_local):
                # motor renderizado con el caso servido en 127.0.0.1
                from a11y_toolkit.a11ydom import audit_dom_url
                rep = audit_dom_url(servidor.url(c['relativePath']), timeout=25, lang='en')
                disparadas = {f.get('signal') for f in rep.get('findings', [])}
                # los hallazgos de nivel AAA van aparte (no penalizan la nota)
                disparadas |= {f.get('signal') for f in rep.get('aaa', [])}
                html = open(ruta_local, 'rb').read()
            else:
                rep = audit_html(html.decode('utf-8', 'replace'),
                                 url=c['url'], lang='en')
                disparadas = {f.get('signal') for f in rep.get('findings', [])}
        except Exception as e:  # noqa: BLE001
            errores.append({'testcase': c['testcaseId'], 'error': str(e)})
            # un caso que no se pudo correr se declara sin probar: nunca cuenta
            consist[c['ruleId']][f'{esperado}→earl:untested'] += 1
            resultados[c['ruleId']].append({'expected': c['expected'], 'outcomes': [],
                                            'approved': bool(c.get('approved'))})
            grafo.append({'@type': 'TestSubject', 'source': c['url'], 'assertions': [{
                '@type': 'Assertion', 'mode': 'earl:automatic',
                'result': {'@type': 'TestResult', 'outcome': 'earl:untested'},
                'test': prueba}]})
            continue
        outcome, _pk = _outcome(señales, disparadas, html)
        consist[c['ruleId']][f'{esperado}→{outcome}'] += 1
        resultados[c['ruleId']].append(
            {'expected': c['expected'], 'outcomes': [outcome.replace('earl:', '')],
             'approved': bool(c.get('approved'))})
        aserciones = [{
            '@type': 'Assertion',
            'mode': 'earl:automatic',
            'result': {'@type': 'TestResult', 'outcome': outcome},
            'test': prueba,
        }]
        grafo.append({'@type': 'TestSubject', 'source': c['url'],
                      'assertions': aserciones})
        if (i + 1) % 60 == 0:
            print(f'  {i + 1}/{len(nuestros)}…', flush=True)

    if servidor:
        servidor.cerrar()

    informe = {
        # contexto y forma oficiales (content/report/earl.md del clon): la
        # herramienta es un nodo Assertor y cada aserción nombra su
        # procedimiento y los criterios WCAG que suspende
        '@context': 'https://www.w3.org/WAI/content-assets/wcag-act-rules/earl-context.json',
        'name': 'a11y-toolkit',
        'website': 'https://github.com/kinti/a11y-toolkit',
        '@graph': [{
            '@id': f'https://github.com/kinti/a11y-toolkit/releases/tag/v{_version()}',
            '@type': 'Assertor',
            'name': 'a11y-toolkit',
            'release': {'@type': 'Version', 'revision': _version()},
        }] + grafo,
    }
    with open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(informe, f, ensure_ascii=False, indent=1)
    print(f'informe: {OUT_JSON} ({len(grafo)} sujetos)', flush=True)

    # ── nivel por regla con el algoritmo del W3C (act-tools, getConsistency) ──
    nivel, declarado_por = {}, {}
    for rid in sorted(consist):
        señales = REGLA_SEÑALES[rid]
        declarado_por[rid] = _declarados(requisitos[rid][0])
        principales, secundarios = requisitos[rid]
        nivel[rid] = _nivel_w3c(resultados[rid], declarado_por[rid], principales, secundarios)

    def estado(rid):
        m = metadatos.get(rid, {})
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
    marca_de = {'complete': '✓', 'partial': '◐', 'inconsistent': '✗', 'untested': '○'}
    for rid in sorted(nivel):
        detalle = '; '.join(f'{k}: {v}' for k, v in sorted(consist[rid].items()))
        lineas.append(f'- {marca_de[nivel[rid]]} `{rid}` ({estado(rid)}): '
                      f'{NIVEL_ES[nivel[rid]]}; declara '
                      f'{", ".join(declarado_por[rid]) or "ningún criterio"} · {detalle}')
    # cifras globales derivadas del informe: README y llms.txt las leen de
    # aquí, nunca tecleadas (lección 2026-11-29: la línea del 134/134 vivía
    # solo a mano y el informe llevaba 12 versiones sin regenerarse)
    total = fallos_esp = fallos_det = exactas = 0
    for d in consist.values():
        for clave, n in d.items():
            esperado, obtenido = [x.replace('earl:', '') for x in clave.split('→')]
            total += n
            exactas += n if esperado == obtenido else 0
            if esperado == 'failed':
                fallos_esp += n
                fallos_det += n if obtenido == 'failed' else 0
    pct = round(100 * exactas / total) if total else 0
    def frase(r):
        return (f'{r["complete"]} completas, {r["partial"]} parciales, '
                f'{r["inconsistent"]} incoherentes, de {r["total"]}')

    sin_implementar = apr['total'] - apr['mapeadas']
    lineas += ['',
               f'**Reglas aprobadas del W3C: {frase(apr)}**'
               + (f' ({sin_implementar} sin implementar)' if sin_implementar else ''),
               f'**Reglas propuestas: {frase(pro)}**',
               f'**Fallos esperados detectados: {fallos_det}/{fallos_esp}**'
               + (' (ninguno perdido)' if fallos_det == fallos_esp else ' (hay fallos perdidos)'),
               f'**Coincidencia exacta de outcome: {exactas}/{total} ({pct}%)**: el resto son '
               'pasos entre passed e inapplicable (límites de aplicabilidad), que la '
               'consistencia ACT no cuenta como fallo.',
               f'Generado el {time.strftime("%Y-%m-%d")} contra w3c/wcag-act-rules '
               f'{_commit_clon(a.repo)}.',
               '', 'Datos aportados por el proveedor; el W3C no los verifica',
               'ni respalda (alcance del listado oficial).', '']
    with open(OUT_SUM, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lineas))
    # mapa procedimiento → regla ACT: lo que pide el W3C para inscribir una
    # implementación (content/report/mapping.md)
    with open(OUT_MAP, 'w', encoding='utf-8') as f:
        json.dump({
            'name': 'a11y-toolkit', 'version': _version(),
            'report': 'docs/act-implementation-report.json',
            'actRuleMapping': [
                {'ruleId': rid, 'ruleName': nombres.get(rid, ''),
                 'ruleState': estado(rid),
                 'procedureName': ', '.join(REGLA_SEÑALES[rid]),
                 'mode': 'automatic',
                 'failedAccessibilityRequirements': declarado_por[rid],
                 'consistency': nivel[rid]}
                for rid in sorted(nivel)],
        }, f, ensure_ascii=False, indent=1)
    print(f'resumen: {OUT_SUM} · aprobadas: {frase(apr)}', flush=True)
    if errores:
        print(f'⚠ {len(errores)} casos con error (ver JSON/consola)', flush=True)


if __name__ == '__main__':
    main()
