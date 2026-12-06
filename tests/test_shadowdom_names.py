#!/usr/bin/env python3
"""Nombres a través del shadow DOM y por aria-owns (interop-accessibility).

El innerText y el textContent NO cruzan la frontera del shadow: el walk del
nameOf recorre ahora el shadow root, los <slot> (nodos asignados o contenido
por defecto) y sigue aria-owns. Cuatro fixtures PROPIOS (no copias de WPT)"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

try:
    from a11y_toolkit.a11ydom import audit_dom_url
except ImportError:
    audit_dom_url = None

PAGINA = ('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>S</title></head>'
          '<body><main><h1>S</h1>\n'
          '<label id="et1"><div id="h1"></div></label>'
          '<button id="b1" aria-labelledby="et1"></button>\n'
          '<label id="et2"><div id="h2">slotted</div></label>'
          '<button id="b2" aria-labelledby="et2"></button>\n'
          '<span id="poseido">Texto del poseído</span>'
          '<button id="b3" aria-owns="poseido"></button>\n'
          '<button id="mudo"></button>\n'
          '<script>\n'
          'document.getElementById("h1").attachShadow({mode:"open"}).innerHTML ='
          ' \'foo <slot>por defecto</slot> bar\';\n'
          'document.getElementById("h2").attachShadow({mode:"open"}).innerHTML ='
          ' \'foo <slot></slot> bar\';\n'
          '</script></main></body></html>')

if audit_dom_url is None:
    print('sin Playwright: se omite (se omite)')
else:
    fx = tempfile.mkdtemp(prefix='a11y-shadow-')
    p = os.path.join(fx, 'pagina.html')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(PAGINA)
    r = audit_dom_url('file://' + p, timeout=30, lang='en')
    assert not r.get('error'), r.get('error')
    cn = [f for f in r['findings'] if f['signal'] == 'ctrl_name']
    ejemplos = ', '.join(cn[0].get('examples', [])) if cn else ''
    assert '#b1' not in ejemplos, 'FP: el shadow por defecto debería nombrar a b1'
    assert '#b2' not in ejemplos, 'FP: el slot con texto asignado debería nombrar a b2'
    assert '#b3' not in ejemplos, 'FP: el aria-owns debería nombrar a b3'
    assert '#mudo' in ejemplos, 'el botón mudo sigue acusando (precisión en las dos direcciones)'
    print('shadow + slot + aria-owns: los tres nombran; el mudo acusa ✓')
print('OK test_shadowdom_names')
