#!/usr/bin/env python3
"""Contenido CSS generado como nombre (::before/::after con texto).

Los cuatro motores lo exponen en el nombre accesible (interop-accesibility,
issue #250): nuestro pase renderizado lo ignoraba y acusaba «sin nombre» y
«objetivo pequeño» en botones etiquetados solo con ::before — falso positivo
medido el 6-dic. Tres casos propios: nombre por ::before (no acusa), control
mudo (acusa) y content: url() (no es texto: acusa)."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

try:
    from a11y_toolkit.a11ydom import audit_dom_url
except ImportError:
    audit_dom_url = None

PAGINA = ('<!doctype html><html lang="es"><head><meta charset="utf-8"><style>\n'
          '.icon-btn::before { content: "\\2b05  Anterior"; }\n'
          '.icon-url::before { content: url(x.png); }</style>\n'
          '<title>Controles</title></head><body><main><h1>Controles</h1>\n'
          '<button class="icon-btn uno" id="con-nombre"></button>\n'
          '<button class="dos" id="mudo"></button>\n'
          '<button class="icon-url tres" id="icono-url"></button>\n'
          '</main></body></html>')

if audit_dom_url is None:
    print('sin Playwright: se omite (se omite)')
else:
    fx = tempfile.mkdtemp(prefix='a11y-gen-')
    p = os.path.join(fx, 'pagina.html')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(PAGINA)
    r = audit_dom_url('file://' + p, timeout=30, lang='en')
    assert not r.get('error'), r.get('error')
    cn = [f for f in r['findings'] if f['signal'] == 'ctrl_name']
    ejemplos = ', '.join(cn[0].get('examples', [])) if cn else ''
    assert '#con-nombre' not in ejemplos, 'FP: el nombre por ::before no se vio'
    assert '#mudo' in ejemplos, 'un control mudo debe acusar'
    assert '#icono-url' in ejemplos, 'content: url() no es texto: debe acusar'
    print('contenido generado: ::before con texto nombra; mudo y url() acusan ✓')
from a11y_toolkit.a11yaudit import audit_html
r2 = audit_html(PAGINA, url='estática', lang='en')
cn2 = [f for f in r2['findings'] if f['signal'] == 'ctrl_name']
assert len(cn2) == 1, cn2
ej2 = ', '.join(cn2[0].get('paths', []))
assert 'button:nth-of-type(1)' not in ej2, 'FP: el ::before debería nombrar al primero'
assert 'button:nth-of-type(2)' in ej2 and 'button:nth-of-type(3)' in ej2, ej2
assert 'nth-of-type(2)' in ej2 and 'nth-of-type(3)' in ej2, ej2
print('estático conservador: la regla con content nombra por clase; mudo y url() acusan ✓')
print('OK test_generated_content')
