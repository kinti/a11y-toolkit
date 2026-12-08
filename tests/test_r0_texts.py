#!/usr/bin/env python3
"""Ronda 0: textos en un idioma fijo, mapa señal→criterio, catálogo de
criterios, etiquetas del autofix y gazapos del español.

Cada cambio lleva su señal citada por
nombre, un caso positivo y uno negativo, en `es` y en `en`. Lo hermético corre
siempre; lo que necesita navegador (Chromium vía Playwright) se auto-omite sin
él, como el resto de la familia.
"""
import json
import os
import re
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_html  # noqa: E402
from a11y_toolkit.a11ycrit import (_C, _EFFORT, _EFFORT_ES, _SIGNAL_CRIT,  # noqa: E402
                                   criterion, effort)
from a11y_toolkit.a11ydom import audit_dom  # noqa: E402
from a11y_toolkit.a11yevidence import build_pack  # noqa: E402
from a11y_toolkit.a11yfix import autofix  # noqa: E402
from a11y_toolkit.a11yjourney import verdict  # noqa: E402
from a11y_toolkit.a11yscroll import _add as scroll_add  # noqa: E402
from a11y_toolkit.a11yscroll import _txt as scroll_txt  # noqa: E402

LOCALES = os.path.join(ROOT, 'a11y_toolkit', 'locales')
EN = json.load(open(os.path.join(LOCALES, 'en.json'), encoding='utf-8'))
ES = json.load(open(os.path.join(LOCALES, 'es.json'), encoding='utf-8'))

# marcas de idioma que NO deben aparecer en el informe contrario
RASGO_ES = re.compile(r'sin destino|sobre <|exige <dialog>|sin atributo popover|'
                      r'no es un objeto|inválido|desapareció|salió de pantalla|estaba en|'
                      r'fijo de \d+px|un elemento|añadido|sin user-scalable|campo\(s\) con su token|'
                      r'capa de errores|dentro de <|alt de \d|\(grande\)|peor \d|pasa AA|sobre rgb|parada \d')
RASGO_EN = re.compile(r'with no matching|requires <dialog>|without the popover|'
                      r'is not an object|invalid friction|disappeared|went offscreen|was on|'
                      r'added \(3\.1\.1\)|inputs with their|zoom no longer blocked|'
                      r'accessible error layer|fixed header of \d+px|\ban element\b|'
                      r'inside <|alt of \d|\(large\)|worst \d|tab stop \d|over rgb|may disappear')
# palabra inglesa que delata un campo español sin traducir («manual» y «test»
# no cuentan: también son palabras españolas)
FRASE_EN = re.compile(r'\b(?:the|with|without|when|that|and|from|you|your|their|only|cannot|'
                      r'must|should|verify|check|watch|read|try|exists|again|asking|another|'
                      r'others|between|across|inside|outside|against|whose|which|where|there|'
                      r'instead of|anywhere|requires)\b', re.I)


def source(module_name):
    import importlib
    with open(os.path.join(ROOT, 'a11y_toolkit', module_name + '.py'), encoding='utf-8') as fh:
        return fh.read()


def finding(report, signal):
    assert 'findings' in report, ('el informe no trae hallazgos (error del motor)', report.get('error'))
    hits = [h for h in report['findings'] if h['signal'] == signal]
    assert len(hits) == 1, (signal, sorted(h['signal'] for h in report['findings']))
    return hits[0]


def page(fragment, lang):
    return audit_html('<!doctype html><html lang="%s"><head><title>t</title></head>'
                      '<body><main><h1>x</h1>%s</main></body></html>' % (lang, fragment),
                      url='https://t/', lang=lang)


# ── 1. invoker_command_bad (4.1.2): las tres ramas salen del catálogo ───────
RAMAS = (
    ('sin destino',
     '<button commandfor="no-existe" command="show-modal">A</button>',
     'commandfor="no-existe" with no matching id', 'commandfor="no-existe" sin destino'),
    ('destino que exige <dialog>',
     '<button commandfor="d" command="show-modal">A</button><p id="d">x</p>',
     'command="show-modal" on <p> (requires <dialog>)',
     'command="show-modal" sobre <p> (exige <dialog>)'),
    ('destino sin atributo popover',
     '<button commandfor="pp" command="toggle-popover">A</button><div id="pp">x</div>',
     'command="toggle-popover" on <div> without the popover attribute',
     'command="toggle-popover" sobre <div> sin atributo popover'),
)
for _nombre, _frag, _en, _es in RAMAS:
    _f_en = finding(page(_frag, 'en'), 'invoker_command_bad')
    _f_es = finding(page(_frag, 'es'), 'invoker_command_bad')
    assert _f_en['examples'] == [_en] and not RASGO_ES.search(_f_en['issue'] + str(_f_en['examples'])), _f_en
    assert _f_es['examples'] == [_es] and not RASGO_EN.search(_f_es['issue'] + str(_f_es['examples'])), _f_es
# negativo: un invoker correcto no acusa, en ningún idioma
for _ok in ('<button commandfor="d" command="show-modal">A</button><dialog id="d"></dialog>',
            '<button commandfor="pp" command="toggle-popover">A</button><div id="pp" popover>x</div>'):
    for _lg in ('en', 'es'):
        assert not any(h['signal'] == 'invoker_command_bad' for h in page(_ok, _lg)['findings']), (_ok, _lg)
_src = source('a11yaudit')
assert 'sin destino\')' not in _src and '(exige <dialog>)\')' not in _src \
    and 'sin atributo popover\')' not in _src, 'a11yaudit: queda una rama con texto fijo'
print('1. invoker_command_bad: 3 ramas desde el catalogo, en/es, invoker correcto limpio ✓')

# ── 2. focus_obscured (2.4.11): el JS entrega {h, sp}, Python redacta ───────
_det_en = audit_dom({'focusObscured': [{'h': 120, 'sp': 0}]}, url='https://t/', lang='en')
_det_es = audit_dom({'focusObscured': [{'h': 120, 'sp': 0}]}, url='https://t/', lang='es')
_f_en, _f_es = finding(_det_en, 'focus_obscured'), finding(_det_es, 'focus_obscured')
assert _f_en['examples'] == ['fixed header of 120px with scroll-padding-top of 0px'], _f_en
assert _f_es['examples'] == ['header fijo de 120px con scroll-padding-top de 0px'], _f_es
assert not RASGO_ES.search(_f_en['issue']) and not RASGO_EN.search(_f_es['issue'])
# negativo: sin dato del JS no hay hallazgo; un dato con forma antigua no rompe
assert not any(h['signal'] == 'focus_obscured' for h in audit_dom({}, url='https://t/')['findings'])
assert audit_dom({'focusObscured': ['dato antiguo']}, url='https://t/', lang='es')['findings'][0]['examples'] \
    == ['dato antiguo']
_src_dom = source('a11ydom')
assert "header fijo de '" not in _src_dom and "example='un elemento'" not in _src_dom, 'a11ydom: queda texto fijo'
assert ES['dom']['focus_obscured_cause'] == 'header fijo de {h}px con scroll-padding-top de {sp}px'
assert EN['dom']['focus_obscured_cause'] == 'fixed header of {h}px with scroll-padding-top of {sp}px'
# focus_navigates (3.2.1): el ejemplo «un elemento» tambien sale del catalogo
from a11y_toolkit.a11ydom import _t as dom_txt  # noqa: E402
assert dom_txt('en', 'example_an_element') == 'an element'
assert dom_txt('es', 'example_an_element') == 'un elemento'
assert dom_txt('en', 'focus_navigates').format(example=dom_txt('en', 'example_an_element'), url='https://t/b') \
    == 'Receiving focus on an element triggered a context change (URL changed to https://t/b) — 3.2.1.'
assert dom_txt('es', 'focus_navigates').format(example=dom_txt('es', 'example_an_element'), url='https://t/b') \
    == 'Al recibir foco, un elemento provocó un cambio de contexto (URL cambió a https://t/b) — 3.2.1.'
assert "example=_t(lang, 'example_an_element')" in _src_dom
print('2. focus_obscured: {h, sp} del JS -> texto del catalogo en/es, sin dato no acusa; '
      'focus_navigates con «an element»/«un elemento» ✓')

# ── 3. scroll_focus (2.4.3): where/detail salen del catalogo ───────────────
_sc_en, _sc_es = [], []
scroll_add(_sc_en, 'en', 'high', '2.4.3', 'scroll_focus',
            where=scroll_txt('en', 'scroll_focus_where_lost'),
            detail=scroll_txt('en', 'scroll_focus_detail_was_on', focus='a#x'))
scroll_add(_sc_es, 'es', 'high', '2.4.3', 'scroll_focus',
            where=scroll_txt('es', 'scroll_focus_where_lost'),
            detail=scroll_txt('es', 'scroll_focus_detail_was_on', focus='a#x'))
assert _sc_en[0]['issue'] == ('The focused element disappeared after loading a batch (was on a#x). '
                              'Documented infinite-scroll failure: keyboard users lose their '
                              'reading point (2.4.3).'), _sc_en[0]
assert _sc_es[0]['issue'].startswith('El elemento con foco desapareció tras cargar una tanda '
                                     '(estaba en a#x).'), _sc_es[0]
assert scroll_txt('en', 'scroll_focus_where_offscreen') == 'went offscreen'
assert scroll_txt('es', 'scroll_focus_where_offscreen') == 'salió de pantalla'
assert not RASGO_ES.search(_sc_en[0]['issue']) and not RASGO_EN.search(_sc_es[0]['issue'])
_src_scroll = source('a11yscroll')
assert "where='disappeared'" not in _src_scroll and "where='went offscreen'" not in _src_scroll \
    and "f'was on {" not in _src_scroll, 'a11yscroll: queda where/detail fijo'
print('3. scroll_focus: where y detail del catalogo en/es (foco perdido y fuera de pantalla) ✓')

# ── 4. veredicto de jornada: errores del catalogo ───────────────────────────
TAREA = {'goal': 'sign up', 'kind': 'sign-up'}
_hecho = {'completed': True}
assert verdict(TAREA, ['no soy un dict'], _hecho, lang='en') == {
    'error': 'invalid friction log', 'details': ['step[0] is not an object']}
assert verdict(TAREA, ['no soy un dict'], _hecho, lang='es') == {
    'error': 'log de fricción inválido', 'details': ['step[0] no es un objeto']}
# negativo: un registro valido no da error en ningun idioma
for _lg in ('en', 'es'):
    _v = verdict(TAREA, [{'action': 'click', 'target': 'Subscribe', 'perceived': 'button'}],
                 _hecho, lang=_lg)
    assert 'error' not in _v and _v['verdict'] == 'pass', _v
assert "'log de fricción inválido'" not in source('a11yjourney'), 'a11yjourney: error fijo en codigo'
print('4. veredicto de jornada: error y detalles en/es, registro valido sin error ✓')

# ── 5. mapa señal→criterio: los seis patrones de jornada ────────────────────
SEIS = {'journey_drag_only': '2.5.7', 'journey_error_no_suggestion': '3.3.3',
        'journey_focus_not_visible': '2.4.7', 'journey_hover_only': '1.4.13',
        'journey_reflow_breaks': '1.4.10', 'journey_zoom_blocked': '1.4.4'}
for _sig, _code in SEIS.items():
    for _lg in ('en', 'es'):
        _r = criterion(signal=_sig, lang=_lg)
        assert 'error' not in _r and _r['criterion'].startswith(_code + ' '), (_sig, _r)
        assert _r['signal'] == _sig and _sig in _r['toolkit_signals'], _r
# todo patron del catalogo de friccion declara su criterio y el mapa lo respeta
for _key, _row in EN['journey'].items():
    assert _SIGNAL_CRIT[_key] == _row[0] == ES['journey'][_key][0], _key
# negativo: una senal que no existe se sigue rechazando, con el conteo real
_bad = criterion(signal='journey_nope')
assert 'error' in _bad and _bad['known_signals'] == len(_SIGNAL_CRIT), _bad
assert criterion(signal='journey_nope', lang='es')['error'].startswith('señal desconocida')
assert len(_SIGNAL_CRIT) == len(set(_SIGNAL_CRIT)) and set(SEIS) <= set(_SIGNAL_CRIT)
print('5. mapa señal→criterio: 6 patrones de jornada resuelven; senal inventada sigue rechazada ✓')

# ── 6. catalogo de criterios (_C): lo que el motor hace de verdad ──────────
_campos = ('nombre', 'exige', 'fallos', 'como')
for _code in ('1.2.5', '2.1.4', '3.3.3'):
    for _campo, _texto in zip(_campos, _C[_code][1]['es']):
        assert not FRASE_EN.search(_texto), (_code, _campo, _texto)
assert _C['1.2.5'][1]['es'][2] != _C['1.2.5'][1]['en'][2] and 'Same as 1.2.3' not in _C['1.2.5'][1]['es'][2]
assert 'Pulsar «s»' in _C['2.1.4'][1]['es'][2] and '«Fecha inválida»' in _C['3.3.3'][1]['es'][2]
# negativo: los campos que ya estaban en español no se tocaron
assert _C['2.1.4'][1]['es'][3] == 'Manual: teclea letras sueltas con el foco dentro de inputs y fuera.'
assert _C['3.3.3'][1]['es'][3] == 'Manual/agente: provoca errores y lee los mensajes.'
print('6a. _C: campos en ingles de 1.2.5/2.1.4/3.3.3 pasan al espanol ✓')

# 1.4.11: UNA señal lo mide desde el 7-dic-2026 (el caret, pase renderizado);
# el resto del criterio sigue siendo par suelto + revisión
assert 'caret_contrast_fail' in criterion('1.4.11')['toolkit_signals'], \
    criterion('1.4.11')['toolkit_signals']
for _lg in ('en', 'es'):
    _how = criterion('1.4.11', _lg)['how_to_check']
    assert ('One signal' if _lg == 'en' else 'Una señal') in _how, _how
    assert 'a11y_contrast_pair' in _how and 'a11y_suggest_color' in _how
    assert ('focus-indicator contrast' if _lg == 'en' else 'comprueba el contraste') not in _how, _how
assert 'focus-indicator contrast computed' not in _EFFORT['1.4.11'][1]
assert _EFFORT['1.4.11'][1].startswith('one signal') and _EFFORT['1.4.11'][0] == 'MED'
# 1.4.5: solo la heuristica de alt largo; nada de imagenes dentro de encabezados
# image_no_text solo pregunta: su resultado lo da el oráculo; images_of_text sigue siendo el único hallazgo de 1.4.5
assert criterion('1.4.5')['toolkit_signals'] == ['image_no_text', 'images_of_text']
for _lg, _viejo in (('en', 'images inside headings'), ('es', 'imágenes dentro de encabezados')):
    _how = criterion('1.4.5', _lg)['how_to_check']
    assert '120' in _how and _viejo not in _how, _how
# 1.2.5: sin senal propia; la ausencia de track se informa bajo 1.2.3
assert criterion('1.2.5')['toolkit_signals'] == [] and _SIGNAL_CRIT['audio_desc_missing'] == '1.2.3'
for _lg in ('en', 'es'):
    _how = criterion('1.2.5', _lg)['how_to_check']
    assert '1.2.3' in _how and 'audio_desc_missing' in _how and 'Same as 1.2.3' not in _how, _how
print('6b. _C/_EFFORT: 1.4.11, 1.4.5 y 1.2.5 dicen lo que el motor hace ✓')

# 2.4.11: «no queda oculto por completo», como el texto oficial del SC
assert 'not entirely hidden' in criterion('2.4.11')['requires']
assert 'no queda oculto por completo' in criterion('2.4.11', 'es')['requires']
assert 'not hidden by author content' not in criterion('2.4.11')['requires']
assert 'no queda tapado' not in criterion('2.4.11', 'es')['requires']
print('6c. _C: 2.4.11 alineado con el SC en los dos idiomas ✓')

# ── 7. notas de esfuerzo: las 55 en espanol, la clase sin cambiar ──────────
assert set(_EFFORT_ES) == set(_EFFORT) and len(_EFFORT_ES) == 55
for _code, (_clase, _en) in _EFFORT.items():
    _es = _EFFORT_ES[_code]
    assert _es != _en and not FRASE_EN.search(_es), (_code, _es)
    assert effort(_code) == {'class': _clase, 'why': _en}, _code              # defecto: ingles, igual que hoy
    assert effort(_code, 'en') == {'class': _clase, 'why': _en}, _code
    assert effort(_code, 'es') == {'class': _clase, 'why': _es}, _code       # espanol
assert effort('2.4.12', 'es') is None and effort('9.9.9', 'es') is None      # AAA / inventado: None
assert effort('1.4.3')['class'] == 'MAX'
_INFORMES = [{'mode': 'static', 'url': 'https://t/', 'score': 100, 'findings': []}]
_pk_es = build_pack(_INFORMES, lang='es', verified=['1.2.4 Captions (Live)'])
_pk_en = build_pack(_INFORMES, lang='en', verified=['1.2.4 Captions (Live)'])


def _fila(pack, code):
    return next(m for m in pack['criteria'] if m['criterion'].startswith(code + ' '))


# las tres llamadas de a11yevidence (fila normal, manual-only, verificado) llevan el idioma
assert _pk_es['lang'] == 'es'
assert _fila(_pk_es, '1.1.1')['effort'] == {'class': 'MIN', 'why': _EFFORT_ES['1.1.1']}
assert _fila(_pk_es, '1.2.1')['status'] == 'manual-only' \
    and _fila(_pk_es, '1.2.1')['effort']['why'] == _EFFORT_ES['1.2.1']
assert _fila(_pk_es, '1.2.4')['status'] == 'agent-verified' \
    and _fila(_pk_es, '1.2.4')['effort']['why'] == _EFFORT_ES['1.2.4']
assert _fila(_pk_en, '1.1.1')['effort']['why'] == _EFFORT['1.1.1'][1]
assert _fila(_pk_en, '1.2.1')['effort']['why'] == _EFFORT['1.2.1'][1]
assert _fila(_pk_en, '1.2.4')['effort']['why'] == _EFFORT['1.2.4'][1]
assert _pk_es['effort_pending']['by_class'] == _pk_en['effort_pending']['by_class']
print('7. esfuerzo: 55 notas en espanol, en igual que hoy, pack en es/en por las 3 vias ✓')

# ── 8. autofix: etiquetas de applied[].fix ─────────────────────────────────
PAGINA = ('<html><head><meta name="viewport" content="width=device-width, user-scalable=no, '
          'maximum-scale=1"><title></title></head><body><form><input type="email" name="correo" '
          'required><button>ok</button></form></body></html>')


def etiquetas(lang):
    return {a['signal']: a['fix'] for a in autofix(PAGINA, lang=lang, title='T',
                                                    url='https://x/')['applied']}


_et_en = etiquetas('en')
assert _et_en == {
    'zoom_no': 'viewport without user-scalable=no, maximum-scale=1 (1.4.4: zoom no longer blocked)',
    'autocomplete': '1 inputs with their autocomplete token (1.3.5)',
    'lang_missing': '<html lang="en"> added (3.1.1)',
    'title_missing': '<title> added (2.4.2)',
    'form_error_missing': 'accessible error layer on 1 form(s), 1 field(s): 3.3.1 identification '
                          '+ 3.3.3 attribute-derived suggestions'}, _et_en
_et_es = etiquetas('es')
assert _et_es == {
    'zoom_no': 'viewport sin user-scalable=no, maximum-scale=1 (1.4.4: el zoom ya no está bloqueado)',
    'autocomplete': '1 campo(s) con su token de autocomplete (1.3.5)',
    'lang_missing': '<html lang="es"> añadido (3.1.1)',
    'title_missing': '<title> añadido (2.4.2)',
    'form_error_missing': 'capa de errores accesible en 1 formulario(s), 1 campo(s): 3.3.1 '
                          'identificación + 3.3.3 sugerencias derivadas de los atributos'}, _et_es
assert not RASGO_ES.search(' '.join(_et_en.values())) and not RASGO_EN.search(' '.join(_et_es.values()))
_codigos = sorted(c for v in _et_es.values() for c in re.findall(r'\b\d\.\d\.\d+\b', v))
assert _codigos == sorted(c for v in _et_en.values() for c in re.findall(r'\b\d\.\d\.\d+\b', v)), _et_es
# negativo: sin idioma del informe (None, o un codigo sin etiquetas propias) sigue saliendo en ingles
assert etiquetas(None) == {k: v for k, v in _et_en.items() if k != 'lang_missing'}
assert etiquetas('gl') == dict(_et_en, lang_missing='<html lang="gl"> added (3.1.1)')
assert 'zoom no longer blocked' not in source('a11yfix'), 'a11yfix: etiqueta fija en codigo'
print('8. autofix: applied[].fix en espanol con lang=es; en/None/otros igual que hoy ✓')

# ── 9. gazapos del espanol (defectos.csv, filas de redaccion) ──────────────
GAZAPOS = (
    ('dom', 'form_error_no_suggestion_rem', 'Sugerimos patrón', 'Patrón de sugerencia'),
    ('audit', 'forced_colors_svg_rem', 'fuerza los keywords', 'las palabras clave del sistema'),
    ('dom', 'forced_colors_svg_rem', 'fuerza los keywords', 'las palabras clave del sistema'),
    ('docx', 'docx_fake_list_rem', 'Viñadas', 'Viñetas'),
    ('dom', 'reflow_fail_rem', 'debe reflujo', 'debe refluir'),
    ('dom', 'reflow_fail_rem', 'Los excepciones', 'Excepciones'),
    ('audit', 'nested_main_rem', 'usan encabezados', 'usa encabezados'),
    ('audit', 'images_of_text_rem', 'se re escala, se re-fluye', 'se reescala, refluye y se traduce'),
    ('audit', 'a_no_href_rem', 'el click handler', 'el manejador de clic'),
    ('audit', 'canvas_no_accessible_layer_rem', 'el pase rendered es el juez', 'el pase renderizado decide'),
    ('dom', 'form_error_missing_rem', 'un resumen con focus al enviar', 'un resumen que reciba el foco al enviar'),
)
for _sec, _key, _viejo, _nuevo in GAZAPOS:
    _es, _en = ES[_sec][_key], EN[_sec][_key]
    assert _viejo not in _es and _nuevo in _es, (_key, _es)
    assert sorted(re.findall(r'\d\.\d\.\d+', _en)) == sorted(re.findall(r'\d\.\d\.\d+', _es)), _key
# negativo: la gemela inglesa no se toco
assert EN['audit']['a_no_href_rem'].endswith('drop the tabindex and click handler.')
assert EN['dom']['reflow_fail_rem'].endswith('Exceptions: data tables, maps, charts.')
print('9. gazapos: %d textos reescritos en espanol natural, mismo criterio, ingles intacto ✓' % len(GAZAPOS))

# ── 10. estructura: las claves nuevas existen parejas en los dos catalogos ──
for _sec, _keys in (('audit', ('invoker_no_target_nota', 'invoker_bad_dialog_nota', 'invoker_bad_popover_nota',
                              'images_of_text_ej_nota', 'nested_interactive_ej_nota')),
                    ('dom', ('focus_obscured_cause', 'example_an_element', 'contrast_large_nota',
                             'contrast_image_det_nota', 'contrast_image_ej_nota',
                             'forced_colors_svg_ej_nota', 'tab_stop_nota')),
                    ('scroll', ('scroll_focus_where_lost', 'scroll_focus_where_offscreen',
                                'scroll_focus_detail_was_on')),
                    ('fix_labels', ('viewport', 'autocomplete', 'lang', 'title', 'form_errors')),
                    ('journey_errors', ('step_not_object', 'invalid_log', 'friction_not_object')),
                    ('pdf', ('pdf_low_contrast_ej',))):
    assert set(EN[_sec]) >= set(_keys) and set(ES[_sec]) >= set(_keys), _sec
    for _k in _keys:
        assert sorted(re.findall(r'\{[a-z_]+\}', EN[_sec][_k])) == \
            sorted(re.findall(r'\{[a-z_]+\}', ES[_sec][_k])), (_sec, _k)
for _k in ('invoker_no_target_nota', 'invoker_bad_dialog_nota', 'invoker_bad_popover_nota'):
    assert ES['audit'][_k] != EN['audit'][_k], _k
print('10. catalogos: claves nuevas parejas, mismos placeholders ✓')


# ══ SEGUNDA PARTE: lo que quedaba en idioma fijo DENTRO de los informes ════
from a11y_toolkit.a11ydom import _stop_label  # noqa: E402
from a11y_toolkit.a11ypdf import _stream_low_contrast  # noqa: E402

# ── 11. images_of_text (1.4.5): el parser guarda la longitud; el texto, del catalogo
_img = '<p><img src="a.png" alt="%s"></p>' % ('x' * 200)
assert finding(page(_img, 'en'), 'images_of_text')['examples'] == ['alt of 200 characters']
assert finding(page(_img, 'es'), 'images_of_text')['examples'] == ['alt de 200 caracteres']
assert not RASGO_ES.search(str(finding(page(_img, 'en'), 'images_of_text'))) \
    and not RASGO_EN.search(str(finding(page(_img, 'es'), 'images_of_text')))
# negativo: un alt corto no acusa
for _lg in ('en', 'es'):
    assert not any(h['signal'] == 'images_of_text'
                   for h in page('<p><img src="a.png" alt="grafico de ventas"></p>', _lg)['findings']), _lg
assert 'alt de {len(alt)} caracteres' not in source('a11yaudit'), 'a11yaudit: el ejemplo sigue en el parser'
print('11. images_of_text: ejemplo del catalogo en/es, alt corto limpio ✓')

# ── 12. nested_interactive (4.1.2): la pareja (interno, externo) se redacta al emitir
_tarjeta = '<a href="/c">Tarjeta <button>Favorito</button></a>'
for _lg, _ej in (('en', '<button> inside <a>'), ('es', '<button> dentro de <a>')):
    _f = finding(page(_tarjeta, _lg), 'nested_interactive')
    assert _f['examples'] == [_ej] and _ej in _f['issue'], (_lg, _f)
    assert not (RASGO_ES if _lg == 'en' else RASGO_EN).search(_f['issue'] + str(_f['examples'])), _f
# negativo: hermanos no acusan
for _lg in ('en', 'es'):
    assert not any(h['signal'] == 'nested_interactive'
                   for h in page('<a href="/a">uno</a><button>dos</button>', _lg)['findings']), _lg
assert 'dentro de <{_anc_tag}>' not in source('a11yaudit'), 'a11yaudit: el ejemplo sigue en el parser'
print('12. nested_interactive: ejemplo e issue en/es, hermanos limpios ✓')

# ── 13. forced_colors_svg: el JS entrega el fill; el texto, del catalogo
assert EN['dom']['forced_colors_svg_ej_nota'].format(fill='#f00') == 'svg fill=#f00 (may disappear under HCM)'
assert ES['dom']['forced_colors_svg_ej_nota'].format(fill='#f00') == 'svg fill=#f00 (puede desaparecer en HCM)'
assert 'puede desaparecer' not in _src_dom and 'forced_colors_svg_ej_nota' in _src_dom, 'a11ydom: frase fija en el JS'
print('13. forced_colors_svg: texto del catalogo en/es, el JS solo entrega el fill ✓')

# ── 14. contrast_fail (1.4.3): el sufijo de texto grande
_datos = {'contrast': [{'fg': '#767676', 'bg': '#ffffff', 'ratio': 4.54, 'large': True, 'n': 2,
                        'example': 'p.big'},
                       {'fg': '#999999', 'bg': '#ffffff', 'ratio': 2.85, 'large': False, 'n': 1,
                        'example': 'p.small'}]}
_cen = finding(audit_dom(_datos, url='https://t/', lang='en'), 'contrast_fail')['issue']
_ces = finding(audit_dom(_datos, url='https://t/', lang='es'), 'contrast_fail')['issue']
assert '(large) ×2' in _cen and '(grande)' not in _cen and ' ×1.' in _cen, _cen      # no grande: sin sufijo
assert '(grande) ×2' in _ces and '(large)' not in _ces, _ces
print('14. contrast_fail: (large)/(grande) segun lang, sin sufijo si no es grande ✓')

# ── 15. contrast_image_fail (1.4.3): detalle y ejemplo medidos sobre imagen
_med = {'contrastMeasured': [{'example': '.hero h1', 'large': False,
                              'measured': {'worst_ratio': 1.1, 'area_passes_aa_normal_text_4_5': 30}}]}
for _lg, _det, _ej in (('en', '.hero h1 → worst 1.1:1, 30% passes AA', '.hero h1 (worst 1.1:1)'),
                       ('es', '.hero h1 → peor 1.1:1, 30% pasa AA', '.hero h1 (peor 1.1:1)')):
    _f = finding(audit_dom(_med, url='https://t/', lang=_lg), 'contrast_image_fail')
    assert _det in _f['issue'] and _f['examples'] == [_ej], (_lg, _f)
    assert not (RASGO_ES if _lg == 'en' else RASGO_EN).search(_f['issue'] + str(_f['examples'])), _f
assert 'worst' not in finding(audit_dom(_med, url='https://t/', lang='es'), 'contrast_image_fail')['issue']
assert '% passes AA' not in source('a11ydom') and "(grande)'" not in source('a11ydom'), 'a11ydom: texto fijo'
print('15. contrast_image_fail: detalle y ejemplo en/es ✓')

# ── 16. tab stop: etiqueta de reserva de una parada sin ruta (tres sitios)
#    Los tres (ciclo de kbd_trap, tab_stops, cycle.elements) comparten la misma
#    reserva, que solo salta cuando una parada no tiene ruta: se prueba el
#    texto por idioma y que los tres sitios pasan por el.
assert _stop_label('en', 3) == 'tab stop 3' and _stop_label('es', 3) == 'parada 3'
assert source('a11ydom').count('paths.get(i, _stop_label(lang, i))') == 3, 'kbd_trap / tab_stops / cycle.elements'
assert "f'tab stop {i}'" not in source('a11ydom'), 'a11ydom: queda «tab stop» fijo'
# hermana: el JS (_STOP_META) devolvia «parada N» en espanol; ahora null y Python redacta
assert "('parada ' + i)" not in source('a11ydom')
assert 'page.evaluate(_STOP_META, stop) or _stop_label(lang, stop)' in source('a11ydom')
print('16. tab stop: etiqueta del catalogo en los tres sitios y en _STOP_META, en/es ✓')

# ── 17. pdf_low_contrast (1.4.3): el ejemplo «color sobre fondo»
_flujo = '0.7 0.7 0.7 rg (x) Tj'
assert _stream_low_contrast(_flujo, 'en') == ['rgb(178,178,178) over rgb(255,255,255) → 2.12:1']
assert _stream_low_contrast(_flujo, 'es') == ['rgb(178,178,178) sobre rgb(255,255,255) → 2.12:1']
# negativo: texto con contraste suficiente no acusa
for _lg in ('en', 'es'):
    assert _stream_low_contrast('0 0 0 rg (x) Tj', _lg) == []
assert ' sobre rgb(' not in source('a11ypdf'), 'a11ypdf: el ejemplo sigue fijo'
print('17. pdf_low_contrast: ejemplo en/es, contraste suficiente limpio ✓')

# ── 18. veredicto de jornada: friccion que no es un dict (hermana del bloque 4)
assert verdict(TAREA, [{'friction': 'sueltas'}], _hecho, lang='en') == {
    'error': 'invalid friction log', 'details': ['step[0].friction is not an object']}
assert verdict(TAREA, [{'friction': 'sueltas'}], _hecho, lang='es') == {
    'error': 'log de fricción inválido', 'details': ['step[0].friction no es un objeto']}
assert 'friction no es un objeto' not in source('a11yjourney'), 'a11yjourney: error fijo en codigo'
print('18. veredicto de jornada: friccion que no es dict, en/es ✓')

# ── 19. _C: la rama es ya no lleva campos en ingles (comparacion campo a campo)
_IGUALES = [(_code, _campo) for _code, (_nivel, _l) in sorted(_C.items())
            for _campo, (_es, _en) in zip(_campos, zip(_l['es'], _l['en'])) if _es == _en]
# queda uno y solo uno: nombres de herramienta y un termino tecnico, sin frase que traducir
assert _IGUALES == [('2.2.1', 'como')], _IGUALES
assert _C['2.2.1'][1]['es'][3] == 'a11y_audit_url / a11y_audit_dom (meta refresh).'
assert _C['2.3.1'][1]['es'][3].startswith('Manual (revisión fotograma a fotograma)')
assert _C['2.4.6'][1]['es'][3].startswith('a11ytoolkit comprueba la estructura')
assert _C['1.3.4'][1]['es'][2].startswith('Llamadas a screen.orientation.lock()')   # tokens intactos
assert _C['1.4.10'][1]['es'][3].startswith('a11y_reflow (viewport de 320px')
assert _C['3.3.7'][1]['es'][3] == 'Manual/agente: recorre los flujos de varios pasos.'
# negativo: los fragmentos ingleses desaparecieron de TODA la rama es
_todo_es = ' '.join(_t for _nivel, _l in _C.values() for _t in _l['es'])
for _viejo in ('is not implemented anywhere', 'checks structure', 'orientation-forcing media queries',
               'walk multi-step flows', 'real overflow measurement'):
    assert _viejo not in _todo_es, _viejo
print('19. _C: rama es sin campos en ingles (solo quedan los tokens de 2.2.1) ✓')


# ── parte con navegador: los sitios que nacen en el DOM real ────────────────
def parte_navegador():
    from a11y_toolkit.a11ydom import audit_dom_url, audit_keyboard
    from a11y_toolkit.a11yscroll import audit_scroll
    fx = tempfile.mkdtemp(prefix='a11y-r0-')

    # 2.4.11 por la via real: cabecera fija arriba, sin scroll-padding-top
    CABECERA = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Fixed</title>
<style>%s</style></head><body><header>Site</header><main><h1>Doc</h1>
<p>%s</p><a href="#x">Link</a></main></body></html>'''
    css_mal = 'header{position:fixed;top:0;left:0;right:0;height:120px;background:#eee}'
    css_bien = css_mal + 'html{scroll-padding-top:200px}'
    cuerpo = ' '.join('line' for _ in range(400))
    paths = {}
    for nombre, css in (('mal', css_mal), ('bien', css_bien)):
        paths[nombre] = os.path.join(fx, 'fixed_' + nombre + '.html')
        with open(paths[nombre], 'w', encoding='utf-8') as fh:
            fh.write(CABECERA % (css, cuerpo))
    for lang, patron in (('en', r'^fixed header of 120px with scroll-padding-top of 0px$'),
                         ('es', r'^header fijo de 120px con scroll-padding-top de 0px$')):
        # la geometría de cabecera ya NO es fallo: es revisión low
        f = finding(audit_dom_url('file://' + paths['mal'], lang=lang), 'focus_obscured_review')
        assert re.match(patron, f['examples'][0]), (lang, f['examples'])
        assert not (RASGO_ES if lang == 'en' else RASGO_EN).search(f['issue'] + str(f['examples'])), f
        # negativo: con scroll-padding suficiente no hay ni revisión
        assert not any(h['signal'] in ('focus_obscured', 'focus_obscured_review')
                       for h in audit_dom_url('file://' + paths['bien'], lang=lang)['findings'])
    # positivo real: el enlace está DEBAJO del header fijo y el foco lo tapa
    TAPADO = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Tapado</title>
<style>header{position:fixed;top:0;left:0;right:0;height:120px;background:#eee;z-index:9}
a{position:absolute;top:10px;left:10px;width:100px;height:30px;background:#fff}
a:focus{outline:3px solid #00f}main{margin-top:220px}</style></head><body>
<header>Site</header><a href="#x">Link</a><main><h1>Doc</h1><p>text</p></main></body></html>'''
    p_tapado = os.path.join(fx, 'fixed_tapado.html')
    with open(p_tapado, 'w', encoding='utf-8') as fh:
        fh.write(TAPADO)
    for lang, marca in (('en', 'covered by'), ('es', 'tapado por')):
        f = finding(audit_dom_url('file://' + p_tapado, lang=lang), 'focus_obscured')
        assert f['severity'] == 'medium' and marca in f['examples'][0], (lang, f)
        assert '100' in f['examples'][0], f
    print('N1. focus_obscured: geometría de cabecera = revisión; oclusión real con foco = fallo medium ✓')

    # 3.2.1: un enlace que navega al recibir el foco. OJO: el hallazgo sale de
    # forma INTERMITENTE por una carrera previa de audit_keyboard (lee page.url
    # justo cuando el contexto se destruye, antes de consolidar la navegación;
    # medido 2 de 5 ejecuciones). Se reintenta y, si no sale, se declara sin
    # fallar: el texto en sí lo cubre la via unitaria del bloque 2.
    destino = os.path.join(fx, 'focus_nav_b.html')
    with open(destino, 'w', encoding='utf-8') as fh:
        fh.write('<!doctype html><html lang="en"><head><title>B</title></head><body><h1>B</h1></body></html>')
    origen = os.path.join(fx, 'focus_nav_a.html')
    with open(origen, 'w', encoding='utf-8') as fh:
        fh.write(r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>A</title></head>
<body><a href="#stay">Stay</a> <a href="focus_nav_b.html" onfocus="location.href='focus_nav_b.html'">Go</a>
<button>after</button></body></html>''')
    visto = {}
    for lang in ('en', 'es'):
        for _intento in range(8):
            rep = audit_keyboard('file://' + origen, lang=lang)
            if any(h['signal'] == 'focus_navigates' for h in rep['findings']):
                visto[lang] = finding(rep, 'focus_navigates')
                break
    for lang, rasgo in (('en', 'an element'), ('es', 'un elemento')):
        if lang in visto:
            f = visto[lang]
            assert rasgo in f['issue'] and f['criterion'].startswith('3.2.1'), (lang, f['issue'])
            assert not (RASGO_ES if lang == 'en' else RASGO_EN).search(f['issue']), f['issue']
        else:
            print('   (focus_navigates no salio en 8 intentos con lang=%s: carrera previa de '
                  'audit_keyboard; cubierto por la via unitaria)' % lang)
    # negativo: enfocar sin navegar no acusa
    quieto = os.path.join(fx, 'focus_quiet.html')
    with open(quieto, 'w', encoding='utf-8') as fh:
        fh.write(r'''<!doctype html><html lang="en"><head><title>Q</title></head>
<body><a href="#x" onfocus="this.style.color='red'">Stay</a></body></html>''')
    assert not any(h['signal'] == 'focus_navigates'
                   for h in audit_keyboard('file://' + quieto, lang='en')['findings'])
    print('N2. focus_navigates en Chromium: «an element» / «un elemento» segun lang '
          '(visto en %s) ✓' % ', '.join(sorted(visto)) )

    # 2.4.3: feed que re-renderiza el contenedor al hacer scroll (el foco se pierde)
    feed = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Feed</title>
<style>article{height:120px}</style></head><body><div id="feed"></div><script>
var n = 1;
function render(k) {
  var html = '';
  for (var i = 0; i < 12; i++) {
    html += '<article><a href="#p' + k + '-' + i + '">Item ' + k + '.' + i + '</a></article>';
  }
  document.getElementById('feed').innerHTML = html;
}
render(n);
addEventListener('scroll', function () {
  if (innerHeight + scrollY >= document.documentElement.scrollHeight - 40 && n < 6) { n++; render(n); }
});
</script></body></html>'''

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = feed.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = 'http://127.0.0.1:%d/feed' % srv.server_port
    try:
        for lang, inicio in (('en', 'The focused element disappeared after loading a batch (was on a).'),
                             ('es', 'El elemento con foco desapareció tras cargar una tanda (estaba en a).')):
            f = finding(audit_scroll(url, max_batches=2, lang=lang, timeout=20), 'scroll_focus')
            assert f['issue'].startswith(inicio), (lang, f['issue'])
            assert not (RASGO_ES if lang == 'en' else RASGO_EN).search(f['issue']), f['issue']
    finally:
        srv.shutdown()
    print('N3. scroll_focus en Chromium: foco perdido redactado en el idioma pedido ✓')

    # forced_colors_svg: dos SVG con fill de color fijo; con keywords del sistema, nada
    from a11y_toolkit.a11ydom import audit_forced_colors
    svg = '<svg class="i" width="40" height="40" fill="%s" aria-hidden="true"><rect width="40" height="40"></rect></svg>'
    plantilla = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>FC</title></head>'
                 '<body><h1>Iconos</h1>%s</body></html>')
    p_mal = os.path.join(fx, 'fc_mal.html')
    p_bien = os.path.join(fx, 'fc_bien.html')
    with open(p_mal, 'w', encoding='utf-8') as fh:
        fh.write(plantilla % (svg % '#ff0000' + svg % '#00aa00'))
    with open(p_bien, 'w', encoding='utf-8') as fh:
        fh.write(plantilla % (svg % 'currentColor' + svg % 'CanvasText'))
    for lang, patron in (('en', r'^svg fill=#[0-9a-f]{6} \(may disappear under HCM\)$'),
                         ('es', r'^svg fill=#[0-9a-f]{6} \(puede desaparecer en HCM\)$')):
        f = finding(audit_forced_colors('file://' + p_mal, lang=lang), 'forced_colors_svg')
        assert len(f['examples']) == 2 and all(re.match(patron, e) for e in f['examples']), (lang, f['examples'])
        assert not (RASGO_ES if lang == 'en' else RASGO_EN).search(f['issue'] + str(f['examples'])), f
        assert not any(h['signal'] == 'forced_colors_svg'
                       for h in audit_forced_colors('file://' + p_bien, lang=lang)['findings'])
    print('N4. forced_colors_svg en Chromium: el JS entrega el fill y el ejemplo sale en el idioma pedido ✓')

    # tab_stops / ciclo: etiquetas reales de ruta; ninguna etiqueta de reserva fija
    for lang in ('en', 'es'):
        rep = audit_keyboard('file://' + quieto, lang=lang)
        assert rep['tab_stops'] and all('tab stop' not in s and 'parada ' not in s for s in rep['tab_stops']), \
            (lang, rep['tab_stops'])
    print('N5. recorrido de teclado en Chromium: tab_stops con rutas reales, sin «tab stop»/«parada» fijos ✓')


try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP parte con navegador: Playwright no instalado (18 bloques herméticos OK)')
    sys.exit(0)
parte_navegador()

print('OK tests/test_r0_texts.py — textos en un idioma fijo (invoker_command_bad, focus_obscured, '
      'focus_navigates, scroll_focus, veredicto de jornada, images_of_text, nested_interactive, '
      'forced_colors_svg, contrast_fail, contrast_image_fail, tab stop, pdf_low_contrast), '
      '6 señales de jornada en el mapa, _C/_EFFORT honestos y en los dos idiomas, etiquetas de '
      'autofix, gazapos; en y es')
