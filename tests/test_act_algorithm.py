#!/usr/bin/env python3
"""Trascripción del algoritmo con que el W3C clasifica una implementación ACT
(act-tools: getConsistency y mapsAllRequirements). El informe público dice
«17 completas de 37» con este algoritmo: estos tests atan cada rama con casos
propios, para que un cambio en la trascripción no pase inadvertido.
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    'act_report', os.path.join(ROOT, 'scripts', 'act_report.py'))
act_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(act_report)

nivel = act_report._nivel_w3c
A, P = ['WCAG2:criterio-a'], ['WCAG2:criterio-a']       # declarado / principal
NADA = []


def caso(esperado, *resultados, approved=True):
    return {'expected': esperado, 'outcomes': list(resultados), 'approved': approved}


LIMPIO = [caso('failed', 'failed'), caso('passed', 'passed'),
          caso('inapplicable', 'inapplicable')]

# 1. todo bien y todo declarado: completa
assert nivel(LIMPIO, A, P, NADA) == 'complete'
# 2. un caso conforme acusado: falso positivo, incoherente
assert nivel(LIMPIO + [caso('passed', 'failed')], A, P, NADA) == 'inconsistent'
# 3. un caso no aplicable acusado: también falso positivo
assert nivel(LIMPIO + [caso('inapplicable', 'failed')], A, P, NADA) == 'inconsistent'
# 4. un fallo no detectado: no es completa (parcial mientras haya otros aciertos)
assert nivel(LIMPIO + [caso('failed', 'passed')], A, P, NADA) == 'partial'
assert nivel(LIMPIO + [caso('failed', 'inapplicable')], A, P, NADA) == 'partial'
# 5. un caso sin correr (vacío o «untested») nunca da completa
assert nivel(LIMPIO + [caso('passed')], A, P, NADA) == 'partial'
assert nivel(LIMPIO + [caso('passed', 'untested')], A, P, NADA) == 'partial'
# 6. passed e inapplicable cruzados no cuentan como error
assert nivel([caso('failed', 'failed'), caso('passed', 'inapplicable'),
              caso('inapplicable', 'passed')], A, P, NADA) == 'complete'
print('1. completa, incoherente y parcial por casos ✓')

# 7. criterios declarados: falta un principal → no es completa
assert nivel(LIMPIO, [], P, NADA) == 'partial'
assert nivel(LIMPIO, ['WCAG2:otro'], P, NADA) == 'partial'      # declara fuera de la regla
assert nivel(LIMPIO, P + ['WCAG2:secundario'], P, ['WCAG2:secundario']) == 'complete'
assert nivel(LIMPIO, P + ['WCAG2:ajeno'], P, ['WCAG2:secundario']) == 'partial'
assert nivel(LIMPIO, ['tecno:ARIA6'], P, NADA) == 'partial'     # no normativo, pero falta el principal
assert nivel(LIMPIO, ['tecno:ARIA6'], NADA, NADA) == 'complete'  # regla sin criterios WCAG
print('2. criterios declarados (mapsAllRequirements) ✓')

# 8. si hay casos aprobados, mandan y se ignoran los propuestos
mixto = [caso('failed', 'failed', approved=True), caso('passed', 'passed', approved=True),
         caso('passed', 'failed', approved=False)]              # falso positivo solo en propuesto
assert nivel(mixto, A, P, NADA) == 'complete'
todo_propuesto = [caso('failed', 'failed', approved=False),
                  caso('passed', 'failed', approved=False)]
assert nivel(todo_propuesto, A, P, NADA) == 'inconsistent'
print('3. los casos aprobados mandan ✓')

# 9. «no se puede decir»: sin aciertos, con inaplicables bien tratados → parcial
cant = [caso('failed', 'cantTell'), caso('inapplicable', 'inapplicable')]
assert nivel(cant, A, P, NADA) == 'partial'
# un no aplicable acusado es un falso positivo, aunque no haya aciertos
assert nivel(cant + [caso('inapplicable', 'failed')], A, P, NADA) == 'inconsistent'
assert nivel([], A, P, NADA) == 'untested'
print('4. «no se puede decir» y sin probar ✓')

# 10. lectura de los requisitos de una regla del formato del clon
scid = {'1.1.1': 'WCAG2:no-text', '4.1.2': 'WCAG2:name-role'}
requisitos = {'wcag20:1.1.1': {'failed': 'not satisfied'},
              'wcag20:4.1.2': {'failed': 'further testing needed'},
              'wcag-technique:G94': {'failed': 'not satisfied'},
              'en-301-549:9.1.1.1': {'failed': 'not satisfied'},
              'wcag20:9.9.9': {'failed': 'not satisfied'}}
principales, secundarios = act_report._criterios_de_regla(requisitos, scid)
assert principales == ['WCAG2:no-text'], principales
assert secundarios == ['WCAG2:name-role'], secundarios
assert act_report._criterios_de_regla(None, scid) == ([], [])
print('5. requisitos principales y secundarios ✓')

# 11. el banco de pruebas sirve el clon con las rutas del W3C y sin red: un
# recurso de otro host se corta (un caso oficial incrusta w3.org), el local
# queda intacto y un ancla no se toca (no dispara petición al abrir la página)
import tempfile
import urllib.error
import urllib.request
html = ('<link rel="stylesheet" href="https://example.org/a.css">'
        '<img src="https://www.w3.org/x.png">'
        '<img src="/WAI/content-assets/wcag-act-rules/test-assets/a.png">'
        '<a href="https://www.w3.org/TR/">norma</a>'
        '<iframe src="https://www.w3.org/TR/WCAG22/"></iframe>'
        '<script src="https://cdn.example.net/j.js"></script>')
servido = act_report._RECURSO_EXTERNO.sub(r'\1/bloqueado/\2', html)
assert servido.count('"/bloqueado/"') == 4, servido
assert '/WAI/content-assets/wcag-act-rules/test-assets/a.png' in servido
assert '<a href="https://www.w3.org/TR/">norma</a>' in servido
with tempfile.TemporaryDirectory() as repo:
    caso = os.path.join(repo, 'content-assets', 'wcag-act-rules', 'testcases', 'c.html')
    os.makedirs(os.path.dirname(caso))
    with open(caso, 'w', encoding='utf-8') as f:
        f.write(html)
    servidor = act_report._ServidorClon(repo)
    try:
        with urllib.request.urlopen(servidor.url('testcases/c.html'), timeout=5) as r:
            cuerpo = r.read().decode('utf-8')
            assert r.status == 200 and cuerpo.count('"/bloqueado/"') == 4, cuerpo
        for ruta in ('/WAI/content-assets/wcag-act-rules/no-existe.png', '/otro/cosa',
                     '/WAI/content-assets/../../secretos'):
            try:
                urllib.request.urlopen(servidor.origen + ruta, timeout=5)
                raise AssertionError(f'{ruta} debía dar error')
            except urllib.error.HTTPError as e:
                assert e.code == 404, (ruta, e.code)
    finally:
        servidor.cerrar()
print('6. banco local: rutas del W3C, sin red ✓')

# A missing capture and a missed target remain misses, even on a content rule.
def check_failure_breakdown():
    cases, graph = [], [{'@type': 'Assertor'}]
    for index, (rid, mode, result) in enumerate([
            ('e086e5', 'automatic', 'failed'),
            ('qt1vmo', 'semiAuto', 'failed'),
            ('c4a8a4', 'automatic', 'cantTell'),
            ('0va7u6', 'automatic', 'inapplicable'),
            ('e086e5', 'automatic', 'passed'),
            ('qt1vmo', 'automatic', 'untested'),
            ('e086e5', 'automatic', None)]):
        url = f'https://example.org/{index}'
        cases.append(dict(ruleId=rid, url=url, expected='failed'))
        if result:
            graph.append(dict(source=url, assertions=[dict(
                mode='earl:' + mode, test=dict(identifier=rid),
                result=dict(outcome='earl:' + result))]))
    cases.append(dict(ruleId='qt1vmo', url='https://example.org/control', expected='passed'))
    assert act_report.failure_breakdown(graph, cases) == dict(
        automatic=1, assisted=1, awaiting=1, missed=4)


check_failure_breakdown()
print('OK test_act_algorithm')
