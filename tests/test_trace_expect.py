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

# 1. el juicio, como función pura: nunca un falso PASÓ. El pareo es por
# IDENTIDAD de nodo (uid del recolector), no por la cadena del selector
def _j(before, after, anns, ok=True, uid='doc:1'):
    return T._judge_expectation('#confirmation', before, after, anns, ok, uid)


_EV = {'target': '#confirmation', '_uid': 'doc:1', '_region': 'doc:1'}
assert _j('rendered', 'rendered', [dict(_EV)])['status'] == 'passed'
# selector equivalente: mismo nodo, otro selector — MISMA identidad
assert _j('rendered', 'rendered', [dict(_EV)])['status'] == 'passed'
assert _j('rendered', 'rendered', [{'target': '#bg', '_uid': 'doc:9', '_region': 'doc:9'}])['status'] == 'failed'
assert _j('rendered', 'rendered', [])['status'] == 'failed'
assert _j('rendered', 'rendered', [{'target': '#confirmation', '_uid': 'doc:1', '_why': 'hidden'}])['status'] == 'failed'
assert _j('rendered', 'rendered', [{'target': '#confirmation', '_uid': 'doc:1', '_why': 'off'}])['reason'] == 'live_off'
# aria-busy al cierre: el AT puede entregarla luego → sin concluir
assert _j('rendered', 'rendered', [{'target': '#confirmation', '_uid': 'doc:1', '_why': 'busy'}])['status'] == 'inconclusive'
# el nodo existe y se ve, pero no es anunciador: no puede pasar
assert _j('rendered', 'rendered', [dict(_EV)], uid=None)['reason'] == 'not_announcing_node'
assert _j('hidden', 'rendered', [dict(_EV)])['status'] == 'inconclusive'
assert _j('missing', 'rendered', [dict(_EV)])['status'] == 'inconclusive'
assert _j('rendered', 'missing', [])['status'] == 'failed'
assert _j('rendered', 'rendered', [dict(_EV)], ok=False)['status'] == 'inconclusive'
assert _j('rendered', 'rendered', None)['status'] == 'inconclusive'
assert _j('unknown', 'rendered', [dict(_EV)])['status'] == 'inconclusive'
desviado = _j('rendered', 'rendered', [{'target': '#bg', '_uid': 'doc:9', '_region': 'doc:9', 'text': 'fondo'}])
assert desviado['reason'] == 'not_announced' and desviado['announced'] == ['#bg']
# los eventos NO elegibles no cuentan como anunciado disponible
_mixed = _j('rendered', 'rendered', [{'target': '#confirmation', '_uid': 'doc:1', '_why': 'hidden'}])
assert _mixed['announced'] == [], _mixed
print('1. juicio: 14 casos por identidad con elegibilidad ✓')

# 2. el guion sobre una página falsa: la expectativa se juzga en SU paso
class _Pagina:
    url = 'https://edit.example/'
    first = None

    def __init__(self, estados, anuncios):
        self.estados, self.anuncios = list(estados), list(anuncios)
        self.drenados = []
        self.first = self

    def locator(self, sel):
        return self

    def click(self, timeout=None):
        pass

    def evaluate(self, expr, arg=None):
        if expr is T._EXPECT_STATE_JS:
            return self.estados.pop(0)
        if expr is T._REGION_UID_JS:
            # el drain YA vació la lista: la identidad se mira sobre lo drenado
            return 'doc:1' if any(e.get('_uid') == 'doc:1' for e in self.drenados) else None
        if expr == T._DRAIN:
            self.drenados = self.anuncios.pop(0)
            return self.drenados
        return 'botón "Publicar"'

    def wait_for_timeout(self, ms):
        pass


GUION = [{'kind': 'click', 'selector': '#publish', 'expect_announcement': '#confirmation'}]
pasos, _ = T._run_script(_Pagina(['rendered', 'rendered'], [[{'target': '#confirmation', '_uid': 'doc:1', '_region': 'doc:1'}]]), GUION)
assert pasos[0]['expectation']['status'] == 'passed'
pasos, _ = T._run_script(_Pagina(['rendered', 'rendered'], [[{'target': '#bg', '_uid': 'doc:9', '_region': 'doc:9'}]]), GUION)
assert pasos[0]['expectation']['status'] == 'failed'
pasos, _ = T._run_script(_Pagina(['hidden', 'rendered'], [[{'target': '#confirmation', '_uid': 'doc:1', '_region': 'doc:1'}]]), GUION)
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
for selector in (None, '#other'):
    candidate = _traza('passed')
    if selector:
        candidate['steps'][0]['expectation']['selector'] = selector
    else:
        candidate['steps'][0].pop('expectation')
    mismatch = T.trace_diff(_traza('passed'), candidate)
    assert not mismatch['ok'] and mismatch['error']
for malformed in (None, {}, {'selector': '#confirmation', 'status': 'unknown'}):
    candidate = _traza('passed')
    candidate['steps'][0]['expectation'] = malformed
    assert 'error' in T.trace_diff(candidate, candidate)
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
        ('hidden-child', '<div id="confirmation" role="status">Ready</div>', '',
         'c.innerHTML="<span hidden>Saved</span>";', 'failed'),
        ('silent-child', '<div id="confirmation" role="status">Ready</div>', '',
         """c.insertAdjacentHTML('beforeend','<span aria-hidden="true">Saved</span>');""", 'failed'),
        ('lost-role', '<div id="confirmation" role="status">Ready</div>', '',
         'c.removeAttribute("role");c.textContent="Saved";', 'failed'),
        ('notify-empty', '<div id="confirmation" role="status">Ready</div>', '',
         'c.ariaNotify(" ");', 'failed'),
        ('notify-hidden', '<div id="confirmation" aria-hidden="true">Ready</div>', '',
         'c.ariaNotify("Saved");', 'failed'),
        ('notify-off', '<div id="confirmation" aria-live="off">Ready</div>', '',
         'c.ariaNotify("Saved");', 'failed'),
        ('notify-valid', '<div id="confirmation">Ready</div>', '',
         'c.ariaNotify("Saved");', 'passed'),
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
        if nombre in ('notify-empty', 'notify-hidden', 'notify-valid', 'hidden-child', 'lost-role', 'silent-child'):
            events = [e for e in t['steps'][0]['announcements'] if e['target'] == '#confirmation']
            assert events and all(e['eligible'] == (esperado == 'passed') for e in events), events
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

    # 5. revisión externa 12-dic: los cinco casos tal cual, con Chromium
    BASE5 = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title></head>'
             '<body><div id="status" {attrs}>Waiting</div>'
             '<button id="update" onclick="document.querySelector(\'#status\').textContent=\'Saved\'">Update</button></body></html>')
    for nombre, attrs, sel, estado in (
            ('visible', 'role="status"', '#status', 'passed'),
            ('hidden', 'role="status" aria-hidden="true"', '#status', 'failed'),
            ('busy', 'role="status" aria-busy="true"', '#status', 'inconclusive'),
            ('off', 'aria-live="off"', '#status', 'failed'),
            ('selector-equivalente', 'role="status"', '[role="status"]', 'passed')):
        pag5 = os.path.join(fx, 're-' + nombre + '.html')
        with open(pag5, 'w', encoding='utf-8') as f:
            f.write(BASE5.format(attrs=attrs))
        t5 = T.trace('file://' + pag5, browser='chromium',
                     script=[{'kind': 'click', 'selector': '#update', 'expect_announcement': sel}])
        e5 = t5['steps'][0]['expectation']
        assert e5['status'] == estado, (nombre, e5)
    # document.ariaNotify queda grabado como evento de documento
    pag6 = os.path.join(fx, 're-notify.html')
    with open(pag6, 'w', encoding='utf-8') as f:
        f.write('<!doctype html><html lang="en"><title>t</title><body>'
                '<button id="doc" onclick="document.ariaNotify(\'Saved from document\')">d</button>'
                '<button id="el" onclick="document.body.ariaNotify(\'Saved from body\')">e</button></body></html>')
    t6 = T.trace('file://' + pag6, browser='chromium',
                 script=[{'kind': 'click', 'selector': '#doc'}, {'kind': 'click', 'selector': '#el'}])
    a6 = [a for paso in t6['steps'] for a in paso['announcements'] if a.get('role') == 'ariaNotify']
    assert {'document', 'body'} <= {a['target'] for a in a6}, a6
    print('5. revisión externa: hidden/off fallen, busy sin concluir, selector equivalente pasa, '
          'document.ariaNotify grabado ✓')

print('OK test_trace_expect')
