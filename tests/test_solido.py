#!/usr/bin/env python3
"""Invariantes de diseño — lo que debe ser cierto SIEMPRE, o el test grita.

Nació del análisis de fragilidad (2026-09): tres clases de bug se repitieron
porque nada obligaba a que fueran falsas. Aquí quedan clavadas:
  1. Catálogo de mensajes: es/en parejos, todo finding con _rem, CRIT parejo.
     (El KeyError 'input_img_alt_rem' already ocurrió una vez.)
  2. Versiones: pyproject == server.VERSION == server.json. (Derivaron a mano
     durante 10 releases.)
  3. Conteos: README/GIF dicen las tools y prompts que hay de verdad.
     (El barrido manual quemó dos sesiones.)
  4. Robustez: el auditor no crashea ante HTML hostil (fuzz determinista).
"""

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

# ---------- 1. catálogo ----------
from a11y_toolkit.a11yaudit import T, CRIT, audit_html  # noqa: E402
from a11y_toolkit.a11ydom import _TD  # noqa: E402

es, en = set(T['es']), set(T['en'])
assert es == en, f"catálogo desparejo: solo es={sorted(es-en)[:3]} solo en={sorted(en-es)[:3]}"
_hallazgo = {k for k in es
             if not k.endswith(('_rem', '_nota')) and k not in
             ('limits', 'interp', 'criteria', 'score_note', 'lightening', 'darkening',
              'no_post_copy', 'invalid_color', 'invalid_region', 'region_outside',
              'no_pixels', 'load_error', 'opaque_text', 'fetch_error',
              'rendered_reason', 'overlay_widgets_note', 'statement_note',
              'err_unparseable', 'err_too_big', 'err_incomplete_html', 'err_not_html',
              'err_redirect_blocked', 'err_tls_certificate', 'err_invalid_links')}   # diagnostic, not a finding
sin_rem = sorted(k for k in _hallazgo if f'{k}_rem' not in es)
assert not sin_rem, f"findings sin _rem (KeyError al emitir): {sin_rem}"
assert set(CRIT['es']) == set(CRIT['en']), 'CRIT desparejo es/en'
# enlace oficial Understanding por criterio (5.12): el catálogo nunca queda
# con un criterio sin su fuente en w3.org
from a11y_toolkit.a11ycrit import _UNDERSTANDING, _C, _SIGNAL_CRIT, criterion as _crit  # noqa: E402
_sin_link = [c for c in _C if c not in _UNDERSTANDING]
assert not _sin_link, f'criterios sin enlace Understanding: {_sin_link}'
# biblia COMPLETA: los 86 criterios de WCAG 2.2 (A/AA/AAA) contra la fuente
# canónica ingesta da (w3c/wcag, snapshot generado por scripts/wcag22_ingest.py)
_sc_src = json.load(open(os.path.join(ROOT, 'docs', 'wcag22-criteria-source.json'),
                         encoding='utf-8'))['criteria']
_fuente = {s['num']: s['level'] for s in _sc_src}
assert len(_fuente) == 86 and len(_C) == 86, f'biblia incompleta: fuente {len(_fuente)}, catálogo {len(_C)}'
_des = {c: v[0] for c, v in _C.items() if c in _fuente and _fuente[c] != v[0]}
assert not _des, f'niveles ≠ fuente canónica: {_des}'
assert set(_C) == set(_fuente), 'el catálogo y la fuente canónica divergen'
_r = _crit('1.4.3', 'en')
assert _r['understanding'].startswith('https://www.w3.org/WAI/WCAG22/Understanding/') and _r['understanding'].endswith('.html')

# 5.12: mapa señal→criterio sincronizado con los puntos de emisión que el regex
# alcanza (llamadas add() y dicts literales) — una señal así emitida sin entrada
# (o con criterio cambiado) rompe la suite. Emisiones multi-línea o de clave
# variable (target_small, vtt_*) se mantienen manualmente y se listan abajo.
import glob as _glob
import re as _re
_CODE = _re.compile(r"(?:\.get\('|'criterion':\s*'|,\s*')([\d]\.[\d]{1,2}\.[\d]{1,2})")
_derivado = {}
for _f in _glob.glob(os.path.join(ROOT, 'a11y_toolkit', '*.py')):
    _lineas = open(_f, encoding='utf-8').read().splitlines()
    for _i, _l in enumerate(_lineas):
        for _m in _re.finditer(r"(?:_add_ej|_add|add_ej|add|_agrega|agrega)\(\s*(?:findings|hallazgos)?\s*,?\s*(?:lang\s*,\s*)?[^,]*,\s*'([\d.]+)'\s*,\s*'([a-z0-9_]+)'", _l):
            _derivado[_m.group(2)] = _m.group(1)
        for _m in _re.finditer(r"'signal':\s*'([a-z0-9_]+)'", _l):
            _antes = _CODE.findall(' '.join(_lineas[max(0, _i-4):_i]) + ' ' + _l[:_m.start()])
            _despues = _CODE.findall(_l[_m.end():] + ' ' + ' '.join(_lineas[_i+1:_i+3]))
            if _antes:
                _derivado[_m.group(1)] = _antes[-1]
            elif _despues:
                _derivado[_m.group(1)] = _despues[0]
        for _m in _re.finditer(r"'([a-z0-9_]{5,45})':\s*\('([\d.]+)',\s*'(?:high|medium|low)'", _l):
            _derivado[_m.group(1)] = _m.group(2)
assert set(_derivado) <= set(_SIGNAL_CRIT), (
    f'señales emitidas fuera del mapa: {sorted(set(_derivado) - set(_SIGNAL_CRIT))[:5]}')
_div = [(k, _derivado[k], _SIGNAL_CRIT[k]) for k in _derivado if _SIGNAL_CRIT[k] != _derivado[k]]
assert not _div, f'señal→criterio divergente entre código y mapa: {_div[:5]}'
# emisiones no derivables por regex (multi-línea/clave variable) — mantenimiento manual
for _manual in ('target_small', 'vtt_malformed', 'vtt_overlap', 'vtt_too_fast'):
    assert _manual in _SIGNAL_CRIT, f'señal manual {_manual} perdida del mapa'
# toda señal con regla ACT present criterio, y las URLs/status son honestos
from a11y_toolkit.a11yact import ACT_MAP, act_rules_for
_sin = sorted(set(ACT_MAP) - set(_SIGNAL_CRIT))
assert not _sin, f'señales ACT sin criterio: {_sin}'
for _senal in ACT_MAP:
    for _r in act_rules_for(_senal):
        assert _r['url'].startswith('https://www.w3.org/WAI/standards-guidelines/act/rules/') and _r['url'].endswith('/')
        assert _r['status'] in ('published', 'proposed', 'retired')
        if _r['status'] != 'published':
            assert _r['url'].endswith('/proposed/'), 'las no publicadas se citan bajo /proposed/'

# 5.13: MODES_BY_CRITERION re-derivada de los puntos de emisión — la tabla de
# cobertura por modo que el pack de evidencia usa para not-run/not-flagged
# (revisión externa 2026-11-22: la atribución de cobertura tiene que nacer del
# código, no de la fe). Estático por fichero, especializados por FUNCIÓN.
from a11y_toolkit.a11ycrit import MODES_BY_CRITERION as _MODES

def _emisiones(nombre_fichero):
    """[(funcion, señal)] de un módulo — add/add_ej multilínea y 'signal': literales."""
    lineas = open(os.path.join(ROOT, 'a11y_toolkit', nombre_fichero),
                  encoding='utf-8').read().splitlines()
    texto = '\n'.join(lineas)
    pares = []
    pat_add = _re.compile(
        r"(?:_add_ej|_add|add_ej|add|_agrega|agrega)\(\s*(?:findings\s*,\s*)?"
        r"(?:hallazgos\s*,\s*)?(?:lang\s*,\s*)?'(?:high|medium|low)'"
        r"[^()]*?,\s*'([\d.]+)',\s*'([a-z0-9_]+)'", _re.S)
    for m in pat_add.finditer(texto):
        linea = texto[:m.start()].count('\n')
        pares.append((_funcion_en(lineas, linea, nombre_fichero), m.group(2), m.group(1)))
    pat_sig = _re.compile(r"'signal':\s*'([a-z0-9_]+)'")
    for m in pat_sig.finditer(texto):
        linea = texto[:m.start()].count('\n')
        ctx = ' '.join(lineas[max(0, linea - 4):linea + 3])
        codigos = _CODE.findall(ctx)
        if codigos:
            pares.append((_funcion_en(lineas, linea, nombre_fichero), m.group(1), codigos[-1]))
    return pares

_FUNC_CACHE = {}
def _funcion_en(lineas, n, fichero=''):
    clave = (fichero, n)
    if clave not in _FUNC_CACHE:
        actual = 'top'
        for i in range(min(n + 1, len(lineas))):
            m = _re.match(r'^def (\w+)', lineas[i])
            if m:
                actual = m.group(1)
        _FUNC_CACHE[clave] = actual
    return _FUNC_CACHE[clave]

_esperado = {}
def _cubre(crit, modo):
    if crit in {c for c in _C if _C[c][0] in ('A', 'AA')}:
        _esperado.setdefault(crit, set()).add(modo)

# estático: TODO a11yaudit salvo evaluate_site → static+site (el crawl son
# páginas estáticas; un 'site' aplanado también las limpia); evaluate_site → site
for fn, sig, crit in _emisiones('a11yaudit.py'):
    if sig not in _SIGNAL_CRIT:
        continue
    if fn == 'evaluate_site':
        _cubre(crit, 'site')
    else:
        _cubre(crit, 'static')
        _cubre(crit, 'site')
# a11ydom por función: el bloque compartido (audit_dom) re-ejecuta el
# repertorio estático sobre el DOM vivo → 'rendered'; cada especializado, el suyo
_FUNC_MODO = {'audit_dom': 'rendered', 'audit_keyboard': 'keyboard',
              'audit_forms': 'forms', 'audit_hover': 'hover',
              'audit_reflow': 'reflow', 'audit_forced_colors': 'forced-colors',
              'audit_reduced_motion': 'reduced-motion'}
for fn, sig, crit in _emisiones('a11ydom.py'):
    if sig in _SIGNAL_CRIT and fn in _FUNC_MODO:
        _cubre(crit, _FUNC_MODO[fn])
_cubre('2.5.8', 'rendered')   # target_small: clave variable, no derivable por regex
for fn, sig, crit in _emisiones('a11yscroll.py'):
    if sig in _SIGNAL_CRIT:
        _cubre(crit, 'scroll')
# journey: el catálogo de fricción del locale ES su superficie de señal (el
# veredicto mapea patrón→criterio desde locales/<lang>.json — no hay puntos
# de emisión add() que escanear)
_journey_cat = json.load(open(os.path.join(ROOT, 'a11y_toolkit', 'locales', 'en.json'),
                              encoding='utf-8')).get('journey', {})
for _jkey, _jval in _journey_cat.items():
    if isinstance(_jval, list) and isinstance(_jval[0], str):
        _cubre(_jval[0], 'journey')
# (4ª pasada: los tres que se colaron sin señal mapeada — 1.2.5/1.4.11/3.2.4
# — cayeron de la tabla y del claim público del README; bijección EXACTA)
_tabla = {c: set(m) for c, m in _MODES.items()}
assert _tabla == _esperado, (
    f'MODES_BY_CRITERION diverge de los puntos de emisión: '
    f'faltan={ {c: sorted(m) for c, m in _esperado.items() if _tabla.get(c) != m} } '
    f'sobran={ {c: sorted(m) for c, m in _tabla.items() if _esperado.get(c) != m} }')

# lo mismo para el catálogo del modo renderizado
for lang in ('es', 'en'):
    pass  # _TD comparte claves por diseño; la paridad de T already lo cubre
assert set(_TD['es']) == set(_TD['en']), 'catálogo DOM desparejo'

# ---------- 2. versiones ----------
from a11y_toolkit import server  # noqa: E402
pp = re.search(r'version = "([\d.]+)"', open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8").read()).group(1)
sj = json.load(open(os.path.join(ROOT, 'server.json')))['version']
assert pp == server.VERSION == sj, f'versión derivada: pyproject={pp} server={server.VERSION} server.json={sj}'

# ---------- 3. conteos en las superficies públicas ----------
readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
m_intro = re.search(r'(\d+) MCP tools, (\d+) prompts and a skill', readme)
m_tabla = re.search(r'The tools \((\d+)\)', readme)
assert m_intro and int(m_intro.group(1)) == len(server.TOOLS), f'README intro dice {m_intro and m_intro.group(1)}, hay {len(server.TOOLS)}'
assert int(m_intro.group(2)) == len(server._PROMPTS), f'README prompts: {m_intro.group(2)} vs {len(server._PROMPTS)}'
assert m_tabla and int(m_tabla.group(1)) == len(server.TOOLS), f'README tabla: {m_tabla and m_tabla.group(1)} vs {len(server.TOOLS)}'
vis = open(os.path.join(ROOT, 'docs', 'gen-visuals.py'), encoding='utf-8').read()
# el banner del GIF se deriva de server.TOOLS (drift imposible): el pin exige
# la derivación misma, no el número — un literal aquí volvería a caducar
assert '{len(_server.TOOLS)} tools · {len(_server._PROMPTS)} prompts' in vis, \
    'el banner del GIF debe derivarse de server.TOOLS/_PROMPTS en docs/gen-visuals.py'
# la imagen social lleva el mismo conteo: nada tecleado a mano (convivió un
# «23 MCP tools» fijo con un GIF que ya derivaba el número)
assert not re.search(r'<b>\d+</b> (MCP tools|prompts)', vis), \
    'docs/gen-visuals.py: el conteo de la imagen social debe salir de server.TOOLS/_PROMPTS'
# y los visuales GENERADOS tienen que estar al día: `make visual` deja el
# conteo en docs/visuals.json. Derivar el número no bastó: el GIF siguió
# diciendo «35 tools · 6 prompts» semanas después de haber 37 y 5.
with open(os.path.join(ROOT, 'docs', 'visuals.json'), encoding='utf-8') as _vf:
    _vis = json.load(_vf)
assert (_vis['tools'], _vis['prompts']) == (len(server.TOOLS), len(server._PROMPTS)), \
    f'docs/demo.gif y docs/social-preview.png están viejos (generados con ' \
    f'{_vis["tools"]} tools · {_vis["prompts"]} prompts, hay ' \
    f'{len(server.TOOLS)} · {len(server._PROMPTS)}): corre `make visual`'
doc_server = server.__doc__
assert all(t['name'] in doc_server for t in server.TOOLS), 'docstring del server incompleto'

# superficies con conteo no generadas (AGENTS, reglas Cursor/VS Code, npm,
# plugin.json y npm/README — ronda 4: TODO "NN tools" debe decir el número
# real, también hacia ABAJO: un 34/33 huérfano pasaba el <= )
for _path in ('AGENTS.md', os.path.join('rules', 'a11y-toolkit.mdc'),
              os.path.join('npm', 'package.json'), 'plugin.json',
              os.path.join('npm', 'README.md')):
    _txt = open(os.path.join(ROOT, _path), encoding='utf-8').read()
    _nums = {int(_n) for _n in re.findall(r'(\d+) (?:Mcp |MCP |)tools', _txt)}
    assert _nums == {len(server.TOOLS)}, \
        f'{_path} dice tools={_nums}, hay {len(server.TOOLS)} — conteo exacto'

# README.es: tabla hermana — las 37 tools presentes y el conteo exacto
# (ronda 4: la tabla es manual y ninguna superficie la vigilaba)
_es = open(os.path.join(ROOT, 'README.es.md'), encoding='utf-8').read()
_missing_es = [t['name'] for t in server.TOOLS if f'`{t["name"]}`' not in _es]
assert not _missing_es, f'README.es sin filas para: {_missing_es[:5]}'
_es_nums = {int(_n) for _n in re.findall(r'(\d+) herramientas', _es)}
assert _es_nums <= {len(server.TOOLS)}, f'README.es dice {_es_nums} herramientas'
assert 'a11y_scope' in open(os.path.join(ROOT, 'skills', 'a11y-toolkit', 'SKILL.md'),
                            encoding='utf-8').read(), 'la skill no conoce a11y_scope'

# ---------- 3b. tool schema hygiene (the Glama/TDQS penalties, pinned) ----------
for _t in server.TOOLS:
    for _p, _d in _t['inputSchema'].get('properties', {}).items():
        assert _d.get('description'), f"{_t['name']}.{_p} lacks a description"
    assert ' — ' in _t['description'] or _t['name'] == 'a11y_badge', \
        f"{_t['name']} lacks sibling-routing guidance"
    for _k in ('title', 'annotations'):
        assert _t.get(_k), f"{_t['name']} lacks {_k}"

# ---------- 3c. conteos normativos WCAG 2.2 (fijados contra deriva) ----------
from a11y_toolkit.a11ycrit import _C as _CAT, _EFFORT, effort  # noqa: E402
from a11y_toolkit.a11yevidence import MANUAL_AA, build_pack  # noqa: E402
from a11y_toolkit.a11yjourney import _J  # noqa: E402

# el conjunto A/AA normativo (w3.org/TR/WCAG22; 4.1.1 retirado; 3.2.6 y 3.3.7 son A)
_NORM_A = {'1.1.1', '1.2.1', '1.2.2', '1.2.3', '1.3.1', '1.3.2', '1.3.3', '1.4.1', '1.4.2',
           '2.1.1', '2.1.2', '2.1.4', '2.2.1', '2.2.2', '2.3.1', '2.4.1', '2.4.2', '2.4.3',
           '2.4.4', '2.5.1', '2.5.2', '2.5.3', '2.5.4', '3.1.1', '3.2.1', '3.2.2', '3.2.6',
           '3.3.1', '3.3.2', '3.3.7', '4.1.2'}
_NORM_AA = {'1.2.4', '1.2.5', '1.3.4', '1.3.5', '1.4.3', '1.4.4', '1.4.5', '1.4.10', '1.4.11',
            '1.4.12', '1.4.13', '2.4.5', '2.4.6', '2.4.7', '2.4.11', '2.5.7', '2.5.8', '3.1.2',
            '3.2.3', '3.2.4', '3.3.3', '3.3.4', '3.3.8', '4.1.3'}
_NORM = _NORM_A | _NORM_AA
assert len(_NORM) == 55 and len(_NORM_A) == 31 and len(_NORM_AA) == 24, 'fixture normativo corrupto'
_aa = {k for k, v in _CAT.items() if v[0] in ('A', 'AA')}
assert _aa == _NORM, f'catálogo A/AA ≠ normativo: {sorted(_aa ^ _NORM)}'
_nivel_mal = {k: (_CAT[k][0], 'AA' if k in _NORM_AA else 'A') for k in _NORM
              if _CAT[k][0] != ('AA' if k in _NORM_AA else 'A')}
assert not _nivel_mal, f'levels ≠ normativo: {_nivel_mal}'
assert not ({m.split(' ')[0] for m in MANUAL_AA} - _NORM), 'MANUAL_AA removed del conjunto A/AA'
assert set(_EFFORT) == _NORM, 'la tabla de esfuerzo debe cubrir exactamente los 55 A/AA'
assert effort('1.4.3')['class'] == 'MAX' and effort('9.9.9') is None
assert set(_J['es']) == set(_J['en']), 'catálogo journey desparejo'
assert all(_J['es'][k][0] == _J['en'][k][0] and _J['es'][k][1] == _J['en'][k][1] for k in _J['en']), 'journey: criterion/severidad divergen'
from collections import Counter  # noqa: E402
_dist = Counter(c for c, _ in _EFFORT.values())
assert _dist == Counter({'MIN': 23, 'MED': 19, 'MAX': 13}), f'distribución de esfuerzo derivó: {dict(_dist)}'
# (4ª pasada): el claim nace de las señales EMITIDAS, no de la esperanza —
# 48 reales; los tres sin señal mapeada (1.2.5/1.4.11/3.2.4) viven en manual
assert '50 of 55 A/AA criteria carry at least one automated signal (91%)' in readme, 'claim de cobertura en README'
assert '1.2.5, 1.3.1' not in readme and '3.2.1–3.2.4' not in readme, 'la tabla vuelve a reclamar lo sin señal'
_tools_doc = open(os.path.join(ROOT, 'docs', 'tools.md'), encoding='utf-8').read()
_faltan_tabla = [t['name'] for t in server.TOOLS if f'[`{t["name"]}`](docs/tools.md' not in readme]
assert not _faltan_tabla, f'tools sin fila en la tabla del README: {_faltan_tabla}'
_faltan_doc = [t['name'] for t in server.TOOLS if f'#### `{t["name"]}`' not in _tools_doc]
assert not _faltan_doc, f'tools sin entry completa en docs/tools.md: {_faltan_doc}'
_faltan_prompts = [p2['name'] for p2 in server._PROMPTS if f'`{p2["name"]}`' not in readme]
assert not _faltan_prompts, f'prompts sin entry en README: {_faltan_prompts}'
assert 'of 54' not in readme and '94%' not in readme, 'quedan restos del conteo antiguo en README'
# pack de evidencia: las 55 filas conservan su clase, el pack no ofrece duraciones
_pack = build_pack([{'mode': 'static', 'url': 'https://t', 'score': 90, 'findings': []}])
assert _pack['format'] == 'a11y-evidence-pack/3'
assert len(_pack['criteria']) == 55, f'matriz del pack: {len(_pack["criteria"])} rows'
assert all(set(m['effort']) == {'class', 'why'} for m in _pack['criteria'])
assert _pack['effort_pending']['by_class'] == {
    'MIN': {'criteria': 23}, 'MED': {'criteria': 19}, 'MAX': {'criteria': 13}}
assert 'total_minutes' not in _pack['effort_pending']


# ---------- 3d. ARCHITECTURE.md: el mapa no puede derivar ----------
_mapa = open(os.path.join(ROOT, 'docs', 'ARCHITECTURE.md'), encoding='utf-8').read()
_mods = [f[:-3] for f in os.listdir(os.path.join(ROOT, 'a11y_toolkit'))
         if f.endswith('.py') and f != '__init__.py']
_sin_mapa = [m for m in _mods if f'`{m}.py`' not in _mapa]
assert not _sin_mapa, f'módulos ausentes del mapa (docs/ARCHITECTURE.md): {_sin_mapa}'
assert 'D12' in _mapa and 'T12' in _mapa, 'el mapa perdió secciones (decisiones/trampas)'
assert f'{len(server.TOOLS)} tools' in _mapa or f'{len(server.TOOLS)} MCP' in _mapa, 'el mapa no refleja el conteo de tools'

# ---------- 4. fuzz determinista: HTML hostil no crashea ----------
HOSTILES = [
    '<html><body><p' * 40 + 'x',                       # anidamiento roto
    '<a href="' + 'x' * 5000 + '">l</a>',              # atributo gigante
    '<div aria-labelledby="a b c d e">',               # refs vacías
    '<ul><li><ul><li><div>' * 30,                      # listas profundas sin cerrar
    '<img src=x alt=',                                 # atributo cortado
    '<table><tr><td>' + 'cell' * 2000,                # tabla enorme sin cerrar
    '\x00\x01<html><body>binario',                     # bytes de control
    '<h1><h2><h3><h4><h5><h6><h7>skip',                # h7 inexistente
    '<label for="a"><label for="a"><input id="a">',    # labels anidados
    '<div onclick="f()" role="bottun" aria-hidden="si">',  # sopa de atributos
    '',                                                # vacío
    '<html lang="' + 'e' * 300 + '">',                 # lang absurdo
    '<html><body><div role>texto</div></body></html>',     # atributo sin valor (HTML5 válido)
    '<html><head><title>t</title><meta name></head><body><p>x</p></body></html>',
    '<div role="heading" aria-level="cero">h</div>',   # aria-level basura: jamás tira el parse
    '<div role="button" aria-label="x" role="link">dup</div>',  # atributo duplicado
]
for h in HOSTILES:
    r = audit_html(h, lang='en')
    assert isinstance(r, dict) and ('findings' in r or 'error' in r), f'crasheó con: {h[:40]!r}'
# un atributo sin valor (HTML5 VÁLIDO) JAMÁS convierte la auditoría entera en
# error: 3 MB de página no mueren por un <div role> — el bug exterior de 2026-11
for _v in ('<html><body><div role>texto</div></body></html>',
           '<html><head><title>t</title><meta name></head><body><p>x</p></body></html>',
           '<div role="heading" aria-level="cero">h</div>'):
    _r = audit_html(_v, lang='en')
    assert 'error' not in _r, f'un atributo hostil tiró el informe: {_v[:40]!r} → {_r.get("error")}'

# el diff de snapshots con JSON malformado no traza (vía CLI sí; vía API lanza
# ValueError controlado por el servidor — aquí solo la garantía del auditor)

# ---------- 4b. gramática 3.9 en f-strings (la lección de v5.18.0) ----------
# Una barra invertida DENTRO de las llaves de un f-string compila en 3.12+ y
# es SyntaxError en el suelo del producto (3.9): v5.18.0 llegó a PyPI roto
# para ≤3.11 y solo lo cazó el CI. En 3.12+ los tokens del f-string permiten
# verlo; en <3.12 el propio intérprete habría reventado antes de llegar aquí.
if sys.version_info >= (3, 12):
    import io
    import tokenize

    def _backslash_en_llaves_fstring(src):
        prof = 0
        hallazgos = []
        try:
            toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
        except (tokenize.TokenError, SyntaxError) as _e:
            # un fichero del repo que ni siquiera tokeniza está roto de por sí:
            # se denuncia, no se da por limpio
            return [f'no tokeniza: {type(_e).__name__}: {_e}']
        for tok in toks:
            if tok.type == tokenize.FSTRING_START:
                prof += 1
            elif tok.type == tokenize.FSTRING_END:
                prof -= 1
            elif prof > 0 and tok.type == tokenize.STRING and '\\' in tok.string:
                hallazgos.append(tok.line.strip()[:80])
        return hallazgos

    # el detector detecta: la línea culpable de v5.18.0 debe dar positivo
    assert _backslash_en_llaves_fstring(
        'x = f"{len(re.findall(r"<input\\b", h))} texto"'), \
        'el detector de barras en f-strings dejó de detectar'
    # se revisa TODO el Python del repo, no solo el paquete: la misma barra en
    # una suite de test compila en el portátil (3.12+), pasa `make test` y
    # tira el CI en 3.9-3.11 antes de ejecutar una sola suite
    for _d in ('a11y_toolkit', 'tests', 'bench', 'scripts', 'docs'):
        _dir = os.path.join(ROOT, _d)
        assert os.path.isdir(_dir), f'{_d}/ ya no existe: actualizar la lista del guardián'
        for _f in sorted(os.listdir(_dir)):
            if not _f.endswith('.py'):
                continue
            with open(os.path.join(_dir, _f), encoding='utf-8') as _fh:
                _malas = _backslash_en_llaves_fstring(_fh.read())
            assert not _malas, \
                (f'{_d}/{_f}: {_malas[:2]} '
                 '(barra invertida dentro de llaves de f-string, SyntaxError <3.12, '
                 'o fichero que no tokeniza)')
    # y el guardián mira de verdad las carpetas nuevas: la línea que rompió el
    # CI en 3.10 (un test nuevo) tiene que dar positivo aquí
    assert _backslash_en_llaves_fstring(
        "f'<img src=\"p{i}.png\"{\"\" if i in broken else \" alt=\\\"pic\\\"\"}>'"), \
        'el guardián dejó de ver la barra dentro de un f-string de test'
    print('  gramática 3.9: sin barras en llaves de f-string (paquete, tests, bench, scripts, docs) ✓')

# ---------- 5. higiene: lo interno no entra en el repo público ----------
# 2026-10: .zcodeignore (fichero que el editor escribe en el workspace y que
# lista rutas internas) viajó barrida por git add -A en 23 releases, desde
# v4.0.1. Clavado: no vuelve a trackearse, y el nombre de ninguna ubicación
# interna aparece en fichero trackeado alguno (el hook bloquea al commit).
_tracked = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout.split()
_tracked = [f for f in _tracked if os.path.isfile(os.path.join(ROOT, f))]
assert '.zcodeignore' not in _tracked, '.zcodeignore trackeada — git rm --cached .zcodeignore'
_aguja = b'a11y-' + b'drafts'  # partida: el propio test no contiene el literal que busca
for _f in _tracked:
    with open(os.path.join(ROOT, _f), 'rb') as _fh:
        assert _aguja not in _fh.read().lower(), f'nombre de ubicación interna publicado en {_f}'
# 5a. la misma higiene para cualquier término interno: COMENTARIOS del código
# incluidos (el repaso antes de publicar miraba CHANGELOG, readmes y docs, y
# unas etiquetas de trabajo se quedaron en fuentes y tests a través de varias
# versiones). La lista no puede vivir en este fichero sin publicarla: se lee
# de .git/a11y-internal-terms.txt (un término por línea, `#` = comentario),
# que git jamás trackea. Sin la lista la comprobación se omite CON AVISO
_terms = os.path.join(ROOT, '.git', 'a11y-internal-terms.txt')
_publico = [f for f in _tracked if not f.startswith(('bench/tetra-acl/', 'bench/results/'))]
if os.path.exists(_terms):
    _pat = []
    with open(_terms, encoding='utf-8') as _fh:
        for _ln in _fh:
            _ln = _ln.strip().lower()
            if _ln and not _ln.startswith('#'):
                _pat.append(_ln.encode())
    assert _pat, 'la lista de términos internos está vacía'
    _fugas = set()
    for _f in _publico:
        with open(os.path.join(ROOT, _f), 'rb') as _fh:
            _low = _fh.read().lower()
        if any(_t in _low for _t in _pat):
            _fugas.add(_f)
    # jamás imprimir el término: solo el fichero (la salida de un test es
    # pública en cuanto se pega en un issue o en un log de CI)
    assert not _fugas, f'términos internos en ficheros trackeados: {sorted(_fugas)[:8]}'
    print(f'  higiene: {len(_pat)} términos internos ausentes de {len(_publico)} ficheros trackeados ✓')
else:
    print('  higiene: AVISO, sin .git/a11y-internal-terms.txt (lista privada): término interno no comprobado')

# ---------- 5b. frontera de ficheros (la respuesta VERIFICADA al aviso
# "Filesystem access" de los escáneres de supply-chain): el motor no abre
# rutas absolutas propias ni toca el home del usuario — solo los argumentos,
# sus defaults documentados y el catálogo de locales empaquetado ----------
_frontera = []
for _f2 in sorted(os.listdir(os.path.join(ROOT, 'a11y_toolkit'))):
    if not _f2.endswith('.py'):
        continue
    with open(os.path.join(ROOT, 'a11y_toolkit', _f2), encoding='utf-8') as _fh2:
        for _i2, _l2 in enumerate(_fh2, 1):
            if ("open('/" in _l2 or 'open("/' in _l2 or "open('~" in _l2
                    or "open('~" in _l2 or 'expanduser' in _l2 or 'Path.home' in _l2):
                _frontera.append(f'{_f2}:{_i2}')
assert not _frontera, \
    f'open() con ruta absoluta/home fuera de la frontera declarada (SECURITY.md): {_frontera}'
print('  frontera de ficheros: cero rutas absolutas/own-home en open() ✓')

print('INVARIANTES OK ✓ (catálogo parejo, _rem completo, versiones alineadas, '
      f'conteos = {len(server.TOOLS)}+{len(server._PROMPTS)} en todas las superficies, '
      'fuzz hostil sin caídas, superficie interna limpia)')
