#!/usr/bin/env python3
"""Sprint ACT, reglas que se deciden en el pase RENDERIZADO: tres reglas
aprobadas del W3C. Fixtures propios (no copias de los casos oficiales); por
señal, un caso positivo, uno negativo y uno no aplicable:

  focus_invisible            2.4.7  oj04fd: basta UN píxel del viewport que
                                    cambie al enfocar, SEA DONDE SEA (fondo,
                                    padre, hermano): se mide con capturas
  iframe_taborder_excluded   2.1.1  akn7bn: iframe con tabindex negativo cuyo
                                    documento trae controles visibles
  scroll_region_unfocusable  2.1.1  0ssw9k: zona desplazable (overflow
                                    auto/scroll, más allá del padding) con
                                    contenido visible y nada enfocable dentro

La sección 0 (pines sin navegador) corre siempre; el resto se auto-omite si no
hay Playwright o ningún navegador (como test_dom). Sin red: solo file://.
"""
import importlib.util
import json
import os
import re
import sys
import tempfile
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit import a11ydom  # noqa: E402
from a11y_toolkit.a11ycrit import _SIGNAL_CRIT, MODES_BY_CRITERION  # noqa: E402
from a11y_toolkit.a11yact import ACT_MAP  # noqa: E402

# ── 0. sin navegador: mapa, catálogo, algoritmo y pines de fuente ────────────
assert _SIGNAL_CRIT['iframe_taborder_excluded'] == '2.1.1'
assert _SIGNAL_CRIT['scroll_region_unfocusable'] == '2.1.1'
assert _SIGNAL_CRIT['focus_invisible'] == '2.4.7'
# las dos señales nuevas nacen del pase renderizado (audit_dom): el modo tiene
# que estar declarado o el pack de evidencia cuenta 2.1.1 como no corrido
assert 'rendered' in MODES_BY_CRITERION['2.1.1'], MODES_BY_CRITERION['2.1.1']
# solo las reglas que llegan a «complete» con el banco se declaran. oj04fd lo
# está desde que el banco sirve el clon bajo /WAI/content-assets/ (su único
# caso failed carga el CSS con ruta raíz; abierto como file:// no salía)
assert ACT_MAP['iframe_taborder_excluded'] == [('akn7bn', 'Iframe with interactive elements is not excluded from tab-order')]
assert ACT_MAP['scroll_region_unfocusable'] == [('0ssw9k', 'Scrollable content can be reached with sequential focus navigation')]
assert ('oj04fd', 'Element in sequential focus order has visible focus') in ACT_MAP['focus_invisible']

LOCALES = {lg: json.load(open(os.path.join(ROOT, 'a11y_toolkit', 'locales', lg + '.json'), encoding='utf-8'))['dom']
           for lg in ('en', 'es')}
_ARGS = re.compile(r'\{([a-zA-Z_][a-zA-Z0-9_]*)\}')
for _s in ('iframe_taborder_excluded', 'scroll_region_unfocusable', 'scroll_region_native_focus'):
    for _lg in LOCALES:
        assert set(_ARGS.findall(LOCALES[_lg][_s])) == {'n', 'det'}, (_lg, _s)
        assert LOCALES[_lg][_s] and LOCALES[_lg][_s + '_rem'], (_lg, _s)
    assert set(_ARGS.findall(LOCALES['es'][_s])) == set(_ARGS.findall(LOCALES['en'][_s]))
    assert set(_ARGS.findall(LOCALES['es'][_s + '_rem'])) == set(_ARGS.findall(LOCALES['en'][_s + '_rem']))

# agregación: sin dato no acusa; con dato, severidad y texto en el idioma pedido
_vacio = a11ydom.audit_dom({}, url='https://t/', lang='en')['findings']
assert not any(h['signal'] in ('iframe_taborder_excluded', 'scroll_region_unfocusable') for h in _vacio), _vacio
_ifr = a11ydom.audit_dom({'iframeTabExcluded': ['#f [srcdoc] → a', '#g [src=x.html] → button']},
                         url='https://t/', lang='en')
_h = next(h for h in _ifr['findings'] if h['signal'] == 'iframe_taborder_excluded')
assert _h['severity'] == 'high' and _h['criterion'].startswith('2.1.1') and _h['count'] == 2, _h
assert '2 iframes taken out of the tab order' in _h['issue'] and '#f [srcdoc]' in _h['examples'][0], _h
_scr = a11ydom.audit_dom({'scrollUnfocusable': ['#z (240px)']}, url='https://t/', lang='es')
_h = next(h for h in _scr['findings'] if h['signal'] == 'scroll_region_unfocusable')
assert _h['severity'] == 'medium' and _h['criterion'].startswith('2.1.1'), _h
assert _h['issue'] == ('1 zonas desplazables que ni reciben el foco ni contienen nada que lo reciba: '
                       '#z (240px). Su contenido no se puede desplazar con el teclado.'), _h['issue']
assert 'tabindex' in _h['remediation'] and _h['remediation'].endswith('(2.1.1).'), _h
_base = a11ydom.audit_dom({}, lang='es')
_native = a11ydom.audit_dom({'scrollNativeFocus': ['#z (240px)'], 'scrollNativeFocusTotal': 24},
                            lang='es')
_h = next(h for h in _native['findings'] if h['signal'] == 'scroll_region_native_focus')
assert _h['severity'] == 'low' and _h['count'] == 24 and _h['examples'] == ['#z (240px)'], _h
assert 'navegadores compatibles' in _h['issue'] and 'Tab y las flechas' in _h['remediation'], _h
assert _native['score'] == _base['score'] - 2
assert 'scroll_region_native_focus' not in ACT_MAP

# aplicabilidad del informe ACT y reglas que se miden en renderizado
_spec = importlib.util.spec_from_file_location('act_report', os.path.join(ROOT, 'scripts', 'act_report.py'))
_ar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ar)
assert {'oj04fd', 'akn7bn', '0ssw9k'} <= _ar.REGLAS_RENDERIZADAS, _ar.REGLAS_RENDERIZADAS
assert all(r in _ar.REGLA_SEÑALES for r in ('akn7bn', '0ssw9k')), dict(_ar.REGLA_SEÑALES)
_rx = _ar._APLICA['focus_invisible']
for _html, _aplica in (('<a href="/x">l</a>', True), ('<span tabindex="0">l</span>', True),
                       ('<a tabindex="-1" href="/x">l</a>', False), ('<span>l</span>', False),
                       ('<button tabindex="-2">l</button>', False)):
    assert bool(re.search(_rx, _html.encode(), re.I)) == _aplica, (_html, _rx)
assert re.search(_ar._APLICA['iframe_taborder_excluded'], b'<iframe tabindex="-1" src="x.html">', re.I)
assert not re.search(_ar._APLICA['iframe_taborder_excluded'], b'<iframe tabindex="0" src="x.html">', re.I)
assert re.search(_ar._APLICA['scroll_region_unfocusable'], b'<div style="overflow-y:auto">', re.I)
assert not re.search(_ar._APLICA['scroll_region_unfocusable'], b'<div style="overflow:hidden">', re.I)
# pines de fuente: los helpers van EMPALMADOS una sola vez en cada guion
assert '/*__SEQHELPERS__*/' not in a11ydom._JS and a11ydom._JS.count('const visibleBox') == 1
assert '/*__SEQHELPERS__*/' not in a11ydom._JS_FRAME_OWNER and '/*__SEQHELPERS__*/' not in a11ydom._JS_FRAME_SEQ
assert 'const inSeqFocus' in a11ydom._JS_FRAME_SEQ and 'dialog:modal' in a11ydom._JS_FRAME_OWNER
print('0. sin navegador: mapa 2.1.1/2.4.7, modo rendered, catálogo es/en, agregación, '
      '_APLICA y empalme de helpers ✓')

try:
    import playwright  # noqa: F401 — sonda de la dependencia real, como test_dom
    a11ydom._get_browser()   # arranque real: sin Chromium (ni otro navegador) no hay pase
except Exception as _e:  # noqa: BLE001 — sin Playwright, sin driver o sin navegador
    print(f'SKIP test_act_sprint_r (navegador): {type(_e).__name__}: {str(_e)[:80]}')
    sys.exit(0)

# cero red: la página auditada solo puede cargar file://, data: y about:
_con_prestamo = a11ydom._pooled_page


def _prestado_sin_red(nav, auth_state=None, **kw):
    page, close = _con_prestamo(nav, auth_state, **kw)
    page.route('**/*', lambda route: route.continue_()
               if route.request.url.split(':', 1)[0] in ('file', 'data', 'about') else route.abort())
    return page, close


a11ydom._pooled_page = _prestado_sin_red

TMP = tempfile.mkdtemp(prefix='a11y-rendered-')
MIO = ('focus_invisible', 'focus_static_indicator', 'focus_not_focusable',
       'iframe_taborder_excluded', 'scroll_region_unfocusable')


def page(name, body, head=''):
    """Escribe el fixture y devuelve su file://."""
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<title>{name}</title>{head}</head><body><main><h1>{name}</h1>{body}</main></body></html>')
    path = os.path.join(TMP, name + '.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    return 'file://' + path


def audit(name, body, head='', lang='en'):
    return a11ydom.audit_dom_url(page(name, body, head), lang=lang)


def senales(report):
    return {h['signal']: h for h in report['findings'] if h['signal'] in MIO}


TEXTO = '<p>' + 'Texto de relleno que ocupa varias líneas dentro del contenedor. ' * 14 + '</p>'
LINEAS = 'línea de texto\n' * 8


# ── 1. focus_invisible (medio, 2.4.7 — ACT oj04fd) ───────────────────────────
# POSITIVO: outline:none y nada más cambia, ni en el enlace ni en ningún píxel
# del viewport (el segundo está debajo del pliegue: se mide al traerlo a pantalla)
r = senales(audit('foco_pos', '<a href="#a" id="x">enlace</a><div style="height:1500px"></div>'
                      '<a href="#b" id="y">otro</a>',
                  '<style>a:focus{outline:none}</style>'))
assert set(r) == {'focus_invisible'} and r['focus_invisible']['severity'] == 'medium', r
assert r['focus_invisible']['count'] == 2 and r['focus_invisible']['examples'] == ['#x', '#y'], r['focus_invisible']
# El giro permanece en la misma fase durante la comparación y luego se reanuda.
animated_url = page('focus_animated', '<div style="width:60px;height:60px;background:#c00;'
                    'animation:rotate 3s infinite"></div><a href="#a" id="x">enlace</a>',
                    '<style>@keyframes rotate{to{transform:rotate(1turn)}}a:focus{outline:none}</style>')
nav = a11ydom._get_browser()
animated_page, close_page = a11ydom._pooled_page(nav)
animation_states = []
pixels_changed = a11ydom._pixels_changed


def observe_animation(*args):
    animation_states.append(animated_page.evaluate('document.getAnimations()[0].playState'))
    return pixels_changed(*args)


try:
    animated_page.goto(animated_url)
    data = animated_page.evaluate(a11ydom._JS, a11ydom.MAX_EXAMPLES)
    with patch.object(a11ydom, '_pixels_changed', observe_animation):
        a11ydom._probe_focus_pixels(nav, animated_page, data)
    assert animation_states and set(animation_states) == {'paused'}, animation_states
    assert animated_page.evaluate('document.getAnimations()[0].playState') == 'running'
finally:
    close_page()
r = senales(a11ydom.audit_dom(data))
assert set(r) == {'focus_invisible'} and r['focus_invisible']['examples'] == ['#x'], r
print('1a. focus_invisible: outline:none sin nada más acusa (también bajo el pliegue, '
      'también con la página animada) ✓')

# NEGATIVO: el indicador no está en el outline del elemento y aun así se ve
r = senales(audit('foco_neg',
                  # cambio de fondo: antes salía como focus_invisible
                  '<a href="#a" id="fondo" class="sin">enlace</a>'
                  # el indicador lo pone un manejador en el PADRE
                  '<span id="papa" style="display:inline-block">'
                  '<a href="#b" id="hijo" style="outline:none"'
                  ' onfocus="papa.style.outline=\'3px solid navy\'"'
                  ' onblur="papa.style.outline=\'\'">hijo</a></span>'
                  # un cuadro HERMANO lejano se enciende con el foco
                  '<span id="lampara" style="display:inline-block;width:12px;height:12px"></span>'
                  '<a href="#c" id="lejos" style="outline:none"'
                  ' onfocus="lampara.style.background=\'navy\'"'
                  ' onblur="lampara.style.background=\'\'">lejos</a>'
                  # sombra y subrayado al enfocar, anillo del navegador, :focus-visible
                  '<button type="button" id="sombra">s</button>'
                  '<a href="#d" id="subrayado" class="sin">u</a><a href="#e" id="agente">a</a>'
                  '<a href="#f" id="visible" class="sin">v</a>'
                  # el careto de un campo sin anillo
                  '<input id="campo" aria-label="nombre">',
                  '<style>.sin:focus{outline:none}#fondo:focus{background:#ffd700}'
                  '#sombra:focus{outline:none;box-shadow:0 0 0 3px teal}'
                  '#subrayado:focus{text-decoration:underline wavy}'
                  '#visible:focus-visible{outline:3px solid fuchsia}</style>'))
assert not r, r
print('1b. focus_invisible NO acusa: cambio de fondo, indicador en el padre o en un hermano, '
      'sombra, subrayado, anillo del navegador, :focus-visible, careto ✓')

# NO APLICABLE: fuera del orden de foco secuencial, o sin nada enfocable
r = senales(audit('foco_na', '<a href="#a" tabindex="-1" style="outline:none">uno</a>'
                  '<a href="#b" tabindex="-2" style="outline:none">dos</a>'
                  '<span tabindex="-1" style="outline:none">tres</span>', ''))
assert not r, r
r = senales(audit('foco_na_vacio', '<p>solo texto</p><span tabindex="-1">x</span>'))
assert not r, r
# la reseña de decoración permanente se mantiene: un borde que estaba y sigue
# igual NO es indicador (aunque algún píxel cambie… aquí no cambia ninguno)
r = senales(audit('foco_borde', '<button type="button" id="x" style="border:2px solid #333;outline:none">b</button>'))
assert set(r) == {'focus_static_indicator'} and r['focus_static_indicator']['severity'] == 'low', r
# …pero si al enfocar algo cambia en otro sitio, el borde permanente no se reseña
r = senales(audit('foco_borde_luz', '<span id="l" style="display:inline-block;width:10px;height:10px"></span>'
                  '<button type="button" id="x" style="border:2px solid #333;outline:none"'
                  ' onfocus="l.style.background=\'navy\'" onblur="l.style.background=\'\'">b</button>'))
assert not r, r
print('1c. focus_invisible NO aplica: tabindex -1/-2, sin enfocables; el borde permanente '
      'sigue siendo reseña salvo que algo cambie al enfocar ✓')

# lo que no es un defecto de foco no se reporta como tal: un control bloqueado
# por un diálogo modal abierto, un iframe con tabindex (su anillo solo sale con
# teclado) y un autofocus cuyo anillo ya estaba puesto al medir el reposo
r = senales(audit('foco_modal', '<button type="button" id="fuera">detrás del diálogo</button>'
                  '<iframe id="marco" tabindex="0" title="marco" srcdoc="<p>texto</p>"></iframe>'
                  '<dialog id="d"><button type="button" id="dentro">cerrar</button></dialog>'
                  '<script>document.getElementById("d").showModal();</script>'))
assert not r, r
r = senales(audit('foco_autofocus', '<input autofocus aria-label="buscar"><button type="button">b</button>'))
assert not r, r
print('1d. ni el control tras un modal, ni el iframe con tabindex, ni el autofocus '
      'salen como foco roto ✓')

# ── 2. iframe_taborder_excluded (alto, 2.1.1 — ACT akn7bn) ──────────────────
with open(os.path.join(TMP, 'hijo.html'), 'w', encoding='utf-8') as f:
    f.write('<!doctype html><html lang="en"><head><title>hijo</title></head><body>'
            '<label>Correo <input></label></body></html>')
# POSITIVO: tabindex negativo (el que sea, ya parseado) y controles visibles dentro
r = senales(audit('iframe_pos',
                  '<iframe id="a" title="a" tabindex="-1" srcdoc="<a href=\'/\'>inicio</a>"></iframe>'
                  '<iframe id="b" title="b" tabindex="-2" srcdoc="<button type=\'button\'>b</button>"></iframe>'
                  '<iframe id="c" title="c" tabindex=" -1x" src="hijo.html"></iframe>'
                  '<iframe id="d" title="d" tabindex="-1" srcdoc="<p>sin controles</p>"></iframe>'))
assert set(r) == {'iframe_taborder_excluded'} and r['iframe_taborder_excluded']['severity'] == 'high', r
assert r['iframe_taborder_excluded']['count'] == 3, r['iframe_taborder_excluded']
_ej = ' '.join(r['iframe_taborder_excluded']['examples'])
assert '#a [srcdoc] → html > body > a' in _ej and '#c [src=hijo.html]' in _ej and '#d ' not in _ej, _ej
print('2a. iframe_taborder_excluded: tabindex -1/-2/mal escrito con controles visibles '
      'dentro (srcdoc y src) acusa, alto; el que no trae controles no ✓')

# NEGATIVO: el iframe sigue en el orden de tab
r = senales(audit('iframe_neg', '<iframe id="a" title="a" srcdoc="<a href=\'/\'>inicio</a>"></iframe>'
                  '<iframe id="b" title="b" tabindex="0" srcdoc="<button type=\'button\'>b</button>"></iframe>'))
assert not r, r
print('2b. iframe_taborder_excluded NO acusa sin tabindex o con tabindex=0 ✓')

# NO APLICABLE: el contenido no se ve o no está en el orden de foco del marco
r = senales(audit('iframe_na',
                  # ocultos o sin tamaño: no muestran contenido
                  '<iframe id="oculto" title="o" tabindex="-1" hidden srcdoc="<a href=\'/\'>a</a>"></iframe>'
                  '<iframe id="none" title="n" tabindex="-1" style="display:none" srcdoc="<a href=\'/\'>a</a>"></iframe>'
                  '<iframe id="invisible" title="i" tabindex="-1" style="visibility:hidden" srcdoc="<a href=\'/\'>a</a>"></iframe>'
                  '<iframe id="pixel" title="p" tabindex="-1" width="1" height="1" srcdoc="<a href=\'/\'>a</a>"></iframe>'
                  '<iframe id="fuera" title="f" tabindex="-1" style="position:absolute;left:-5000px" srcdoc="<a href=\'/\'>a</a>"></iframe>'
                  '<div style="width:0;height:0;overflow:hidden">'
                  '<iframe id="recortado" title="r" tabindex="-1" srcdoc="<a href=\'/\'>a</a>"></iframe></div>'
                  # inert: propio, heredado
                  '<iframe id="inerte" title="x" tabindex="-1" inert srcdoc="<a href=\'/\'>a</a>"></iframe>'
                  '<div inert><iframe id="inerto" title="y" tabindex="-1" srcdoc="<a href=\'/\'>a</a>"></iframe></div>'
                  # dentro no hay nada en el orden de foco
                  '<iframe id="texto" title="t" tabindex="-1" srcdoc="<h1>hola</h1>"></iframe>'
                  '<iframe id="saltado" title="s" tabindex="-1" srcdoc="<a href=\'/\' tabindex=\'-1\'>a</a>"></iframe>'
                  '<iframe id="apagado" title="d" tabindex="-1" srcdoc="<button disabled>b</button><input disabled>"></iframe>'
                  '<iframe id="escondido" title="e" tabindex="-1" srcdoc="<div style=\'display:none\'><a href=\'/\'>a</a></div>"></iframe>'))
assert not r, r
# bloqueado por un diálogo modal abierto (inert mientras el diálogo está encima)
r = senales(audit('iframe_na_modal', '<iframe id="a" title="a" tabindex="-1" srcdoc="<a href=\'/\'>a</a>"></iframe>'
                   '<dialog id="d"><button type="button">cerrar</button></dialog>'
                   '<script>document.getElementById("d").showModal();</script>'))
assert not r, r
print('2c. iframe_taborder_excluded NO aplica: oculto, 1 px, fuera de pantalla, recortado, '
      'inert, detrás de un modal, o sin controles en el orden de foco ✓')

# ── 3. scroll_region_unfocusable (medio, 2.1.1 — ACT 0ssw9k) ────────────────
# POSITIVO: desborda más allá del padding y ni él ni un descendiente recibe foco
INSIGNIAS = ''.join(f'<span style="display:inline-block;width:140px;height:30px;background:#{ 112 + i * 20:03x}030"></span>'
                    for i in range(8))
r = senales(audit('zona_pos',
                  f'<div id="v" tabindex="-1" style="height:50px;width:220px;overflow:auto">{TEXTO}</div>'
                  f'<div id="h" tabindex="-1" style="height:40px;width:300px;overflow-x:auto;white-space:nowrap">{INSIGNIAS}</div>'
                  f'<div id="m" style="height:60px;width:220px;overflow-y:scroll" tabindex="-1">{TEXTO}</div>'
                  # un botón deshabilitado no está en el orden de foco
                  f'<div id="d" tabindex="-1" style="height:60px;width:220px;overflow:auto">{TEXTO}<button disabled>b</button></div>'))
assert set(r) == {'scroll_region_unfocusable'} and r['scroll_region_unfocusable']['severity'] == 'medium', r
assert r['scroll_region_unfocusable']['count'] == 4, r['scroll_region_unfocusable']
assert [e.split(' ')[0] for e in r['scroll_region_unfocusable']['examples']] == ['#v', '#h', '#m', '#d'], \
    r['scroll_region_unfocusable']
print('3a. scroll_region_unfocusable: desborda y nada enfocable dentro (vertical, horizontal, '
      'tabindex=-1, solo un botón disabled) acusa, medio ✓')
# la zona está ARRIBA y la página acaba desplazada abajo (el pase de foco trae
# los enlaces a pantalla): lo que se alcanza desplazando no depende de dónde
# esté el viewport ahora
r = senales(audit('zona_pos_arriba', f'<div id="v" tabindex="-1" style="height:50px;width:220px;overflow:auto">{TEXTO}</div>'
                                     + ''.join(f'<p style="height:200px"><a href="#i{i}">enlace {i}</a></p>' for i in range(12))))
assert set(r) == {'scroll_region_unfocusable'} and re.fullmatch(r'#v \(\d+px\)', r['scroll_region_unfocusable']['examples'][0]), r

# NEGATIVO: la zona está en el orden de foco, o trae algo que lo esté
r = senales(audit('zona_neg',
                  f'<div id="a" style="height:50px;width:220px;overflow:auto" tabindex="0">{TEXTO}</div>'
                  f'<div id="b" style="height:50px;width:220px;overflow:auto">{TEXTO}<a href="#x">enlace</a></div>'
                  f'<div id="c" style="height:50px;width:220px;overflow:auto">{TEXTO}<label>n <input></label></div>'
                  # un textarea desbordado se enfoca él mismo
                  f'<textarea rows="2" cols="16">{LINEAS}</textarea>'
                  # dentro de un shadow root abierto
                  '<mi-caja id="s"></mi-caja>',
                  '<script>customElements.define("mi-caja", class extends HTMLElement{connectedCallback(){'
                  'const r=this.attachShadow({mode:"open"});'
                  'r.innerHTML=\'<style>:host{display:block;height:50px;width:220px;overflow:auto}</style>'
                  + TEXTO + '<a href="#y">dentro</a>\';}});</script>'))
assert not r, r
print('3b. scroll_region_unfocusable NO acusa con tabindex=0, un enlace o un campo dentro, '
      'un textarea o un enlace en un shadow root ✓')

# NO APLICABLE: sin desbordamiento, sin contenido visible, no renderizado…
r = senales(audit('zona_na',
                  f'<div id="oculto" style="height:50px;width:220px;overflow:hidden">{TEXTO}</div>'
                  f'<div id="cabe" style="height:900px;width:900px;overflow:auto">{TEXTO}</div>'
                  f'<div id="recorte" style="height:50px;width:220px;overflow:clip">{TEXTO}</div>'
                  # un espaciador vacío y transparente tiene caja pero no pinta nada
                  '<div id="separador" style="height:20px;width:300px;overflow-x:scroll">'
                  '<div style="width:900px;height:1px"></div></div>'
                  f'<div id="none" style="display:none;height:50px;width:220px;overflow:auto">{TEXTO}</div>'
                  f'<div style="opacity:0"><div id="transparente" style="height:50px;width:220px;overflow:auto">{TEXTO}</div></div>'
                  f'<div inert><div id="inerte" style="height:50px;width:220px;overflow:auto">{TEXTO}</div></div>'
                  f'<details><summary>más</summary><div id="cerrado" style="height:50px;width:220px;overflow:auto">{TEXTO}</div></details>'
                  f'<div id="fuera" style="position:fixed;left:-700px;top:0;height:200px;width:600px;overflow:auto">{TEXTO}</div>'
                  # el iframe no desplaza su contenido: lo desplaza el documento que embebe
                  f'<div id="raiz" style="overflow:auto">{TEXTO[:120]}</div>',
                  '<style>html,body{overflow:auto}</style>'))
assert not r, r
# el desbordamiento no pasa del padding: el contenido sigue entero a la vista
r = senales(audit('zona_na_padding', f'<div id="c" style="height:420px;width:620px;overflow:scroll;padding:20px">'
                                     f'<div style="width:600px">{TEXTO}</div></div>'))
assert not r, r
print('3c. scroll_region_unfocusable NO aplica: overflow hidden/clip, sin desborde, dentro del padding, '
      'solo un espaciador, no renderizado, inert, <details> cerrado, fuera de pantalla, raíz ✓')

a11ydom._close_pool()
print('OK test_act_sprint_r: focus_invisible por píxeles (oj04fd), iframe_taborder_excluded (akn7bn) '
      'y scroll_region_unfocusable (0ssw9k) — positivo, negativo y no aplicable ✓')
