#!/usr/bin/env python3
"""Señales renderizadas de la tanda dic-2026.

- caret_hidden (2.4.7): caret-color transparente en un campo: el indicador
  de escritura es invisible y quien teclea no ve dónde está.
- table_display_stripped (1.3.1): CSS despelleja la tabla (display block en
  la tabla o en la mitad de sus celdas, el patrón «tabla apilada»
  responsive): la semántica de tabla desaparece del árbol.
- base_select_unnamed (4.1.2): un <select appearance:base-select> con
  opciones de solo icono: la opción sin nombre es un fantasma en la lista.
- hidden_tab_stop (2.4.3): el Tab aterriza en un elemento de 0px/opacidad
  ~0 (el menú escondido de La Liga): el foco viaja a lo invisible.
- pattern_dialog_no_focus_return (2.4.3): al cerrar un diálogo con Escape,
  el foco no vuelve al lanzador identificado.
- trace: los anuncios hechos con ariaNotify (Chromium 134+) entran al
  log del viaje — el colector de regiones vivas era ciego a ellos."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

try:
    import playwright  # noqa: F401
    from a11y_toolkit.a11ydom import audit_dom_url, audit_keyboard
    from a11y_toolkit.a11ypatterns import audit_patterns
except ImportError:
    print('SKIP test_rendered_wave: Playwright no instalado')
    sys.exit(0)


def _fx(html):
    d = tempfile.mkdtemp(prefix='a11y-rw-')
    p = os.path.join(d, 'p.html')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(html)
    return 'file://' + p


BASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<title>RW</title><style>%s</style></head><body><main><h1>RW</h1>%s'
        '</main></body></html>')

# ── caret_hidden ───────────────────────────────────────────────────────────
r = audit_dom_url(_fx(BASE % ('.ghost { caret-color: transparent; }',
        '<label>Nombre <input class="ghost" name="n"></label>')), timeout=30)
assert not r.get('error'), r.get('error')
hits = [h for h in r['findings'] if h['signal'] == 'caret_hidden']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['criterion'].startswith('2.4.7'), hits[0]['criterion']

r = audit_dom_url(_fx(BASE % ('',
        '<label>Nombre <input name="n"></label>')), timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'caret_hidden'], 'FP caret'

# ── table_display_stripped ─────────────────────────────────────────────────
r = audit_dom_url(_fx(BASE % (
        'table.stripped td { display: block; }',
        '<table class="stripped"><tr><th>Producto</th><td>Café</td>'
        '<td>Té</td><td>Cacao</td></tr></table>')), timeout=30)
hits = [h for h in r['findings'] if h['signal'] == 'table_display_stripped']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['criterion'].startswith('1.3.1'), hits[0]['criterion']

# tabla normal y tabla con rol explícito re-declarado: sin hallazgo
r = audit_dom_url(_fx(BASE % ('',
        '<table><tr><th>P</th><td>Café</td></tr></table>'
        '<table role="table" style="display:block"><tr><th>P</th>'
        '<td>Café</td></tr></table>')), timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'table_display_stripped'], 'FP tabla'

# ── base_select_unnamed ────────────────────────────────────────────────────
r = audit_dom_url(_fx(BASE % (
        'select { appearance: base-select; }',
        '<label>Idioma <select name="lang">'
        '<option value="es"><img src="es.png" alt="Español"> Español</option>'
        '<option value="en"><img src="en.png"></option>'
        '</select></label>')), timeout=30)
hits = [h for h in r['findings'] if h['signal'] == 'base_select_unnamed']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['criterion'].startswith('4.1.2'), hits[0]['criterion']

# select clásico: la señal no aplica (appearance normal)
r = audit_dom_url(_fx(BASE % ('',
        '<label>Idioma <select name="lang"><option value="en">'
        '<img src="en.png"></option></select></label>')), timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'base_select_unnamed'], 'FP select'

# ── hidden_tab_stop (pase de teclado real) ─────────────────────────────────
hidden = audit_keyboard(_fx(BASE % (
        'a.ghost-link { display: block; width: 0; height: 0; overflow: hidden; }',
        '<a href="#x" class="ghost-link">Secreto</a>'
        '<a href="#y">Visible</a>')), max_steps=8, timeout=30)
hits = [h for h in hidden['findings'] if h['signal'] == 'hidden_tab_stop']
assert hits, hidden['findings']
assert hits[0]['criterion'].startswith('2.4.3'), hits[0]['criterion']

ok_kb = audit_keyboard(_fx(BASE % ('',
        '<a href="#x">Uno</a><a href="#y">Dos</a>')), max_steps=8, timeout=30)
assert not [h for h in ok_kb['findings'] if h['signal'] == 'hidden_tab_stop'], 'FP tab'

# ── pattern_dialog_no_focus_return ─────────────────────────────────────────
r = audit_patterns(_fx(BASE % ('', '''
<script>
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.getElementById('dlg').hidden = true;
});
</script>
<button id="open" aria-haspopup="dialog" aria-expanded="true"
        aria-controls="dlg">Abrir</button>
<div role="dialog" aria-modal="true" aria-label="Confirmar" id="dlg">
  <p>¿Seguro?</p><button>X</button>
</div>''')), timeout=30)
hits = [h for h in r['findings'] if h['signal'] == 'pattern_dialog_no_focus_return']
assert hits, [h['signal'] for h in r['findings']]

good = audit_patterns(_fx(BASE % ('', '''
<script>
const b = document.getElementById('open'), d = document.getElementById('dlg');
b.addEventListener('click', () => d.showModal ? d.showModal() : null);
d.addEventListener('close', () => b.focus());
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && d.open === undefined) { d.hidden = true; b.focus(); }
});
</script>
<button id="open" aria-haspopup="dialog" aria-expanded="true"
        aria-controls="dlg">Abrir</button>
<div role="dialog" aria-modal="true" aria-label="Confirmar" id="dlg">
  <p>¿Seguro?</p><button>X</button>
</div>''')), timeout=30)
assert not [h for h in good['findings']
            if h['signal'] == 'pattern_dialog_no_focus_return'], 'FP retorno'

# ── trace: los anuncios con ariaNotify entran al log del viaje ─────────────
from a11y_toolkit.a11ytrace import trace  # noqa: E402

t = trace(_fx(BASE % ('', '''
<button id="save" onclick="document.getElementById('host').ariaNotify(
    'Guardado con ariaNotify')">Guardar</button>
<div id="host"></div>''')), script=[{'kind': 'click', 'selector': '#save'}])
assert 'error' not in t, t.get('error')
anns = [a for s in t['steps'] for a in s['announcements'] if a.get('role') == 'ariaNotify']
assert anns and 'Guardado con ariaNotify' in anns[0]['text'], t['steps'][-1]['announcements']

print('TEST RENDERED WAVE PASA ✓ (caret, tabla CSS, base-select, tab oculto, diálogo, ariaNotify)')
