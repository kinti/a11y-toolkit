#!/usr/bin/env python3
"""Sprint ACT, nombres y estructura: ocho reglas aprobadas del W3C, con casos propios.

Cada cambio cita su señal y trae un caso positivo (acusa), uno negativo (aplica
y no acusa) y uno no aplicable (no hay nada que juzgar). Fixtures propios, sin
copiar los casos oficiales. Corre sin navegador y sin el clon del W3C.

  m6b1q3  ctrl_name                menuitem: cualquier elemento con ese rol explícito
  2t702h  ctrl_name                summary: solo el primer summary hijo de details
  7d6734  img_no_alt               SVG con rol explícito graphics-document/symbol
  a25f45  headers_attr_bad         tabla visible, en el árbol, con rol table/grid/treegrid
  bisz58  meta_refresh_long        refresco de más de 20 horas (low, 2.2.1)
  24afc2 / 9e45ec  text_spacing_important   cero sin unidad en letter/word-spacing
  78fd32  text_spacing_important   ancho fijo donde el texto no salta de línea
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import T, audit_html  # noqa: E402
from a11y_toolkit.a11yact import ACT_MAP, act_ids, act_rules_for  # noqa: E402
from a11y_toolkit.a11ycrit import _SIGNAL_CRIT  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'act_report', os.path.join(ROOT, 'scripts', 'act_report.py'))
act_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(act_report)

URL = 'https://example.org/report'
RULES = {  # regla → señal que la declara
    'm6b1q3': 'ctrl_name', '2t702h': 'ctrl_name', '7d6734': 'img_no_alt',
    'a25f45': 'headers_attr_bad', 'bisz58': 'meta_refresh_long',
    '24afc2': 'text_spacing_important', '9e45ec': 'text_spacing_important',
    '78fd32': 'text_spacing_important',
}
LONG = 'Visitors are welcome from Monday to Friday during the morning. ' * 12


def page(body, head='', lang='en'):
    """Página limpia + <head> y <cuerpo>: la base sola no produce hallazgos."""
    return audit_html('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                      '<title>Quarterly report</title>' + head + '</head>'
                      '<body><main><h1>Quarterly report</h1>' + body
                      + '</main></body></html>', url=URL, lang=lang)


def finding(report, signal):
    return next((h for h in report['findings'] if h['signal'] == signal), None)


def total(report, signal):
    """Instancias (count), nunca las muestras, que van recortadas."""
    h = finding(report, signal)
    return h['count'] if h and 'count' in h else (1 if h else 0)


def spaced(style):
    return page('<p style="%s">%s</p>' % (style, LONG))


assert page('<p>Revenue grew 4% over the previous period.</p>')['findings'] == [], \
    'la página base debe salir limpia'


# ── 1. declaración: las ocho reglas cuelgan de su señal y son publicadas ──────
for rule, signal in RULES.items():
    assert rule in act_ids(signal), (rule, signal, act_ids(signal))
    entry = next(r for r in act_rules_for(signal) if r['id'] == rule)
    assert entry['status'] == 'published' and entry['name'], entry
    assert entry['url'] == 'https://www.w3.org/WAI/standards-guidelines/act/rules/%s/' % rule
# una señal, varias reglas; el informe saca las señales de cada regla del mapa
assert act_ids('text_spacing_important') == ['24afc2', '9e45ec', '78fd32']
assert act_ids('headers_attr_bad') == ['a25f45']
assert act_ids('meta_refresh_long') == ['bisz58']
assert act_ids('meta_refresh') == ['bc659a', 'bisz58']       # bisz58 = las DOS señales
assert '23a2a8' in act_ids('img_no_alt') and '7d6734' in act_ids('img_no_alt')
assert 'bc659a' not in act_ids('meta_refresh_long')          # >20 h queda exento ahí
assert sorted(act_report.REGLA_SEÑALES['bisz58']) == ['meta_refresh', 'meta_refresh_long']
assert act_report._APLICA['meta_refresh_long'] == act_report._APLICA['meta_refresh']
print('1. declaración: m6b1q3, 2t702h, 7d6734, a25f45, bisz58, 24afc2, 9e45ec y 78fd32 en ACT_MAP, publicadas ✓')


# ── 2. m6b1q3 / ctrl_name: menuitem ──────────────────────────────────────────
# positivo: CUALQUIER elemento con role=menuitem y sin nombre accesible, no solo
# el <button> nativo — li y div entran por rol, y también el ancla sin href
MENU = '<ul role="menu">%s</ul>'
for unnamed in ('<li role="menuitem" tabindex="-1"></li>',
                '<li role="menuitem" tabindex="-1"><img src="cut.png" alt=""></li>'):
    h = finding(page(MENU % unnamed), 'ctrl_name')
    assert h is not None and h['count'] == 1 and h['severity'] == 'high', unnamed
    assert h['criterion'].startswith('4.1.2') and '<role:menuitem>' in h['issue'], h
h = finding(page('<div role="menu"><div role="menuitem" tabindex="0"></div></div>'), 'ctrl_name')
assert h is not None and h['count'] == 1 and '<role:menuitem>' in h['issue'], h
h = finding(page('<div role="menu"><button role="menuitem"></button></div>'), 'ctrl_name')
assert h is not None and h['count'] == 1 and '<button>' in h['issue'], h
# …y el ancla sin href que declara el rol (sin rol, un ancla pura no se audita)
assert total(page('<div role="menu"><a role="menuitem" tabindex="0"></a></div>'), 'ctrl_name') == 1
# negativo: con nombre por cada vía (texto propio, de un hijo, aria-label, alt de una img interna)
for named in ('<li role="menuitem" tabindex="-1">Cut</li>',
              '<li role="menuitem" tabindex="-1"><span>Cut</span></li>',
              '<li role="menuitem" tabindex="-1" aria-label="Cut"></li>',
              '<li role="menuitem" tabindex="-1"><img src="cut.png" alt="Cut"></li>'):
    assert finding(page(MENU % named), 'ctrl_name') is None, named
assert finding(page('<div role="menu"><button role="menuitem">Cut</button></div>'), 'ctrl_name') is None
# no aplicable: fuera del árbol de accesibilidad (él o un ancestro), o en <template>
for hidden in ('<li role="menuitem" tabindex="-1" aria-hidden="true"></li>',
               '<li role="menuitem" tabindex="-1" hidden></li>'):
    assert finding(page(MENU % hidden), 'ctrl_name') is None, hidden
assert finding(page('<div aria-hidden="true">' + MENU % '<li role="menuitem"></li>' + '</div>'),
               'ctrl_name') is None
assert finding(page('<template>' + MENU % '<li role="menuitem"></li>' + '</template>'),
               'ctrl_name') is None
# dos vacíos en un menú: dos instancias; el ancla pura sin href ni rol sigue sin auditarse
assert total(page(MENU % ('<li role="menuitem" tabindex="-1">Copy</li>'
                          '<li role="menuitem" tabindex="-1"></li>'
                          '<li role="menuitem" tabindex="-1"></li>')), 'ctrl_name') == 2
assert finding(page('<a id="top"></a>'), 'ctrl_name') is None
print('2. m6b1q3: ctrl_name acusa cualquier elemento role=menuitem sin nombre (li, div, ancla sin href, '
      'button); con nombre u oculto no ✓')


# ── 3. 2t702h / ctrl_name: summary ───────────────────────────────────────────
# positivo: el summary botón de un details, vacío
h = finding(page('<details><summary></summary><p>We are open on weekdays.</p></details>'), 'ctrl_name')
assert h is not None and h['count'] == 1 and '<summary>' in h['issue'], h
# role=none/presentation se ignora (summary es enfocable): sigue siendo el botón
assert total(page('<details><summary role="none"></summary><p>We are open.</p></details>'), 'ctrl_name') == 1
# negativo: el botón de details, con nombre (aunque no sea el primer hijo)
assert finding(page('<details><p>We are open on weekdays.</p><summary>Opening times</summary></details>'),
               'ctrl_name') is None
assert finding(page('<details><summary aria-label="Opening times"></summary><p>x</p></details>'),
               'ctrl_name') is None
# no aplicable: solo el PRIMER summary hijo manda; los demás no son el control
assert finding(page('<details><summary>Opening times</summary><summary></summary><p>x</p></details>'),
               'ctrl_name') is None
# …y el primero vacío se acusa una sola vez aunque el segundo traiga texto
assert total(page('<details><summary></summary><summary>Opening times</summary><p>x</p></details>'),
             'ctrl_name') == 1
# …cada details tiene SU summary: dos details vacíos son dos instancias (también anidados)
assert total(page('<details><summary></summary><p>a</p></details><details><summary></summary><p>b</p></details>'),
             'ctrl_name') == 2
assert total(page('<details><summary></summary><details><summary></summary><p>b</p></details></details>'),
             'ctrl_name') == 2
# no aplicable: fuera de un details, o sin ser hijo directo
assert finding(page('<div><summary></summary><p>We are open on weekdays.</p></div>'), 'ctrl_name') is None
assert finding(page('<details><div><summary></summary></div><p>We are open.</p></details>'),
               'ctrl_name') is None
# no aplicable: oculto para todos
assert finding(page('<details style="display:none"><summary></summary><p>x</p></details>'), 'ctrl_name') is None
# un rol válido distinto manda sobre la posición: se exige nombre donde esté
assert total(page('<div><summary role="button"></summary></div>'), 'ctrl_name') == 1
# un rol desconocido no cuenta como rol explícito: manda la posición
assert finding(page('<div><summary role="bogus"></summary></div>'), 'ctrl_name') is None
print('3. 2t702h: ctrl_name acusa solo el summary que es botón de su details (y el que trae rol) ✓')


# ── 4. 7d6734 / img_no_alt: SVG con rol explícito ────────────────────────────
h = finding(page('<svg width="80" height="40"><circle role="graphics-symbol"></circle></svg>'),
            'img_no_alt')
assert h is not None and h['count'] == 1 and h['severity'] == 'high', h
assert h['criterion'].startswith('1.1.1') and h['examples'] == ['(role=graphics-symbol)'], h
assert total(page('<svg width="80" height="40"><g role="graphics-document"><rect width="4" height="4">'
                  '</rect></g></svg>'), 'img_no_alt') == 1
# negativo: con nombre por cada vía
for named in ('<circle role="graphics-symbol" aria-label="One dot"></circle>',
              '<circle role="graphics-symbol"><title>One dot</title></circle>',
              '<circle role="graphics-symbol" aria-labelledby="dot-label"></circle>'):
    assert total(page('<p id="dot-label">One dot</p><svg width="80" height="40">' + named + '</svg>'),
                 'img_no_alt') == 0, named
# no aplicable: otro rol, elemento HTML (no SVG), fuera del árbol, sin renderizar
for absent in ('<circle role="graphics-object"></circle>',
               '<circle role="graphics-symbol" aria-hidden="true"></circle>',
               '<defs><circle role="graphics-symbol"></circle></defs>',
               '<symbol viewBox="0 0 10 10" role="graphics-symbol"><rect width="4" height="4"></rect></symbol>',
               '<use href="#dot" role="graphics-symbol"></use>'):   # el <title> puede venir del símbolo
    assert total(page('<svg width="80" height="40">' + absent + '</svg>'), 'img_no_alt') == 0, absent
assert total(page('<div role="graphics-symbol"></div>'), 'img_no_alt') == 0
# el <title> nombra al ancestro con rol explícito más cercano, no al <svg> de fuera
h = finding(page('<svg role="img"><g role="img"><title>Sales chart</title></g></svg>'), 'img_no_alt')
assert h is not None and h['count'] == 1 and h['examples'] == ['(role=img)'], h
assert finding(page('<svg role="graphics-document"><title>Sales chart</title><rect></rect></svg>'),
               'img_no_alt') is None
print('4. 7d6734: img_no_alt acusa el SVG con rol graphics-document/symbol sin nombre; '
      'con <title> hijo, otro rol, oculto o sin renderizar no ✓')


# ── 5. a25f45 / headers_attr_bad ─────────────────────────────────────────────
BROKEN = ('<tr><th id="prod">Product</th><th id="goal">Goal</th></tr>'
          '<tr><td headers="missing-a">15%</td><td headers="missing-b">10%</td></tr>')
VALID = ('<tr><th id="prod">Product</th><th id="goal">Goal</th></tr>'
         '<tr><td headers="prod">15%</td><td headers="goal">10%</td></tr>')
h = finding(page('<table>' + BROKEN + '</table>'), 'headers_attr_bad')
assert h is not None and h['count'] == 2 and h['severity'] == 'medium', h
assert h['criterion'].startswith('1.3.1') and 'headers="missing-a"' in h['examples'], h
# negativo: los ids existen en la MISMA tabla
assert finding(page('<table>' + VALID + '</table>'), 'headers_attr_bad') is None
# grid y treegrid aplican igual que table; un rol desconocido deja el implícito
assert total(page('<table role="grid">' + BROKEN + '</table>'), 'headers_attr_bad') == 2
assert total(page('<table role="treegrid">' + BROKEN + '</table>'), 'headers_attr_bad') == 2
assert total(page('<table role="bogus">' + BROKEN + '</table>'), 'headers_attr_bad') == 2
# no aplicable: tabla fuera del árbol de accesibilidad (ella o un ancestro)
for hidden in ('<table style="display:none">' + BROKEN + '</table>',
               '<table aria-hidden="true">' + BROKEN + '</table>',
               '<table hidden>' + BROKEN + '</table>',
               '<div style="display:none"><table>' + BROKEN + '</table></div>',
               '<div aria-hidden="true"><table>' + BROKEN + '</table></div>',
               '<template><table>' + BROKEN + '</table></template>'):
    assert finding(page(hidden), 'headers_attr_bad') is None, hidden
# no aplicable: rol semántico distinto de table/grid/treegrid (el primer rol válido manda)
assert finding(page('<table role="region">' + BROKEN + '</table>'), 'headers_attr_bad') is None
assert finding(page('<table role="region grid">' + BROKEN + '</table>'), 'headers_attr_bad') is None
assert total(page('<table role="bogus grid">' + BROKEN + '</table>'), 'headers_attr_bad') == 2
print('5. a25f45: headers_attr_bad acusa referencias rotas en la tabla visible con rol table/grid/'
      'treegrid; oculta, con otro rol o con referencias válidas no ✓')


# ── 6. bisz58 / meta_refresh_long (señal nueva, low, 2.2.1) ──────────────────
assert _SIGNAL_CRIT['meta_refresh_long'] == '2.2.1'
for key in ('meta_refresh_long', 'meta_refresh_long_rem'):   # gemela en los dos idiomas
    placeholders = re.findall(r'{(\w+)}', T['en'][key])
    assert placeholders == re.findall(r'{(\w+)}', T['es'][key]), key
    assert T['en'][key] and T['es'][key], key
assert '{v}' in T['en']['meta_refresh_long'] and '{v}' in T['es']['meta_refresh_long']


def refresh(content):
    return page('<p>Revenue grew 4%.</p>', head='<meta http-equiv="refresh" content="%s">' % content)


# positivo: más de 20 horas → señal baja; nunca la media de 2.2.1
h = finding(refresh('75000'), 'meta_refresh_long')
assert h is not None and h['severity'] == 'low' and h['criterion'].startswith('2.2.1'), h
assert '75000s' in h['issue'] and h['remediation'] and h['paths'], h
assert finding(refresh('75000'), 'meta_refresh') is None
# positivo: gana el primer meta que parsea — uno inválido se salta
h = finding(page('<p>x</p>', head='<meta http-equiv="refresh" content="later">'
                                      '<meta http-equiv="refresh" content="80000">'), 'meta_refresh_long')
assert h is not None and '80000s' in h['issue'], h
# negativo: dentro de las 20 horas manda meta_refresh (medium), no la señal larga
assert finding(refresh('45'), 'meta_refresh_long') is None
h = finding(refresh('45'), 'meta_refresh')
assert h is not None and h['severity'] == 'medium', h
assert finding(refresh('72000'), 'meta_refresh_long') is None      # justo 20 horas
assert finding(refresh('72000'), 'meta_refresh') is not None
# negativo: redirección inmediata
assert finding(refresh('0; url=next.html'), 'meta_refresh_long') is None
assert finding(refresh('0; url=next.html'), 'meta_refresh') is None
# …y un 0 inmediato que gana sobre un refresco largo posterior
assert finding(page('<p>x</p>', head='<meta http-equiv="refresh" content="0">'
                                      '<meta http-equiv="refresh" content="80000">'),
               'meta_refresh_long') is None
# no aplicable: content ausente o inválido según los pasos del HTML
for content in ('', '; 75000', '0: https://example.org', '+75000', 'soon; url=https://example.org'):
    assert finding(refresh(content), 'meta_refresh_long') is None, content
    assert finding(refresh(content), 'meta_refresh') is None, content
# bilingüe: el catálogo es el mismo par de claves en los dos idiomas
h_es = finding(page('<p>x</p>', head='<meta http-equiv="refresh" content="75000">', lang='es'),
               'meta_refresh_long')
assert h_es is not None and h_es['criterion'] != h['criterion'] and '75000s' in h_es['issue'], h_es
print('6. bisz58: meta_refresh_long (low, 2.2.1) acusa el refresco de más de 20 horas; '
      '≤20 h es meta_refresh, 0 y content inválido no acusan ✓')


# ── 7. 24afc2 / 9e45ec / text_spacing_important: cero sin unidad ─────────────
for prop, style in (('letter-spacing', 'letter-spacing: 0 !important'),
                    ('letter-spacing', 'letter-spacing:0 !important'),
                    ('word-spacing', 'word-spacing: 0 !important')):
    h = finding(spaced(style), 'text_spacing_important')
    assert h is not None and h['examples'] == ['p[%s:0 !important]' % prop], (style, h)
# negativo: en el mínimo de WCAG ya se puede ampliar
assert finding(spaced('letter-spacing: 0.12em !important'), 'text_spacing_important') is None
assert finding(spaced('word-spacing: 0.16em !important'), 'text_spacing_important') is None
# no aplicable: sin !important lo amplía la hoja de la persona usuaria
assert finding(spaced('letter-spacing: 0'), 'text_spacing_important') is None
assert finding(spaced('word-spacing: 0'), 'text_spacing_important') is None
print('7. 24afc2 / 9e45ec: text_spacing_important acusa letter/word-spacing: 0 !important; '
      'en el mínimo o sin !important no ✓')


# ── 8. 78fd32 / text_spacing_important: ancho fijo sin salto de línea ────────
# positivo: texto que no cabe en el ancho fijo → salta de línea → se acusa
assert total(page('<div style="overflow-x: auto"><p style="line-height: 1em !important; width: 900px;">'
                  + LONG + '</p></div>'), 'text_spacing_important') == 1
# …también con el ancho fijo en el ancestro y el texto repartido en hijos
assert total(page('<div style="width: 700px"><p style="line-height: 1em !important">' + LONG
                  + '<span>' + LONG + '</span></p></div>'), 'text_spacing_important') == 1
# …y un max-width absoluto también acota
assert total(page('<p style="line-height: 1em !important; max-width: 450px">' + LONG + '</p>'),
             'text_spacing_important') == 1
# negativo: cabe, pero el valor ya es bastante ancho
assert finding(page('<div style="width: 900px; line-height: 1.6 !important">Short note</div>'),
               'text_spacing_important') is None
# no aplicable: el texto cabe en el ancho fijo → ningún soft wrap break
assert finding(page('<div style="overflow-x: auto"><p style="line-height: 1em !important; width: 900px;">'
                    'Visitors are welcome on weekdays.</p></div>'), 'text_spacing_important') is None
assert finding(page('<div style="width: 900px; line-height: 1em !important">Short note</div>'),
               'text_spacing_important') is None
# …tampoco cuenta el texto de un hijo oculto
assert finding(page('<div style="width: 900px; line-height: 1em !important">Short note'
                    '<span style="display:none">' + LONG + '</span></div>'),
               'text_spacing_important') is None
# …ni lo que cuelga de un contenedor cerrado antes (el texto de después es de otro)
assert finding(page('<div style="width: 900px; line-height: 1em !important">Short note</div>'
                    '<p>' + LONG + '</p>'), 'text_spacing_important') is None
# sin certeza no se exime: tamaño de letra desconocido (hoja externa), ancho relativo (em),
# posicionado (su contenedor es otro) y span en línea (width no aplica)
assert total(page('<p style="line-height: 1em !important; width: 900px;">Short note</p>',
                  head='<link rel="stylesheet" href="theme.css">'), 'text_spacing_important') == 1
assert total(page('<p style="line-height: 1em !important; width: 50em;">Short note</p>'),
             'text_spacing_important') == 1
assert total(page('<div style="width: 900px"><p style="position: absolute; line-height: 1em !important">'
                  'Short note</p></div>'), 'text_spacing_important') == 1
assert total(page('<span style="line-height: 1em !important; width: 900px;">' + LONG + '</span>'),
             'text_spacing_important') == 1
# el eximente es SOLO del line-height: letter-spacing no necesita salto de línea
assert total(page('<p style="letter-spacing: 0 !important; width: 900px;">Short note</p>'),
             'text_spacing_important') == 1
print('8. 78fd32: text_spacing_important acusa el line-height en ancho fijo solo si el texto salta; '
      'si cabe (sin soft wrap break) no acusa; sin certeza (hoja externa, em, posicionado, inline) '
      'acusa igual; letter-spacing no necesita salto ✓')

print('OK test_act_sprint_a — 8 reglas ACT: m6b1q3, 2t702h, 7d6734, a25f45, bisz58, 24afc2, 9e45ec, 78fd32')
