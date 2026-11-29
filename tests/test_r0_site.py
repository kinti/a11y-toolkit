#!/usr/bin/env python3
"""Ronda 0: criterios a nivel de sitio: 3.2.3, 3.2.6 y 2.4.5.

`evaluate_site` es una función pura: los parsers se construyen con el HTML de
cada página, como hace tests/test_audit.py. Cada cambio lleva su señal citada
por nombre, un caso positivo y uno negativo.

  nav_inconsistent   (3.2.3) solo entre páginas del MISMO mecanismo de
                     navegación (un sitio multilingüe tiene uno por idioma)
  help_inconsistent  (3.2.6) el ORDEN de los enlaces de ayuda compartidos,
                     no los conjuntos
  no_multiple_ways   (2.4.5) un enlace a la página de búsqueda también es una
                     vía; y ningún texto en un idioma fijo dentro del código
"""
import inspect
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import _Auditor, _nav_mechanisms, evaluate_site  # noqa: E402


def nav(*hrefs):
    return '<nav>' + ''.join(f'<a href="{h}">x</a>' for h in hrefs) + '</nav>'


def footer(*hrefs):
    return '<footer>' + ''.join(f'<a href="{h}">x</a>' for h in hrefs) + '</footer>'


def build(*pages):
    """Un parser por página: `cuerpo` (html lang="es") o `(lang, cuerpo)`."""
    out = []
    for page in pages:
        lang, body = ('es', page) if isinstance(page, str) else page
        p = _Auditor()
        p.feed(f'<html lang="{lang}"><head><title>t</title></head><body>{body}'
               f'<main><h1>Titulo</h1></main></body></html>')
        p.close()
        out.append(p)
    return out


def signals(parsers, lang='en'):
    return {f['signal'] for f in evaluate_site(parsers, lang=lang)}


def finding(parsers, signal, lang='en'):
    return [f for f in evaluate_site(parsers, lang=lang) if f['signal'] == signal]


MENU = ('/', '/servicios', '/proyectos', '/equipo')
HELP = ('/ayuda', '/contacto')

# --- 0. _nav_mechanisms: páginas agrupadas por mecanismo de navegación -------
# solapan 2 de 4 = 50 % del menor → mismo mecanismo
grupo = _nav_mechanisms(build(nav('/a', '/b', '/c', '/d'), nav('/a', '/b', '/e', '/f')))
assert [[p.nav_hrefs for p in g] for g in grupo] == [[['/a', '/b', '/c', '/d'], ['/a', '/b', '/e', '/f']]], grupo
# 2 de 5 = 40 % → por debajo del umbral: dos mecanismos de UNA página, no se devuelven
assert _nav_mechanisms(build(nav('/a', '/b', '/c', '/d', '/h'), nav('/a', '/b', '/e', '/f', '/g'))) == []
# transitiva: A~B (2 de 3) y B~C (2 de 4) agrupan a las tres aunque A y C no solapen
tres = _nav_mechanisms(build(nav('/a', '/b', '/c'), nav('/a', '/b', '/x', '/y'), nav('/x', '/y', '/z', '/w')))
assert len(tres) == 1 and len(tres[0]) == 3, [[p.nav_hrefs for p in g] for g in tres]
# una página sin <nav> no entra; un grupo de una sola página no se devuelve
assert _nav_mechanisms(build(nav('/a', '/b'), '<p>sin navegación</p>', '<p>tampoco</p>')) == []
assert _nav_mechanisms(build('<p>sin navegación</p>', '<p>ni esta</p>', '<p>ni esa</p>')) == []
print('_nav_mechanisms: agrupa al 50 % del menor, transitiva, sin <nav> no entra ✓')

# --- 1. muestra multilingüe: dos páginas en español y dos en inglés ----------
MENU_ES = ('/', '/servicios', '/proyectos', '/equipo', '/en')
MENU_EN = ('/en/', '/en/services', '/en/projects', '/en/team', '/')
MENU_ES_DRIFT = ('/', '/equipo', '/proyectos', '/servicios', '/en')
# la ayuda propia cambia de idioma; el centro de ayuda y el sistema de tickets
# no se traducen y van en OTRO orden en cada idioma
HELP_ES = ('/ayuda', '/help-center', '/contacto', '/support/tickets')
HELP_EN = ('/en/contact', '/support/tickets', '/help-center', '/en/help')


def pagina(lang, menu, helps):
    """(html lang, cuerpo): menú de navegación + pie con enlaces de ayuda."""
    return (lang, nav(*menu) + f'<p>Texto de la página. <a href="/{lang}/aviso">Aviso</a></p>'
            + footer(*helps))


multi = build(pagina('es', MENU_ES, HELP_ES), pagina('es', MENU_ES, HELP_ES),
              pagina('en', MENU_EN, HELP_EN), pagina('en', MENU_EN, HELP_EN))
sen = signals(multi)
assert 'nav_inconsistent' not in sen, sen      # antes: 4 pares falsos (cruzar «/» y «/en»)
assert 'help_inconsistent' not in sen, sen     # antes: ayudas distintas = 2 variantes; y ahora
#                                              # «/help-center» y «/support/tickets» van cruzados
assert multi[0].help_hrefs != multi[2].help_hrefs          # dos ayudas de verdad distintas
assert [h for h in multi[2].help_hrefs if h in multi[0].help_hrefs] == ['/support/tickets', '/help-center']
assert [h for h in multi[0].help_hrefs if h in multi[2].help_hrefs] == ['/help-center', '/support/tickets']
# control positivo: la deriva DENTRO de un idioma se sigue acusando
assert 'nav_inconsistent' in signals(build(
    pagina('es', MENU_ES, HELP_ES), pagina('es', MENU_ES_DRIFT, HELP_ES),
    pagina('en', MENU_EN, HELP_EN), pagina('en', MENU_EN, HELP_EN)))
assert 'help_inconsistent' in signals(build(
    pagina('es', MENU_ES, HELP_ES), pagina('es', MENU_ES, HELP_ES[::-1]),
    pagina('en', MENU_EN, HELP_EN), pagina('en', MENU_EN, HELP_EN)))
print('muestra multilingüe: ni nav_inconsistent ni help_inconsistent; la deriva interna sí acusa ✓')

# --- 2. nav_inconsistent (3.2.3): mismo mecanismo, dos enlaces intercambiados -
drift = build(nav(*MENU), nav(*MENU), nav('/', '/equipo', '/proyectos', '/servicios'))
hits = finding(drift, 'nav_inconsistent')
assert len(hits) == 1 and hits[0]['severity'] == 'medium', hits
assert hits[0]['criterion'].startswith('3.2.3'), hits[0]['criterion']
# negativo: enlace contextual insertado sin mover a los demás
insertado = build(nav(*MENU), nav(*MENU), nav('/', '/promo', '/servicios', '/proyectos', '/equipo'))
assert 'nav_inconsistent' not in signals(insertado), signals(insertado)
print('nav_inconsistent: dos enlaces intercambiados acusan; la inserción contextual no ✓')

# --- 3. help_inconsistent (3.2.6): el ORDEN de la ayuda compartida -----------
help_drift = build(nav(*MENU) + footer(*HELP), nav(*MENU) + footer(*HELP),
                   nav(*MENU) + footer(*HELP[::-1]))
hits = finding(help_drift, 'help_inconsistent')
assert len(hits) == 1 and hits[0]['severity'] == 'medium', hits      # antes: no salía
assert hits[0]['criterion'].startswith('3.2.6'), hits[0]['criterion']
# help_hrefs es una lista ORDENADA y sin repetidos
assert isinstance(help_drift[0].help_hrefs, list) and help_drift[0].help_hrefs == ['/ayuda', '/contacto']
assert help_drift[2].help_hrefs == ['/contacto', '/ayuda']
repetido = build(nav(*MENU) + footer('/ayuda', '/ayuda#top', '/contacto', '/contacto/'))
assert repetido[0].help_hrefs == ['/ayuda', '/contacto'], repetido[0].help_hrefs
# negativo: enlace de ayuda insertado sin mover los demás (antes acusaba por conjuntos)
calm = build(nav(*MENU) + footer(*HELP), nav(*MENU) + footer(*HELP),
             nav(*MENU) + footer('/ayuda', '/soporte', '/contacto'))
assert 'help_inconsistent' not in signals(calm), signals(calm)
# se conservan las tres páginas o más de la muestra
corta = build(nav(*MENU) + footer(*HELP), nav(*MENU) + footer(*HELP[::-1]))
assert 'help_inconsistent' not in signals(corta), signals(corta)
print('help_inconsistent: orden distinto acusa, lista ordenada sin repetidos, inserción no ✓')

# --- 4. no_multiple_ways (2.4.5): un enlace al buscador es una vía ------------
def con_enlace(link):
    return signals(build(*[nav(*MENU) + f'<a href="{link}">x</a>'] * 3))


sin_via = build(*[nav(*MENU)] * 3)
base = finding(sin_via, 'no_multiple_ways')
assert len(base) == 1 and base[0]['severity'] == 'low', base      # muestra pequeña → low
assert base[0]['criterion'].startswith('2.4.5'), base[0]['criterion']
for link in ('/buscar', '/Search?q=accesibilidad', '/búsqueda', '/busqueda#resultados',
             '/en/recherche/'):
    assert 'no_multiple_ways' not in con_enlace(link), link
# negativo: el límite de palabra — no es la página de búsqueda
for link in ('/buscadores', '/research', '/buscar-avanzado'):
    assert 'no_multiple_ways' in con_enlace(link), link
# se conserva lo afinado: índice o tabla de contenidos y sitemap cuentan como vía
for link in ('/indice', '/table-of-contents', '/mapa-del-sitio'):
    assert 'no_multiple_ways' not in con_enlace(link), link
# ... y la severidad sube a medium a partir de 4 páginas
assert finding(build(*[nav(*MENU)] * 5), 'no_multiple_ways')[0]['severity'] == 'medium'
print('no_multiple_ways: /buscar, /Search, /búsqueda y /recherche son vía; índice y sitemap siguen; low/medium ✓')

# --- 5. dos menús realmente distintos (solapan 2 de 6 = 33 %) ------------------
MENU_A = ('/', '/servicios', '/proyectos', '/equipo', '/precios', '/prensa')
MENU_B = ('/prensa', '/blog', '/noticias', '/eventos', '/tienda', '/')
MENU_B_DRIFT = ('/prensa', '/blog', '/tienda', '/eventos', '/noticias', '/')
distintos = build(nav(*MENU_A), nav(*MENU_A), nav(*MENU_B), nav(*MENU_B))
assert 'nav_inconsistent' not in signals(distintos), signals(distintos)   # antes: acusaba
assert len(_nav_mechanisms(distintos)) == 2
# control positivo: la deriva dentro del segundo menú sí se acusa
assert 'nav_inconsistent' in signals(build(nav(*MENU_A), nav(*MENU_A), nav(*MENU_B), nav(*MENU_B_DRIFT)))
print('dos menús distintos que comparten dos enlaces en otro orden: nada; la deriva interna sí ✓')

# --- 6. un solo idioma por salida: nada en un idioma fijo dentro del código ----
# las tres señales a la vez
todo = build(nav(*MENU) + footer(*HELP), nav(*MENU) + footer(*HELP),
             nav('/', '/equipo', '/proyectos', '/servicios') + footer(*HELP[::-1]))
RASGO_ES = re.compile(r'pares|páginas|orden distinto|variantes|evidencia parcial|muestra pequeña'
                      r'|sin buscador')
RASGO_EN = re.compile(r'\bpairs\b|\bpages\b|different|partial evidence|small sample'
                      r'|search and sitemap')
PH = re.compile(r'\{(\w+)\}')
for lang, propio, ajeno in (('en', RASGO_EN, RASGO_ES), ('es', RASGO_ES, RASGO_EN)):
    hallazgos = {f['signal']: f for f in evaluate_site(todo, lang=lang)}
    assert {'nav_inconsistent', 'help_inconsistent', 'no_multiple_ways'} <= set(hallazgos), sorted(hallazgos)
    for senal in ('nav_inconsistent', 'help_inconsistent', 'no_multiple_ways'):
        assert propio.search(hallazgos[senal]['issue']), \
            f'{lang} {senal}.issue sin su idioma: {hallazgos[senal]["issue"]}'
        for campo in ('issue', 'remediation'):
            texto = hallazgos[senal][campo]
            assert not ajeno.search(texto), f'{lang} {senal}.{campo} en otro idioma: {texto}'
        assert '{' not in hallazgos[senal]['issue'], hallazgos[senal]['issue']   # placeholders resueltos
    assert re.search(r'\d+ pares|\d+ pairs', hallazgos['nav_inconsistent']['issue'])
    assert re.search(r'\d+ pares|\d+ pairs', hallazgos['help_inconsistent']['issue'])
# el ejemplo con placeholders vive en AMBOS catálogos, con los mismos placeholders
_en = json.load(open(os.path.join(ROOT, 'a11y_toolkit', 'locales', 'en.json'), encoding='utf-8'))['audit']
_es = json.load(open(os.path.join(ROOT, 'a11y_toolkit', 'locales', 'es.json'), encoding='utf-8'))['audit']
for clave in ('nav_inconsistent_example_nota', 'help_inconsistent_example_nota',
              'no_multiple_ways_partial_nota'):
    assert clave in _en and clave in _es, clave
    assert set(PH.findall(_en[clave])) == set(PH.findall(_es[clave])), clave
assert set(PH.findall(_en['nav_inconsistent_example_nota'])) == {'pairs', 'pages'}
# y evaluate_site ya no reparte textos a mano por idioma
_codigo = inspect.getsource(evaluate_site) + inspect.getsource(_nav_mechanisms)
for fuga in ("lang == 'en'", 'pares de', 'variantes', 'evidencia parcial', 'partial evidence'):
    assert fuga not in _codigo, fuga
print('idiomas: en sin español y es sin inglés en los tres hallazgos; ejemplos en el catálogo ✓')

print('test_r0_site.py OK — 3.2.3 y 3.2.6 por mecanismo de navegación, ayuda por orden, '
      'enlace de búsqueda como vía, textos en el catálogo')

# Del enlace a la búsqueda solo cuenta una ruta
# RELATIVA A LA RAÍZ del propio sitio; un buscador externo no es vía de aquí.
def _tiene_buscador(enlaces):
    from a11y_toolkit.a11yaudit import _Auditor
    p = _Auditor()
    p.feed('<html><body><nav>' + ''.join(f'<a href="{h}">x</a>' for h in enlaces) + '</nav></body></html>')
    p.close()
    return p.has_search


assert _tiene_buscador(['/buscar', '/precios']), 'un enlace interno a /buscar es vía de búsqueda'
assert _tiene_buscador(['/es/buscar?q=a']), 'con ruta y consulta también'
assert not _tiene_buscador(['https://www.boe.es/buscar/act.php']), 'un buscador EXTERNO no es vía del sitio'
assert not _tiene_buscador(['//otro.es/buscar']), 'ni uno con protocolo relativo'
print('29-nov: enlace a la búsqueda solo interno ✓')
