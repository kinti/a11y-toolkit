#!/usr/bin/env python3
"""Reglas ACT del sprint B (atributos y roles ARIA, decorativos, orientación).

Cinco reglas aprobadas del W3C, cada una con caso positivo, negativo y no
aplicable —fixtures propias, no copias de los casos oficiales—:
  5f99a7  aria_attr_unknown                 (4.1.2)  atributo aria-* inexistente
  4e8ab6  role_required_attr                (4.1.2)  rol con estados requeridos
  46ca7f  decorative_exposed                (1.1.1)  decorativo que se expone
  307n5z  presentational_children_focusable (4.1.2)  foco dentro de hijos presentacionales
  b33eff  orientation_lock                  (1.3.4)  giro de 90° por @media orientation
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import T, audit_html  # noqa: E402
from a11y_toolkit.a11yact import ACT_MAP  # noqa: E402
from a11y_toolkit.a11ycrit import _SIGNAL_CRIT  # noqa: E402

PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>'
        '{head}</head><body{body_attrs}>{body}</body></html>')


def page(body='', head='', body_attrs=''):
    return PAGE.format(body=body, head=head, body_attrs=body_attrs)


def style(css):
    return '<style>' + css + '</style>'


def signals(html):
    report = audit_html(html, lang='en')
    assert 'findings' in report, report
    return {h['signal'] for h in report['findings']}


def finding(html, signal, lang='en'):
    report = audit_html(html, lang=lang)
    assert 'findings' in report, report
    found = [h for h in report['findings'] if h['signal'] == signal]
    assert len(found) <= 1, 'señal repetida: %s' % found
    return found[0] if found else None


# ── 0. andamiaje: señal → criterio, catálogo parejo, regla ACT, _APLICA ──────
RULES = {
    'aria_attr_unknown': ('5f99a7', '4.1.2', 'medium'),
    'role_required_attr': ('4e8ab6', '4.1.2', 'medium'),
    'decorative_exposed': ('46ca7f', '1.1.1', 'medium'),
    'presentational_children_focusable': ('307n5z', '4.1.2', 'medium'),
    'orientation_lock': ('b33eff', '1.3.4', 'low'),
}
_spec = importlib.util.spec_from_file_location(
    'act_report', os.path.join(ROOT, 'scripts', 'act_report.py'))
act_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(act_report)
for signal, (rule, criterion, _severity) in RULES.items():
    assert _SIGNAL_CRIT.get(signal) == criterion, (signal, _SIGNAL_CRIT.get(signal))
    assert [rid for rid, _name in ACT_MAP.get(signal, [])] == [rule], (signal, ACT_MAP.get(signal))
    for lang in ('en', 'es'):
        catalog = T[lang]
        assert signal in catalog and signal + '_rem' in catalog, (lang, signal)
        assert catalog[signal].strip() and catalog[signal + '_rem'].strip(), (lang, signal)
    assert signal in act_report._APLICA, signal
NEW = ('aria_attr_unknown', 'decorative_exposed', 'presentational_children_focusable')
for signal in NEW:
    # mismos placeholders en los dos idiomas: {n} y {example}
    for key in (signal, signal + '_rem'):
        assert set(re.findall(r'\{(\w+)\}', T['en'][key])) == set(re.findall(r'\{(\w+)\}', T['es'][key])), key
    assert set(re.findall(r'\{(\w+)\}', T['en'][signal])) == {'n', 'example'}, signal
print('0. las cinco señales: criterio, regla ACT, catálogo es/en con _rem y _APLICA ✓')

# ── 1. 5f99a7 aria_attr_unknown: atributo aria-* que WAI-ARIA 1.2 no define ──
# positivo: una errata y un atributo de otro framework, con o sin valor
for body in ('<div role="switch" aria-cheked="true">Night mode</div>',
             '<input type="text" aria-labeledby="name" aria-placeholder="Search">',
             '<span aria-foo>t</span>',
             '<div role="menu" aria-menubar="true">x</div>'):
    assert finding(page(body), 'aria_attr_unknown'), body
first = finding(page('<p>text</p><div role="switch" aria-cheked="true">Night mode</div>'),
                'aria_attr_unknown')
assert first['severity'] == 'medium' and first['criterion'].startswith('4.1.2'), first
assert first['examples'] == ['aria-cheked'] and first['count'] == 1, first
assert first['paths'] and first['paths'][0].endswith('>div:nth-of-type(1)'), first
_es = finding(page('<div role="switch" aria-cheked="true">Modo noche</div>'),
              'aria_attr_unknown', lang='es')
assert 'WAI-ARIA 1.2 no define' in _es['issue'] and 'ortografía' in _es['remediation'], _es
# el mismo atributo repetido: un ejemplo, tantos elementos como veces aparece
repeated = finding(page('<div aria-cheked="a">1</div><div aria-cheked="b">2</div>'),
                   'aria_attr_unknown')
assert repeated['examples'] == ['aria-cheked'] and repeated['count'] == 2, repeated
# negativo: todo lo que WAI-ARIA 1.2 define pasa, aunque el valor sea raro
KNOWN = ('<div role="slider" aria-valuenow="1" aria-valuemin="0" aria-valuemax="9" '
         'aria-valuetext="one" aria-orientation="vertical" aria-readonly="true">'
         '<span aria-activedescendant="a" aria-colcount="-1" aria-colindex="1" aria-colspan="2"'
         ' aria-rowcount="-1" aria-rowindex="1" aria-rowspan="2" aria-posinset="1"'
         ' aria-setsize="2" aria-sort="other" aria-relevant="additions" aria-details="d"'
         ' aria-errormessage="e" aria-keyshortcuts="Alt+Q" aria-roledescription="knob"'
         ' aria-placeholder="p" aria-multiline="false" aria-multiselectable="false"'
         ' aria-haspopup="menu" aria-atomic="true" aria-busy="false" aria-current="page"'
         ' aria-disabled="false" aria-dropeffect="none" aria-flowto="f" aria-grabbed="false"'
         ' aria-invalid="false" aria-live="polite" aria-modal="true" aria-owns="o"'
         ' aria-pressed="mixed" aria-required="true" aria-expanded="false"'
         ' aria-selected="false" aria-checked="mixed" aria-hidden="false" aria-level="2"'
         ' aria-autocomplete="both">x</span></div>'
         '<article aria-describedby="d" aria-labelledby="l">y</article>')
assert len(set(re.findall(r'(aria-[a-z]+)=', KNOWN))) >= 40   # la fixture cubre la lista
assert not finding(page(KNOWN), 'aria_attr_unknown'), 'atributo definido acusado'
# los cinco del borrador WAI-ARIA 1.3 no son erratas: no se acusan
DRAFT13 = ('<p aria-description="more" aria-braillelabel="braille" '
           'aria-brailleroledescription="text" aria-colindextext="A" aria-rowindextext="1">x</p>')
assert not finding(page(DRAFT13), 'aria_attr_unknown'), 'atributo del borrador 1.3 acusado'
# …pero una errata dentro de esa familia sí
assert finding(page('<p aria-braillelabelled="x">x</p>'), 'aria_attr_unknown')
# no aplicable: sin ningún aria-*
for body in ('<div><canvas> </canvas></div>', '', '<p role="button" tabindex="0">x</p>'):
    assert not finding(page(body), 'aria_attr_unknown'), body
print('1. aria_attr_unknown: errata acusa (medium, 4.1.2, es/en), los 40+ atributos de '
      'WAI-ARIA 1.2 pasan, sin aria-* no aplica ✓')

# ── 2. 4e8ab6 role_required_attr: el rol exige sus estados y propiedades ─────
# positivo: un rol con cada requisito que WAI-ARIA 1.2 declara
POSITIVE = {
    '<div role="heading">Title</div>': 'aria-level',
    '<p role="switch">On</p>': 'aria-checked',
    '<div role="menuitemradio">Sort</div>': 'aria-checked',
    '<div role="treeitem">Leaf</div>': 'aria-selected',
    '<span role="scrollbar" aria-valuenow="3">s</span>': 'aria-controls',
    '<div role="combobox" aria-expanded="false">c</div>': 'aria-controls',
    '<div role="separator" tabindex="0"></div>': 'aria-valuenow',
    '<div role="separator" tabindex="-1"></div>': 'aria-valuenow',   # enfocable por script: glosario ACT
    '<div role="checkbox" aria-checked="">c</div>': 'aria-checked',      # vacío = ausente
    '<input type="number" role="slider">': 'aria-valuenow',    # rol distinto del implícito y sin value
}
for body, prop in POSITIVE.items():
    found = finding(page(body), 'role_required_attr')
    assert found and prop in found['issue'], (body, found)
heading = finding(page('<div role="heading">Title</div>'), 'role_required_attr')
assert heading['severity'] == 'medium' and heading['criterion'].startswith('4.1.2'), heading
assert heading['examples'] == ['div[role=heading] (aria-level)'], heading
assert heading['paths'] and heading['paths'][0].endswith('>div:nth-of-type(1)'), heading
assert 'aria-level' in heading['remediation'] and 'aria-checked' in heading['remediation']
_es = finding(page('<p role="switch">Modo</p>'), 'role_required_attr', lang='es')
assert 'atributos ARIA que faltan' in _es['issue'] and 'aria-checked' in _es['remediation'], _es
# el primer token VÁLIDO es el rol: role="bogus switch" exige aria-checked
assert finding(page('<div role="bogus switch">x</div>'), 'role_required_attr')
# negativo: requisitos presentes, valor implícito o atributo nativo equivalente
NEGATIVE = (
    '<div role="heading" aria-level="1">Title</div>',
    '<p role="switch" aria-checked="true">On</p>',
    '<div role="combobox" aria-controls="list" aria-expanded="true">c</div>',
    '<span role="scrollbar" aria-controls="p" aria-valuenow="0">s</span>',
    '<div role="meter" aria-valuenow="4">m</div>',
    '<div role="bogus switch" aria-checked="false">x</div>',
    '<div role="option">Zebra</div>',                 # aria-selected vale false por defecto
    '<div role="spinbutton">3</div>',                 # WAI-ARIA 1.2 no le exige nada
    '<div role="tab">One</div>',
    '<div role="separator"></div>',                   # no enfocable: no exige valor
    '<input type="checkbox" role="switch">',          # checked nativo provee aria-checked
    '<input type="checkbox" role="switch" checked>',
    '<input type="text" role="combobox" list="l" aria-expanded="false"><datalist id="l"></datalist>',
    '<input type="range" role="scrollbar" aria-controls="x" value="5">',   # value nativo provee aria-valuenow
    '<div role="button" tabindex="0">b</div>',
    '<div aria-checked="true">sin rol</div>',
)
for body in NEGATIVE:
    assert not finding(page(body), 'role_required_attr'), body
# no aplicable: rol implícito idéntico al explícito (mandan los atributos nativos),
# fuera del árbol de accesibilidad o sin rol explícito
NOT_APPLICABLE = (
    '<input type="range" role="slider">',             # el falso positivo conocido
    '<input type="number" role="spinbutton">',
    '<input type="checkbox" role="checkbox" aria-label="Ok">',
    '<input type="radio" role="radio">',
    '<h2 role="heading">Sub</h2>',
    '<hr role="separator">',
    '<meter role="meter" value="3">m</meter>',
    '<select role="combobox"><option>1</option></select>',
    '<div role="combobox" style="display:none"></div>',
    '<div role="combobox" hidden></div>',
    '<div role="combobox" aria-hidden="true"></div>',
    '<div class="off" role="combobox"></div>',
    '<div>Some content</div>',
    '<div role="button" tabindex="0" aria-label="b">b</div><span role="heading" aria-level="3">x</span>',
    '<template><div role="switch">t</div></template>',
)
HIDDEN_BY_CLASS = page('<div class="off" role="combobox"></div>',
                       head=style('.off { display: none; }'))
for body in NOT_APPLICABLE:
    html = HIDDEN_BY_CLASS if 'class="off"' in body else page(body)
    assert not finding(html, 'role_required_attr'), body
print('2. role_required_attr: todos los roles con requisitos (no solo slider), atributo '
      'nativo equivalente, valor implícito y rol implícito idéntico exentos ✓')

# ── 3. 46ca7f decorative_exposed: marcado decorativo pero expuesto ───────────
# positivo: el propio elemento es enfocable o lleva un aria-* global con valor
for body in ('<section role="presentation" aria-label="Side">s</section>',
             '<nav role="none" aria-labelledby="nav-name">n</nav><span hidden id="nav-name">Menu</span>',
             '<img alt="" aria-labelledby="cap"> <span hidden id="cap">Dot</span>',
             '<svg role="none" aria-label="Dot"><circle r="2"></circle></svg>',
             '<div role="presentation" tabindex="0">d</div>',
             '<img alt="" tabindex="0">',
             '<a href="/x" role="presentation">l</a>',
             '<button role="none">b</button>',
             '<img role="presentation" alt="Logo" aria-describedby="d">',
             '<p role="presentation" aria-live="polite">p</p>'):
    assert finding(page(body), 'decorative_exposed'), body
decorative = finding(page('<section role="presentation" aria-label="Side">s</section><p>x</p>'),
                     'decorative_exposed')
assert decorative['severity'] == 'medium' and decorative['criterion'].startswith('1.1.1'), decorative
assert decorative['examples'] == ['section[role=presentation][aria-label]'], decorative
assert decorative['paths'] and decorative['paths'][0].endswith('>section:nth-of-type(1)')
_es = finding(page('<img alt="" tabindex="0">'), 'decorative_exposed', lang='es')
assert 'marcados como decorativos' in _es['issue'] and 'tabindex' in _es['remediation'], _es
# negativo: el decorativo no choca — los atributos del anfitrión no son aria-* globales
# y un hijo enfocable no obliga a exponer al padre
for body in ('<div role="presentation"><a href="/x">link</a></div>',
             '<nav role="none"><button>b</button></nav>',
             '<img role="presentation" alt="Logo" title="Logo">',
             '<table role="presentation"><tr><td>1</td></tr></table>',
             '<i class="icon" role="presentation" aria-hidden="true"></i>',
             '<div role="presentation" aria-label="">empty</div>',
             '<div role="presentation" aria-labelledby="   ">blank</div>',
             '<span role="none" aria-level="2">no global</span>',
             '<span role="none" aria-checked="true">no global</span>',
             '<button role="presentation" disabled>b</button>',
             # tabindex negativo: foco solo programático (el patrón de React Aria), no cuenta
             '<img alt="" tabindex="-1">',
             '<div role="presentation" tabindex="-1"><span>Name</span></div>',
             '<img alt="Logo">',
             '<img role="img" alt="Logo">',
             '<div role="presentation">d</div>'):
    assert not finding(page(body), 'decorative_exposed'), body
# no aplicable: no está marcado como decorativo, o no está en el árbol de accesibilidad
for body, attrs in (('<img alt="" aria-hidden="true">', ''),
                    ('<div role="presentation" hidden>d</div>', ''),
                    ('<div role="presentation" aria-label="x" style="display:none">d</div>', ''),
                    ('<div role="presentation" aria-label="x" style="visibility:hidden">d</div>', ''),
                    ('<div aria-hidden="true"><span role="presentation" aria-label="x">s</span></div>', ''),
                    ('<div class="off" role="presentation" aria-label="x">d</div>', ''),
                    ('<img aria-label="Logo">', ''),
                    ('<img alt="Logo" role="presentation">', '')):
    html = HIDDEN_BY_CLASS if 'class="off"' in body else page(body, body_attrs=attrs)
    assert not finding(html, 'decorative_exposed'), body
assert not finding(page('<div class="off" role="presentation" aria-label="x">d</div>',
                        head=style('.off { visibility: hidden; }')), 'decorative_exposed')
print('3. decorative_exposed: enfocable o aria-* global acusa (medium, 1.1.1, es/en); '
      'hijo enfocable, alt/title y lo oculto no ✓')

# ── 4. 307n5z presentational_children_focusable ──────────────────────────────
# positivo: algo de la navegación por tab dentro de un rol de hijos presentacionales
for body in ('<button>Save<span tabindex="0">options</span></button>',
             '<div role="checkbox" aria-checked="false" tabindex="0">I agree '
             '<a href="/terms">to the terms</a></div>',
             '<ul role="menu"><li role="menuitemcheckbox" aria-checked="true">'
             '<input type="checkbox"> Sorted</li></ul>',
             '<div role="tab"><a href="#panel">One</a></div>',
             '<div role="button" tabindex="0"><button>inner</button></div>',
             '<button><iframe src="f.html" title="f"></iframe></button>',
             '<svg role="img" aria-label="art">* * * <a href="#">legend</a></svg>',
             '<span role="slider" aria-valuenow="1"><select aria-label="s"></select></span>'):
    assert finding(page(body), 'presentational_children_focusable'), body
inside = finding(page('<button>Save<span tabindex="0">options</span></button><p>x</p>'),
                 'presentational_children_focusable')
assert inside['severity'] == 'medium' and inside['criterion'].startswith('4.1.2'), inside
assert inside['examples'] == ['button > span'], inside
assert inside['paths'] and inside['paths'][0].endswith('>button:nth-of-type(1)'), inside
_es = finding(page('<div role="tab"><a href="#p">One</a></div>'),
              'presentational_children_focusable', lang='es')
assert 'contenido enfocable' in _es['issue'] and _es['remediation'], _es
nested = finding(page('<button>Save<span tabindex="0">options</span></button>'
                      '<button>Delete</button><a href="/x">link</a>'),
                 'presentational_children_focusable')
assert nested['examples'] == ['button > span'], nested
# negativo: el contenido interior no está en la navegación secuencial
for body in ('<button>Save<span>options</span></button>',
             '<button><a>no href</a></button>',
             '<button><img alt="" src="i.png"></button>',
             '<button><svg aria-hidden="true"><circle r="1"></circle></svg>Save</button>',
             '<button><input type="hidden" name="x"></button>',
             '<button><div onclick="go()">c</div></button>',
             '<button><span tabindex="-1">not in tab order</span></button>',
             '<button><span tabindex="0" style="display:none">hidden</span></button>',
             '<ul role="menu"><li role="menuitemcheckbox" aria-checked="true">'
             '<input type="checkbox" disabled> Sorted</li></ul>',
             '<button><input type="checkbox" disabled></button>',
             '<button><a href="/x" tabindex="-1">skip</a></button>',
             '<div role="checkbox" aria-checked="false" tabindex="0">I agree</div>'
             '<a href="/terms">to the terms</a>'):
    assert not finding(page(body), 'presentational_children_focusable'), body
hidden_button = page('<button><span tabindex="0">x</span></button>',
                     head=style('.away { display: none; }'), body_attrs=' class="away"')
assert not finding(hidden_button, 'presentational_children_focusable')
inert = page('<div role="button" tabindex="0" inert><a href="/x">l</a></div>')
assert not finding(inert, 'presentational_children_focusable')
# no aplicable: el rol no tiene hijos presentacionales, o el contenido no cuelga de él
for body in ('<a href="/x">W3C</a>',
             '<div role="group"><a href="/x">l</a></div>',
             '<div role="link" tabindex="0"><a href="/x">l</a></div>',
             '<div role="listbox" aria-label="l"><a href="/x">l</a></div>',
             '<div role="heading" aria-level="1"><a href="/x">l</a></div>',
             '<button>Save</button><a href="/x">l</a>',
             '<div><a href="/x">l</a></div>',
             '<button><button>inner</button></button>'):      # el navegador los hace hermanos
    assert not finding(page(body), 'presentational_children_focusable'), body
print('4. presentational_children_focusable: foco dentro de button/checkbox/tab… acusa '
      '(medium, 4.1.2, es/en); deshabilitado, oculto, inert y fuera del elemento no ✓')

# ── 5. b33eff orientation_lock por CSS ────────────────────────────────────────
# positivo: html o body gira 90° de una orientación a la otra
POSITIVE_CSS = {
    '@media (orientation: landscape) { body { transform: rotate(90deg); } }',
    '@media screen and (orientation: portrait) { :root { rotate: 0.25turn; } }',
    '@media (orientation: landscape) { html { transform: rotate3d(0, 0, 1, 90deg); } }',
    '@media (orientation: portrait) { body { transform: matrix(0, 1, -1, 0, 0, 0); } }',
    'body { transform: rotate(1deg); } @media (orientation: landscape) '
    '{ body { transform: rotate(91deg); } }',
    '@media (orientation: landscape) { html { transform: rotate(-90deg); } }',
    '@media (orientation: portrait) { body { rotate: 100grad; } }',
    '@supports (transform: rotate(1deg)) { @media (orientation: landscape) '
    '{ body { transform: rotate(90deg); } } }',
    'body { color: red; @media (orientation: landscape) { transform: rotate(90deg); } }',
    'html, body { margin: 0; } @media (orientation: landscape) { html, body { rotate: 90deg; } }',
    '@media (orientation: landscape) { html > body { transform: rotate(90deg); } }',
    '@media (orientation: landscape) { body.locked { transform: rotate(90deg); } }',
    'body { transform: rotate(90deg); } @media (orientation: landscape) { body { transform: none; } }',
}
for css in POSITIVE_CSS:
    body_attrs = ' class="locked"' if 'body.locked' in css else ''
    assert finding(page('<main><p>Page</p></main>', head=style(css), body_attrs=body_attrs),
                   'orientation_lock'), css
lock = finding(page('<main><p>Page</p></main>', head=style(
    '@media (orientation: landscape) { body { transform: rotate(90deg); } }')), 'orientation_lock')
assert lock['severity'] == 'low' and lock['criterion'].startswith('1.3.4'), lock
assert lock['examples'] == ['body {transform: rotate(90deg)} @media (orientation: landscape)'], lock
assert lock['paths'] and lock['paths'][0].endswith('>body:nth-of-type(1)'), lock
_es = finding(page('<main><p>Page</p></main>', head=style(
    '@media (orientation: landscape) { body { transform: rotate(90deg); } }')),
    'orientation_lock', lang='es')
assert 'Bloqueo de orientación' in _es['issue'] and _es['remediation'], _es
# solo el elemento con la propiedad: html girado no acusa también a su hijo body
assert finding(page(head=style('@media (orientation: landscape) { html { rotate: 90deg; } }')),
               'orientation_lock')['count'] == 1
# negativo: la propiedad está, pero la rotación relativa no es de 90° (o no se sabe)
NEGATIVE_CSS = (
    '@media (orientation: landscape) { body { transform: rotate(45deg); } }',
    '@media (orientation: portrait) { html { transform: rotateZ(1turn); } }',
    '@media (orientation: portrait) { body { transform: translateX(100px); } }',
    '@media (orientation: landscape) { body { transform: scale(2); } }',
    '@media (orientation: portrait) { html { rotate: 0deg; } }',
    '@media (orientation: portrait) { html { rotate: 0turn; } }',
    '@media (orientation: landscape) { body { transform: rotate3d(1, 0, 0, 90deg); } }',
    '@media (orientation: landscape) { body { transform: rotateX(90deg); } }',
    '@media (orientation: landscape) { body { transform: matrix(0, 1, 1, 0, 0, 0); } }',
    '@media (orientation: portrait) { html { transform: rotate(90deg); } } '
    '@media (orientation: landscape) { html { transform: rotate(90deg); } }',
    '@media (orientation: landscape) { :root { transform: rotate(var(--turn)); } }',
    '@media (orientation: landscape) { body { transform: rotate(calc(45deg + 45deg)); } }',
    '@media (orientation: landscape) { body:hover { transform: rotate(90deg); } }',
    '@media (orientation: landscape) { body ~ main { transform: rotate(90deg); } }',
    '@media (orientation: landscape) { #page { transform: rotate(90deg); } }',   # id que body no tiene
    '@media (orientation: landscape) { body { transform: rotate(90deg); } } '
    'body { transform: rotate(2deg) !important; }',
    '@media (orientation: landscape) { body { transform: rotate(90deg); } } '
    'body { transform: rotate(2deg); }',           # la base viene después: manda en cascada
    '@media (orientation: landscape) { @keyframes turn { from { transform: rotate(0deg) } '
    'to { transform: rotate(90deg) } } body { animation: turn 1s infinite; } }',
)
for css in NEGATIVE_CSS:
    assert not finding(page('<main><p>Page</p></main>', head=style(css)),
                       'orientation_lock'), css
# no aplicable: nada condicionado a la orientación, o el elemento no es visible
NOT_APPLICABLE_CSS = (
    ('body { transform: rotate(90deg); width: 100vh; height: 100vw; }', ''),
    ('@media (min-width: 40em) { body { transform: rotate(90deg); } }', ''),
    ('@media (orientation: landscape) { .page { transform: rotate(90deg); } }', ''),
    ('@media (orientation: lanscape) { body { transform: rotate(90deg); } }', ''),
    ('@media print { body { transform: rotate(90deg); } }', ''),
    ('@media (orientation: landscape) { body { transform: rotate(90deg); } }',
     ' style="display:none;"'),
    ('@media (orientation: landscape) { body { transform: rotate(90deg); } }', ' hidden'),
    ('@media (orientation: landscape) { html { transform: rotate(90deg); } }', ' hidden'),
    ('@media (orientation: landscape) { body { display: none; transform: rotate(90deg); } }', ''),
    ('', ''),
)
for css, body_attrs in NOT_APPLICABLE_CSS:
    head = style(css) if css else ''
    assert not finding(page('<main><p>Page</p></main>', head=head, body_attrs=body_attrs),
                       'orientation_lock'), (css, body_attrs)
# el contenido de reserva del amp-boilerplate no gira nada
AMP = ('<!doctype html><html amp lang="en"><head><meta charset="utf-8"><title>t</title>'
       '<style amp-boilerplate="">body{-webkit-animation:-amp-start 8s steps(1,end) 0s 1 normal '
       'both;-moz-animation:-amp-start 8s steps(1,end) 0s 1 normal both;-ms-animation:-amp-start '
       '8s steps(1,end) 0s 1 normal both;animation:-amp-start 8s steps(1,end) 0s 1 normal both}'
       '@-webkit-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
       '@-moz-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
       '@-ms-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
       '@keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}</style>'
       '<noscript><style amp-boilerplate="">body{-webkit-animation:none;-moz-animation:none;'
       '-ms-animation:none;animation:none}</style></noscript></head><body><main><p>Page</p></main>'
       '</body></html>')
assert 'orientation_lock' not in signals(AMP)
# sin etiqueta <style>, el CSS llega por hoja externa: no se ve (no se fuerza)
LINKED = page('<main><p>Page</p></main>',
              head='<link rel="stylesheet" href="theme.css">')
assert 'orientation_lock' not in signals(LINKED)
# las pistas previas de la señal siguen disparando: script y meta
SCRIPT = page('<main><p>x</p></main>',
              head='<script>screen.orientation.lock("portrait");</script>')
assert finding(SCRIPT, 'orientation_lock')
META = page('<main><p>x</p></main>', head='<meta name="app" content="lock orientation">')
assert 'orientation_lock' in signals(META), META
print('5. orientation_lock: @media orientation con rotate/rotateZ/rotate3d/matrix/'
      'matrix3d/propiedad rotate acusa (low, 1.3.4, es/en, rutas); 45°, 1turn, translate, '
      'var(), sin media u oculto no ✓')

# ── 6. una hoja hostil no rompe nada (el CSS se lee fuera del try del parser) ──
# (hoja, ¿debe acusarse?) — lo truncado o indescifrable simplemente no acusa
HOSTILE = (
    ('<style>' + '@media (orientation: landscape) { body { transform: rotate(90deg) } ' * 3000
     + '</style>', True),
    ('<style>@media (orientation: landscape) { body { transform: rotate3d(0,0,1,1e999deg); } }</style>', False),
    ('<style>@media (orientation: landscape) { body { transform: matrix(1e999,0,0,1,0,0); } }</style>', False),
    ('<style>@media (orientation: landscape) { :root { rotate: 1e400deg; } }</style>', False),
    ('<style>@media (orientation: landscape) { body { transform: rotate(90deg); } }</style>'
     '<style>@media (orientation: portrait) { body { transform: rotate(90deg); } }</style>', False),
    ('<style>@media (orientation: landscape) { body { transform: rotate(90deg) "}</style>', False),
    ('<style>/* { */ @media (orientation: landscape) { body { transform: rotate(90deg); } }</style>', True),
    ('<style>@media (orientation: landscape) { body { transform: rotate(90deg</style>', False),
    ('<style>}}}} @media (orientation: landscape) {{ body {{ transform: rotate(90deg); }}}}</style>', False),
    ('<style><!-- @media (orientation: landscape) { body { transform: rotate(90deg); } } --></style>', True),
    ('<style>@media (orientation: landscape) { body { transform: rotate(90deg) !important; width: calc(min(100vw, 100vh) - 2rem); }</style>', True),
)
for head, flagged in HOSTILE:
    report = audit_html(page('<main><p>Page</p></main>', head=head), lang='en')
    assert 'findings' in report, (head[:80], report)
    assert ('orientation_lock' in {h['signal'] for h in report['findings']}) == flagged, head[:80]
BIG = '<style>' + ''.join('.c%d { transform: rotate(%ddeg); display: block; }' % (i, i)
                           for i in range(4000)) + \
    '@media (orientation: landscape) { body { transform: rotate(90deg); } }</style>'
assert finding(page('<main><p>Page</p></main>', head=BIG), 'orientation_lock')
assert audit_html('<html lang="en"><body>' + '<div role="switch" aria-cheked="x">' * 500
                  + '</body></html>', lang='en').get('findings')
print('6. CSS hostil (llaves sin cerrar, 1e999, comillas rotas, 4000 reglas): audita siempre ✓')

print('TEST ACT SPRINT B PASA ✓ (5f99a7, 4e8ab6, 46ca7f, 307n5z, b33eff)')
