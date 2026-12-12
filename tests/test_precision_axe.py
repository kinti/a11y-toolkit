#!/usr/bin/env python3
"""Precisión frente a la referencia conductual axe-core (4.14.1).

Cubre las causas raíz documentadas en docs/PRECISION.md:
  - presupuesto de candidatos y cobertura declarada
  - totales reales separados de los ejemplos recortados
  - contraste contado por ELEMENTOS, no por grupos fg/bg
  - estructura de listas de descripción (<dl>/<dt>/<dd>)
  - aplicabilidad y geometría de target-size (círculo de 24 px)
  - aria-hidden solo si el descendiente entra de verdad en la tabulación
  - foco tapado con evidencia (elementFromPoint), no por geometría de header

El pase renderizado se auto-omite si Playwright no está instalado.
"""
import os
import sys
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_html          # noqa: E402
from a11y_toolkit.a11ydom import audit_dom_url        # noqa: E402

PAGE = '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{t}</title>{css}</head><body>{body}</body></html>'


def _finding(rep, signal):
    return next((h for h in rep.get('findings', []) if h['signal'] == signal), None)


def _write(tmpdir, name, body, css=''):
    path = os.path.join(tmpdir, name + '.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(PAGE.format(t=name, css=css, body=body))
    return 'file://' + path


# ── 1. <dl> estático: grupos, div envolvente, hijos ilegales ────────────────
def _dl(body):
    rep = audit_html(PAGE.format(t='dl', css='', body=body))
    return _finding(rep, 'dl_structure')


assert _dl('<dl><dt>A</dt><dd>a</dd></dl>') is None
assert _dl('<dl><dt>A</dt><dt>B</dt><dd>Shared</dd><dd>Alternative</dd></dl>') is None
assert _dl('<dl><div><dt>A</dt><dd>a</dd></div></dl>') is None
assert _dl('<dl><dt>A<dd>a<dt>B<dd>b</dl>') is None          # cierre implícito
# div ENCAJADO dentro del wrapper: el content model solo permite UN nivel
# de div envolvente; el estático y el renderizado acusan igual (alineado)
assert _dl('<dl><div><div><dt>A</dt><dd>a</dd></div></div></dl>') is not None
for _bad in ('<dl><dt>A</dt></dl>', '<dl><dd>a</dd></dl>',
             '<dl><p>x</p><dt>A</dt><dd>a</dd></dl>',
             '<dl><dd>a</dd><dt>A</dt><dd>b</dd></dl>'):
    _f = _dl(_bad)
    assert _f and _f.get('count') == 1, (_bad, _f)
print('1. dl_structure: grupos válidos, div envolvente y cierres implícitos; '
      'dt sin dd, dd sin dt e hijos ilegales acusan ✓')

good_labels = ''.join(f'<a href="#item{i}" aria-label="Item {i}">Item {i}</a>' for i in range(30))
bad_label = '<a id="bad-label" href="#account" aria-label="Manage your account">Close my account</a>'
static_labels = audit_html(PAGE.format(t='labels', css='', body=good_labels + bad_label))
assert _finding(static_labels, 'label_in_name')['count'] == 1

# ── 2. presupuesto de candidatos: 650 enlaces, el último sin nombre ──────────
try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP test_precision_axe renderizado: Playwright no instalado')
    sys.exit(0)

import tempfile  # noqa: E402

_tmp = tempfile.mkdtemp(prefix='a11y_precision_')

# 1b. la misma estructura <dl> en el pase renderizado
_rep = audit_dom_url(_write(
    _tmp, 'dl_render',
    '<dl><dt>A</dt></dl><dl><div><dt>B</dt><dd>b</dd></div></dl>'), lang='en')
_f = _finding(_rep, 'dl_structure')
assert _f and _f.get('count') == 1, _rep.get('summary')
print('1b. dl_structure también en el pase renderizado: dt sin dd acusa, '
      'div envolvente válido ✓')

_links = ''.join('<a href="#x%d">ok</a> ' % i for i in range(649))
_rep = audit_dom_url(_write(
    _tmp, 'links650',
    _links + '<a href="#last"><span aria-hidden="true" style="display:inline-block;'
             'width:12px;height:12px"></span></a>'), lang='en')
_f = _finding(_rep, 'ctrl_name')
assert _f and _f.get('count') == 1, _rep.get('summary')
_cov = [c for c in (_rep.get('coverage') or [])
        if 'a[href]' in c.get('selector', '') and 'button' in c.get('selector', '')]
assert _cov and _cov[0]['found'] >= 650 and not _cov[0]['truncated'], _cov
print('2. 650 enlaces: el último sin nombre se detecta; coverage declara found>=650 '
      'sin truncar (el tope de 600 ya no oculta) ✓')

# ── 3. 40 imágenes sin alt: count real, ejemplos recortados ─────────────────
_rep = audit_dom_url(_write(_tmp, 'imgs40', ''.join('<img src="x%d.png">' % i
                                                   for i in range(40))), lang='en')
_f = _finding(_rep, 'img_no_alt')
assert _f and _f.get('count') == 40, _f
assert len(_f.get('examples') or []) <= 6, _f
print('3. 40 imágenes sin alt: count=40 y examples<=6 (total y presentación separados) ✓')

# ── 4. contraste: 3 elementos del MISMO par fg/bg cuentan 3, no 1 grupo ─────
_p = '<p style="color:#999;background:#fff">same failing pair</p>'
_rep = audit_dom_url(_write(_tmp, 'contrast3', _p * 3), lang='en')
_f = _finding(_rep, 'contrast_fail')
assert _f and _f.get('count') == 3, _f
print('4. contraste: count=3 elementos del mismo par (antes count=1 grupo) ✓')

# ── 5. target-size: círculo de 24, separación e inline ──────────────────────
_m = '<style>.t{width:20px;height:20px;padding:0;border:0}</style>'
_rep = audit_dom_url(_write(_tmp, 'target_gap0',
                            _m + '<button class="t">a</button><button class="t">b</button>'),
                     lang='en')
_f = _finding(_rep, 'target_small')
assert _f and _f.get('count') == 2, _f
assert all('spacing' in e for e in _f.get('examples') or []), _f
_rep = audit_dom_url(_write(_tmp, 'target_gap30',
                            _m + '<button class="t">a</button>'
                                 '<button class="t" style="margin-left:30px">b</button>'),
                     lang='en')
assert _finding(_rep, 'target_small') is None, _rep.get('summary')
_rep = audit_dom_url(_write(_tmp, 'target_inline',
                            '<p>Read <a href="#x" style="font-size:10px">this link</a> now</p>'),
                     lang='en')
assert _finding(_rep, 'target_small') is None, _rep.get('summary')
print('5. target-size: dos 20×20 pegados fallan; 30 px de hueco e inline en frase pasan ✓')

# ── 6. aria-hidden: solo cuenta si entra en la tabulación real ──────────────
_rep = audit_dom_url(_write(_tmp, 'ah_neg',
                            '<div aria-hidden="true"><button tabindex="-1">x</button></div>'
                            '<div aria-hidden="true" style="display:none">'
                            '<button>y</button></div>'), lang='en')
assert _finding(_rep, 'aria_hidden_focusable') is None, _rep.get('summary')
_rep = audit_dom_url(_write(_tmp, 'ah_pos',
                            '<div aria-hidden="true"><button>z</button></div>'), lang='en')
_f = _finding(_rep, 'aria_hidden_focusable')
assert _f and _f.get('count') == 1, _rep.get('summary')
print('6. aria-hidden: tabindex=-1 y display:none exentos; botón tabulable visible acusa ✓')

# ── 7. foco tapado (2.4.11): oclusión comprobada acusa; cabecera alta sola
#    es solo dato de revisión; scroll-padding adecuado no acusa nada ──────────
_capa = ('<div style="position:fixed;top:0;left:0;width:100vw;height:200px;'
         'background:#333;z-index:50" aria-hidden="true"></div>')
_rep = audit_dom_url(_write(_tmp, 'focus_ocluido',
                            _capa
                            + '<a href="#uno" style="position:absolute;top:260px">'
                              'Enlace libre</a>'
                            + '<a href="#dos" style="position:absolute;top:80px">'
                              'Enlace tapado</a>'), lang='en')
_f = _finding(_rep, 'focus_obscured')
assert _f and _f.get('count') == 1, _rep.get('summary')
assert '100% of the visible area' in (_f.get('examples') or [''])[0], _f
assert _finding(_rep, 'focus_obscured_review') is None, _rep.get('summary')

_rep = audit_dom_url(_write(_tmp, 'focus_cabecera',
                            '<style>header{position:fixed;top:0;left:0;width:100%;'
                            'height:200px;background:#eee;z-index:10}</style>'
                            '<header>Cabecera</header>'
                            '<a href="#x" style="position:absolute;top:260px">'
                            'Enlace bajo la cabecera</a>'), lang='en')
assert _finding(_rep, 'focus_obscured') is None, _rep.get('summary')
_f = _finding(_rep, 'focus_obscured_review')
assert _f and _f.get('severity') == 'low', _rep.get('summary')

_rep = audit_dom_url(_write(_tmp, 'focus_cabecera_sp',
                            '<style>html{scroll-padding-top:210px}'
                            'header{position:fixed;top:0;left:0;width:100%;'
                            'height:200px;background:#eee;z-index:10}</style>'
                            '<header>Cabecera</header>'
                            '<a href="#x" style="position:absolute;top:260px">'
                            'Enlace bajo la cabecera</a>'), lang='en')
assert _finding(_rep, 'focus_obscured') is None, _rep.get('summary')
assert _finding(_rep, 'focus_obscured_review') is None, _rep.get('summary')
print('7. foco tapado: oclusión real acusa (medium); cabecera alta sola es '
      'revisión low; scroll-padding adecuado limpia todo ✓')

# ── 8. revisión externa 8-dic: los cinco probes reproducidos ────────────────
# 2.4.11 exige ocultación TOTAL y que la capa pinte: 60 % cubierto no acusa,
# una capa transparente tampoco, la opaca total sí.
_foco = ('<style>#target{position:absolute;top:50px;left:40px;width:150px;height:40px}'
         '.cover{position:fixed;top:0;left:0;width:100%;z-index:5}</style>'
         '<div class="cover" aria-hidden="true"></div>'
         '<button id="target">Focusable control</button>')
_rep = audit_dom_url(_write(_tmp, 'foco_parcial', _foco,
                            '<style>.cover{height:74px;background:#000}</style>'), lang='en')
assert _finding(_rep, 'focus_obscured') is None, _rep.get('summary')
assert _finding(_rep, 'focus_obscured_review') is not None, 'riesgo queda como revisión'
_rep = audit_dom_url(_write(_tmp, 'foco_transparente', _foco,
                            '<style>.cover{height:100px;background:transparent}</style>'),
                     lang='en')
assert _finding(_rep, 'focus_obscured') is None, _rep.get('summary')
_rep = audit_dom_url(_write(_tmp, 'foco_total', _foco,
                            '<style>.cover{height:100px;background:#000}</style>'), lang='en')
_f = _finding(_rep, 'focus_obscured')
assert _f and _f.get('count') == 1, _rep.get('summary')
print('8a. foco 2.4.11: 60 % y transparente no acusan; opaco total sí ✓')

# 2.5.8: los interactivo con tabindex="-1" SON objetivos (funcionan con
# ratón) y dos enlaces contiguos al mismo destino son DOS objetivos.
_peq = ('<style>.targets{position:absolute;left:40px;top:150px;display:flex}'
        '.targets a{width:20px;height:20px;display:block;margin:0;padding:0}</style>')
_rep = audit_dom_url(_write(_tmp, 'obj_pointer_only', _peq +
    '<div class="targets"><a id="t1" tabindex="-1" href="#one" aria-label="One">1</a>'
    '<a id="t2" tabindex="-1" href="#two" aria-label="Two">2</a></div>'), lang='en')
_f = _finding(_rep, 'target_small')
assert _f and _f.get('count') == 2, _rep.get('summary')
_rep = audit_dom_url(_write(_tmp, 'obj_mismo_destino', _peq +
    '<div class="targets"><a id="t1" href="#one" aria-label="One">1</a>'
    '<a id="t2" href="#one" aria-label="One again">2</a></div>'), lang='en')
_f = _finding(_rep, 'target_small')
assert _f and _f.get('count') == 2, _rep.get('summary')
print('8b. objetivos 2.5.8: tabindex=-1 y mismo destino cuentan ✓')

# nombres: una imagen dentro del enlace se nombra por labelledby, aria-label,
# alt o title (el pase renderizado solo leía alt y acusaba 3 conformes ACT);
# placeholder nombra el campo como último recurso (4º conforme ACT) sin que
# el pase renderizado lo marque como campo sin nombre.
_nombres = ('<a href="#x"><img src="i.png" aria-label="Buscar productos"></a>'
            '<a href="#y"><img src="j.png" title="Ver carro"></a>'
            '<div id="lbl-img">Enviar formulario</div>'
            '<a href="#z"><img src="k.png" aria-labelledby="lbl-img"></a>'
            '<input type="text" name="q" placeholder="Filter results">')
_rep = audit_dom_url(_write(_tmp, 'nombres_imagen', _nombres), lang='en')
assert _finding(_rep, 'ctrl_name') is None, _rep.get('summary')
assert _finding(_rep, 'field_label') is None, _rep.get('summary')
assert _finding(_rep, 'field_name_missing') is None, _rep.get('summary')
_nombres_calculados = {n['target']: n['name'] for n in _rep.get('computed_names') or []}
assert 'Buscar productos' in list(_nombres_calculados.values()), _nombres_calculados
assert 'Enviar formulario' in list(_nombres_calculados.values()), _nombres_calculados
assert 'Filter results' in list(_nombres_calculados.values()), _nombres_calculados
print('8c. nombres: imagen por aria-label/title/labelledby y placeholder último recurso ✓')
name_css = '<style>#adorned::before{content:"Open"}#adorned::after{content:"menu"}</style>'
names = ('<button id="adorned">account</button><button id="mixed">'
         '<img alt="Download" width="18" height="18"> file</button>')
name_report = audit_dom_url(_write(_tmp, 'name_content', names, name_css))
computed = {item['target']: item['name'] for item in name_report['computed_names']}
# el pegado es literal: content:"Open" sin espacios no añade separación
# (WPT no-space joiner, confirmado en el árbol nativo de Chromium);
# 'Open account menu' exigiría content:"Open "
assert computed['#adorned'] == 'Openaccountmenu' and computed['#mixed'] == 'Download file', computed

# aria-hidden: un centinela que REDIRIGE el foco al diálogo saca al
# candidato del árbol efectivo: no se acusa.
_rep = audit_dom_url(_write(_tmp, 'ah_centinela',
    '<div role="dialog" aria-modal="true" aria-label="Diálogo" id="dlg">'
    '<button>Acción</button></div>'
    '<div aria-hidden="true"><a href="#x" id="cand">Candidato</a></div>'
    '<script>document.getElementById("cand").addEventListener("focus", () => {'
    'document.querySelector("#dlg button").focus();});</script>'), lang='en')
assert _finding(_rep, 'aria_hidden_focusable') is None, _rep.get('summary')
print('8d. aria-hidden: el centinela que redirige el foco no expone ✓')

# Regression cases from the public-page review.
valid_dl = '<dl><dt>First term</dt><dt>Second term</dt><dd>Shared definition</dd></dl>'
assert _finding(audit_dom_url(_write(_tmp, 'valid_group', valid_dl)), 'dl_structure') is None
empty_dd = '<dl><dt>Declaration</dt><dd></dd></dl>'
assert _finding(audit_dom_url(_write(_tmp, 'empty_description', empty_dd)), 'dl_structure') is None
split_dl = '<dl><div><dt>Term</dt></div><div><dd>Description</dd></div></dl>'
assert _dl(split_dl)['count'] == 2
assert _finding(audit_dom_url(_write(_tmp, 'split_group', split_dl)), 'dl_structure')['count'] == 2

labels = (good_labels + '<span id="effective">Save changes after review</span>'
          '<button aria-label="Ignored" aria-labelledby="effective">Save changes</button>'
          '<button aria-label="Home"><span class="sr">Previous page</span>Home</button>'
          f'<script>document.body.insertAdjacentHTML("beforeend", {bad_label!r})</script>')
sr_style = '<style>.sr{position:absolute;width:1px;height:1px;clip:rect(0,0,0,0);overflow:hidden}</style>'
label_report = audit_dom_url(_write(_tmp, 'rendered_labels', labels, sr_style))
label_finding = _finding(label_report, 'label_in_name')
assert label_finding and label_finding['count'] == 1 and label_finding['paths'] == ['#bad-label'], label_report

part = '<p style="color:#999;background:white">Low-contrast text</p><button style="width:40px;height:30px"></button>'
child = PAGE.format(t='frame', css='', body=part * 2)
container = f'{part}<iframe title="Test frame" srcdoc="{escape(child, quote=True)}"></iframe>'
frame_report = audit_dom_url(_write(_tmp, 'frame_totals', container))
assert _finding(frame_report, 'contrast_fail')['count'] == 3, frame_report
assert _finding(frame_report, 'ctrl_name')['count'] == 3, frame_report
assert frame_report['frame_coverage'] == {'found': 1, 'scanned': 1, 'skipped': 0, 'unavailable': 0, 'budget': 4}
assert any(row.get('frame') == 1 for row in frame_report['coverage'])
five = '<iframe title="Empty frame" srcdoc="<p>Safe text</p>"></iframe>' * 4
five += f'<iframe title="Last frame" srcdoc="{escape(child, quote=True)}"></iframe>'
limited = audit_dom_url(_write(_tmp, 'frame_budget', five))
assert limited['frame_coverage'] == {'found': 5, 'scanned': 4, 'skipped': 1, 'unavailable': 0, 'budget': 4}
assert limited['coverage_truncated'] is True
from a11y_toolkit.a11yaudit import completed_report_pages
assert completed_report_pages({'reports': [limited]})[1]
crowded = '<span hidden role="note"></span>' * 8000 + '<button style="width:40px;height:40px"></button>'
cutoff = audit_dom_url(_write(_tmp, 'selector_budget', crowded))
assert cutoff['coverage_truncated'] and not cutoff.get('page_errors')
assert any(row['found'] == 8001 and row['examined'] == 8000 and row['truncated']
           for row in cutoff['coverage'])
assert completed_report_pages(cutoff)[1] and completed_report_pages({'reports': [cutoff]})[1]

scroll_text = 'Scrollable text that does not fit in the viewport of this preformatted block.'
scrollers = f'<pre tabindex="-1">{scroll_text}</pre>' * 25
scroll_style = '<style>pre{width:125px;max-height:40px;overflow:auto;white-space:pre}</style>'
scroll_report = audit_dom_url(_write(_tmp, 'scroll_totals', scrollers, scroll_style), browser='chromium')
assert _finding(scroll_report, 'scroll_region_unfocusable')['count'] == 25, scroll_report
auto_url = _write(_tmp, 'scroll_native', f'<button>Start</button><pre id="native">{scroll_text}</pre>', scroll_style)
from a11y_toolkit.a11ydom import _get_browser, _pooled_page  # noqa: E402
page, close_page = _pooled_page(_get_browser(preferred='chromium'))
try:
    page.goto(auto_url)
    page.locator('button').focus()
    page.keyboard.press('Tab')
    assert page.evaluate('document.activeElement.id') == 'native'
    page.keyboard.press('ArrowRight')
    page.wait_for_function('document.querySelector("pre").scrollLeft > 0')
finally:
    close_page()
auto_report = audit_dom_url(auto_url, browser='chromium')
assert _finding(auto_report, 'scroll_region_unfocusable') is None
portability = _finding(auto_report, 'scroll_region_native_focus')
assert portability and portability['severity'] == 'low' and portability['count'] == 1, auto_report
assert portability['examples'][0].startswith('#native ('), portability

authored_url = _write(_tmp, 'scroll_authored', f'<pre tabindex="0">{scroll_text}</pre>', scroll_style)
authored_report = audit_dom_url(authored_url, browser='chromium')
assert not _finding(authored_report, 'scroll_region_unfocusable'), authored_report
assert not _finding(authored_report, 'scroll_region_native_focus'), authored_report

invalid_tabs = ''.join(f'<pre id="invalid-{i}" tabindex="{value}">{scroll_text}</pre>'
                       for i, value in enumerate(('', 'bogus', '-99999999999')))
invalid_url = _write(_tmp, 'scroll_invalid_tabindex', invalid_tabs, scroll_style)
invalid_report = audit_dom_url(invalid_url, browser='chromium')
assert not _finding(invalid_report, 'scroll_region_unfocusable'), invalid_report
assert _finding(invalid_report, 'scroll_region_native_focus')['count'] == 3, invalid_report

slotted = (
    '<div id="component"><button slot="control">Next</button></div>'
    '<script>document.getElementById("component").attachShadow({mode:"open"}).innerHTML = '
    '`<div id="scroller" tabindex="-1" style="overflow:auto;width:125px;height:40px">'
    '<p style="height:140px">Scroll to continue</p><slot name="control"></slot></div>`;</script>'
)
slotted_url = _write(_tmp, 'scroll_slotted', slotted, '')
slotted_report = audit_dom_url(slotted_url, browser='chromium')
assert not _finding(slotted_report, 'scroll_region_unfocusable'), slotted_report
assert not _finding(slotted_report, 'scroll_region_native_focus'), slotted_report

native_children = f'<pre>{scroll_text}</pre>' * 21
child = PAGE.format(t='Native scrollers in a frame', css=scroll_style, body=native_children)
native_frames = f'{native_children}<iframe title="Test frame" srcdoc="{escape(child, quote=True)}"></iframe>'
frames_report = audit_dom_url(_write(_tmp, 'scroll_native_frames', native_frames, scroll_style),
                              browser='chromium')
portability = _finding(frames_report, 'scroll_region_native_focus')
assert portability and portability['count'] == 42 and len(portability['examples']) == 6, frames_report

for case, css, expected in (
    ('opaque_pointerless', 'background:#000;pointer-events:none', True),
    ('transparent_gradient', 'background-image:linear-gradient(transparent,transparent)', False),
    ('translucent_layer', 'background:#000;opacity:.97', False),
):
    cover = '<style>.cover{height:100px;' + css + '}</style>'
    report = audit_dom_url(_write(_tmp, case, _foco, cover))
    assert bool(_finding(report, 'focus_obscured')) == expected, (case, report)

switches = ('<style>.switches{display:flex}.switches>div{width:20px;height:20px}</style>'
            '<div class="switches"><div role="switch" aria-checked="false" aria-label="One">1</div>'
            '<div role="switch" aria-checked="false" aria-label="Two">2</div></div>')
assert _finding(audit_dom_url(_write(_tmp, 'pointer_switches', switches)), 'target_small')['count'] == 2
separate_line = ('<style>p a{display:inline-block;width:20px;height:20px}</style>'
                 '<p>Separate explanatory text.<br><a href="#one">1</a><a href="#two">2</a></p>')
assert _finding(audit_dom_url(_write(_tmp, 'pointer_other_line', separate_line)), 'target_small')['count'] == 2

print('OK test_precision_axe: cobertura, totales, dl, contraste, target-size, '
      'aria-hidden, foco tapado, etiqueta visible y regresiones de la revisión externa')
