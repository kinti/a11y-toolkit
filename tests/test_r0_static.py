#!/usr/bin/env python3
"""Ronda 0 del remapeo del motor: auditor ESTÁTICO.

Regresión de las cinco correcciones de a11yaudit.py, cada señal con un caso
positivo y uno negativo:
  1. fieldset_missing / required_no_indication (ya no viven bajo el placeholder)
  2. text_spacing_important decide por VALOR (ACT 24afc2/78fd32/9e45ec)
  3. ctrl_name: texto oculto que da nombre y texto oculto que no
  4. aria_hidden_focusable: [inert] no es enfocable
  5. idiomas: tablas del registro IANA y validación BCP-47 completa
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from a11y_toolkit.a11yaudit import (  # noqa: E402
    audit_html, _lang_bad_subtag, _LANG_CODES, _EXTLANG_PREFIX, _SCRIPTS,
    _REGIONS, _VARIANTS, _GRANDFATHERED)

PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Page title</title>'
        '%s</head><body><h1>Page heading</h1><main>@</main></body></html>')


def report(fragment, head='', lang='en', page=PAGE):
    return audit_html(page.replace('@', fragment).replace('</head>', head + '</head>'),
                      lang=lang)


def signals(fragment, head='', lang='en', page=PAGE):
    return {f['signal'] for f in report(fragment, head, lang, page)['findings']}


def finding(fragment, signal, head='', lang='en'):
    return next((f for f in report(fragment, head, lang)['findings']
                 if f['signal'] == signal), None)


# ── 1. fieldset_missing: los radios se cuentan con o sin placeholder ────────
RADIOS = ('<input type="radio" name="plan" id="r1"><label for="r1">Basic</label>'
          '<input type="radio" name="plan" id="r2"><label for="r2">Pro</label>')
_f = finding('<form>' + RADIOS + '</form>', 'fieldset_missing')
assert _f and _f['criterion'].startswith('1.3.1') and _f['severity'] == 'medium', _f
assert 'fieldset_missing' in signals(
    '<form>' + RADIOS.replace('type="radio"', 'type="RADIO"') + '</form>')
assert 'fieldset_missing' not in signals('<fieldset><legend>Choose a plan</legend>' + RADIOS + '</fieldset>')
assert 'fieldset_missing' not in signals('<div role="group" aria-label="Plan">' + RADIOS + '</div>')
assert 'fieldset_missing' not in signals(
    '<div role="radiogroup" aria-labelledby="lg">' + RADIOS + '</div><p id="lg">Plan</p>')
# un fieldset anidado se cierra sin «cerrar» el de fuera
assert 'fieldset_missing' not in signals(
    '<fieldset><legend>A</legend><fieldset><legend>B</legend>'
    '<input type="radio" name="x" id="x1"><label for="x1">1</label></fieldset>'
    '<input type="radio" name="x" id="x2"><label for="x2">2</label></fieldset>')
# sin name no hay grupo; dentro de <template> es inerte; un radio solo no es grupo
assert 'fieldset_missing' not in signals(
    '<input type="radio"><label>One</label><input type="radio"><label>Two</label>')
assert 'fieldset_missing' not in signals('<template><form>' + RADIOS + '</form></template>')
assert 'fieldset_missing' not in signals(RADIOS.split('<label')[0])
print('1. fieldset_missing: grupo sin fieldset acusa; fieldset, grupo ARIA y anidados no ✓')

# ── 1b. required_no_indication: en todo campo, con o sin placeholder ────────
_f = finding('<form><label for="n">Name</label><input id="n" required></form>',
             'required_no_indication')
assert _f and _f['criterion'].startswith('3.3.2') and _f['severity'] == 'low', _f
assert _f['examples'] == ['input[name=?]'], _f
assert 'required_no_indication' not in signals('<label for="n">Name *</label><input id="n" required>')
assert 'required_no_indication' not in signals(
    '<label>Name (obligatorio) <input name="n" required></label>')
# gallego y portugués (obrigatorio / obrigatório, con tilde o sin ella)
for _word in ('obrigatorio', 'obrigatório', 'obrigatòrio'):
    assert 'required_no_indication' not in signals(
        f'<label>Nome {_word} <input name="n" required></label>'), _word
    assert 'required_no_indication' not in signals(
        f'<label for="n">Nome ({_word})</label><input id="n" required>'), _word
assert 'required_no_indication' in signals('<label>Nome <input name="n" required></label>')
# select, textarea, checkbox y radio: sin etiqueta, no revienta y sigue acusando
SEL = ('<label for="s">Choose</label><select id="s" required><option value="a">A</option></select>'
       '<textarea required placeholder="Message"></textarea>'
       '<input type="checkbox" required><input type="radio" name="r" required>')
assert 'required_no_indication' in signals(SEL)
assert finding(SEL, 'required_no_indication')['count'] == 4, finding(SEL, 'required_no_indication')
assert 'required_no_indication' not in signals(
    '<select required aria-label="Choose" title="Required"><option>a</option></select>'
    '<input type="text" required placeholder="Email *">')
assert 'required_no_indication' not in signals(
    '<input type="text" aria-required="false"><input type="submit" required>')
# lo que ya pasaba por llevar placeholder sigue igual
assert finding('<input placeholder="Email" required>', 'required_no_indication')['count'] == 1
assert 'required_no_indication' not in signals('<input placeholder="Email">')
assert 'placeholder_only' in signals('<input placeholder="Email" required>')
print('1b. required_no_indication: todo campo acusa sin indicación; *, obligatorio y obrigatório salvan ✓')

# ── 2. text_spacing_important: decide por valor, no por la presencia de !important
P = lambda style, text='Some sample text to read': f'<p style="{style}">{text}</p>'  # noqa: E731
for _bad in ('letter-spacing: 0.05em !important', 'line-height: 1.1 !important',
             'word-spacing: 0.05em !important', 'letter-spacing: normal !important',
             'line-height: initial !important', 'letter-spacing: 0.5px !important'):
    assert 'text_spacing_important' in signals(P(_bad)), _bad
for _ok in ('letter-spacing: 0.15em !important', 'line-height: 2em !important',
            'word-spacing: 0.2em !important', 'line-height: 1.5 !important',
            'letter-spacing: 0.12em !important', 'word-spacing: 0.16em !important',
            'letter-spacing: 0.05em', 'line-height: 1.1',
            'word-spacing: 0.05em !important; word-spacing: 0.2em !important',
            'letter-spacing: 0.1em !important; letter-spacing: 0.15em !important',
            'letter-spacing: 0.15em !important; letter-spacing: 0.1em',
            'letter-spacing: inherit !important', 'letter-spacing: 2ex !important',
            'letter-spacing: calc(0.05em) !important'):
    assert 'text_spacing_important' not in signals(P(_ok)), _ok
# sin texto visible no hay nada que re-espaciar (aplicabilidad de las reglas ACT)
for _frag in ('<div style="letter-spacing: 0.05em !important;"></div>',
              '<p style="display: none; letter-spacing: 0.05em !important;">hidden</p>',
              '<p style="position: absolute; top: -999em; letter-spacing: 0.05em !important;">far</p>',
              '<div style="display:none"><p style="letter-spacing: 0.05em !important">in</p></div>',
              '<p style="letter-spacing: 0.05em !important"><span>child</span></p>',
              '<p style="opacity:0; line-height: 1.1 !important">transparent</p>',
              '<p style="white-space: nowrap; line-height: 1.1 !important">one line</p>',
              '<svg><text style="letter-spacing: 0.1em !important">ACT</text></svg>',
              '<template><p style="letter-spacing: 0.05em !important">x</p></template>'):
    assert 'text_spacing_important' not in signals(_frag), _frag
assert 'text_spacing_important' not in signals(
    '<p class="off" style="letter-spacing: 0.05em !important">x</p>',
    '<style>.off{display:none}</style>')
# el tamaño de letra decide con px: se resuelve de <style>, de la línea o no se acusa
assert 'text_spacing_important' not in signals(
    P('letter-spacing: 3px !important'), '<style>p { font-size: 25px; }</style>')
assert 'text_spacing_important' in signals(
    P('letter-spacing: 2px !important'), '<style>p { font-size: 20px; }</style>')
assert 'text_spacing_important' not in signals(
    P('letter-spacing: 0.5px !important'), '<link rel="stylesheet" href="x.css">')
assert 'text_spacing_important' not in signals(
    P('letter-spacing: 2px !important'),
    '<style>@media (max-width: 600px) { p { font-size: 40px } }</style>')
assert 'text_spacing_important' not in signals('<small style="letter-spacing: 1.8px !important">small</small>')
_f = finding(P('letter-spacing: 0.05em !important') + P('line-height: 1.1 !important'),
             'text_spacing_important')
assert _f['severity'] == 'medium' and _f['criterion'].startswith('1.4.12'), _f
assert _f['examples'] == ['p[letter-spacing:0.05em !important]',
                          'p[line-height:1.1 !important]'], _f
assert 'below the WCAG minimum' in _f['issue'] and '0.12em' in _f['remediation']
_f_es = finding(P('letter-spacing: 0.05em !important'), 'text_spacing_important', lang='es')
assert 'por debajo del mínimo de WCAG' in _f_es['issue'] and _f_es['remediation'], _f_es
print('2. text_spacing_important: solo acusa el valor por debajo del mínimo; sin texto o no evaluable, no ✓')

# ── 3. ctrl_name: qué texto oculto da nombre ────────────────────────────────
SR_ONLY = ('.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;'
           'overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}')
SR_STYLE = SR_ONLY[SR_ONLY.index('{') + 1:-1]
ICON = '<svg aria-hidden="true" width="16" height="16"></svg>'
assert 'ctrl_name' not in signals(
    f'<button type="button"><span class="sr-only">Close</span>{ICON}</button>',
    f'<style>{SR_ONLY}</style>')
assert 'ctrl_name' not in signals(
    f'<button type="button"><span style="{SR_STYLE}">Close</span>{ICON}</button>')
assert 'ctrl_name' not in signals('<button><span style="opacity:0">Open</span></button>')
# un control visible cuyo único texto está bajo aria-hidden sigue sin nombre
assert 'ctrl_name' in signals('<button type="button"><span aria-hidden="true">×</span></button>')
assert 'ctrl_name' in signals('<button><span style="display:none">×</span></button>')
assert 'ctrl_name' in signals('<button><span style="visibility: hidden">Open</span></button>')
assert 'ctrl_name' in signals('<a href="/x"><span aria-hidden="true">→</span></a>')
# ni una imagen ni un <title> de svg ocultos dan nombre
assert 'ctrl_name' in signals('<button><img alt="X" style="display:none"></button>')
assert 'ctrl_name' in signals('<button><span aria-hidden="true"><img alt="X"></span></button>')
assert 'ctrl_name' in signals('<button><svg aria-hidden="true"><title>Save</title></svg></button>')
# las otras fuentes de nombre siguen valiendo; el vacío sigue acusando en high
for _named in ('<button aria-label="Close">' + ICON + '</button>', '<button><img alt="Search"></button>',
               '<button>Save</button>', '<button><svg><title>Save</title><use href="#i"/></svg></button>',
               '<button title="Open"><span aria-hidden="true">×</span></button>'):
    assert 'ctrl_name' not in signals(_named), _named
_f = finding('<button></button>', 'ctrl_name')
assert _f and _f['severity'] == 'high' and _f['criterion'].startswith('4.1.2'), _f
# un control DENTRO de un contenedor oculto por clase tiene por nombre el texto
# que muestra al abrirse; el aria-hidden dentro de ese control no lo salva
HIDDEN_CSS = '<style>.sub{display:none}</style>'
assert 'ctrl_name' not in signals(
    '<nav><ul><li><a href="/a">Services</a><ul class="sub"><li><a href="/b">Design</a></li>'
    '</ul></li></ul></nav>', HIDDEN_CSS)
_f = finding('<nav><ul><li><a href="/a">Services</a><ul class="sub"><li><a href="/b">'
             '<span aria-hidden="true">×</span></a></li><li><a href="/c"></a></li></ul></li></ul></nav>',
             'ctrl_name', HIDDEN_CSS)
assert _f['count'] == 2, _f
# lo mismo cuando el control se oculta por su PROPIA clase (botón de «cargar
# más» que aparece después); su texto oculto por aria-hidden no lo salva
assert 'ctrl_name' not in signals('<button class="btn hidden">Load more</button>', HIDDEN_CSS)
assert 'ctrl_name' in signals(
    '<button class="btn hidden"><span aria-hidden="true">×</span></button>', HIDDEN_CSS)
# lo mismo con la hoja escrita en varias líneas (el selector llega con saltos y sangría)
MENU_HTML = ('<nav><ul><li><a href="/a">Services</a><ul class="sub"><li><a href="/b">Design</a></li>'
             '</ul></li></ul></nav>')
assert 'ctrl_name' not in signals(MENU_HTML, '<style>\n\t.sub {\n\t\tdisplay: none;\n\t}\n</style>')
# el enlace de salto oculto por recorte sigue siendo un enlace de salto
SKIP = ('<!doctype html><html lang="en"><head><title>Page title</title><style>.vh{position:absolute;'
        'width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}</style></head><body>'
        '<a class="vh" href="#main">Skip to main content</a><h1>Page heading</h1>'
        '<main id="main"><p>Text</p></main></body></html>')
_skip_signals = {f['signal'] for f in audit_html(SKIP, lang='en')['findings']}
assert not {'no_bypass', 'skip_broken', 'ctrl_name', 'aria_hidden_focusable'} & _skip_signals, _skip_signals
print('3. ctrl_name: sr-only da nombre; aria-hidden/display:none/visibility:hidden no; menú oculto no acusa ✓')

# ── 4. aria_hidden_focusable: [inert] no es enfocable ───────────────────────
assert 'aria_hidden_focusable' in signals('<div aria-hidden="true"><button>x</button></div>')
for _inert in ('<div inert aria-hidden="true"><button>x</button></div>',
               '<button inert aria-hidden="true">x</button>',
               '<div aria-hidden="true"><a href="/x" inert>l</a><input inert></div>',
               '<div inert><span aria-hidden="true" tabindex="0">z</span></div>'):
    assert 'aria_hidden_focusable' not in signals(_inert), _inert
# cerrado el inert, el siguiente aria-hidden con foco vuelve a acusar
assert 'aria_hidden_focusable' in signals(
    '<div inert><button aria-hidden="true">x</button></div>'
    '<div aria-hidden="true"><button>y</button></div>')
# el menú hamburguesa oculto por CLASE no es enfocable — también con la hoja en
# varias líneas; y una clase que no oculta no exime (negativo del recorte del selector)
HAMBURGER = '<div class="menu" aria-hidden="true"><button>x</button></div>'
assert 'aria_hidden_focusable' not in signals(
    HAMBURGER, '<style>\n\t.menu {\n\t\tdisplay: none;\n\t}\n</style>')
assert 'aria_hidden_focusable' in signals(
    HAMBURGER, '<style>\n\t.menu {\n\t\tcolor: red;\n\t}\n</style>')
print('4. aria_hidden_focusable: inert (propio o de un ancestro) exime; sin inert acusa ✓')

# ── 5. idiomas: tablas del registro IANA y BCP-47 completo ──────────────────
# conteos del registro (File-Date 2026-11-18): pineados para que una tabla
# dañada no pase en silencio
assert (len(_LANG_CODES), len(_EXTLANG_PREFIX), len(_SCRIPTS), len(_REGIONS),
        len(_VARIANTS), len(_GRANDFATHERED)) == (8275, 258, 224, 301, 141, 26)
assert {'ast', 'fil', 'gd', 'in', 'iw', 'ji', 'jw', 'mo', 'sh'} <= _LANG_CODES
assert not {'xx', 'zzz', 'esp', 'eng', 'english', 'qaa'} & _LANG_CODES
assert {'hans', 'hant', 'latn', 'cyrl'} <= _SCRIPTS and 'sg' not in _SCRIPTS
assert {'jp', 'pt', 'sk', 'si', 'sg', 'es', 'gb', '419'} <= _REGIONS
assert not {'zz', 'uk', 'aa', 'qm', 'xz'} & _REGIONS
assert _EXTLANG_PREFIX['cmn'] == _EXTLANG_PREFIX['yue'] == 'zh' and _EXTLANG_PREFIX['aao'] == 'ar'
assert {'1996', '1901', 'fonipa'} <= _VARIANTS and 'de' not in _VARIANTS
assert {'i-klingon', 'zh-min-nan', 'en-gb-oed'} <= _GRANDFATHERED

VALID = ('zh-Hans', 'zh-Hant-TW', 'fil', 'ast', 'ast-ES', 'en-SG', 'sr-Latn-RS', 'de-CH-1996', 'es-ES',
         'ZH-HANS', 'pt-BR', 'es-419', 'zh-cmn', 'zh-yue-Hant-HK', 'ar-aao', 'ja-JP', 'pt-PT', 'sk-SK',
         'lb', 'zh-min-nan', 'en-GB-oed', 'sgn-BE-FR',
         'gd', 'eo', 'yi', 'ji', 'jw', 'mo', 'sh', 'gv', 'oc', 'aa', 'io', 'kl', 'lg', 'kv', 'in')
# el idioma base no se puede determinar: subtag principal sin registrar o
# «grandfathered» con i- (i-klingon, i-lux…), que no lleva subtag de idioma
PRIMARY = ('xx', 'xx-YY', 'english', 'zzz', 'esp', 'xyz', 'español', 'en_US', 'qaa', 'eng', 'em-US', '#1',
           'i-klingon', 'i-lux', 'I-DEFAULT')
# subtag secundario sin registrar EN SU SITIO (extlang, escritura, región)
SECONDARY = ('en-ZZ', 'ast-ZZ', 'en-UK', 'zh-Latx', 'en-cmn', 'en-Qaaa', 'es-1234ab')
# lo que NO impide determinar el idioma no se acusa (de46e4 y bf051a lo
# exigen): subetiquetas sobrantes detrás de las válidas, repetidas, extensiones
# y uso privado
TOLERATED = ('en-US-GB', 'de-1996-x1', 'en-GB-x-foo', 'en-Latn-Cyrl', 'en-GB-abc',
             'de-DE-1901-1901', 'en-a-bbb-a-ccc', 'tlh-a-b-foo', 'en-u-ca-u-bb', 'en-US-GB-u-ca-gregory')


def page_lang(tag):
    """Hallazgos de idioma de una página con <html lang=tag>."""
    _r = audit_html(f'<html lang="{tag}"><head><title>t</title></head><body><h1>Page heading</h1>'
                    '<main><p>Text</p></main></body></html>', lang='en')
    return [h for h in _r['findings'] if h['criterion'].startswith('3.1.')]


def part_lang(tag):
    """Hallazgos de idioma de un <blockquote lang=tag> con texto, en página en inglés."""
    _r = audit_html(f'<html lang="en"><head><title>t</title></head><body><h1>Page heading</h1>'
                    f'<main><blockquote lang="{tag}">quote</blockquote></main></body></html>', lang='en')
    return [h for h in _r['findings'] if h['criterion'].startswith('3.1.')]


for _tag in VALID + TOLERATED:
    assert _lang_bad_subtag(_tag) is None, _tag
    assert not page_lang(_tag), (_tag, page_lang(_tag))
    assert not part_lang(_tag), (_tag, part_lang(_tag))
for _tag in PRIMARY + SECONDARY:
    assert _lang_bad_subtag(_tag) is not None, _tag
    assert len(part_lang(_tag)) == 1 and part_lang(_tag)[0]['signal'] == 'element_lang_invalid', _tag
    assert part_lang(_tag)[0]['criterion'].startswith('3.1.2'), _tag
for _tag in PRIMARY:
    _h = page_lang(_tag)
    assert len(_h) == 1 and _h[0]['signal'] == 'lang_invalid' and _h[0]['severity'] == 'medium', (_tag, _h)
    assert 'BCP-47' in _h[0]['issue'], _h
for _tag in SECONDARY:
    _sub = _tag.split('-')[1].lower()
    for _lang, _piece, _close in (('en', 'is invalid', '”'), ('es', 'no es válida', '»')):
        _r = audit_html(f'<html lang="{_tag}"><head><title>t</title></head><body><h1>Page heading</h1>'
                        '<main><p>Text</p></main></body></html>', lang=_lang)
        _h = next(h for h in _r['findings'] if h['criterion'].startswith('3.1.1'))
        assert _h['signal'] == 'lang_region_invalid' and _h['severity'] == 'low', (_tag, _h)
        assert _piece in _h['issue'] and _sub + _close in _h['issue'] and _h['remediation'], _h
# el idioma base manda en 3.1.1 aunque el resto falle
assert page_lang('xx-ZZ')[0]['signal'] == 'lang_invalid'
# un lang VACÍO no declara idioma (de46e4 lo da por no aplicable); SOLO
# ESPACIOS sí es inválido como lengua de parte. En <html>, los dos son
# lang_missing: b5c3f8 espera failed y su señal mapeada es esa
assert part_lang('') == []
for _blank in (' ', '  ', ' \t '):
    _h = part_lang(_blank)
    assert len(_h) == 1 and _h[0]['signal'] == 'element_lang_invalid', (_blank, _h)
    assert _h[0]['examples'] == [f'blockquote lang="{_blank}"'], _h
    assert [h['signal'] for h in page_lang(_blank)] == ['lang_missing'], repr(_blank)
assert [h['signal'] for h in page_lang('')] == ['lang_missing']
print('5. idiomas: tablas IANA; primario, escritura, región, variante y extlang validados; '
      'sobrantes y repetidas toleradas; vacío vs solo espacios ✓')

# ── 6. label_in_name: el texto oculto por recorte da nombre, pero no es etiqueta visible
CLIP = ('position:absolute;width:1px;height:1px;overflow:hidden;'
        'clip:rect(0 0 0 0);white-space:nowrap')
LINK = ('<a aria-label="Download specification" href="#">Download <span{}>gizmo</span>'
        ' specification</a>')
MULTILINE = ('<style>\n\t.sr-only {\n\t\tclip-path: inset(50%);\n\t\theight: 1px;\n\t\t'
             'overflow: hidden;\n\t\tposition: absolute;\n\t\twidth: 1px;\n\t}\n</style>')
# la hoja lleva saltos de línea y sangría, como cualquier CSS real
assert 'label_in_name' not in signals(LINK.format(' class="sr-only"'), MULTILINE)
assert 'label_in_name' not in signals(LINK.format(f' style="{CLIP}"'))
assert 'ctrl_name' not in signals(LINK.format(' class="sr-only"'), MULTILINE)
# NEGATIVO: la palabra extra, si se ve, sí rompe la etiqueta en el nombre
for _span in ('', ' aria-hidden="true"', ' style="opacity:0.5"'):
    assert 'label_in_name' in signals(LINK.format(_span)), repr(_span)
_f = finding(LINK.format(''), 'label_in_name')
assert _f['severity'] == 'medium' and _f['criterion'].startswith('2.5.3'), _f
print('6. label_in_name: el texto recortado (.sr-only en hoja multilínea o clip en línea) no es visible ✓')

# ── 7. empty_heading: role=none/presentation NO apaga un encabezado que lleva aria-*
NONE_EMPTY = '<h1 aria-label="" role="none"><span aria-hidden="true">News</span></h1>'
_f = finding(NONE_EMPTY, 'empty_heading')
assert _f and _f['severity'] == 'low' and _f['criterion'].startswith('1.3.1'), _f
assert 'heading_role_removed' not in signals(NONE_EMPTY)
# NEGATIVO: sin ningún aria-*, el rol presentacional sigue apagando el encabezado
assert 'empty_heading' not in signals('<h2 role="presentation">Decorative</h2>')
assert 'empty_heading' not in signals('<h2 role="none"><span aria-hidden="true">Decorative</span></h2>')
assert 'empty_heading' not in signals('<h2 role="presentation" aria-hidden="true"></h2>')
# y con nombre, es un encabezado normal
assert 'empty_heading' not in signals('<h1 role="none" aria-label="Section">Text</h1>')
assert finding('<h1 role="none" aria-label="">Section title</h1>', 'empty_heading') is None
print('7. empty_heading: role=none con aria-* sigue siendo encabezado (vacío si no tiene nombre) ✓')

print('OK test_r0_static — fieldset_missing, required_no_indication, text_spacing_important, '
      'ctrl_name, aria_hidden_focusable, idiomas, label_in_name y empty_heading '
      '(positivo y negativo por señal)')
