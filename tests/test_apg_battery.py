#!/usr/bin/env python3
"""Regresiones nacidas de la batería contra falsos positivos (29-nov-2026).

La batería pasa los ejemplos oficiales de ARIA del W3C por el motor: son
páginas buenas por definición, así que ahí cada acusación o es un falso
positivo del motor o un defecto real del ejemplo, y hay que saber cuál.
Este test fija los falsos positivos que la batería destapó, con fixtures
propios (no copiados del W3C). Los defectos reales que también destapó no
se tocan: se acusan y está bien (iframes sin título, árbol sin
`aria-selected`, un id repetido en un árbol sombra, la zona de código que no
se puede desplazar con teclado).
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_html  # noqa: E402

# 1. <a> sin href con un rol de control explícito y en el orden de tabulación:
#    se anuncia como ese control (el botón con <a> del ejemplo oficial de ARIA)
H = lambda b: ('<html lang="en"><head><title>t</title></head><body><h1>Page</h1>'
               + b + '</body></html>')
def sale_a_no_href(b):
    return any(f['signal'] == 'a_no_href' for f in audit_html(H(b), lang='en')['findings'])

assert not sale_a_no_href('<a role="button" tabindex="0" aria-pressed="false">Mute</a>')
assert not sale_a_no_href('<a href="/x" role="button" tabindex="0">Mute</a>')
# lo que sigue acusándose: sin tabindex no se alcanza con teclado; con rol de
# enlace y sin href no es un enlace; sin rol es un genérico con clic
assert sale_a_no_href('<a role="button" id="x">Mute</a>')
assert sale_a_no_href('<a role="link" tabindex="0">Go</a>')
assert sale_a_no_href('<a tabindex="0" onclick="x()">Do it</a>')
assert sale_a_no_href('<a onclick="x()">Do it</a>')
print('1. <a role="button" tabindex="0"> ya no se acusa de no ser enlace ✓')

# 2. nombre accesible renderizado: un control HECHO con otra etiqueta toma el
#    nombre de su contenido, como hacen los botones nativos
try:
    from a11y_toolkit.a11ydom import audit_dom_url
    import pathlib
    fx = tempfile.mkdtemp(prefix='a11y-apg-')

    def renderizado(body):
        p = os.path.join(fx, 'c.html')
        with open(p, 'w', encoding='utf-8') as f:
            f.write('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>'
                    '</head><body><h1>Page</h1><main>' + body + '</main></body></html>')
        r = audit_dom_url('file://' + p, timeout=30, lang='en')
        assert not r.get('error'), r.get('error')
        return [f for f in r['findings'] if f['signal'] == 'ctrl_name']

    assert not renderizado('<div role="button" tabindex="0">Print Page</div>')
    assert not renderizado('<span role="button" tabindex="0">Open</span>')
    assert not renderizado('<div role="button" tabindex="0" aria-label="Cerrar"></div>')
    # solo un icono bajo aria-hidden: sin nombre de verdad, y con tamaño
    icono = ('<div role="button" tabindex="0" style="display:inline-block;width:40px;'
             'height:24px;background:#ccc"><svg aria-hidden="true" width="16" '
             'height="16"></svg></div>')
    assert renderizado(icono), 'un botón de icono sin nombre debe acusarse'
    dos = renderizado(icono + '<div role="button" tabindex="0">Con nombre</div>')
    assert len(dos) == 1 and 'Con nombre' not in str(dos[0].get('examples')), dos
    print('2. nombre de controles hechos con div o span (renderizado) ✓')
except ImportError:
    print('2. sin Chromium: nombre renderizado no probado (se omite)')

print('OK test_apg_battery')
