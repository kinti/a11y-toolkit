#!/usr/bin/env python3
"""Tests del pase perceptual (contrast_walk, `contrast-dom --walk`) contra un
fixture local file://: umbral large-text por font computada, muestreo por
píxeles del fondo con imagen, delta de esquema de color (dark).

Se auto-omiten si Playwright no está instalado (misma doctrina que test_dom:
el núcleo cero-dependencias ya está cubierto por las suites estáticas).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

# ── herméticos del pase de foco del snapshot (2026-11): corren SIEMPRE ──────
# Regresión: dos enfocables con la MISMA firma (dos botones-icono sin name,
# un Edit por fila) truncaban el walk a la segunda aparición; y el diff
# colapsaba claves duplicadas («sin cambios» ante una duplicación).
from a11y_toolkit.a11ydiff import FOCUS_KEY_JS, _walk_focus, _WALK_STEP_JS, diff

# Identity is local to the walk. The measurement must not mutate page data.
assert 'state.ids.has(el)' in _WALK_STEP_JS and 'dataset' not in _WALK_STEP_JS


class _FakeFocusRing:
    """Anillo de foco con firmas DUPLICADAS a mitad del pase: el stop es la
    IDENTIDAD del primer elemento, no la firma repetida."""

    class _KB:
        def __init__(self, ring):
            self.ring = ring

        def press(self, key):
            if key == 'Tab' and self.ring.sigs:
                r = self.ring
                r.i = 0 if r.i == -1 else (r.i + 1) % len(r.sigs)

    def __init__(self, sigs):
        self.sigs = sigs
        self.i = -1                  # body: nada enfocado aún
        self.disposed = False
        self.keyboard = self._KB(self)

    def evaluate_handle(self, expr):
        assert 'WeakMap' in expr
        return self

    def dispose(self):
        self.disposed = True

    def evaluate(self, expr, handle):
        assert expr == _WALK_STEP_JS and handle is self
        return (self.i, self.sigs[self.i]) if self.i >= 0 else None


# 0b. el walk atraviesa la firma duplicada y para en la vuelta (identidad)
_ring = _FakeFocusRing(['button:pay', 'button:edit', 'button:edit', 'button:del'])
_order, _cov = _walk_focus(_ring, 20)
assert _order == ['button:pay', 'button:edit', 'button:edit', 'button:del'], _order
assert _cov == 'complete', _cov
assert _ring.disposed
assert _walk_focus(_FakeFocusRing(['a', 'b', 'c']), 1) == (['a'], 'limit-incomplete')
assert _walk_focus(_FakeFocusRing(['a', 'a']), 5) == (['a', 'a'], 'complete')
print('0b. walk por identidad: firma duplicada no trunca; vuelta detectada ✓')

# 0b-bis (revisión externa 2026-11-22): la duplicada EN PRIMERA POSICIÓN era
# la que truncaba — Edit, Edit, Continue dejaba UNA sola parada porque el
# chequeo secundario «firma == primera» confundía duplicado con vuelta
_ring2 = _FakeFocusRing(['button:edit', 'button:edit', 'button:continue'])
_order2, _cov2 = _walk_focus(_ring2, 20)
assert _order2 == ['button:edit', 'button:edit', 'button:continue'], _order2
assert _cov2 == 'complete', _cov2
print('0b-bis. duplicado en cabeza: tres paradas, no una ✓')

# 0a-priv (revisión externa 2026-11-22): la firma JAMÁS lleva el value de
# campos editables — input.value sin filtro exportaba lo tecleado (snapshots,
# trazas, matriz de motores) al JSON. Solo inputs-botón, como el COLLECTOR.
assert "['submit','button','reset'].includes(el.type)" in FOCUS_KEY_JS, \
    'FOCUS_KEY_JS volvió a leer input.value sin filtro de tipo'
import re as _re_priv
_bad = _re_priv.search(r"INPUT'\s*&&\s*el\.value\)", FOCUS_KEY_JS)
assert not _bad, 'FOCUS_KEY_JS exporta el value editable'
print('0a-priv. firma de foco sin values editables (solo inputs-botón) ✓')

# 0c. nada enfocable → orden vacío sin crash
# una identidad ÚNICA que se repite no prueba la vuelta (un carrusel CSS
# expone sus scroll-buttons sobre el MISMO elemento origen): el walk
# anda hasta el tope y declara la cobertura incompleta
assert _walk_focus(_FakeFocusRing(['a:x']), 5) == (['a:x'], 'identity-incomplete')
assert _walk_focus(_FakeFocusRing([]), 5) == ([], 'complete')
print('0c. walk sin enfocables → [] ✓')

# 0d. diff multiset: duplicar un control con el mismo nombre ES un cambio
SNAPA = {'elements': [{'key': 'button:edit', 'name': 'Edit'},
                      {'key': 'button:del', 'name': 'Del'}],
         'focus_order': ['button:edit', 'button:del']}
SNAPB = {'elements': [{'key': 'button:edit', 'name': 'Edit'},
                      {'key': 'button:edit', 'name': 'Edit'},
                      {'key': 'button:del', 'name': 'Del'}],
         'focus_order': ['button:edit', 'button:edit', 'button:del']}
_d = diff(SNAPA, SNAPB)
assert not _d['ok'] and _d['added'] == ['button:edit'], _d
assert _d['summary']['elements'] == {'before': 2, 'after': 3}
assert diff(SNAPA, SNAPA)['ok']            # idénticos siguen ok
_d2 = diff(SNAPB, SNAPA)
assert _d2['removed'] == ['button:edit']   # y a la inversa
print('0d. diff multiset: la duplicación cuenta como añadido ✓')

try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP test_walk: Playwright no instalado')
    sys.exit(0)

from a11y_toolkit.a11ydom import contrast_walk, contrast_dom_main  # noqa: E402

# 0e. revisión externa 12-dic: foco PROFUNDO en shadow roots abiertos y
# controles generados por CSS declarados como cobertura incompleta
import tempfile as _tf
from pathlib import Path as _Path
from a11y_toolkit.a11ydiff import snapshot as _snapshot

_fx = _tf.mkdtemp(prefix='a11y-walk-re-')
def _pag(nombre, body, css=''):
    p = _Path(_fx) / (nombre + '.html')
    p.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                 '<title>t</title><style>%s</style></head><body>%s</body></html>' % (css, body),
                 encoding='utf-8')
    return p.as_uri()

_sh = _snapshot(_pag('shadow',
    '<div id="host"></div><button id="after">After</button>'
    '<script>document.getElementById("host").attachShadow({mode:"open"}).innerHTML = '
    '"<button id=\\"first\\">First</button><button id=\\"second\\">Second</button>"</script>'))
assert _sh['focus_order'] == ['#host→#first', '#host→#second', '#after'], _sh['focus_order']
assert _sh['focus_coverage'] == 'complete', _sh
print('0e. shadow root: las paradas internos se firman y el ciclo cierra ✓')

_css = ('#slider { width:240px; height:95px; display:flex; overflow:auto; scroll-snap-type:x mandatory; }'
        '#slider div { flex:0 0 240px; scroll-snap-align:start; }'
        '#slider::scroll-button(left) { content:"Previous"; }'
        '#slider::scroll-button(right) { content:"Next"; }')
_uri_c = _pag('carousel',
    '<div id="slider" aria-label="Gallery"><div>One</div><div>Two</div><div>Three</div></div>'
    '<button id="after">After the gallery</button>'
    '<script>document.getElementById("slider").scrollLeft=240;</script>', _css)
_c1, _c2 = _snapshot(_uri_c), _snapshot(_uri_c)
assert _c1['focus_coverage'] == 'identity-incomplete', _c1
_d_car = diff(_c1, _c2)
assert _d_car.get('focus_inconclusive') is True and not _d_car['ok'], _d_car
print('0f. carrusel CSS: identidad repetida declarada; el diff no afirma igualdad ✓')

_ct = _snapshot(_pag('control', '<button id="one">One</button><button id="two">Two</button><button id="three">Three</button>'))
assert _ct['focus_order'] == ['#one', '#two', '#three'] and _ct['focus_coverage'] == 'complete', _ct
print('0g. botones normales: sin cambios ✓')

single = _snapshot(_pag('single', '<button id="solo">Go</button>'))
assert single['focus_coverage'] == 'complete' and single['focus_order'] == ['#solo'], single
shadow = ('<div id="host"></div><script>document.getElementById("host").attachShadow({mode:"open"})'
          '.innerHTML = `' + ''.join('<button id="n%d">Go</button>' % i for i in range(1, 19))
          + '`</script>')
full = _snapshot(_pag('long', shadow))
changed = _snapshot(_pag('lost', shadow.replace('id="n16"', 'id="n16" tabindex="-1"')))
assert len(full['elements']) == len(full['focus_order']) == 18, full
assert full['elements'][15]['key'] == '#host→#n16'
assert diff(full, changed)['focus']['removed'] == ['#host→#n16']
assert not diff(full, changed)['ok']
from a11y_toolkit.a11yengines import matrix
uncertain = matrix('test', ('chromium', 'webkit'), capture=lambda *args: _c1)
assert not uncertain['ok'] and uncertain['focus_inconclusive'] and not uncertain['divergences']
print('Single stop, deep inventory and loss of the 16th Tab stop ✓')

FIXTURE = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Fixture walk</title>
<style>
body { background: #ffffff; }
.good { color: #333333; font-size: 16px; }
.bad { color: #999999; font-size: 16px; }
.large-ok3 { color: #8a8a8a; font-size: 26px; font-weight: 700; }
.over-image { color: #999999; font-size: 20px; background-image: linear-gradient(90deg, #cccccc, #eeeeee); }
.dark-ok { color: #999999; }
.ghost { color: rgba(20, 20, 20, 0.35); }
@media (prefers-color-scheme: dark) {
  body { background: #111111; }
  .dark-ok { color: #cccccc; }
  .bad { color: #dddddd; }
}
</style></head><body>
<p class="good">Fine text passes with a comfortable margin</p>
<p class="bad">Failing body text for the 4.5 threshold</p>
<h1 class="large-ok3">Large heading at the 3.0 threshold</h1>
<p class="over-image">Text over a light gradient must be pixel sampled</p>
<p class="dark-ok">Color scheme sensitive paragraph</p>
<p class="ghost">Translucent text is skipped and counted</p>
</body></html>'''

fixture_path = os.path.join('/tmp', 'a11y_walk_fixture.html')
with open(fixture_path, 'w', encoding='utf-8') as fh:
    fh.write(FIXTURE)
url = 'file://' + fixture_path

# --- 1. pase claro: 5 textos visibles, translúcido saltado y contado ---
r = contrast_walk(url, max_walk=50, max_sample=8)
assert r['mode'] == 'contrast-walk' and r['scheme'] == 'light'
assert r['checked'] == 5, r['checked']
assert r['summary']['translucent_text_skipped'] == 1
assert not any('ghost' in e['path'] for e in r['elements'])
print('1. colección: 5 textos, translúcido saltado+contado ✓')

by = {e['path'].split(' > ')[-1]: e for e in r['elements']}
good, bad, large, over, dark = (by['p:nth-of-type(1)'], by['p:nth-of-type(2)'],
                                by['h1'], by['p:nth-of-type(3)'], by['p:nth-of-type(4)'])

# --- 2. umbral large-text por font-size/weight COMPUTADOS (3.0, no 4.5) ---
assert good['threshold'] == 4.5 and good['large_text'] is False
assert large['large_text'] is True and large['threshold'] == 3.0
assert large['font_px'] == 26.0 and large['bold'] is True
assert large['verdict'] == 'pass' and 3.0 <= large['ratio'] < 4.0, large
assert good['verdict'] == 'pass' and good['ratio'] > 10
print('2. large-text computado → umbral 3.0; texto normal → 4.5 ✓')

# --- 3. fallos reales ---
assert bad['verdict'] == 'fail' and bad['ratio'] < 3.0
assert r['summary']['fails_4_5_normal_text'] == 3
assert r['summary']['fails_3_0_large_text'] == 0
print('3. fallos 1.4.3 contados por umbral ✓')

# --- 4. fondo con imagen → muestreo por píxeles (peor caso) ---
assert over['pixel_sampled'] is True and over['bg_image'], over
assert over['ratio'] is not None and over['verdict'] == 'fail'
assert r['summary']['pixel_sampled'] == 1
print('4. gradiente muestreado por píxeles ✓')

# --- 5. sugerencia de color en el peor fallo plano ---
assert r['summary']['worst_ratio'] is not None and r['summary']['worst_element']
sugg = [e for e in r['elements'] if 'suggestion' in e]
assert sugg, 'ninguna sugerencia generada'
s0 = sugg[0]['suggestion']
assert s0['color'] and s0['ratio'] >= sugg[0]['threshold'] and s0['action']
print('5. sugerencia de color alcanza el umbral del elemento ✓')

# --- 6. pase dark + delta: el media query reescribe y el delta lo ve ---
r2 = contrast_walk(url, max_walk=50, max_sample=8, dark=True)
assert 'dark' in r2 and r2['dark']['checked'] == 5
delta = r2['dark_delta']
assert set(delta) >= {'new_fails', 'resolved'}
# la página responde al media query pero rompe el texto bueno en dark: #333 sobre #111
assert any('p:nth-of-type(1)' in p for p in delta['new_fails']), delta
# y repara los dos que fallaban en claro
assert any('p:nth-of-type(2)' in p for p in delta['resolved']), delta
print('6. dark delta: nuevos fallos y resueltos detectados ✓')

# --- 7. límites declarados, veredicto honesto ---
assert 'unmeasured' in r['limits'] and '1.4.3' in r['limits']
print('7. límites honestos en el informe ✓')

# --- 8. CLI: --walk sin --selector; sin nada → error; exit codes ---
assert contrast_dom_main([url, '--walk']) == 0
assert contrast_dom_main([url]) == 1                      # sin selector ni walk
assert contrast_dom_main([url, '--walk', '--selector', 'p']) == 1  # contradictorio
print('8. CLI contrast-dom --walk ✓')

os.remove(fixture_path)
print('OK test_walk: 8 checks')
