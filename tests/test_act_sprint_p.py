#!/usr/bin/env python3
"""Sprint ACT, reglas propuestas: texto recortado al ampliar (1.4.4), regla
ACT 59br37. Una caja con `overflow: hidden` y altura fija corta líneas de
texto cuando la página se amplía al 200 %. Fixtures propios (no copias de los
casos oficiales): un caso positivo, uno negativo y uno no aplicable."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

try:
    from a11y_toolkit.a11ydom import audit_dom_url
except ImportError:
    audit_dom_url = None

TEXTO = ('En un lugar de la Mancha, de cuyo nombre no quiero acordarme, no ha '
         'mucho tiempo que vivía un hidalgo de los de lanza en astillero. '
         'Corridas y toros, ferias y mercados, todo cabe en esta caja. ')

CASOS = [
    # (estilo de la caja, debe acusarse). La altura corta una línea por la
    # mitad: con line-height 1.5 cada línea mide 24 px y la caja deja ver
    # una línea y un trozo de la siguiente.
    ('overflow: hidden; height: 1.5em; font-size: 16px', True),    # corta la segunda línea
    ('overflow: hidden; height: 2.2em; font-size: 16px; line-height: 1.5', True),
    ('overflow: clip; height: 1.5em; font-size: 16px', True),      # clip, no solo hidden
    ('overflow: auto; height: 1.5em; font-size: 16px; line-height: 1.5', False),   # se puede desplazar
    ('overflow: visible; font-size: 16px; line-height: 1.5', False),                # no recorta
    ('overflow: hidden; height: 12em; font-size: 16px; line-height: 1.5', False),   # sobra altura
    ('display: none; overflow: hidden; height: 1em', False),       # no se ve: no aplica
]

if audit_dom_url is None:
    print('sin Playwright: se omite (se omite)')
else:
    fx = tempfile.mkdtemp(prefix='a11y-zoom-')
    for i, (estilo, esperado) in enumerate(CASOS):
        p = os.path.join(fx, 'c%d.html' % i)
        with open(p, 'w', encoding='utf-8') as f:
            f.write('<!doctype html><html lang="es"><head><meta charset="utf-8">'
                    '<title>Ampliar</title></head><body><h1>Prueba</h1><main>'
                    '<div style="%s">%s</div></main></body></html>' % (estilo, TEXTO))
        r = audit_dom_url('file://' + p, timeout=30, lang='en')
        assert not r.get('error'), r.get('error')
        sale = [f for f in r['findings'] if f['signal'] == 'text_clipped_zoom']
        assert bool(sale) == esperado, (estilo, esperado, [(f['signal'], f['severity']) for f in r['findings']])
        if sale:
            assert sale[0]['severity'] == 'medium' and sale[0]['criterion'].startswith('1.4.4'), sale[0]
            assert sale[0]['remediation'], 'todo hallazgo lleva su arreglo'
    print('59br37: caja que corta líneas acusa; desplazable, sin recorte, alta u oculta no ✓')

print('OK test_act_sprint_p')
