#!/usr/bin/env python3
"""Regla ACT propuesta 5c01ea: estado o propiedad ARIA permitido (4.1.2).

Un aria-* que el rol del elemento no admite lo ignora el navegador: el estado
que debía anunciar nunca llega a la tecnología asistida. El motor mira solo
aria-sort y aria-orientation (listas cerradas de roles), nunca los estados
globales, y no acusa cuando el rol implícito depende del contexto.
Fixtures propias, no copias de los casos oficiales: positivos, negativos
(uso permitido, estado global, rol implícito incierto) y no aplicables.
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import T, audit_html  # noqa: E402
from a11y_toolkit.a11yact import ACT_MAP, ACT_PROPOSED, _state_and_url  # noqa: E402
from a11y_toolkit.a11ycrit import _SIGNAL_CRIT  # noqa: E402

SIGNAL = 'aria_attr_not_permitted'
RULE = '5c01ea'
PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>'
        '{head}</head><body>{body}</body></html>')


def page(body='', head=''):
    return PAGE.format(body=body, head=head)


def finding(html, lang='en'):
    report = audit_html(html, lang=lang)
    assert 'findings' in report, report
    found = [h for h in report['findings'] if h['signal'] == SIGNAL]
    assert len(found) <= 1, 'señal repetida: %s' % found
    return found[0] if found else None


# ── 0. andamiaje: señal → criterio, regla propuesta, catálogo es/en, _APLICA ──
assert _SIGNAL_CRIT.get(SIGNAL) == '4.1.2', _SIGNAL_CRIT.get(SIGNAL)
assert [rid for rid, _name in ACT_MAP.get(SIGNAL, [])] == [RULE], ACT_MAP.get(SIGNAL)
assert RULE in ACT_PROPOSED and _state_and_url(RULE)[0] == 'proposed', 'la regla es propuesta'
for lang in ('en', 'es'):
    catalog = T[lang]
    assert SIGNAL in catalog and SIGNAL + '_rem' in catalog, (lang, SIGNAL)
    assert catalog[SIGNAL].strip() and catalog[SIGNAL + '_rem'].strip(), (lang, SIGNAL)
    assert set(re.findall(r'\{(\w+)\}', catalog[SIGNAL])) == {'n', 'example'}, lang
assert set(re.findall(r'\{(\w+)\}', T['en'][SIGNAL])) == set(re.findall(r'\{(\w+)\}', T['es'][SIGNAL]))
_spec = importlib.util.spec_from_file_location(
    'act_report', os.path.join(ROOT, 'scripts', 'act_report.py'))
act_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(act_report)
assert SIGNAL in act_report._APLICA, SIGNAL
print('0. la señal: criterio 4.1.2, regla propuesta %s, catálogo es/en con _rem y _APLICA ✓' % RULE)

# ── 1. positivos: el rol no admite el atributo ─────────────────────────────
POSITIVES = [
    # (markup, ejemplo esperado)
    ('<button aria-sort="">Sort by year</button>', 'button[aria-sort]'),        # valor vacío: la regla no valora el valor
    ('<table><tr><td><button aria-sort="ascending">Price</button></td></tr></table>', 'button[aria-sort]'),
    ('<audio controls aria-orientation="horizontal"></audio>', 'audio[aria-orientation]'),
    ('<div aria-sort="descending">Name</div>', 'div[aria-sort]'),                # sin rol: solo estados globales
    ('<span aria-orientation="vertical">Menu</span>', 'span[aria-orientation]'),
    ('<ul aria-orientation="vertical"><li>One</li></ul>', 'ul[aria-orientation]'),
    ('<a href="#by-year" aria-sort="ascending">Sort</a>', 'a[aria-sort]'),
    ('<h2 aria-sort="none">Title</h2>', 'h2[aria-sort]'),
    ('<div role="tab" aria-sort="ascending">Tab</div>', 'div[role=tab][aria-sort]'),
    ('<div role="grid" aria-orientation="vertical">Grid</div>', 'div[role=grid][aria-orientation]'),
    ('<table aria-sort="ascending"><tr><td>a</td></tr></table>', 'table[aria-sort]'),
    ('<div role=" LISTITEM " aria-sort="ascending">Name</div>', 'div[role=listitem][aria-sort]'),  # mayúsculas y espacios: rol válido
]
for body, example in POSITIVES:
    found = finding(page(body))
    assert found, body
    assert found['severity'] == 'medium' and found['criterion'].startswith('4.1.2'), found
    assert found['count'] == 1 and found['examples'] == [example], (body, found['examples'])
    assert example in found['issue'] and found['remediation'], found
    assert found.get('paths'), 'el hallazgo lleva la ruta del elemento'
    es = finding(page(body), lang='es')
    assert es and es['issue'] != found['issue'] and es['remediation'] != found['remediation'], body
# varios elementos: una sola señal con el recuento y hasta 5 ejemplos
many = page('<div aria-sort="ascending">a</div><div aria-sort="ascending">b</div>'
            '<div aria-sort="ascending">c</div><p aria-orientation="vertical">d</p>')
found = finding(many)
assert found['count'] == 4 and found['examples'] == ['div[aria-sort]', 'div[aria-sort]',
                                                     'div[aria-sort]', 'p[aria-orientation]'], found
# el estado incorrecto no se confunde con los otros avisos aria
report = audit_html(page('<button aria-sort="ascending">Sort</button>'))
assert not [h for h in report['findings'] if h['signal'] in ('aria_attr_unknown', 'aria_value_invalid')]
print('1. aria-sort fuera de columnheader/rowheader y aria-orientation en un rol que no lo admite acusan '
      '(medium, 4.1.2, es/en, ejemplos y rutas) ✓')

# ── 2. negativos ──────────────────────────────────────────────────────────
# 2a. uso permitido: el rol admite el atributo (lista cerrada de roles)
PERMITTED = [
    '<table><tr><th aria-sort="ascending">Name</th><th aria-sort="descending">Year</th></tr></table>',
    '<table><tr><th scope="row" aria-sort="other">Total</th></tr></table>',
    '<div role="columnheader" aria-sort="ascending">Name</div>',
    '<div role="rowheader" aria-sort="none">Total</div>',
    '<div role="tablist" aria-orientation="vertical"><div role="tab">One</div></div>',
    '<ul role="menubar" aria-orientation="vertical"><li role="none"><a role="menuitem" href="#">One</a></li></ul>',
    '<div role="toolbar" aria-orientation="horizontal"><button>Cut</button></div>',
    '<hr aria-orientation="vertical">',
    '<select aria-orientation="vertical" size="3"><option>One</option></select>',
    '<input type="range" aria-orientation="vertical" min="0" max="10">',
]
# cada rol que admite el atributo, con marca propia
for role in ('combobox', 'listbox', 'menu', 'menubar', 'radiogroup', 'scrollbar', 'separator',
             'slider', 'tablist', 'toolbar', 'tree', 'treegrid'):
    PERMITTED.append('<div role="%s" aria-orientation="vertical">x</div>' % role)
for body in PERMITTED:
    assert not finding(page(body)), body
print('2a. uso permitido no acusa: th o columnheader/rowheader con aria-sort, y los 12 roles con aria-orientation ✓')

# 2b. estados y propiedades globales: cualquier rol los admite, nunca se acusan
GLOBALS = [
    '<div aria-label="OK">✓</div>',
    '<div aria-busy="true">Loading</div>',
    '<div role="button" aria-label="OK">✓</div>',
    '<button aria-pressed="false">Pause</button>',
    '<button role="none" aria-pressed="false">Resume</button>',      # decorativo enfocable
    '<div role="checkbox" aria-checked="false">News</div>',
    '<div role="combobox" aria-controls="id1" aria-expanded="undefined" aria-label="Search">Search</div>',
    '<label>Password<input type="password" aria-required="true"></label>',
    '<div role="switch" aria-checked="false" tabindex="0" aria-required="true">Notifications</div>',
    '<div role="separator" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100" tabindex="0">Splitter</div>',
    '<svg role="graphics-object" aria-label="Yellow circle"><circle r="4"></circle></svg>',
]
for body in GLOBALS:
    assert not finding(page(body)), body
# el estado global no arrastra al otro: el no admitido sigue acusando
assert finding(page('<div role="tab" aria-label="Tab" aria-sort="ascending">Tab</div>')), 'global + no admitido'
print('2b. los estados y propiedades globales nunca se acusan ✓')

# 2c. rol implícito incierto o rol que no se sabe: no se acusa
UNCERTAIN = [
    '<table><tr><td aria-sort="ascending">Price</td><th aria-orientation="vertical">Name</th></tr></table>',
    '<table role="grid"><tr><td aria-sort="ascending">Price</td></tr></table>',
    '<input type="text" aria-sort="ascending">',       # el rol del input depende del tipo
    '<input aria-sort="ascending">',
    '<section aria-orientation="vertical">Menu</section>',   # region con nombre, genérico sin él
    '<header aria-orientation="vertical">Menu</header>',
    '<form aria-orientation="vertical"></form>',
    '<menu aria-orientation="vertical"><li>One</li></menu>',
    '<div role="bogus" aria-sort="ascending">Name</div>',     # rol desconocido: lo acusa role_unknown
    '<div role="none" aria-sort="ascending">Name</div>',      # decorativo: fuera del árbol
    '<div role="presentation" aria-sort="ascending">Name</div>',
    '<div role="graphics-object" aria-sort="ascending">Name</div>',
    '<div role="doc-glossary" aria-sort="ascending">Name</div>',
    '<img alt="" aria-sort="ascending" src="x.png">',         # decorativo
    '<my-sorter aria-sort="ascending">Name</my-sorter>',       # custom element
    '<svg aria-sort="ascending"><rect width="4" height="4"></rect></svg>',
]
for body in UNCERTAIN:
    assert not finding(page(body)), body
print('2c. td/th/input/section/menu sin rol explícito, rol desconocido, decorativo, otro módulo o '
      'custom element: no se acusa ✓')

# ── 3. no aplicable: fuera del árbol de accesibilidad, o sin estado ni propiedad ──
INAPPLICABLE = [
    '<div role="button" aria-sort="" style="display:none;"></div>',
    '<div role="button" aria-sort="" style="visibility:hidden"></div>',
    '<div role="tab" aria-sort="ascending" hidden>Tab</div>',
    '<div role="tab" aria-sort="ascending" aria-hidden="true">Tab</div>',
    '<div aria-hidden="true"><div role="tab" aria-sort="ascending">Tab</div></div>',
    '<div role="tab" aria-sort="ascending" inert>Tab</div>',
    '<template><div role="tab" aria-sort="ascending">Tab</div></template>',
    '<div role="group">A group of content</div>',            # sin ningún estado ni propiedad
]
for body in INAPPLICABLE:
    assert not finding(page(body)), body
for css in ('.x{display:none}', '.x{visibility:hidden}'):
    assert not finding(page('<div role="tab" class="x" aria-sort="ascending">Tab</div>',
                            head='<style>%s</style>' % css)), css
print('3. oculto (atributo, estilo en línea, por clase, aria-hidden, inert, template) o sin aria-*: no aplica ✓')

# ── 4. marca hostil: siempre se audita ────────────────────────────────────
for hostile in ('<div aria-sort="', '<div aria-orientation=>', '<div role= aria-sort=x>',
                '<div aria-sort="a" aria-sort="b">', '<p aria-orientation="v"' + 'x' * 5000,
                '<div role="tab" aria-sort="<<<">' * 300):
    report = audit_html(page(hostile))
    assert 'findings' in report, hostile[:40]
print('4. marca hostil (comillas rotas, valor enorme, repetido): audita siempre ✓')

print('OK test_act_sprint_q')
