#!/usr/bin/env python3
"""Contraste mejorado, 1.4.6 (nivel AAA): regla ACT 09o5cg.

El nivel AAA no es obligatorio para conformar A/AA: INFORMA y NO penaliza.
La señal `contrast_enhanced_fail` sale solo para textos que cumplen 1.4.3
pero no llegan a 1.4.6 (7:1; 4,5:1 el grande) y va en `rep['aaa']`, una lista
de hallazgos con severidad 'info': `findings`, `summary` y `score` no cambian.

La sección 0 corre sin navegador; el resto se auto-omite sin Playwright o sin
Chromium (como test_dom). Fixtures propios, sin red (solo file://).
"""
import importlib.util
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit import a11ydom  # noqa: E402
from a11y_toolkit.a11yact import ACT_MAP  # noqa: E402
from a11y_toolkit.a11yaudit import audit_html, compute_score  # noqa: E402
from a11y_toolkit.a11ycrit import _C, _SIGNAL_CRIT, criterion  # noqa: E402
from a11y_toolkit.contrast import parse_color, ratio  # noqa: E402

SEÑAL = 'contrast_enhanced_fail'
FORMA = {'severity', 'criterion', 'signal', 'issue', 'remediation', 'count', 'paths', 'examples'}

# ── 0. sin navegador ────────────────────────────────────────────────────────
assert _SIGNAL_CRIT[SEÑAL] == '1.4.6'
assert criterion('1.4.6')['toolkit_signals'] == [SEÑAL], criterion('1.4.6')['toolkit_signals']
for _lg, _how in (('en', criterion('1.4.6', 'en')['how_to_check']),
                  ('es', criterion('1.4.6', 'es')['how_to_check'])):
    assert 'a11y_audit_dom' in _how, _how
assert 'rendered pass' in _C['1.4.6'][1]['en'][3] and '"aaa"' in _C['1.4.6'][1]['en'][3] \
    and 'without lowering the score' in _C['1.4.6'][1]['en'][3], _C['1.4.6'][1]['en'][3]
assert 'pase renderizado' in _C['1.4.6'][1]['es'][3] and '«aaa»' in _C['1.4.6'][1]['es'][3] \
    and 'sin bajar la nota' in _C['1.4.6'][1]['es'][3], _C['1.4.6'][1]['es'][3]

# catálogo: mismo par de placeholders en los dos idiomas; dice que cumple el
# mínimo y cuánto haría falta (7:1, o 4,5:1 si es grande)
LOCALES = {lg: json.load(open(os.path.join(ROOT, 'a11y_toolkit', 'locales', lg + '.json'), encoding='utf-8'))['dom']
           for lg in ('en', 'es')}
_ARGS = re.compile(r'\{([a-zA-Z_][a-zA-Z0-9_]*)\}')
for _k in (SEÑAL, SEÑAL + '_rem'):
    assert set(_ARGS.findall(LOCALES['en'][_k])) == set(_ARGS.findall(LOCALES['es'][_k])), _k
assert set(_ARGS.findall(LOCALES['en'][SEÑAL])) == {'n', 'det'}
for _txt in (LOCALES['en'][SEÑAL], LOCALES['en'][SEÑAL + '_rem'],
             LOCALES['es'][SEÑAL], LOCALES['es'][SEÑAL + '_rem']):
    assert '7:1' in _txt and ('4.5:1' in _txt or '4,5:1' in _txt), _txt
assert 'minimum contrast (1.4.3)' in LOCALES['en'][SEÑAL] and 'score' in LOCALES['en'][SEÑAL]
assert 'contraste mínimo (1.4.3)' in LOCALES['es'][SEÑAL] and 'nota' in LOCALES['es'][SEÑAL]

# regla ACT: la señal nueva le corresponde; la que suspende 4,5:1 suspende
# también 7:1 (texto plano y texto sobre imagen); el informe la mide en render
REGLA = ('09o5cg', 'Text has enhanced contrast')
assert ACT_MAP[SEÑAL] == [REGLA]
assert REGLA in ACT_MAP['contrast_fail'] and REGLA in ACT_MAP['contrast_image_fail']
assert ('afw4f7', 'Text has minimum contrast') in ACT_MAP['contrast_fail']
_spec = importlib.util.spec_from_file_location('act_report', os.path.join(ROOT, 'scripts', 'act_report.py'))
_ar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ar)
assert '09o5cg' in _ar.REGLAS_RENDERIZADAS and _ar._APLICA[SEÑAL] == rb'<html'
assert set(_ar.REGLA_SEÑALES['09o5cg']) == {'contrast_fail', 'contrast_image_fail', SEÑAL}

# agregación: siempre una lista; con datos, UN hallazgo con la forma de los de
# findings y severidad 'info'; score idéntico al de los mismos findings sin él
GRIS = {'fg': 'rgb(106,106,106)', 'bg': 'rgb(255,255,255)', 'large': False,
        'ratio': 5.41, 'n': 3, 'example': '#t'}
r = a11ydom.audit_dom({}, url='https://t/', lang='en')
assert r['aaa'] == [] and isinstance(r['aaa'], list)
r = a11ydom.audit_dom({'contrastEnhanced': [GRIS]}, url='https://t/', lang='en')
assert len(r['aaa']) == 1 and set(r['aaa'][0]) == FORMA, r['aaa']
_h = r['aaa'][0]
assert _h['severity'] == 'info' and _h['signal'] == SEÑAL and _h['count'] == 1, _h   # count = grupos, como contrast_fail
assert _h['criterion'] == '1.4.6 Contrast (Enhanced)' and _h['paths'] == ['#t'], _h
assert 'rgb(106,106,106) over rgb(255,255,255) → 5.41:1 (e.g. #t)' in _h['examples'], _h
assert 'meet the minimum contrast (1.4.3)' in _h['issue'] and '7:1' in _h['issue'], _h
assert _h['remediation'].endswith('(18 pt, or 14 pt bold).'), _h
# findings, summary y score son LOS MISMOS que sin el dato (no penaliza)
_base = a11ydom.audit_dom({}, url='https://t/', lang='en')
assert r['findings'] == _base['findings'] and r['summary'] == _base['summary'], (r['findings'], _base['findings'])
assert r['score'] == _base['score'] and SEÑAL not in {f['signal'] for f in r['findings']}
# en español, el mismo hallazgo
_h = a11ydom.audit_dom({'contrastEnhanced': [GRIS]}, url='https://t/', lang='es')['aaa'][0]
assert _h['criterion'] == '1.4.6 Contraste (mejorado)' and 'cumplen el contraste mínimo (1.4.3)' in _h['issue'], _h
assert 'sobre rgb(255,255,255)' in _h['examples'][0] and '(p. ej. #t)' in _h['examples'][0], _h

# sobre imagen/degradado (píxeles medidos): cumple AA y no AAA → en aaa;
# suspende AA → contrast_image_fail en findings y NADA en aaa
def _zona(worst, large=False):
    return {'example': '#z', 'fg': 'rgb(102,102,102)', 'large': large,
            'measured': {'worst_ratio': worst, 'area_passes_aa_normal_text_4_5': 60}}
r = a11ydom.audit_dom({'contrastMeasured': [_zona(5.0), _zona(2.0), _zona(3.5, True), _zona(8.0)]},
                      url='https://t/', lang='en')
assert [f['signal'] for f in r['findings'] if f['signal'].startswith('contrast')] == ['contrast_image_fail'], r['findings']
assert len(r['aaa']) == 1 and r['aaa'][0]['count'] == 2, r['aaa']
assert r['aaa'][0]['examples'] == ['#z (worst 5.0:1)', '#z (worst 3.5:1)'], r['aaa']
_solo_malo = a11ydom.audit_dom({'contrastMeasured': [_zona(2.0)]}, url='https://t/', lang='en')
assert r['score'] == _solo_malo['score'] and r['findings'] == _solo_malo['findings'], (r['score'], _solo_malo['score'])
# lo calculado y lo medido van en el MISMO hallazgo
r = a11ydom.audit_dom({'contrastEnhanced': [GRIS], 'contrastMeasured': [_zona(5.0)]}, url='https://t/', lang='en')
assert len(r['aaa']) == 1 and r['aaa'][0]['count'] == 2, r['aaa']

# es del pase RENDERIZADO: el estático jamás la emite; los iframes se fusionan
assert not any(f['signal'] == SEÑAL for f in audit_html(
    '<html lang="en"><body><p style="color:#6a6a6a">texto</p></body></html>')['findings'])
assert 'contrastEnhanced' in a11ydom._IFRAME_LISTS
print('0. sin navegador: mapa 1.4.6, catálogo es/en, ACT_MAP, informe ACT y forma de rep[aaa] ✓')

try:
    import playwright  # noqa: F401 — sonda de la dependencia real, como test_dom
    a11ydom._get_browser()   # arranque real: sin Chromium (ni otro navegador) no hay pase
except Exception as _e:  # noqa: BLE001 — sin Playwright, sin driver o sin navegador
    print(f'SKIP test_act_sprint_aaa (navegador): {type(_e).__name__}: {str(_e)[:80]}')
    sys.exit(0)

# cero red: la página auditada solo puede cargar file://, data: y about:
_con_prestamo = a11ydom._pooled_page


def _prestado_sin_red(nav, auth_state=None, **kw):
    page, close = _con_prestamo(nav, auth_state, **kw)
    page.route('**/*', lambda route: route.continue_()
               if route.request.url.split(':', 1)[0] in ('file', 'data', 'about') else route.abort())
    return page, close


a11ydom._pooled_page = _prestado_sin_red

TMP = tempfile.mkdtemp(prefix='a11y-aaa-')
IMG = 'data:image/gif;base64,R0lGODlhAQABAAAAACw='


def audit(name, body, lang='en'):
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<title>{name}</title></head><body><main><h1>{name}</h1>{body}</main></body></html>')
    path = os.path.join(TMP, name + '.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    rep = a11ydom.audit_dom_url('file://' + path, lang=lang)
    assert 'error' not in rep, rep.get('error')
    assert isinstance(rep.get('aaa'), list), rep.get('aaa')
    return rep


def aaa(rep):
    return [h for h in rep['aaa'] if h['signal'] == SEÑAL]


def contrastes(rep):
    return sorted(f['signal'] for f in rep['findings'] if f['signal'].startswith('contrast'))


# las parejas, calculadas con la misma función del motor
blanco = parse_color('#ffffff')
R = lambda c: round(ratio(parse_color(c), blanco), 2)  # noqa: E731
assert 4.5 < R('#6a6a6a') < 7 and R('#333') >= 7 and 3 < R('#808080') < 4.5 and R('#aaa') < 3, [R(c) for c in ('#6a6a6a', '#333', '#808080', '#aaa')]

# ── 1. sin texto no hay nada; con texto a 5,4:1 informa y la nota no cambia ──
vacia = audit('aaa_vacia', f'<img src="{IMG}" alt="" width="40" height="40"><hr>')
assert vacia['aaa'] == [] and vacia['score'] == 100, vacia
rep = audit('aaa_cinco', '<p id="t" style="color:#6a6a6a">Texto normal a 5,4:1</p>')
assert len(aaa(rep)) == 1 and contrastes(rep) == [], (rep['aaa'], rep['findings'])
_h = aaa(rep)[0]
assert set(_h) == FORMA and _h['severity'] == 'info' and _h['count'] == 1, _h
assert _h['examples'] == ['rgb(106,106,106) over rgb(255,255,255) → 5.41:1 (e.g. #t)'] and _h['paths'] == ['#t'], _h
assert rep['score'] == vacia['score'] == 100 and rep['summary'] == vacia['summary'], (rep['score'], rep['summary'])
rep = audit('aaa_doce', '<p id="t" style="color:#333">Texto a 12,6:1</p>')
assert rep['aaa'] == [] and contrastes(rep) == [], (rep['aaa'], rep['findings'])
print('1. texto normal a 5,4:1 → en aaa, no en findings, nota 100 igual que sin él; a 12,6:1 → nada ✓')

# ── 2. texto grande (24 px, o 19 px en negrita): 3,9:1 cumple 1.4.3, no 1.4.6 ──
for _nombre, _css in (('aaa_grande', 'font-size:24px'), ('aaa_negrita', 'font-size:19px;font-weight:700')):
    rep = audit(_nombre, f'<p id="t" style="color:#808080;{_css}">Texto grande</p>')
    assert len(aaa(rep)) == 1 and contrastes(rep) == [] and rep['score'] == 100, (rep['aaa'], rep['findings'])
    assert aaa(rep)[0]['examples'] == ['rgb(128,128,128) over rgb(255,255,255) → 3.95:1 (e.g. #t)'], rep['aaa']
# el mismo color a 23 px sin negrita NO es texto grande: suspende 1.4.3
rep = audit('aaa_pequeno', '<p id="t" style="color:#808080;font-size:23px">23 px sin negrita</p>')
assert rep['aaa'] == [] and contrastes(rep) == ['contrast_fail'], (rep['aaa'], rep['findings'])
print('2. texto grande a 3,9:1 → en aaa (24 px y 19 px negrita); a 23 px sin negrita es fallo 1.4.3 ✓')

# ── 3. suspende 1.4.3: contrast_fail en findings y NO duplicado en aaa ──────
rep = audit('aaa_dos', '<p id="t" style="color:#aaa">Texto a 2,3:1</p>')
assert rep['aaa'] == [] and contrastes(rep) == ['contrast_fail'], (rep['aaa'], rep['findings'])
assert rep['summary'] == {'high': 1, 'medium': 0, 'low': 0} and rep['score'] < 100, rep['summary']
# añadir un texto que solo incumple AAA no cambia ni la nota ni summary, ni
# siquiera en una página que ya suspende
mas = audit('aaa_dos_mas', '<p id="t" style="color:#aaa">Texto a 2,3:1</p>'
                           '<p id="u" style="color:#6a6a6a">Texto a 5,4:1</p>')
assert len(mas['aaa']) == 1 and mas['aaa'][0]['paths'] == ['#u'], mas['aaa']
assert mas['score'] == rep['score'] and mas['summary'] == rep['summary'], (mas['score'], rep['score'])
assert [f['signal'] for f in mas['findings']] == [f['signal'] for f in rep['findings']]
print('3. texto a 2,3:1 → contrast_fail en findings, nada en aaa; sumar un texto de solo AAA no mueve la nota ✓')

# ── 4. mezcla: cuenta solo lo que cumple el mínimo; las exclusiones de 1.4.3 ──
# valen también (desabilitado, display:none, aria-hidden)
rep = audit('aaa_mezcla',
            '<p id="uno" style="color:#6a6a6a">uno</p><p id="dos" style="color:#666">dos</p>'
            '<p id="tres" style="color:#aaa">tres</p><p id="cuatro" style="color:#333">cuatro</p>'
            '<p id="alfa" style="color:rgba(0,0,0,.6)">alfa</p>'
            '<div style="background:#fff"><p id="opacidad" style="color:#000;opacity:.6">opacidad</p></div>'
            '<button type="button" id="activo" style="color:#6a6a6a">activo</button>'
            '<button type="button" id="apagado" disabled style="color:#6a6a6a">apagado</button>'
            '<p id="oculto" style="color:#666;display:none">oculto</p>'
            '<p id="ninguno" style="color:#666" aria-hidden="true">para nadie</p>')
assert len(aaa(rep)) == 1 and contrastes(rep) == ['contrast_fail'], (rep['aaa'], rep['findings'])
_h = aaa(rep)[0]
# grupos: uno (5,41), dos (5,74), alfa y opacidad (negro al 60 %: mismo par, un grupo),
# y el botón activo (4,7 sobre el gris del navegador); tres (2,32) queda en contrast_fail
assert _h['count'] == 4, _h
assert [e.split(' (e.g. ')[1][:-1] for e in _h['examples']] == ['#uno', '#dos', '#alfa', '#activo'], _h
assert [e.split(' → ')[1].split(' (e.g.')[0] for e in _h['examples']] == ['5.41:1', '5.74:1', '5.74:1', '4.7:1'], _h
assert _h['paths'] == ['#uno', '#dos', '#alfa', '#activo'], _h
_fallo = next(f for f in rep['findings'] if f['signal'] == 'contrast_fail')
assert _fallo['examples'] == ['rgb(170,170,170) over rgb(255,255,255) → 2.32:1 (e.g. #tres)'], _fallo
print('4. mezcla: cuenta los que cumplen 1.4.3 (con alfa y opacidad); apagado, oculto y aria-hidden fuera ✓')

# ── 5. sombra del texto: misma tabla que 1.4.3, con los umbrales de 1.4.6 ───
# negro con sombra #888: contra la sombra da 5,9:1 (cumple 4,5:1, no 7:1);
# con sombra #999 da 7,4:1: cumple también
rep = audit('aaa_sombra', '<p id="t" style="color:#000;text-shadow:0 0 3px #888">Con sombra 5,9</p>'
            '<p id="u" style="color:#000;text-shadow:0 0 3px #999">Con sombra 7,4</p>')
assert len(aaa(rep)) == 1 and contrastes(rep) == [], (rep['aaa'], rep['findings'])
assert aaa(rep)[0]['examples'] == ['rgb(0,0,0) over rgb(136,136,136) → 5.92:1 (e.g. #t)'], rep['aaa']
print('5. sombra: contra la sombra 5,9:1 informa con la sombra como fondo; a 7,4:1 nada ✓')

# ── 6. sobre un degradado (píxeles medidos): cumple 1.4.3, no 1.4.6 ─────────
rep = audit('aaa_degradado', '<p id="t" style="color:#666;background:linear-gradient(to right,#fff,#0ff);'
                             'width:300px">Texto sobre degradado</p>')
assert len(aaa(rep)) == 1 and contrastes(rep) == [], (rep['aaa'], rep['findings'])
assert re.fullmatch(r'#t \(worst [4-6]\.\d+:1\)', aaa(rep)[0]['examples'][0]) and aaa(rep)[0]['paths'] == ['#t'], rep['aaa']
print('6. texto sobre degradado con peor razón entre 4,5 y 7 → en aaa, medido por píxeles ✓')

# ── 7. idioma, iframes y el retorno de error ────────────────────────────────
rep = audit('aaa_es', '<p id="t" style="color:#6a6a6a">Texto normal</p>', lang='es')
_h = rep['aaa'][0]
assert _h['criterion'] == '1.4.6 Contraste (mejorado)' and 'cumplen el contraste mínimo (1.4.3)' in _h['issue'], _h
assert 'sobre rgb(255,255,255)' in _h['examples'][0] and _h['remediation'].endswith('(18 pt, o 14 pt en negrita).'), _h
with open(os.path.join(TMP, 'hijo.html'), 'w', encoding='utf-8') as f:
    f.write('<!doctype html><html lang="en"><head><title>hijo</title></head><body>'
            '<p style="color:#666">texto del hijo</p></body></html>')
rep = audit('aaa_iframe', '<iframe src="hijo.html" title="hijo"></iframe>')
assert len(rep['aaa']) == 1 and rep['aaa'][0]['paths'] == ['iframe: body > p'], rep['aaa']
assert 'iframe: body > p' in rep['aaa'][0]['examples'][0], rep['aaa']
err = a11ydom.audit_dom_url('file://' + os.path.join(TMP, 'no-existe.html'))
assert 'error' in err and err['aaa'] == [], err
print('7. en español; el texto de un iframe se fusiona; el informe de error también lleva aaa=[] ✓')

a11ydom._close_pool()
print('OK test_act_sprint_aaa: contrast_enhanced_fail (1.4.6, ACT 09o5cg) informa en rep[aaa] '
      'sin tocar findings, summary ni score — positivo, umbral grande, no duplicado, vacío ✓')
