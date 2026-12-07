#!/usr/bin/env python3
"""Tercera ola dic-2026: el hueco medido mayor y tres candidatos más.

- accname: controles embebidos. El nombre calculado de un subárbol con un
  input/select dentro aporta su VALOR (accname paso 2F): era la clase de
  fallo mayor de la calibración fase 2b (54/265 contra el corpus del W3C).
- announcement_storm: DATO del trace: una región viva soltando ≥6 anuncios
  en un solo paso (chat en streaming rompiendo 4.1.3).
- line_clamp_truncation (1.4.10, revisión low): contenido REALMENTE cortado
  por line-clamp sin ninguna salida (la hermana al 100 % de
  text_clipped_zoom; interop #243).
- table_complex_no_assoc (1.3.1, revisión low): tabla multidimensional
  (cabeceras en 2+ filas) sin scope/headers en ninguna celda."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_html  # noqa: E402


def _sig(html, **kw):
    r = audit_html(html, **kw)
    assert not r.get('error'), r.get('error')
    return r['findings']


BASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<title>O3</title></head><body><main><h1>O3</h1>%s'
        '</main></body></html>')

# ── table_complex_no_assoc (estático) ──────────────────────────────────────
compleja = ('<table><tr><th></th><th>Lun</th><th>Mar</th></tr>'
            '<tr><th>10:00</th><td>A</td><td>B</td></tr>'
            '<tr><th>11:00</th><td>C</td><td>D</td></tr></table>')
f = _sig(BASE % compleja)
hits = [h for h in f if h['signal'] == 'table_complex_no_assoc']
assert hits, [h['signal'] for h in f]
assert hits[0]['criterion'].startswith('1.3.1'), hits[0]['criterion']
assert hits[0]['severity'] == 'low', hits[0]['severity']

# con scope en algún th, o simple (una fila de th), sin hallazgo
f = _sig(BASE % ('<table><tr><th scope="col"></th><th scope="col">Lun</th>'
                 '<th scope="col">Mar</th></tr>'
                 '<tr><th scope="row">10:00</th><td>A</td><td>B</td></tr>'
                 '<tr><th scope="row">11:00</th><td>C</td><td>D</td></tr></table>'
                 '<table><tr><th>Nombre</th><th>Edad</th></tr>'
                 '<tr><td>Ana</td><td>31</td></tr></table>'))
assert not [h for h in f if h['signal'] == 'table_complex_no_assoc'], 'FP con scope'
print('1. table_complex_no_assoc estático ✓')

try:
    import playwright  # noqa: F401
    from a11y_toolkit.a11ydom import audit_dom_url  # noqa: E402
    from a11y_toolkit.a11ytrace import trace  # noqa: E402
except ImportError:
    print('sin Playwright: la parte renderizada se omite')
    sys.exit(0)


def _fx(html):
    d = tempfile.mkdtemp(prefix='a11y-w3-')
    p = os.path.join(d, 'p.html')
    with open(p, 'w', encoding='utf-8') as f2:
        f2.write(html)
    return 'file://' + p


RBASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
         '<title>W3</title><style>%s</style></head><body><main><h1>W3</h1>%s'
         '</main></body></html>')

# ── accname: controles embebidos (renderizado) ─────────────────────────────
r = audit_dom_url(_fx(RBASE % ('', '''
<div id="lbl">Filtrar por color: <input type="text" value="rojo"></div>
<button aria-labelledby="lbl">Aplicar</button>''')), timeout=30)
assert not r.get('error'), r.get('error')
assert not [h for h in r['findings'] if h['signal'] == 'ctrl_name'], \
    [h['signal'] for h in r['findings']]
nombres = ' | '.join(n['name'] for n in r.get('computed_names', []))
assert 'rojo' in nombres, nombres

# select embebido: la opción seleccionada ES el nombre
r = audit_dom_url(_fx(RBASE % ('', '''
<div id="lbl2">País: <select><option>Francia</option>'
'<option selected>España</option></select></div>
<button aria-labelledby="lbl2">Buscar</button>''')), timeout=30)
nombres = ' | '.join(n['name'] for n in r.get('computed_names', []))
assert 'España' in nombres, nombres
print('2. accname controles embebidos ✓')

# ── line_clamp_truncation (renderizado) ────────────────────────────────────
r = audit_dom_url(_fx(RBASE % (
        '.corta { display:-webkit-box; -webkit-line-clamp:2; '
        '-webkit-box-orient:vertical; overflow:hidden; }',
        '<p class="corta">%s</p>' % ('palabra ' * 60))), timeout=30)
hits = [h for h in r['findings'] if h['signal'] == 'line_clamp_truncation']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['criterion'].startswith('1.4.10'), hits[0]['criterion']
assert hits[0]['severity'] == 'low', hits[0]['severity']

# texto que cabe en las 2 líneas: sin hallazgo
r = audit_dom_url(_fx(RBASE % (
        '.corta { display:-webkit-box; -webkit-line-clamp:2; '
        '-webkit-box-orient:vertical; overflow:hidden; }',
        '<p class="corta">Solo dos líneas y nada más</p>')), timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'line_clamp_truncation'], 'FP clamp'
print('3. line_clamp_truncation ✓')

# ── announcement_storm (dato del trace) ────────────────────────────────────
# los tokens llegan ASÍNCRONOS como en un chat real: cada uno su tarea, cada
# uno su mutación y su anuncio; en un solo bloque síncrono sería UN anuncio
t = trace(_fx(RBASE % ('', '''
<button id="chatear">Chatear</button>
<div role="log" aria-live="polite" id="log"></div>
<script>
document.getElementById('chatear').addEventListener('click', () => {
  for (let i = 0; i < 8; i++) {
    setTimeout(() => {
      const p = document.createElement('p');
      p.textContent = 'token ' + i;
      document.getElementById('log').appendChild(p);
    }, i * 80);
  }
});
</script>''')), script=[{'kind': 'click', 'selector': '#chatear'},
                        {'kind': 'wait', 'ms': 1200}])
assert 'error' not in t, t.get('error')
tormentas = t.get('announcement_storm')
assert tormentas, t['steps'][-1]['announcements']
assert tormentas[0]['count'] >= 8, tormentas

# tres anuncios normales: sin dato
t2 = trace(_fx(RBASE % ('', '''
<button id="chatear2">Chatear</button>
<div role="log" aria-live="polite" id="log2"></div>
<script>
document.getElementById('chatear2').addEventListener('click', () => {
  for (let i = 0; i < 3; i++) {
    const p = document.createElement('p');
    p.textContent = 'mensaje ' + i;
    document.getElementById('log2').appendChild(p);
  }
});
</script>''')), script=[{'kind': 'click', 'selector': '#chatear2'}])
assert not t2.get('announcement_storm'), 'FP tormenta'
print('4. announcement_storm ✓')

print('TEST OLA 3 PASA ✓ (embebidos, tormenta, line-clamp, tabla compleja)')
