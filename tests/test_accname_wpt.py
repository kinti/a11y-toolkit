#!/usr/bin/env python3
"""Regresiones de nombre accesible derivadas del corpus WPT AccName (fase 3).

El comparador scripts/wpt_fase2b.py mide el nameOf del motor sobre el
elemento exacto de cada expectativa data-expectedlabel; estos tests fijan
en CI los patrones corregidos en esa medición (5.55.0): la vía rápida de
innerText solo para hojas de texto, display:contents y otros elementos sin
caja dentro del diagnóstico de nombres, el descendiente CON nombre propio
aporta su nombre (no su contenido crudo), la recursión de labelledby no
repite lo ya consumido, aria-owns concatena y reubica, la sintaxis
content: " x " / " alt " resuelve el texto alternativo y los contenedores
fieldset/table/svg se nombran por legend/caption/title.

El pase renderizado se auto-omite si Playwright no está instalado.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11ydom import audit_dom_url  # noqa: E402

try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP test_accname_wpt: Playwright no instalado')
    sys.exit(0)

CSS = '''
<style>
.fb::before { content: " before "; content: " before " / " alt-before "; }
.fa::after { content: " after "; content: " after " / " alt-after "; }
.mx::before { content: " b "; content: " b " / " start " attr(data-alt) " end "; }
.mx::after { content: " a "; content: " a " / " start " attr(data-alt2) " end "; }
.no-space::before, .no-space::after { content: "nospace"; }
.iblock > span { display: inline-block; }
</style>'''

# Cada caso conserva el patrón del fixture WPT que lo originó (comentario);
# los ids son únicos para que el target del diagnóstico sea #id
BODY = '''
<div role="button" style="display: contents;" id="dc-btn">x</div><span>fuera</span>
<div role="button" style="display: contents;" id="dc-unnamed"></div>
<fieldset id="fs"><legend>fieldset legend label</legend><input type="text"></fieldset>
<table id="tbl"><caption>table caption label</caption><tr><th>a</th></tr></table>
<svg id="svg1" width="20" height="20"><circle cx="10" cy="10" r="8"><title>circle</title></circle></svg>
<img id="decor" alt="" title="title" src="data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==">
<button aria-labelledby="chk-label" id="btn-chk">Toggle</button>
<input type="checkbox" id="chk-label" value="checkbox-value">
<label for="chk-label">Checkbox Label Text</label>
<h3 id="h-aria">heading <a href="#" aria-label="link aria-label">ignored link text</a> heading</h3>
<h3 id="h-lbl">heading <a href="#" aria-labelledby="nest-img">ignored <img id="nest-img" alt="image" src="data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw=="></a> heading</h3>
<h3 id="h-two"><a href="#" aria-labelledby="shared-img">link1</a>
  <a href="#" id="inner-link">link2 <img id="shared-img" alt="image" src="data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw=="> link3</a></h3>
<button id="btn-spans"><span>one</span> <span>two</span> <span>three</span></button>
<button id="btn-iblock" class="iblock"><span>this is an </span><dfn>example</dfn></button>
<button aria-labelledby="vis-ref" id="btn-vis">v</button>
<span id="vis-ref" style="visibility: hidden;">foo <span style="visibility: visible;">bar</span> <span style="visibility: visible;">baz</span></span>
<h2 id="h-vis">visible to all users, <span style="visibility: hidden;">oculto <span style="visibility: visible;">un-hidden for all users</span></span></h2>
<a href="https://www.w3.org/" id="lnk-owns" aria-owns="owned-warning">World Wide Web Consortium</a>
<div aria-hidden="true"><span id="owned-warning"> (opens in a new window)</span></div>
<h4 id="h-owns">Speeding <mark id="car-x">car</mark></h4>
<span id="other-owner" aria-owns="car-x">owns elsewhere</span>
<button id="btn-nospace" class="no-space">label</button>
<button id="btn-fb" class="fb fa">label</button>
<button id="btn-mix" class="mx" data-alt="alt-before" data-alt2="alt-after">label</button>
<a href="#" id="a-empty" title="title"></a>
<button aria-labelledby="sh-ref" id="s-btn" class="ex">s</button>
<label id="sh-ref">foo <div id="sh-host"></div> bar</label>
<button aria-labelledby="sl-ref" id="sl-btn" class="ex">sl</button>
<label id="sl-ref">foo <div id="sl-host"></div> bar</label>
<div aria-hidden="true"><a href="#" id="own-hidden-aria" aria-owns="nope">reflection</a></div>
<span id="nope"> (mirror)</span>
<a href="https://www.w3.org/" id="own-hidden-target" aria-owns="hidden-owned">World Wide Web Consortium</a>
<span id="hidden-owned" style="display: none;"> (never)</span>
<script>
  document.getElementById('sh-host').attachShadow({mode: 'open'}).innerHTML =
    '<div aria-label="bar"></div>';
  document.getElementById('sl-host').attachShadow({mode: 'open'}).innerHTML =
    '<slot>slotted</slot>';
</script>'''

PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<title>accname wpt</title>' + CSS + '</head><body>' + BODY + '</body></html>')

_tmp = tempfile.mkdtemp(prefix='a11y_accname_')
_path = os.path.join(_tmp, 'accname-wpt.html')
with open(_path, 'w', encoding='utf-8') as _f:
    _f.write(PAGE)
_rep = audit_dom_url('file://' + _path, timeout=60, lang='en')
assert not _rep.get('error'), _rep.get('error')
NAMES = {item['target']: ' '.join(item['name'].split())
         for item in _rep.get('computed_names', [])}


def _name(el_id):
    return NAMES.get('#' + el_id)


# ── 1. sin caja pero renderizado: display:contents entra al diagnóstico ─────
# (comp_name_from_content_display_contents: 13 omisiones)
assert _name('dc-btn') == 'x', ('dc-btn', _name('dc-btn'))
_ctrl = next((h for h in _rep.get('findings', []) if h['signal'] == 'ctrl_name'), None)
assert _ctrl and any('dc-unnamed' in ex for ex in _ctrl.get('examples', [])), _ctrl
assert _name('a-empty') == 'title', ('a-empty', _name('a-empty'))
print('1. display:contents y enlace vacío con title: dentro del diagnóstico,'
      ' el control sin nombre acusa ✓')

# ── 2. contenedores con nombre nativo: legend, caption, title de svg ────────
# (comp_host_language_label: 5 vacíos que esperaban nombre)
assert _name('fs') == 'fieldset legend label', ('fs', _name('fs'))
assert _name('tbl') == 'table caption label', ('tbl', _name('tbl'))
assert _name('svg1') == 'circle', ('svg1', _name('svg1'))
print('2. fieldset>legend, table>caption y svg>title nombran al contenedor ✓')

# ── 3. alt presente (aunque vacío) corta la cadena: title NO lo sustituye ───
# (comp_tooltip.tentative: img con alt="" y title)
assert _name('decor') in (None, ''), ('decor', _name('decor'))
print('3. img decorativa (alt="") sin nombre aunque lleve title ✓')

# ── 4. labelledby que apunta a un control: aporta SU nombre accesible ───────
# (comp_embedded_control: checkbox/radio nombrados por <label for>)
assert _name('btn-chk') == 'Checkbox Label Text', ('btn-chk', _name('btn-chk'))
print('4. la referencia labelledby a un checkbox devuelve su nombre (label for) ✓')

# ── 5. el descendiente con nombre propio aporta SU nombre, no su texto ──────
# (comp_name_from_content: headings con enlaces anidados)
assert _name('h-aria') == 'heading link aria-label heading', ('h-aria', _name('h-aria'))
assert _name('h-lbl') == 'heading image heading', ('h-lbl', _name('h-lbl'))
print('5. enlace anidado con aria-label/labelledby aporta su nombre ✓')

# ── 6. recursión de labelledby: lo ya referenciado no se repite ─────────────
# (heading con dos enlaces que comparten la imagen: "image link2 link3")
assert _name('h-two') == 'image link2 link3', ('h-two', _name('h-two'))
assert _name('inner-link') == 'link2 image link3', ('inner-link', _name('inner-link'))
print('6. la imagen ya consumida por el primer enlace no se repite en el segundo ✓')

# ── 7. innerText solo para hojas de texto: el árbol decide el espaciado ─────
# (botones con spans inline/inline-block; label con shadow y slot)
assert _name('btn-spans') == 'one two three', ('btn-spans', _name('btn-spans'))
assert _name('btn-iblock') == 'this is an example', ('btn-iblock', _name('btn-iblock'))
assert _name('btn-vis') == 'foo bar baz', ('btn-vis', _name('btn-vis'))
assert _name('h-vis') == 'visible to all users, un-hidden for all users', ('h-vis', _name('h-vis'))
assert _name('s-btn') == 'foo bar bar', ('s-btn', _name('s-btn'))
assert _name('sl-btn') == 'foo slotted bar', ('sl-btn', _name('sl-btn'))
print('7. espaciado por el árbol (spans, inline-block, visibility, shadow, slot) ✓')

# ── 8. aria-owns: concatena al contenido, reubica y sabe ignorar ────────────
# (aria-owns: concatenación, exclusión del reubicado, ignores preservados)
assert _name('lnk-owns') == 'World Wide Web Consortium (opens in a new window)', \
    ('lnk-owns', _name('lnk-owns'))
assert _name('h-owns') == 'Speeding', ('h-owns', _name('h-owns'))
# (propietario bajo aria-hidden: fuera del informe por hiddenStatic; la regla
# «ignore aria-owns» la re-mide el comparador WPT sobre nameOf directo)
assert _name('own-hidden-target') == 'World Wide Web Consortium', \
    ('own-hidden-target', _name('own-hidden-target'))
print('8. aria-owns concatena, excluye lo reubicado e ignora propietario/poseído ocultos ✓')

# ── 9. contenido CSS: pegado sin espacios y sintaxis " x " / " alt " ────────
# (comp_name_from_content: no-space joiner y alternative text con attr())
assert _name('btn-nospace') == 'nospacelabelnospace', ('btn-nospace', _name('btn-nospace'))
assert _name('btn-fb') == 'alt-before label alt-after', ('btn-fb', _name('btn-fb'))
assert _name('btn-mix') == 'start alt-before end label start alt-after end', \
    ('btn-mix', _name('btn-mix'))
print('9. pseudo-elementos: pegado literal y texto alternativo content/alt con attr() ✓')

# ── 10. componente realista: filtro de tienda con envoltorios sin caja ──────
COMPONENT = '''
<nav aria-label="Filtros">
  <div style="display: contents;">
    <button id="c-clear"><span>Limpiar</span> <span>filtros</span></button>
    <button id="c-save" class="fb">Guardar</button>
  </div>
</nav>
<fieldset id="c-fs"><legend>Precio</legend>
  <label for="c-min">Mínimo</label><input id="c-min" type="number">
</fieldset>
<a href="/producto" id="c-card">Añadir <img alt="al carrito" src="data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw=="></a>'''
_comp_path = os.path.join(_tmp, 'componente.html')
with open(_comp_path, 'w', encoding='utf-8') as _f:
    _f.write('<!doctype html><html lang="es"><head><meta charset="utf-8">'
             '<title>componente</title>' + CSS + '</head><body>' + COMPONENT + '</body></html>')
_crep = audit_dom_url('file://' + _comp_path, timeout=60, lang='es')
assert not _crep.get('error'), _crep.get('error')
_CN = {i['target']: ' '.join(i['name'].split()) for i in _crep.get('computed_names', [])}
assert _CN.get('#c-clear') == 'Limpiar filtros', ('c-clear', _CN.get('#c-clear'))
assert _CN.get('#c-save') == 'alt-before Guardar', ('c-save', _CN.get('#c-save'))
assert _CN.get('#c-fs') == 'Precio', ('c-fs', _CN.get('#c-fs'))
assert _CN.get('#c-card') == 'Añadir al carrito', ('c-card', _CN.get('#c-card'))
assert not [h for h in _crep.get('findings', []) if h['signal'] == 'ctrl_name'], \
    [h.get('examples') for h in _crep['findings'] if h['signal'] == 'ctrl_name']
print('10. componente realista: envoltorio display:contents, legend y alt de img ✓')

print('OK test_accname_wpt')
