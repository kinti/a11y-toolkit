#!/usr/bin/env python3
"""Bloque journey de la tanda dic-2026.

- silent_routes (4.1.3, dato del trace): un clic cambia la ruta SPA y NADA
  se anuncia ni el foco se mueve — el cambio de «página» es invisible para
  quien no la ve. Una navegación completa NO cuenta (el contexto muere; el
  colector se re-arma y se declara full_nav).
- redundant_entries (3.3.7, dato del trace): el mismo campo rellenado en
  dos tramos separados por un envío — candidatura a entrada redundante,
  confirmación humana.
- error_not_persistent (3.3.1): el error identificado tras el envío
  DESAPARECE al salir del campo (blur): quien vuelve atrás ya no ve qué
  fallaba (el bug clásico de los plugins de formularios de WordPress)."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

try:
    import playwright  # noqa: F401
    from a11y_toolkit.a11ytrace import trace
    from a11y_toolkit.a11ydom import audit_forms
except ImportError:
    print('SKIP test_journey_wave: Playwright no instalado')
    sys.exit(0)


def _fx(html):
    d = tempfile.mkdtemp(prefix='a11y-jw-')
    p = os.path.join(d, 'p.html')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(html)
    return 'file://' + p


BASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<title>JW</title>%s</head><body><main><h1>JW</h1>%s'
        '</main></body></html>')

# ── silent_routes ──────────────────────────────────────────────────────────
silent = trace(_fx(BASE % ('', '''
<nav><a href="#/pedidos" id="nav">Pedidos</a></nav>
<script>
document.getElementById('nav').addEventListener('click', () => {
  location.hash = '#/pedidos';   // cambia la ruta; nadie anuncia nada
});
</script>''')), script=[{'kind': 'click', 'selector': '#nav'}])
assert 'error' not in silent, silent.get('error')
assert silent.get('silent_routes'), silent['steps']

loud = trace(_fx(BASE % ('', '''
<nav><a href="#/pedidos" id="nav">Pedidos</a></nav>
<div role="status" aria-live="polite" id="sr"></div>
<script>
document.getElementById('nav').addEventListener('click', () => {
  location.hash = '#/pedidos';
  document.getElementById('sr').textContent = 'Vista Pedidos cargada';
});
</script>''')), script=[{'kind': 'click', 'selector': '#nav'}])
assert 'error' not in loud
assert not loud.get('silent_routes'), loud['silent_routes']

# ── redundant_entries ──────────────────────────────────────────────────────
red = trace(_fx(BASE % ('', '''
<form><label>Email <input id="email" name="email"></label>
<button type="submit" id="next">Siguiente</button></form>
<script>document.querySelector('form').addEventListener('submit', e => {
  e.preventDefault();});</script>''')),
    script=[{'kind': 'fill', 'selector': '#email', 'value': 'a@b.co'},
            {'kind': 'click', 'selector': '#next'},
            {'kind': 'fill', 'selector': '#email', 'value': 'a@b.co'}])
assert 'error' not in red
assert red.get('redundant_entries'), red.get('redundant_entries')
assert red['redundant_entries'][0]['field'] == '#email'

single = trace(_fx(BASE % ('', '''
<form><label>Email <input id="email" name="email"></label></form>''')),
    script=[{'kind': 'fill', 'selector': '#email', 'value': 'a@b.co'}])
assert not single.get('redundant_entries'), single.get('redundant_entries')

# ── error_not_persistent ───────────────────────────────────────────────────
# novalidate: los errores que se prueban son los del JS (aria-describedby);
# la validación nativa bloquearía el submit y el manejador jamás correría
r = audit_forms(_fx(BASE % ('', '''
<form action="/registro" method="get" novalidate>
<label>Email <input id="mail" name="mail" type="email" required></label>
<span id="err-mail" hidden>Error: email obligatorio</span>
<button type="submit">Enviar</button></form>
<script>
document.querySelector('form').addEventListener('submit', e => {
  e.preventDefault();
  const f = document.getElementById('mail');
  f.setAttribute('aria-invalid', 'true');
  f.setAttribute('aria-describedby', 'err-mail');
  document.getElementById('err-mail').hidden = false;
  f.addEventListener('blur', () => {
    // el bug clásico de plugins de formularios: al salir del campo, el
    // error se esfuma
    document.getElementById('err-mail').hidden = true;
  }, { once: true });
});
</script>''')), timeout=30)
assert not r.get('error'), r.get('error')
hits = [h for h in r['findings'] if h['signal'] == 'error_not_persistent']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['criterion'].startswith('3.3.1'), hits[0]['criterion']

r = audit_forms(_fx(BASE % ('', '''
<form action="/registro" method="get" novalidate>
<label>Email <input id="mail" name="mail" type="email" required></label>
<span id="err-mail" hidden>Error: email obligatorio</span>
<button type="submit">Enviar</button></form>
<script>
document.querySelector('form').addEventListener('submit', e => {
  e.preventDefault();
  const f = document.getElementById('mail');
  f.setAttribute('aria-invalid', 'true');
  f.setAttribute('aria-describedby', 'err-mail');
  document.getElementById('err-mail').hidden = false;
});   // este error PERSISTE al blur
</script>''')), timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'error_not_persistent'], 'FP persistente'

print('TEST JOURNEY WAVE PASA ✓ (ruta SPA silenciosa, re-entrada, error volátil)')
