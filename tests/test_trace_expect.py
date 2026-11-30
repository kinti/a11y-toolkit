#!/usr/bin/env python3
"""Expectativa por paso en trace (WCAG 4.1.3): una acción del guion puede
declarar `expect_announcement`, la región viva que DEBE anunciar tras ella.
Fixtures propios: un editor con botón «Publicar» y cuatro formas de confirmar."""
import contextlib
import io
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from a11y_toolkit import a11ytrace as T  # noqa: E402

# 1. el juicio, como función pura: nunca un falso PASÓ
def _j(before, after, anns, ok=True):
    return T._judge_expectation('#confirmation', before, after, anns, ok)


assert _j('rendered', 'rendered', [{'target': '#confirmation'}])['status'] == 'passed'
assert _j('rendered', 'rendered', [{'target': '#bg'}, {'target': '#bg2'}])['status'] == 'failed'
assert _j('rendered', 'rendered', [])['status'] == 'failed'
assert _j('hidden', 'rendered', [{'target': '#confirmation'}])['status'] == 'inconclusive'
assert _j('missing', 'rendered', [{'target': '#confirmation'}])['status'] == 'inconclusive'
assert _j('rendered', 'missing', [])['status'] == 'failed'
assert _j('rendered', 'rendered', [{'target': '#confirmation'}], ok=False)['status'] == 'inconclusive'
assert _j('rendered', 'rendered', None)['status'] == 'inconclusive'
assert _j('unknown', 'rendered', [{'target': '#confirmation'}])['status'] == 'inconclusive'
desviado = _j('rendered', 'rendered', [{'target': '#bg', 'text': 'fondo'}])
assert desviado['reason'] == 'not_announced' and desviado['announced'] == ['#bg']
print('1. juicio: 9 casos ✓')

# 2. el guion sobre una página falsa: la expectativa se juzga en SU paso
class _Pagina:
    url = 'https://edit.example/'
    first = None

    def __init__(self, estados, anuncios):
        self.estados, self.anuncios = list(estados), list(anuncios)
        self.first = self

    def locator(self, sel):
        return self

    def click(self, timeout=None):
        pass

    def evaluate(self, expr, arg=None):
        if expr is T._EXPECT_STATE_JS:
            return self.estados.pop(0)
        return self.anuncios.pop(0) if expr == T._DRAIN else 'botón "Publicar"'

    def wait_for_timeout(self, ms):
        pass


GUION = [{'kind': 'click', 'selector': '#publish', 'expect_announcement': '#confirmation'}]
pasos, _ = T._run_script(_Pagina(['rendered', 'rendered'], [[{'target': '#confirmation'}]]), GUION)
assert pasos[0]['expectation']['status'] == 'passed'
pasos, _ = T._run_script(_Pagina(['rendered', 'rendered'], [[{'target': '#bg'}]]), GUION)
assert pasos[0]['expectation']['status'] == 'failed'
pasos, _ = T._run_script(_Pagina(['hidden', 'rendered'], [[{'target': '#confirmation'}]]), GUION)
assert pasos[0]['expectation']['status'] == 'inconclusive'
# sin expectativa declarada el paso no lleva la clave: las trazas de hoy no cambian
pasos, _ = T._run_script(_Pagina([], [[]]), [{'kind': 'click', 'selector': '#publish'}])
assert 'expectation' not in pasos[0]
print('2. guion sobre página falsa: pasada, fallida, sin concluir y sin expectativa ✓')


# 3. la comparación bloquea la regresión medida y pide revisión si no concluye
def _traza(estado):
    return {'steps': [{'step': 1, 'action': 'click:#publish', 'action_succeeded': True,
                       'focus': 'botón "Publicar"', 'announcements': [],
                       'expectation': {'selector': '#confirmation', 'status': estado,
                                       'reason': 'announced', 'announced': []}}]}


v = T.trace_diff(_traza('passed'), _traza('passed'))
assert v['ok'] and v['expectations']['regressions'] == [] and 'error' not in v
v = T.trace_diff(_traza('passed'), _traza('failed'))
assert v['ok'] is False and 'error' not in v, v          # bloquea (código 2): es una medida
v = T.trace_diff(_traza('passed'), _traza('inconclusive'))
assert v['ok'] is False and 'error' in v                 # revisión (código 1): no se concluyó
v = T.trace_diff(_traza('failed'), _traza('passed'))
assert v['ok'] is True                                   # el candidato arregla lo de la referencia
v = T.trace_diff({'steps': [{'focus': 'a', 'announcements': []}]},
                 {'steps': [{'focus': 'a', 'announcements': []}]})
assert v['ok'] and 'expectations' not in v
print('3. trace diff: bloquea la fallida, revisa la inconclusa, informa la referencia ✓')

try:
    import playwright.sync_api  # noqa: F401
except ImportError:
    playwright = None
else:
    playwright = True

if playwright is None:
    print('sin Playwright: se omite la prueba con Chromium')
else:
    # 4. las cuatro variantes, con Chromium de verdad
    PAGINA = ('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Editor</title></head><body>'
              '<h1>Editor</h1><label for="t">Título</label><input id="t">'
              '<button id="publish">Publicar</button><p>El botón guarda y publica el artículo.</p>'
              '{conf}<div id="bg" role="status" aria-live="polite"></div>'
              '<div id="bg2" role="status" aria-live="polite"></div>'
              '<script>const c=document.getElementById("confirmation");'
              'document.getElementById("publish").addEventListener("click",()=>{{'
              'document.getElementById("bg").textContent="Sincronizando borrador…";{fondo}{accion}}});'
              '</script></body></html>')
    CASOS = [
        ('correcta', '<div id="confirmation" role="status" aria-live="polite"></div>', '',
         'c.textContent="Publicado";', 'passed'),
        ('desviada', '<div id="confirmation"></div>',
         'document.getElementById("bg2").textContent="Borrador sincronizado";',
         'c.textContent="Publicado";', 'failed'),
        ('mostrada-y-rellenada', '<div id="confirmation" role="status" aria-live="polite" style="display:none"></div>',
         '', 'c.style.display="block";c.textContent="Publicado";', 'inconclusive'),
        ('cambia-el-texto', '<div id="confirmation" role="status" aria-live="polite">Pendiente de publicar</div>',
         '', 'c.textContent="La publicación se ha guardado correctamente";', 'passed'),
    ]
    fx = tempfile.mkdtemp(prefix='a11y-expect-')
    guion = os.path.join(fx, 'g.json')
    with open(guion, 'w', encoding='utf-8') as f:
        json.dump(GUION, f)
    trazas = {}
    for nombre, conf, fondo, accion, esperado in CASOS:
        p = os.path.join(fx, nombre + '.html')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(PAGINA.format(conf=conf, fondo=fondo, accion=accion))
        salida = os.path.join(fx, nombre + '.json')
        with contextlib.redirect_stdout(io.StringIO()):
            codigo = T.main(['trace', 'file://' + p, '--script', guion, '-o', salida, '--lang', 'en'])
        t = json.load(open(salida, encoding='utf-8'))
        assert not t.get('error'), t.get('error')
        assert t['steps'][0]['expectation']['status'] == esperado, (nombre, t['steps'][0]['expectation'])
        trazas[nombre] = salida
        # el comando solo: fallida → 2 (bloquea), sin concluir → 1 (revisión), pasada → 0
        assert codigo == {'passed': 0, 'failed': 2, 'inconclusive': 1}[esperado], (nombre, codigo)
    with contextlib.redirect_stdout(io.StringIO()) as eco:
        codigo = T.main(['diff', trazas['correcta'], trazas['desviada']])
    veredicto = json.loads(eco.getvalue())
    assert codigo == 2 and veredicto['ok'] is False, (codigo, veredicto.get('summary'))
    assert veredicto['expectations']['regressions'][0]['step'] == 1
    with contextlib.redirect_stdout(io.StringIO()) as eco:
        codigo = T.main(['diff', trazas['correcta'], trazas['cambia-el-texto']])
    assert codigo == 0, eco.getvalue()[:200]
    print('4. Chromium: correcta pasa, desviada bloquea (2), mostrada-y-rellenada pide revisión (1), '
          'cambia-el-texto pasa; diff bloquea la desviada ✓')

print('OK test_trace_expect')
