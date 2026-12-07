#!/usr/bin/env python3
"""Bloqueo de pegar (3.3.8) y alt basura literal (1.1.1), tanda dic-2026.

- paste_block: onpaste que devuelve false o llama preventDefault en un campo
  de credencial (type=password, autocomplete de contraseña o name/id con
  password). Obligar a teclear de memoria una contraseña es un test de
  función cognitiva: los gestores de contraseñas pegan.
- alt basura: «null», «undefined», «none»… son artefactos de plantilla JS
  que hoy superan el chequeo de presencia: entran en alt_quality.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from a11y_toolkit.a11yaudit import audit_html


def _sig(html, **kw):
    r = audit_html(html, **kw)
    assert not r.get('error'), r.get('error')
    return r['findings']


BASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<title>Credenciales</title></head><body><main><h1>Credenciales</h1>'
        '<form action="/login">%s<input type="submit" value="Entrar"></form>'
        '</main></body></html>')

# ── paste_block ────────────────────────────────────────────────────────────
f = _sig(BASE % ('<label>Contraseña <input type="password" name="pwd" '
                 'onpaste="return false"></label>'))
hits = [h for h in f if h['signal'] == 'paste_block']
assert hits, [h['signal'] for h in f]
assert hits[0]['criterion'].startswith('3.3.8'), hits[0]['criterion']
assert hits[0]['severity'] == 'medium', hits[0]['severity']

f = _sig(BASE % ('<input type="text" name="usuario" autocomplete="username">'
                 '<label>Contraseña <input type="password" name="pwd" '
                 'onpaste="event.preventDefault()"></label>'))
hits = [h for h in f if h['signal'] == 'paste_block']
assert hits, 'preventDefault también es bloqueo'

# name con password aunque el type sea text (OTP aparte)
f = _sig(BASE % ('<label>Repite la contraseña <input type="text" '
                 'name="password2" onpaste="return false"></label>'))
hits = [h for h in f if h['signal'] == 'paste_block']
assert hits, 'campo de credencial por nombre'

# pegar LIBRE en credenciales: sin hallazgo
f = _sig(BASE % '<label>Contraseña <input type="password" name="pwd"></label>')
assert not [h for h in f if h['signal'] == 'paste_block'], 'FP pegar libre'

# onpaste en campo no-credencial (sanitizado de rich text): fuera del alcance
f = _sig('<!doctype html><html lang="es"><head><meta charset="utf-8">'
         '<title>Editor</title></head><body><main><h1>E</h1>'
         '<textarea onpaste="return false" name="notas"></textarea>'
         '</main></body></html>')
assert not [h for h in f if h['signal'] == 'paste_block'], 'FP rich text'

# onpaste presente pero SIN bloquear (analítica, formato): no acusa
f = _sig(BASE % ('<label>Contraseña <input type="password" name="pwd" '
                 'onpaste="medir()"></label>'))
assert not [h for h in f if h['signal'] == 'paste_block'], 'FP onpaste inocuo'

# ── alt basura literal ──────────────────────────────────────────────────────
f = _sig(BASE % ('<img src="a.png" alt="null" name="ia-null">'
                 '<img src="b.png" alt=" undefined ">'
                 '<img src="c.png" alt="none" name="ia-none">'))
hits = [h for h in f if h['signal'] == 'alt_quality']
assert hits, [h['signal'] for h in f]
ej = ' '.join(hits[0].get('examples', []))
for basura in ('null', 'undefined', 'none'):
    assert basura in ej, ej

# alt real y alt="" decorativo siguen igual que siempre
f = _sig(BASE % ('<img src="a.png" alt="Retrato de la autora">'
                 '<img src="sep.png" alt="">'))
assert not [h for h in f if h['signal'] == 'alt_quality'], 'FP alt correcto'

print('TEST PASTE/ALT ARTIFACTS PASA ✓ (3.3.8 pegar, 1.1.1 literales)')
