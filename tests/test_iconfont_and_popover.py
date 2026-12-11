#!/usr/bin/env python3
"""Señales estáticas de nombre/rol de la tanda de dic-2026.

Cuatro casos propios:
- icon_font_name (4.1.2): el nombre accesible son glifos del Área de Uso
  Privado Unicode (icon fonts). Un nombre «no vacío» de PUA no es un nombre:
  el lector anuncia el glifo o nada. hoy pasa limpio.
- popover_target_bad (4.1.2): popovertarget solo actúa en button/input;
  en otro elemento la invocación declarativa jamás dispara.
- popover_no_role (4.1.2): un popover sin rol explícito se expone como
  generic al abrirse (HTML-AAM): el usuario no sabe qué es.
- aria_hidden_document (1.3.1): aria-hidden="true" en html/body oculta
  la página entera del árbol de accesibilidad.
Y la higiene ARIA 1.3: roles sectionheader/sectionfooter no pueden ser
«desconocidos», aria-details admite lista de ids (un id muerto acusa)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from a11y_toolkit.a11yaudit import audit_html


def _sig(html, **kw):
    r = audit_html(html, **kw)
    assert not r.get('error'), r.get('error')
    return r['findings']


BASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<title>Naming</title></head><body><main><h1>Naming</h1>%s'
        '</main></body></html>')

# ── icon_font_name ─────────────────────────────────────────────────────────
f = _sig(BASE % '<a href="/x">\ue903</a><button>\ue904\ue905</button>')
hits = [h for h in f if h['signal'] == 'icon_font_name']
assert hits, [h['signal'] for h in f]
assert hits[0]['criterion'].startswith('4.1.2'), hits[0]['criterion']
assert hits[0]['severity'] == 'medium', hits[0]['severity']
assert len(hits[0].get('examples', [])) >= 1

# con aria-label el nombre es real; con texto humano al lado, tampoco acusa
f = _sig(BASE % ('<a href="/x">\ue903 Buscar</a>'
                 '<button aria-label="Cerrar">\ue903</button>'
                 '<button><span aria-hidden="true">\ue903</span> Menú</button>'))
assert not [h for h in f if h['signal'] == 'icon_font_name'], 'FP icon font'

# aria-label PUA también acusa: la precedencia accname no salva al usuario
f = _sig(BASE % '<button aria-label="\ue904">Compra</button>')
assert [h for h in f if h['signal'] == 'icon_font_name'], 'aria-label PUA'

# ── popover_target_bad ─────────────────────────────────────────────────────
f = _sig(BASE % ('<div role="button" tabindex="0" popovertarget="pop">Abrir</div>'
                 '<div id="pop" popover role="note">Info</div>'))
hits = [h for h in f if h['signal'] == 'popover_target_bad']
assert hits, [h['signal'] for h in f]
assert hits[0]['criterion'].startswith('4.1.2')

# en button/input es legal; y con onclick el autor puede abrir por JS
f = _sig(BASE % ('<button popovertarget="pop">Abrir</button>'
                 '<div role="button" tabindex="0" onclick="abrir()" '
                 'popovertarget="pop">JS</div>'
                 '<div id="pop" popover role="note">Info</div>'))
assert not [h for h in f if h['signal'] == 'popover_target_bad'], 'FP popovertarget'

# ── popover_no_role ────────────────────────────────────────────────────────
f = _sig(BASE % ('<button popovertarget="pop">Abrir</button>'
                 '<div id="pop" popover>Contenido plano</div>'))
hits = [h for h in f if h['signal'] == 'popover_no_role']
assert hits, [h['signal'] for h in f]
assert hits[0]['severity'] == 'low', hits[0]['severity']

# dialog popover y rol explícito pasan
f = _sig(BASE % ('<button popovertarget="pop">Abrir</button>'
                 '<dialog id="pop" popover>Diálogo</dialog>'
                 '<div id="pop2" popover role="note" aria-label="Nota">N</div>'))
assert not [h for h in f if h['signal'] == 'popover_no_role'], 'FP popover rol'

# ── invoker: submit/reset con dueño de form jamás invoca (WHATWG 2025) ──────
f = _sig(BASE % ('<form action="/go">'
                 '<button type="submit" command="toggle-popover" '
                 'commandfor="pop">Enviar</button>'
                 '<button command="show-popover" commandfor="pop">Implicit</button>'
                 '</form><div id="pop" popover role="note">Info</div>'))
hits = [h for h in f if h['signal'] == 'invoker_command_bad']
assert hits, [h['signal'] for h in f]
ej = ' '.join(hits[0].get('examples', []))
assert 'submit' in ej or 'reset' in ej, ej

# fuera de form (o con type=button) el invoker vive: sin hallazgo
f = _sig(BASE % ('<form><button type="button" command="toggle-popover" '
                 'commandfor="pop">OK</button></form>'
                 '<div id="pop" popover role="note">Info</div>'))
assert not [h for h in f if h['signal'] == 'invoker_command_bad'], 'FP invoker'

# ── ARIA 1.3: roles nuevos no son desconocidos; aria-details lista de ids ──
f = _sig(BASE % ('<div role="sectionheader">Cabecera de sección</div>'
                 '<footer role="sectionfooter">Pie</footer>'))
assert not [h for h in f if h['signal'] == 'role_unknown'], 'roles 1.3 validos'
f = _sig(BASE % '<div role="sectionheader">S</div><div role="nada-legal">x</div>')
assert [h for h in f if h['signal'] == 'role_unknown'], 'control: rol falso'

f = _sig(BASE % ('<p aria-details="nota-a nota-b" id="t">Texto</p>'
                 '<p id="nota-a">Detalle A</p>'))
assert not [h for h in f if h['signal'] == 'aria_ref_missing'], \
    'una referencia viva basta: la lista parcialmente muerta no acusa (axe pass195)'
f = _sig(BASE % ('<p aria-details="nota-a nota-b" id="t">Texto</p>'
                 '<p id="otra">Detalle</p>'))
hits = [h for h in f if h['signal'] == 'aria_ref_missing']
assert hits, 'aria-details con TODOS los ids muertos debe acusar'
assert 'nota-a' in ' '.join(hits[0].get('examples', [])), hits[0].get('examples')

f = _sig(BASE % ('<p aria-details="nota-a nota-b" id="t">Texto</p>'
                 '<p id="nota-a">A</p><p id="nota-b">B</p>'))
assert not [h for h in f if h['signal'] == 'aria_ref_missing'], 'FP aria-details'

# ── aria_hidden_document ───────────────────────────────────────────────────
f = _sig('<!doctype html><html lang="es" aria-hidden="true"><head>'
         '<meta charset="utf-8"><title>Oculto</title></head><body></body></html>')
hits = [h for h in f if h['signal'] == 'aria_hidden_document']
assert hits, [h['signal'] for h in f]
assert hits[0]['severity'] == 'high', hits[0]['severity']

# until-found es legal; sin aria-hidden obviamente no acusa
f = _sig('<!doctype html><html lang="es" aria-hidden="until-found"><head>'
         '<meta charset="utf-8"><title>Bien</title></head><body></body></html>')
assert not [h for h in f if h['signal'] == 'aria_hidden_document'], 'FP until-found'

print('TEST NAMING WAVE ESTATICO PASA ✓ (icon fonts, popover, invoker, ARIA 1.3)')
