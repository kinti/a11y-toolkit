#!/usr/bin/env python3
"""Ronda 0 del remapeo del motor: el pase RENDERIZADO deja de contradecir al
ESTÁTICO en la misma página (file://), más tres correcciones de detección.

Cada señal se compara en los dos pases sobre la misma página (estático =
audit_html; renderizado = audit_dom_url con el navegador real), con un caso
positivo y uno negativo:

  img_no_alt      1.1.1  nombre por aria-label/labelledby/title; alt="";
                          presentation/none; ocultas (reglas de imgs_all)
  video_captions  1.2.2  muted no cuenta (vídeo sin pista audible)
  iframe_title    4.1.2  oculto, tabindex=-1, role=none/presentation
  meta_refresh    2.2.1  0 < s <= 72000; gana el 1.er meta que parsea
  ctrl_name       4.1.2  el texto bajo aria-hidden no es nombre; el sr-only sí
  target_small    2.5.8  el contenido de un <details> cerrado no se mide
  contrast_fail   1.4.3  opacidad 0 del ancestro; text-shadow (tabla de 4 casos)

Se auto-omite si no hay Playwright o ningún navegador (igual que test_dom).
La sección 0 (pines de fuente y la tabla de meta_refresh) corre sin navegador.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit import a11ydom  # noqa: E402
from a11y_toolkit.a11yaudit import audit_html  # noqa: E402

TMP = tempfile.mkdtemp(prefix='a11y-r0-')
# 1×1 real: la imagen se renderiza (40×40 por atributos). El fragmento (#id)
# distingue cada src en los ejemplos sin tocar el recurso
IMG = 'data:image/gif;base64,R0lGODlhAQABAAAAACw='


def page(name, body, head=''):
    """Escribe el fixture y devuelve (url, html)."""
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<title>{name}</title>{head}</head><body><main><h1>{name}</h1>'
            f'{body}</main></body></html>')
    path = os.path.join(TMP, name + '.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    return 'file://' + path, html


def both(name, body, head=''):
    """Los DOS pases sobre la misma página: (estático, renderizado)."""
    url, html = page(name, body, head)
    st = audit_html(html, url=url, lang='en')
    rd = a11ydom.audit_dom_url(url, lang='en')
    assert 'error' not in rd, rd.get('error')
    return st, rd


def finding(report, signal):
    return next((h for h in report['findings'] if h['signal'] == signal), None)


def examples(report, signal):
    h = finding(report, signal)
    return list(h.get('examples', [])) if h else []


def count(report, signal):
    """Total de instancias (count; nunca las muestras, que van recortadas)."""
    h = finding(report, signal)
    return h.get('count', len(h.get('examples', []))) if h else 0


def img(el_id, attrs):
    return f'<img id="{el_id}" src="{IMG}#{el_id}" width="40" height="40" {attrs}>'


def frame(el_id, attrs):
    return f'<iframe id="{el_id}" src="blank.html#{el_id}" {attrs}></iframe>'


# ── 0. sin navegador: pines de fuente y tabla de meta_refresh ────────────────
# La exclusión de aria-hidden vive dentro del recorrido. Una referencia
# explícita a un rótulo oculto conserva su subárbol como excepción. El
# re-empuje de hijos SOLO para visibility:hidden/collapse: aria-hidden y
# display:none siguen saltando el subárbol entero.
assert ('node.matches(hiddenKid)' in a11ydom._JS_NAMEOF
        and 'if (!includeHidden && hidden(c)) {' in a11ydom._JS_NAMEOF
        and "cs.visibility === 'hidden' || cs.visibility === 'collapse'" in a11ydom._JS_NAMEOF), \
    'textOf volvió a contar el texto bajo aria-hidden como nombre'
assert "i => !i.closest('[aria-hidden=\"true\" i]')" in a11ydom._JS_NAMEOF, \
    'el alt de una imagen bajo aria-hidden volvió a nombrar al control'
# hiddenInDetails: objetivo, vecinos y marcas de hover (esta última no se ve en
# el informe, se fija en fuente). El recorrido de NOMBRE no lo usa: un control
# de verdad sin nombre dentro de un <details> cerrado se sigue reportando
assert 'return !hiddenInDetails(el) && style.display' in a11ydom._JS, \
    'pointerTarget debe excluir un control dentro de un <details> cerrado'
assert 'if (!pointerTarget(el)) continue;' in a11ydom._JS, \
    'los vecinos de tamaño salen del mismo filtro: <details> cerrado no es vecino'


def _mr(refresh):
    return finding(a11ydom.audit_dom({'refresh': refresh}, lang='en'), 'meta_refresh')


# la regla del estático (a11yaudit.py): gana el 1.er meta que parsea
# (dígitos + ; , o fin) y solo acusa con 0 < segundos <= 72000
for _none in (['0;url=/x'], ['0'], ['0: url=/x'], ['72001'], ['luego'], [], None):
    assert _mr(_none) is None, (_none, _mr(_none) and _mr(_none)['issue'])
assert _mr(['10'])['severity'] == 'medium' and '10s' in _mr(['10'])['issue']
assert _mr(['72000']) is not None, 'el borde 72000 (20 h) SÍ acusa'
assert '5s' in _mr(['  5 , url=/x'])['issue'], 'dígitos + , es un refresh válido'
assert '30s' in _mr(['30', '5'])['issue'], 'debe ganar el 1.er meta que parsea'
assert '10s' in _mr(['luego', '10; url=/x'])['issue'], 'un meta que no parsea se salta'
assert '7s' in _mr('7')['issue'], 'la forma antigua (un string) debe seguir valiendo'
print('0. pines de fuente + meta_refresh sin navegador: 0 < s <= 72000, 1.er meta que parsea ✓')

try:
    import playwright  # noqa: F401 — sonda de la dependencia real, como test_dom
    a11ydom._get_browser()   # arranque real: sin Chromium (ni otro navegador) no hay pase
except Exception as _e:  # noqa: BLE001 — sin Playwright, sin driver o sin navegador
    print(f'SKIP test_r0_rendered (navegador): {type(_e).__name__}: {str(_e)[:80]}')
    sys.exit(0)

with open(os.path.join(TMP, 'blank.html'), 'w', encoding='utf-8') as _f:
    _f.write('<!doctype html><html lang="en"><head><title>b</title></head><body></body></html>')

# ── 1. img_no_alt (alto, 1.1.1): las reglas del estático ─────────────────────
# ANTES el renderizado exigía el atributo alt: 3 hallazgos contra 1 del estático
st, rd = both('img', img('i1', 'aria-label="Equipo directivo"') + img('i2', 'title="Equipo"')
              + img('i3', 'alt=""') + img('i4', ''))
assert count(st, 'img_no_alt') == 1, examples(st, 'img_no_alt')
assert count(rd, 'img_no_alt') == 1, examples(rd, 'img_no_alt')   # eran 3
assert finding(rd, 'img_no_alt')['severity'] == 'high'
for _rep in (st, rd):
    assert [e.rsplit('#', 1)[-1] for e in examples(_rep, 'img_no_alt')] == ['i4'], \
        examples(_rep, 'img_no_alt')
# las exenciones, una a una: la enfocable con role=presentation y la de alt solo
# espacios SÍ necesitan nombre en los dos pases; las demás quedan exentas
st, rd = both('img_ex', img('presentacional', 'role="presentation"') + img('ninguno', 'role="none"')
              + img('oculta', 'style="display:none"') + img('aria', 'aria-hidden="true"')
              + img('enfocable', 'role="presentation" tabindex="0"') + img('blanco', 'alt="  "')
              + img('lbl', 'aria-labelledby="equipo"') + '<span id="equipo">Equipo directivo</span>')
for _pase, _rep in (('estático', st), ('renderizado', rd)):
    assert [e.rsplit('#', 1)[-1] for e in examples(_rep, 'img_no_alt')] == ['enfocable', 'blanco'], \
        (_pase, examples(_rep, 'img_no_alt'))
print('1. img_no_alt: aria-label/title/labelledby nombran, alt="" y ocultas exentas, '
      'la enfocable con presentation y la de alt="  " acusan — igual en los dos pases ✓')

# ── 2. video_captions (medio, 1.2.2): muted no cuenta ────────────────────────
st, rd = both('video', '<video muted controls></video><video controls></video>')
assert count(st, 'video_captions') == count(rd, 'video_captions') == 1, \
    (count(st, 'video_captions'), count(rd, 'video_captions'))   # el renderizado daba 2
assert finding(rd, 'video_captions')['severity'] == 'medium'
st, rd = both('video_muted', '<video muted controls></video><video muted></video>')
assert finding(st, 'video_captions') is None and finding(rd, 'video_captions') is None
# 1.4.2 y 1.2.3 no cambian: el estático los sigue emitiendo con su criterio
# (autoplay sin muted ni controls; descripciones en los que tienen audio) y el
# renderizado no los implementa, antes ni ahora
st, rd = both('video_auto', '<video autoplay muted controls></video><video autoplay></video><video></video>')
assert count(st, 'video_captions') == count(rd, 'video_captions') == 2
assert count(st, 'video_autoplay') == 1 and count(st, 'audio_desc_missing') == 2
assert finding(rd, 'video_autoplay') is None and finding(rd, 'audio_desc_missing') is None
print('2. video_captions: muted exento en los dos pases; video_autoplay y audio_desc_missing '
      'sin cambio ✓')

# ── 3. iframe_title (medio, 4.1.2): las exenciones exactas del estático ──────
st, rd = both('iframe', frame('oculto', 'style="display:none"')
              + frame('fuera-de-tab', 'tabindex="-1"')
              + frame('con-titulo', 'title="Mapa" tabindex="-1"') + frame('solo', ''))
assert count(st, 'iframe_title') == 1, examples(st, 'iframe_title')
assert count(rd, 'iframe_title') == 1, examples(rd, 'iframe_title')   # eran 3
assert finding(rd, 'iframe_title')['severity'] == 'medium'
assert examples(st, 'iframe_title') == examples(rd, 'iframe_title') == ['blank.html#solo']
st, rd = both('iframe_ex', frame('none', 'role="none"') + frame('presentacion', 'role="presentation"')
              + frame('aria', 'aria-hidden="true"') + frame('oculto', 'hidden')
              + frame('lbl', 'aria-labelledby="mapa"') + '<span id="mapa">Mapa</span>')
assert finding(st, 'iframe_title') is None and finding(rd, 'iframe_title') is None, \
    examples(rd, 'iframe_title')   # el renderizado acusaba a los cinco
st, rd = both('iframe_vacio', frame('vacio', 'title=""') + frame('espacios', 'aria-label="  "'))
assert count(st, 'iframe_title') == count(rd, 'iframe_title') == 2   # nombre vacío = sin nombre
print('3. iframe_title: display:none, tabindex=-1, role=none/presentation, hidden y labelledby '
      'exentos; el vacío acusa — igual en los dos pases ✓')

# ── 4. meta_refresh (2.2.1): topes del estático ──────────────────────────────
st, rd = both('mr_largo', '<p>hola</p>', '<meta http-equiv="refresh" content="72001">')
assert finding(st, 'meta_refresh') is None and finding(rd, 'meta_refresh') is None, \
    finding(rd, 'meta_refresh')   # el renderizado lo daba medio
st, rd = both('mr_diez', '<p>hola</p>', '<meta http-equiv="refresh" content="10">')
for _rep in (st, rd):
    assert finding(_rep, 'meta_refresh')['severity'] == 'medium', _rep['findings']
    assert '10s' in finding(_rep, 'meta_refresh')['issue']
st, rd = both('mr_dos', '<p>hola</p>', '<meta http-equiv="refresh" content="luego">'
              '<meta http-equiv="refresh" content="10">')
for _rep in (st, rd):
    assert finding(_rep, 'meta_refresh')['severity'] == 'medium' \
        and '10s' in finding(_rep, 'meta_refresh')['issue'], \
        'gana el 1.er meta que parsea'   # el renderizado se quedaba en «luego» y daba bajo
print('4. meta_refresh: 72001 nada, 10 medio, meta que no parsea se salta — igual en los dos '
      'pases (0 y «0: url» en la sección 0, el navegador redirige enseguida) ✓')

# ── 5. ctrl_name (alto, 4.1.2): el texto bajo aria-hidden no es nombre ───────
CSS_SR = ('<style>.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;'
          'clip:rect(0 0 0 0);white-space:nowrap}</style>')
st, rd = both('ctrl', '<button type="button" id="b1"><span aria-hidden="true">×</span></button>'
              '<button type="button" id="b2"><span class="sr-only">Cerrar</span></button>'
              '<button type="button" id="b3"><span aria-hidden="true">×</span> Cerrar</button>'
              '<button type="button" id="b4"></button>'
              '<span id="rotulo" aria-hidden="true">Buscar <span aria-hidden="true">ahora</span></span>'
              '<button type="button" id="b5" aria-labelledby="rotulo"></button>', CSS_SR)
assert count(st, 'ctrl_name') == 2, finding(st, 'ctrl_name')
assert count(rd, 'ctrl_name') == 2, examples(rd, 'ctrl_name')   # era 1: el «×» lo nombraba
assert finding(rd, 'ctrl_name')['severity'] == 'high'
assert examples(rd, 'ctrl_name') == ['#b1', '#b4'], examples(rd, 'ctrl_name')
assert {'target': '#b5', 'name': 'Buscar ahora'} in rd['computed_names'], rd['computed_names']
print('5. ctrl_name: el «×» bajo aria-hidden no nombra (b1 acusa), el sr-only sí (b2 no), '
      'un rótulo aria-hidden REFERENCIADO por labelledby sigue nombrando (b5) ✓')

# ── 6. target_small (2.5.8): el contenido de un <details> cerrado no se mide ─
CSS_DET = '<style>details{margin:0}.mini{font-size:10px;padding:0;width:14px;height:14px}</style>'
INNER = ('<summary id="menu">Menú</summary>'
         '<button type="button" class="mini" id="dentro-a">a</button>'
         '<button type="button" class="mini" id="dentro-b">b</button>')
# cerrado y solo: los controles de dentro no se miden NI son vecinos de su
# <summary> (antes: 3 hallazgos medios por contenido que no está renderizado)
st, rd = both('det_solo_cerrado', f'<details>{INNER}</details>', CSS_DET)
assert finding(rd, 'target_small') is None, examples(rd, 'target_small')
assert finding(rd, 'ctrl_name') is None and finding(rd, 'focus_not_focusable') is None
# abierto: los dos botones pegados no cumplen el círculo de 24; el summary
# ancho pasa porque su centro está lejos del botón (geometría real, no bordes)
st, rd = both('det_solo_abierto', f'<details open>{INNER}</details>', CSS_DET)
assert {e.split()[0] for e in examples(rd, 'target_small')} == {'#dentro-a', '#dentro-b'}, \
    examples(rd, 'target_small')
# cerrado, con un vecino de verdad: no se mide nada de dentro; #fuera queda a
# 8 px del summary y no cumple el círculo de 24 (offset*2 < 24)
for _name, _open, _esperado in (('det_vecino_cerrado', '', {'#fuera'}),
                                ('det_vecino_abierto', ' open',
                                 {'#fuera', '#dentro-a', '#dentro-b'})):
    st, rd = both(_name, f'<button type="button" class="mini" id="fuera">f</button>'
                 f'<details{_open}>{INNER}</details>', CSS_DET)
    _got = {e.split()[0] for e in examples(rd, 'target_small')}
    assert _got == _esperado, (_name, _got)
print('6. details cerrado: sus controles ni se miden ni son vecinos; el summary y #fuera '
      'abierto se mide todo ✓')

# ── 7. contrast_fail (alto, 1.4.3): opacidad 0 del ancestro ─────────────────
# ANTES el texto bajo opacity:0 se juzgaba con alfa 0 → «1:1» alto, y arrastraba
# al párrafo visible al mismo grupo
st, rd = both('opacidad', '<div style="opacity:0"><p id="oculto" style="color:#777">texto</p></div>'
              '<p id="visible" style="color:#777">texto</p>')
_cf = finding(rd, 'contrast_fail')
assert _cf and _cf['severity'] == 'high' and _cf['count'] == 1, rd['findings']
assert '#visible' in _cf['examples'][0] and '#oculto' not in ' '.join(_cf['examples']), _cf['examples']
assert '→ 1:1' not in _cf['examples'][0] and '4.48:1' in _cf['examples'][0], _cf['examples']
st, rd = both('opacidad_solo', '<div style="opacity:0"><p style="color:#777">texto</p></div>')
assert finding(rd, 'contrast_fail') is None, examples(rd, 'contrast_fail')
print('7. opacidad 0: el texto no se juzga (antes «1:1» alto); el visible se mide bien ✓')

# ── 8. contrast_fail / contrast_review: text-shadow ──────────────────────────
# La sombra se compone sobre el fondo real con SU alfa; la casi del color del
# glifo solo lo engorda y se ignora. rBg = texto contra el fondo real, rShadow
# = texto contra la sombra compuesta. El color de la sombra CUENTA como fondo
# cuando queda detrás de la letra (ACT afw4f7):
#   1. pasa/pasa                      → sin hallazgo
#   2. falla el fondo, pasa la sombra → revisión (baja): nunca aprobado
#   3. pasa el fondo, falla la sombra → fallo
#   4. falla/falla                    → fallo
# En todo fallo la evidencia nombra el fondo que da la peor razón.
def _shadow(name, css):
    _st, _rd = both(name, f'<p style="{css}">texto</p>')
    return finding(_rd, 'contrast_fail'), finding(_rd, 'contrast_review')


# caso 1 (pasa/pasa). Casos oficiales «passed» REESCRITOS (otros desplazamientos
# y difuminados, mismos colores): #ccc sobre fondo negro con sombra negra; y
# (c): la sombra se compone con SU alfa (rgba(0,0,0,.2) sobre blanco es #ccc,
# no negro: el motor original daba alto «1:1»)
for _name, _css in (('som_pasa', 'color:#333;text-shadow:0 1px 0 #f5f5f5'),
                    ('som_negra', 'color:#ccc;background:#000;text-shadow:1px 1px 3px #000'),
                    ('som_alfa', 'color:#000;text-shadow:1px 1px 0 rgba(0,0,0,.2)'),
                    ('som_igual', 'color:#333;text-shadow:0 0 2px #444')):   # ≈ color del glifo: se ignora
    _f, _rv = _shadow(_name, _css)
    assert _f is None and _rv is None, (_name, _f and _f['examples'], _rv)
# caso 2: blanco sobre blanco con sombra oscura → revisión (el original lo aprobaba)
_f, _rv = _shadow('som_b', 'color:#fff;text-shadow:0 0 3px rgba(0,0,0,.8)')
assert _f is None and _rv is not None and _rv['severity'] == 'low', (_f, _rv)
assert _rv['count'] == 1, _rv
# el otro «passed» oficial (negro sobre #737373 con sombra blanca) JAMÁS es
# fallo: con los colores declarados el fondo da 4,43:1 (< 4,5), así que cae en
# el caso 2 (revisión) — ACT lo aprueba muestreando píxeles, no colores CSS
_f, _rv = _shadow('som_blanca', 'color:#000;background:#737373;text-shadow:0 0 4px #fff')
assert _f is None and _rv is not None and _rv['severity'] == 'low', (_f, _rv)
# caso 3 — el «failed» oficial REESCRITO (#555 sobre blanco rodeado de cuatro
# sombras #bbb) y (a): la sombra manda, la evidencia la nombra y nunca el
# blanco de la página
_f, _rv = _shadow('som_rodeada', 'color:#555;text-shadow:#bbb 4px 4px 6px, #bbb -4px 4px 6px, '
                                 '#bbb 4px -4px 6px, #bbb -4px -4px 6px')
assert _f is not None and _f['severity'] == 'high', (_f, _rv)
assert 'rgb(85,85,85) over rgb(187,187,187) → 3.88:1' in _f['examples'][0], _f
_f, _rv = _shadow('som_a', 'color:#333;text-shadow:0 1px 2px #999')
assert _f is not None and _f['severity'] == 'high', (_f, _rv)
assert 'rgb(51,51,51) over rgb(153,153,153) → 4.43:1' in _f['examples'][0], _f
assert 'rgb(51,51,51) vs rgb(153,153,153) = 4.43:1' in _f['issue'], _f['issue']
assert 'rgb(255,255,255)' not in ' '.join(_f['examples']) + _f['issue'], _f
# (d): sin sombra, como siempre
_f, _rv = _shadow('som_d', 'color:#999')
assert _f is not None and _f['severity'] == 'high' and '2.85:1' in _f['examples'][0], _f
# caso 4 (falla/falla): la evidencia nombra el fondo que manda — la sombra…
_f, _rv = _shadow('som_e', 'color:#777;text-shadow:0 1px 0 #aaa')
assert _f is not None and 'over rgb(170,170,170)' in _f['examples'][0] \
    and 'rgb(255,255,255)' not in _f['examples'][0], _f
# …o el de la página, cuando es él el que da la peor razón
_f, _rv = _shadow('som_f', 'color:#aaa;text-shadow:0 1px 0 #666')
assert _f is not None and 'over rgb(255,255,255) → 2.32:1' in _f['examples'][0], _f
print('8. text-shadow: tabla de 4 casos (pasa, revisión, fallo con la evidencia nombrando la sombra, '
      'fallo) + sombra compuesta con su alfa + sombra ≈ glifo ignorada ✓')

a11ydom._close_pool()
print('OK test_r0_rendered: el pase renderizado coincide con el estático en img_no_alt, '
      'video_captions, iframe_title, meta_refresh y ctrl_name; details cerrado, opacidad 0 '
      'y text-shadow corregidos ✓')
