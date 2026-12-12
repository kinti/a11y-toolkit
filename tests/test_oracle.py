#!/usr/bin/env python3
"""Tests del oráculo semiautomático: el motor pregunta, alguien responde.

Clava lo que el diseño promete:
  1. PREGUNTAS: las cuatro señales (heading_descriptive, alt_descriptive, title_descriptive,
     image_no_text) salen en questions, nunca en findings; la nota no se
     entera; la aplicabilidad es la de cada regla.
  2. REGISTRO: passed/failed solo con question_id del informe y una
     observación propia; lo demás cantTell; la clave expected se rechaza.
  3. SELLO: verify_record rehace los resultados y detecta la mano humana.
  4. HERRAMIENTA: a11y_oracle está en server.TOOLS y devuelve el registro.
  5. HONESTIDAD: invertir `expected` en los casos de las cuatro reglas no
     cambia ningún resultado del oráculo (fixtures propios siempre; los
     casos oficiales cuando hay un clon local en A11Y_ACT_REPO).
  6. INFORME ACT: sin respuestas nunca earl:passed; con respuestas,
     earl:semiAuto y la observación en result.info.
"""
import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit import server  # noqa: E402
from a11y_toolkit.a11yaudit import (audit_html, compute_score,  # noqa: E402
                                    QUESTION_RULES, MAX_IMAGE_QUESTIONS)
from a11y_toolkit.a11yact import ACT_MAP  # noqa: E402
from a11y_toolkit.a11ycrit import _SIGNAL_CRIT, criterion  # noqa: E402
from a11y_toolkit.a11yoracle import oracle, verify_record, _canonical  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'act_report', os.path.join(ROOT, 'scripts', 'act_report.py'))
act_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(act_report)

PREGUNTAS = ('alt_descriptive', 'title_descriptive', 'image_no_text')

# ── 1. preguntas: exactamente las esperadas, fuera de findings y de la nota ──
PAGINA = '''<!doctype html><html lang="en"><head><title> Sales   report 2026 </title></head>
<body><main><h1>Quarterly results</h1>
<img src="/img/chart.png" alt="Bar chart of quarterly revenue">
<img src="/img/banner.jpg">
</main></body></html>'''
r = audit_html(PAGINA, lang='en')
assert isinstance(r['questions'], list)
assert [q['signal'] for q in r['questions']] == [
    'alt_descriptive', 'title_descriptive', 'image_no_text', 'image_no_text', 'heading_descriptive'], r['questions']
encontradas = {h['signal'] for h in r['findings']}
assert not set(PREGUNTAS) & encontradas, encontradas
assert 'images_of_text' not in encontradas          # el alt corto no es la heurística de 1.4.5
assert 'img_no_alt' in encontradas                  # la segunda imagen sigue siendo un hallazgo
assert r['score'] == compute_score(r['findings'])
assert r['summary'] == {s: sum(1 for h in r['findings'] if h['severity'] == s)
                        for s in ('high', 'medium', 'low')}
alt_q, titulo_q, img_q1, img_q2, heading_q = r['questions']
assert heading_q['accessible_name'] == 'Quarterly results'
assert (alt_q['rule'], alt_q['criterion'], alt_q['selector']) == (
    'qt1vmo', '1.1.1', 'html:nth-of-type(1)>body:nth-of-type(1)>main:nth-of-type(1)>img:nth-of-type(1)')
assert alt_q['accessible_name'] == 'Bar chart of quarterly revenue' and alt_q['src'] == '/img/chart.png'
assert alt_q['name_source'] == 'alt' and alt_q['tag'] == 'img'
assert 'Bar chart of quarterly revenue' in alt_q['question'] and 'qt1vmo' in alt_q['question']
assert (titulo_q['rule'], titulo_q['criterion']) == ('c4a8a4', '2.4.2')
assert titulo_q['title'] == 'Sales report 2026' and titulo_q['h1'] == 'Quarterly results'
assert titulo_q['selector'] == 'html:nth-of-type(1)'
assert (img_q1['rule'], img_q1['criterion'], img_q1['src']) == ('0va7u6', '1.4.5', '/img/chart.png')
assert (img_q2['src'], img_q2['accessible_name']) == ('/img/banner.jpg', '')
assert img_q2['selector'].endswith('img:nth-of-type(2)')
for q in r['questions']:
    assert len(q['question_id']) == 12 and all(c in '0123456789abcdef' for c in q['question_id'])
    assert set(q) >= {'question_id', 'rule', 'criterion', 'signal', 'selector', 'question'}
ids = {q['signal'] + q['selector'] for q in r['questions']}
assert len(ids) == len(r['questions'])
assert len({q['question_id'] for q in r['questions']}) == 5     # la misma imagen, dos reglas: dos ids
# estable: otra pasada y otro idioma dan los mismos ids; el texto sale del catálogo
r_es = audit_html(PAGINA, lang='es')
assert [q['question_id'] for q in r_es['questions']] == [q['question_id'] for q in r['questions']]
assert [q['question_id'] for q in audit_html(PAGINA, lang='en')['questions']] == [q['question_id'] for q in r['questions']]
assert 'regla ACT qt1vmo' in r_es['questions'][0]['question']
assert '¿no muestra texto?' in r_es['questions'][3]['question']
assert 'questions_truncated' not in r
# sin nada que preguntar: lista vacía, no ausencia
assert audit_html('<p>solo texto</p>')['questions'] == []
assert audit_html('<html><head><title> </title></head><body></body></html>')['questions'] == []
# más preguntas no bajan la nota: 60 imágenes con alt frente a las mismas sin dibujarse
MUCHAS = '<html lang="en"><head><title>Gallery</title></head><body><main><h1>Gallery</h1>%s</main></body></html>'
visibles = MUCHAS % ''.join(f'<p><img src="/i/{n}.png" alt="Picture number {n}"></p>' for n in range(60))
ocultas = MUCHAS % ''.join(
    f'<p style="display:none"><img src="/i/{n}.png" alt="Picture number {n}"></p>' for n in range(60))
rv, ro = audit_html(visibles), audit_html(ocultas)
assert rv['score'] == ro['score'] == 100, (rv['score'], ro['score'], ro['findings'])
assert len(rv['questions']) > len(ro['questions'])
# tope de 0va7u6: 50 preguntas por imagen y el resto se declara, nunca se calla
sin_alt = MUCHAS % ''.join(f'<img src="/i/{n}.png" alt="">' for n in range(60))
rc = audit_html(sin_alt)
assert sum(1 for q in rc['questions'] if q['signal'] == 'image_no_text') == MAX_IMAGE_QUESTIONS
assert rc['questions_truncated'] == 10 and rc['score'] == 100
image_answers = [{'question_id': q['question_id'], 'answer': 'yes',
                  'observation': 'The image shows a single solid colour.'}
                 for q in rc['questions'] if q['rule'] == '0va7u6']
limited = oracle(rc, image_answers)
assert limited['questions_truncated'] == 10 and verify_record(limited)['status'] == 'verified'
assert act_report._outcome_oraculo(limited, ['image_no_text'],
                                    limited['questions_truncated'])[0] == 'earl:cantTell'
assert act_report._outcome_oraculo(limited, ['image_no_text'])[0] == 'earl:cantTell'
failed = oracle(rc, [dict(image_answers[0], answer='no')])
assert act_report._outcome_oraculo(failed, ['image_no_text'],
                                    failed['questions_truncated'])[0] == 'earl:failed'

sources = audit_html('''
<span id="caption">Sales per quarter</span>
<img src="chart.png" aria-label="Photo" aria-labelledby="caption">
<input type="image" src="submit.png" alt="Submit">
<div style="background: url('cover.png')"></div>
<div hidden style="background-image:url(hidden.png)"></div>
<div style="background-image:url(reset.png); background:none"></div>
<div style="background-image:url('data:image/gif;base64,AAAA')"></div>
''')['questions']
assert [(q['accessible_name'], q['name_source']) for q in sources
        if q['rule'] == 'qt1vmo'] == [('Sales per quarter', 'aria-labelledby')]
assert [(q['src'], q['resource_origin']) for q in sources if q['rule'] == '0va7u6'] == [
    ('chart.png', 'src'), ('submit.png', 'src'), ('cover.png', 'background'),
    ('data:image/gif;base64,AAAA', 'background')]
print('1. preguntas: exactas, con regla/criterio/selector/datos, estables, fuera de findings y de la nota ✓')

# ── aplicabilidad: lo que cada regla mira ───────────────────────────────────
def señales(html):
    return [q['signal'] for q in audit_html(html, lang='en')['questions']]

BASE = '<html lang="en"><body>%s</body></html>'
# imagen dentro de un botón con aria-label (ancestro nombrado por el autor): no se pregunta por su alt
BOTON = '<button aria-label="Search"><img src="/lupa.png" alt="Magnifier"></button>'
assert señales(BASE % BOTON) == ['image_no_text']
# control negativo: el mismo botón SIN aria-label sí deja la imagen como objetivo de qt1vmo
assert señales(BASE % BOTON.replace(' aria-label="Search"', '')) == ['alt_descriptive', 'image_no_text']
# canvas con nombre y svg con <title>: preguntan; ocultos o sin nombre: no
assert 'alt_descriptive' in señales(BASE % '<canvas aria-label="Traffic by hour">reserva</canvas>')
assert 'alt_descriptive' in señales(BASE % '<svg><title>Logo</title></svg>')
assert 'alt_descriptive' not in señales(BASE % '<canvas>reserva</canvas>')
assert 'alt_descriptive' not in señales(BASE % '<img src="/a.png" alt="">')
assert 'alt_descriptive' not in señales(BASE % '<div role="img" aria-label="Gráfico">x</div>')
assert señales(BASE % '<img src="/oculta.png" alt="Hidden banner" style="display:none">') == []
assert señales(BASE % '<img src="/aria.png" alt="Decorative" aria-hidden="true">') == ['image_no_text']
assert señales(BASE % '<img alt="Sin src">') == []
assert señales('<template><img src="/t.png" alt="En plantilla"></template>') == []
print('2. aplicabilidad: ancestro con aria-label exime qt1vmo; ocultas y sin nombre no preguntan ✓')

# ── mapa y catálogo ─────────────────────────────────────────────────────────
for señal in PREGUNTAS:
    assert señal in _SIGNAL_CRIT and señal in ACT_MAP
    assert [rid for rid, _n in ACT_MAP[señal]] == [QUESTION_RULES[señal][1]]
    crit = criterion(signal=señal)
    assert crit['criterion'].startswith(QUESTION_RULES[señal][0] + ' ')
    assert crit['act_rules'][0]['status'] == 'published'
    assert crit['act_rules'][0]['url'].startswith('https://www.w3.org/WAI/standards-guidelines/act/rules/')
assert criterion('1.4.5')['toolkit_signals'] == ['image_no_text', 'images_of_text']
assert 'a11y_oracle' in criterion('1.1.1')['how_to_check']
assert 'a11y_oracle' in criterion('2.4.2')['how_to_check']
assert 'a11y_oracle' in criterion('1.4.5', 'es')['how_to_check']
assert act_report.REGLAS_SEMIAUTO == {'qt1vmo', 'c4a8a4', '0va7u6', 'b49b2e'}
assert criterion(signal='heading_descriptive')['act_rules'][0]['url'].endswith('/b49b2e/proposed/')
assert 'a11y_oracle' in criterion('2.4.6')['how_to_check']
fragment = ('<h2>A</h2><h2>A</h2><h3 aria-hidden="true">Hidden</h3>'
            '<h3 role="presentation">Removed</h3><span id="label">Schedule</span>'
            '<div role="heading" aria-level="3" aria-labelledby="label" aria-label="Other">Hours</div>'
            '<h4><img alt="Information" src="icon.png"></h4>')
def heading_questions(html, lang='en'):
    return [q for q in audit_html(html, lang=lang)['questions'] if q['rule'] == 'b49b2e']


headings = heading_questions(fragment)
assert [q['accessible_name'] for q in headings] == ['A', 'A', 'Schedule', 'Information']
assert headings[1]['selector'] == 'h2:nth-of-type(2)'
assert len({q['question_id'] for q in headings}) == 4
assert [q['question_id'] for q in headings] == [q['question_id'] for q in heading_questions(fragment, 'es')]
assert headings[0]['question'] != heading_questions(fragment, 'es')[0]['question']
for attr in ('hidden', 'aria-hidden="true"', 'style="display:none"'):
    html = f'<h1><span {attr}>Hidden</span></h1>'
    assert not heading_questions(html)
    assert audit_html(html)['score'] == audit_html('<h1></h1>')['score']
    assert any(h['signal'] == 'empty_heading' for h in audit_html(html)['findings'])
many = audit_html('<h2>Topic</h2><p>Content</p>' * 51)
assert many['heading_questions_truncated'] == 1 and 'questions_truncated' not in many
assert len(many['questions']) == 50
answers = [dict(question_id=q['question_id'], answer='yes', observation='The following paragraph explains the topic.')
           for q in many['questions']]
record = oracle(many, answers)
assert verify_record(record)['status'] == 'verified'
assert act_report._outcome_oraculo(record, ['heading_descriptive'])[0] == 'earl:cantTell'
assert act_report._omitted_questions(many, ['image_no_text']) == 0
assert act_report._omitted_questions(rc, ['heading_descriptive']) == 0
assert act_report._outcome_oraculo(oracle(many, [dict(answers[0], answer='no')]),
                                   ['heading_descriptive'])[0] == 'earl:failed'
print('3. mapa señal→criterio→regla ACT publicada; el criterio dice que el motor pregunta ✓')

# ── 4. oracle(): el registro sellado ────────────────────────────────────────
qid = {q['signal'] + str(i): q['question_id'] for i, q in enumerate(r['questions'])}
A_ID, T_ID, I_ID = qid['alt_descriptive0'], qid['title_descriptive1'], qid['image_no_text2']
respuestas = [
    {'question_id': A_ID, 'answer': 'yes', 'observation': 'Four bars, one per quarter; the name says the same'},
    {'question_id': T_ID, 'answer': 'no', 'observation': 'The page lists support phone numbers'},
    {'question_id': I_ID, 'answer': 'no', 'observation': 'The banner reads "Winter sale"'},
]
rec = oracle(r, respuestas, lang='en', answered_by='agent')
assert rec['format'] == 'a11y-oracle/1' and rec['mode'] == 'semiAuto' and rec['answered_by'] == 'agent'
assert rec['summary'] == {'passed': 1, 'failed': 2, 'cantTell': 2}
por_id = {x['question_id']: x for x in rec['results']}
assert por_id[A_ID]['result'] == 'passed' and por_id[A_ID]['reason'] == 'answered'
assert por_id[T_ID]['result'] == 'failed' and por_id[T_ID]['answer'] == 'no'
assert por_id[I_ID]['result'] == 'failed' and por_id[I_ID]['observation'] == respuestas[2]['observation']
sin = por_id[qid['image_no_text3']]                       # la cuarta pregunta no tuvo respuesta
assert sin['result'] == 'cantTell' and sin['reason'] == 'no_answer' and sin['answer'] is None
for x in rec['results']:
    assert x['mode'] == 'semiAuto' and x['answered_by'] == 'agent'
    assert x['question']['question_id'] == x['question_id']     # cada entrada guarda su pregunta
assert rec['subject']['url'] == '(html)' and rec['subject']['source_sha256'] == r['source_sha256']
assert len(rec['sha256']) == 64 and rec['note']
assert rec['rejected_answers'] == [] and rec['unmatched_answers'] == []
rec_es = oracle(r, respuestas[:1], lang='es')
assert rec_es['note'].startswith('Evidencia semiautomática') and rec_es['answered_by'] == 'human'
print('4. oracle(): passed/failed con observación, sin respuesta cantTell, es/en ✓')

# ── lo que NO vale como evidencia: todo cantTell ────────────────────────────
def resultado(respuesta):
    rec = oracle(r, [dict(respuesta, question_id=A_ID)])
    x = rec['results'][0]
    assert len(rec['results']) == 5 and x['question_id'] == A_ID
    return x['result'], x['reason'], rec
sin_respuesta = oracle(r, [])['results'][0]                                     # pregunta sin respuesta
assert (sin_respuesta['result'], sin_respuesta['reason']) == ('cantTell', 'no_answer')
assert resultado({'answer': 'yes'})[0:2] == ('cantTell', 'empty_observation')      # sin observación
assert resultado({'answer': 'yes', 'observation': '   '})[0:2] == ('cantTell', 'empty_observation')
assert resultado({'answer': 'yes', 'observation': 'Bar chart of quarterly revenue'})[0:2] == \
    ('cantTell', 'observation_repeats_name')                                          # igual al alt
assert resultado({'answer': 'yes', 'observation': 'bar chart of quarterly revenue.'})[1] == \
    'observation_repeats_name'                                                        # igual sin mayúsculas ni signos
assert resultado({'answer': 'maybe', 'observation': 'I looked at it'})[0:2] == \
    ('cantTell', 'invalid_answer')
rechazo = resultado({'answer': 'yes', 'observation': 'I looked at it', 'expected': 'passed'})
assert rechazo[0:2] == ('cantTell', 'expected_present') and rechazo[2]['rejected_answers'] == [A_ID]
# el título repetido tampoco es evidencia en la pregunta del título
rec_t = oracle(r, [{'question_id': T_ID, 'answer': 'yes', 'observation': 'Sales report 2026'}])
assert rec_t['results'][1]['reason'] == 'observation_repeats_name'
# un id que el informe no contiene no cuenta como respuesta
rec_u = oracle(r, [{'question_id': 'noexiste123', 'answer': 'yes', 'observation': 'x'}])
assert rec_u['unmatched_answers'] == ['noexiste123'] and rec_u['summary']['cantTell'] == 5
# dos respuestas contradictorias sobre la misma pregunta
rec_c = oracle(r, [{'question_id': A_ID, 'answer': 'yes', 'observation': 'Vi cuatro barras'},
                   {'question_id': A_ID, 'answer': 'no', 'observation': 'Vi un pastel'}])
assert rec_c['results'][0]['reason'] == 'conflicting_answers' and rec_c['summary']['failed'] == 0
# sin preguntas que responder: error en el idioma pedido, nunca un registro vacío
for idioma, texto in (('en', 'no questions'), ('es', 'no trae preguntas')):
    err = oracle({'url': 'https://x', 'findings': []}, [], lang=idioma)
    assert list(err) == ['error'] and texto in err['error'], err
assert 'error' in oracle({'error': 'boom'}, None) and 'error' in oracle(None, 'basura')
assert oracle({'questions': []}, None)['summary'] == {'passed': 0, 'failed': 0, 'cantTell': 0}
print('5. honestidad del registro: sin observación, repetida, inválida, con expected o contradictoria → cantTell ✓')

# ── 6. verify_record: rehace y compara ──────────────────────────────────────
v = verify_record(rec)
assert v == {'status': 'verified', 'sha256': rec['sha256'], 'summary': rec['summary']}
ida_y_vuelta = json.loads(json.dumps(rec, ensure_ascii=False))
assert verify_record(ida_y_vuelta, lang='es')['status'] == 'verified'
assert verify_record(rec_es)['status'] == 'verified'
# una respuesta cambiada a mano rompe el sello
t1 = copy.deepcopy(rec)
t1['answers'][0]['answer'] = 'no'
v1 = verify_record(t1)
assert v1['status'] == 'tampered' and v1['sha_intact'] is False
# un resultado cambiado a mano, aunque se vuelva a sellar, no se desprende de las respuestas
t2 = copy.deepcopy(rec)
t2['results'][0]['result'] = 'failed'
t2['sha256'] = hashlib.sha256(_canonical({k: v for k, v in t2.items() if k != 'sha256'})).hexdigest()
v2 = verify_record(t2)
assert v2['status'] == 'tampered' and v2['sha_intact'] is True and v2['results_reproducible'] is False
assert v2['recomputed'] == rec['summary']
assert verify_record({})['status'] == 'invalid'
assert verify_record({'format': 'a11y-oracle/1', 'sha256': 5})['status'] == 'invalid'
assert verify_record({}, lang='es')['note'].startswith('No es un registro a11y-oracle/1')
print('6. verify_record: cuadra con el registro intacto y no cuadra con una respuesta o un resultado cambiados ✓')

# ── 7. la herramienta en el servidor ────────────────────────────────────────
nombres = [t['name'] for t in server.TOOLS]
assert nombres.count('a11y_oracle') == 1 and len(nombres) == 38
herr = next(t for t in server.TOOLS if t['name'] == 'a11y_oracle')
assert set(herr['inputSchema']['properties']) == {'report', 'answers', 'answered_by', 'lang'}
assert herr['inputSchema']['required'] == ['report']
assert herr['annotations'] == {'readOnlyHint': True, 'destructiveHint': False,
                               'idempotentHint': True, 'openWorldHint': False}
salida = server.invoke('a11y_oracle', {'report': r, 'answers': respuestas, 'answered_by': 'agent'})
assert not salida.get('isError')
rec_mcp = json.loads(salida['content'][0]['text'])
assert rec_mcp['format'] == 'a11y-oracle/1' and rec_mcp['summary'] == rec['summary']
assert {x['answered_by'] for x in rec_mcp['results']} == {'agent'}
assert verify_record(rec_mcp)['status'] == 'verified'
sin_respuestas = json.loads(server.invoke('a11y_oracle', {'report': r})['content'][0]['text'])
assert sin_respuestas['summary'] == {'passed': 0, 'failed': 0, 'cantTell': 5}
assert sin_respuestas['answered_by'] == 'human'
falla = server.invoke('a11y_oracle', {'report': {'findings': []}, 'lang': 'es'})
assert falla.get('isError') is True and 'no trae preguntas' in falla['content'][0]['text']
assert server.invoke('a11y_oracle', {'report': None}).get('isError') is True
en_ruta = server.invoke('a11y_route', {'goal': 'answer the questions of the audit'})['content'][0]['text']
assert '"route": "oracle"' in en_ruta and 'a11y_oracle' in en_ruta
print('7. herramienta a11y_oracle: en server.TOOLS (38), esquema, anotaciones, invoke y ruta ✓')

# ── 8. honestidad sobre casos con campo expected: el oráculo no lo mira ─────
def registros(casos):
    """Registro por caso mirando SOLO el HTML y las preguntas del informe."""
    salida = []
    for n, caso in enumerate(casos):
        informe = audit_html(caso['html'], url=caso['url'], lang='en')
        respuestas = [{'question_id': q['question_id'], 'answer': 'yes',
                       'observation': 'I looked at the content: observation %d' % n}
                      for q in informe['questions']]
        registro = oracle(informe, respuestas, lang='en', answered_by='agent')
        assert verify_record(registro)['status'] == 'verified'
        salida.append({k: registro[k] for k in ('results', 'summary', 'rejected_answers',
                                                 'unmatched_answers', 'questions')})
    return salida

def invertir(casos):
    cambio = {'passed': 'failed', 'failed': 'passed', 'inapplicable': 'inapplicable'}
    return [dict(caso, expected=cambio[caso['expected']]) for caso in casos]

# fixtures propios en la forma de los casos oficiales (nunca copias de ellos)
PROPIOS = [
    {'ruleId': 'qt1vmo', 'expected': 'passed', 'url': 'https://example.test/1.html',
     'html': '<html><head><title>Team</title></head><body><img src="/team.jpg" '
             'alt="The support team at the winter retreat"></body></html>'},
    {'ruleId': 'qt1vmo', 'expected': 'failed', 'url': 'https://example.test/2.html',
     'html': '<html><head><title>Team</title></head><body><img src="/team.jpg" alt="photo"></body></html>'},
    {'ruleId': 'qt1vmo', 'expected': 'inapplicable', 'url': 'https://example.test/3.html',
     'html': '<html><head><title>Decorative</title></head><body><img src="/line.png" alt=""></body></html>'},
    {'ruleId': 'c4a8a4', 'expected': 'passed', 'url': 'https://example.test/4.html',
     'html': '<html><head><title>Refund policy</title></head><body><h1>Refunds</h1></body></html>'},
    {'ruleId': 'c4a8a4', 'expected': 'failed', 'url': 'https://example.test/5.html',
     'html': '<html><head><title>Page 1</title></head><body><h1>Shopping cart</h1></body></html>'},
    {'ruleId': 'c4a8a4', 'expected': 'inapplicable', 'url': 'https://example.test/6.html',
     'html': '<html><head></head><body><p>No title here</p></body></html>'},
    {'ruleId': '0va7u6', 'expected': 'passed', 'url': 'https://example.test/7.html',
     'html': '<html><head><title>Forest</title></head><body><img src="/forest.jpg" alt="A pine forest"></body></html>'},
    {'ruleId': '0va7u6', 'expected': 'failed', 'url': 'https://example.test/8.html',
     'html': '<html><head><title>Offer</title></head><body><img src="/offer.jpg" alt="Offer"></body></html>'},
    {'ruleId': '0va7u6', 'expected': 'inapplicable', 'url': 'https://example.test/9.html',
     'html': '<html><head><title>Text only</title></head><body><p>Just words</p></body></html>'},
]
directos = registros(PROPIOS)
assert registros(invertir(PROPIOS)) == directos
assert sum(d['summary']['passed'] for d in directos) > 0 and all(d['summary']['failed'] == 0 for d in directos)
# una respuesta que se limita a copiar lo que el caso espera se rechaza: nunca sale passed/failed
def copian_esperado(casos):
    salida = []
    for caso in casos:
        informe = audit_html(caso['html'], url=caso['url'], lang='en')
        respuestas = [{'question_id': q['question_id'],
                       'answer': 'no' if caso['expected'] == 'failed' else 'yes',
                       'observation': 'I looked at the content: copied expectation',
                       'expected': caso['expected']} for q in informe['questions']]
        registro = oracle(informe, respuestas)
        salida.append((registro['summary'], registro['rejected_answers']))
    return salida
assert copian_esperado(PROPIOS) == copian_esperado(invertir(PROPIOS))
assert all(s == {'passed': 0, 'failed': 0, 'cantTell': len(r)} for s, r in copian_esperado(PROPIOS))
# los casos oficiales, cuando hay un clon local (sin red): mismo registro con expected invertido
clon = next((p for p in (os.environ.get('A11Y_ACT_REPO'), act_report.CLON_DEFECTO,
                         '/tmp/wcag-act-rules')
             if p and os.path.isfile(os.path.join(p, 'content-assets', 'wcag-act-rules',
                                                  'testcases.json'))), None)
if clon:
    with open(os.path.join(clon, 'content-assets', 'wcag-act-rules', 'testcases.json'),
              encoding='utf-8') as f:
        oficiales = [c for c in json.load(f)['testcases'] if c['ruleId'] in act_report.REGLAS_SEMIAUTO]
    raiz = os.path.join(clon, 'content-assets', 'wcag-act-rules')
    for c in oficiales:
        with open(os.path.join(raiz, c['relativePath']), 'rb') as f:
            c['html'] = f.read().decode('utf-8', 'replace')
    assert len(oficiales) == 50, len(oficiales)
    oficiales_directos = registros(oficiales)
    assert registros(invertir(oficiales)) == oficiales_directos
    assert copian_esperado(oficiales) == copian_esperado(invertir(oficiales))
    preguntados = sum(1 for d in oficiales_directos if d['summary']['passed'])
    print(f'   casos oficiales de las cuatro reglas: {len(oficiales)} (con preguntas respondidas: '
          f'{preguntados}); expected invertido: resultados idénticos ✓')
else:
    print('   casos oficiales: OMITIDO (sin clon local; fija A11Y_ACT_REPO para correrlos)')
print('8. honestidad: invertir expected no cambia ningún resultado; copiar expected se rechaza ✓')

# ── 9. informe ACT: nunca passed sin respuestas; semiAuto con ellas ─────────
assert act_report._semiauto(['alt_descriptive']) and not act_report._semiauto(['img_no_alt'])
assert act_report._semiauto([]) is False
for caso in PROPIOS:
    informe = audit_html(caso['html'], url=caso['url'], lang='en')
    señales_regla = act_report.REGLA_SEÑALES[caso['ruleId']]
    outcome, info = act_report._outcome_preguntas(informe, señales_regla)
    assert outcome != 'earl:passed'
    hay = any(q['signal'] in señales_regla for q in informe['questions'])
    assert outcome == ('earl:cantTell' if hay else 'earl:inapplicable'), (caso['url'], outcome)
assert act_report._outcome_oraculo({'results': [
    {'signal': 'image_no_text', 'result': 'passed', 'observation': 'a forest'},
    {'signal': 'image_no_text', 'result': 'passed', 'observation': 'a river'}]}, ['image_no_text'])[0:3:2] == \
    ('earl:passed', 'earl:semiAuto')
mixto = act_report._outcome_oraculo({'results': [
    {'signal': 'image_no_text', 'result': 'cantTell', 'reason': 'no_answer'},
    {'signal': 'image_no_text', 'result': 'passed', 'observation': 'a forest'}]}, ['image_no_text'])
assert mixto[0] == 'earl:cantTell' and mixto[2] == 'earl:semiAuto'
fallido = act_report._outcome_oraculo({'results': [
    {'signal': 'title_descriptive', 'result': 'failed', 'observation': 'lists phones, not sales'},
    {'signal': 'image_no_text', 'result': 'passed', 'observation': 'no text'}]}, ['title_descriptive'])
assert fallido == ('earl:failed', '[failed] lists phones, not sales', 'earl:semiAuto')
assert act_report._outcome_oraculo({'results': [
    {'signal': 'image_no_text', 'result': 'passed', 'observation': 'x'}]}, ['title_descriptive'])[0] == \
    'earl:inapplicable'

# punta a punta con un clon mínimo de fixtures propios y salida fuera del repo
with tempfile.TemporaryDirectory() as td:
    repo, salida = os.path.join(td, 'repo'), os.path.join(td, 'out')
    activos = os.path.join(repo, 'content-assets', 'wcag-act-rules')
    os.makedirs(os.path.join(activos, 'testcases'))
    metadatos = []
    for n, caso in enumerate(PROPIOS):
        os.makedirs(os.path.join(activos, 'testcases', caso['ruleId']), exist_ok=True)
        relativa = 'testcases/%s/%d.html' % (caso['ruleId'], n)
        with open(os.path.join(activos, relativa), 'w', encoding='utf-8') as f:
            f.write(caso['html'])
        metadatos.append({'testcaseId': 'propio-%d' % n, 'ruleId': caso['ruleId'],
                          'ruleName': caso['ruleId'], 'url': caso['url'],
                          'relativePath': relativa, 'expected': caso['expected']})

    def correr(extra, casos):
        with open(os.path.join(activos, 'testcases.json'), 'w', encoding='utf-8') as f:
            json.dump({'testcases': casos}, f)
        proc = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'act_report.py'),
                               '--repo', repo, '--out-dir', salida] + extra,
                              capture_output=True, text=True, cwd=ROOT, timeout=120)
        assert proc.returncode == 0, proc.stderr[-800:]
        with open(os.path.join(salida, 'act-implementation-report%s.json' % ('-semiauto' if extra else '')),
                  encoding='utf-8') as f:
            grafo = json.load(f)['@graph'][1:]
        with open(os.path.join(salida, 'act-report-summary%s.md' % ('-semiauto' if extra else '')),
                  encoding='utf-8') as f:
            resumen = f.read()
        with open(os.path.join(salida, 'act-implementation-mapping%s.json' % ('-semiauto' if extra else '')),
                  encoding='utf-8') as f:
            mapa = json.load(f)
        return {s['source']: a for s in grafo for a in s['assertions']}, resumen, mapa

    automatico, resumen_auto, mapa_auto = correr([], metadatos)
    assert len(automatico) == 9
    assert {a['mode'] for a in automatico.values()} == {'earl:automatic'}
    assert {a['result']['outcome'] for a in automatico.values()} == {'earl:cantTell', 'earl:inapplicable'}
    assert 'semiautomática: el motor pregunta' in resumen_auto and 'Reglas semiautomáticas' in resumen_auto
    assert 'preguntados sin respuesta (earl:cantTell)' in resumen_auto
    assert {m['mode'] for m in mapa_auto['actRuleMapping']} == {'automatic'}

    # respuestas: un registro por caso + uno tocado a mano, que debe rechazarse
    registros_fichero = []
    for n, caso in enumerate(PROPIOS):
        informe = audit_html(caso['html'], url=caso['url'], lang='en')
        registro = oracle(informe, [{'question_id': q['question_id'], 'answer': 'yes',
                                     'observation': 'I looked at the content: observation %d' % n}
                                    for q in informe['questions']])
        if n == 0:
            registro = copy.deepcopy(registro)
            registro['answers'][0]['answer'] = 'no'            # sin re-sellar
        registros_fichero.append(registro)
    respuestas_json = os.path.join(td, 'answers.json')
    with open(respuestas_json, 'w', encoding='utf-8') as f:
        json.dump(registros_fichero, f)
    semi, resumen_semi, mapa_semi = correr(['--answers', respuestas_json], metadatos)
    modos = {url: a['mode'] for url, a in semi.items()}
    assert modos[PROPIOS[0]['url']] == 'earl:automatic'            # registro manipulado: no cuenta
    assert semi[PROPIOS[0]['url']]['result']['outcome'] == 'earl:cantTell'
    for n in (1, 3, 6):
        a = semi[PROPIOS[n]['url']]
        assert a['mode'] == 'earl:semiAuto' and a['result']['outcome'] == 'earl:passed', a
        assert 'observation %d' % n in a['result']['info']
    assert '1 registros rechazados por no verificar' in resumen_semi
    assert 'con respuesta verificada del oráculo (earl:semiAuto)' in resumen_semi
    assert {m['ruleId']: m['mode'] for m in mapa_semi['actRuleMapping'] if m['mode'] == 'semiAuto'} == {
        'qt1vmo': 'semiAuto', 'c4a8a4': 'semiAuto', '0va7u6': 'semiAuto'}
    # con expected invertido, los outcomes no se mueven
    invertidos = correr([], invertir(metadatos))[0]
    assert {u: (a['mode'], a['result']['outcome']) for u, a in invertidos.items()} == \
        {u: (a['mode'], a['result']['outcome']) for u, a in automatico.items()}
    assert not os.path.exists(os.path.join(ROOT, 'docs', 'act-implementation-report-semiauto.json'))

    reviewed_case = metadatos[3]
    case_path = os.path.join(activos, reviewed_case['relativePath'])
    with open(case_path, 'w', encoding='utf-8') as f:
        f.write('<title>Welcome</title><h1>Clinic appointments</h1>')
    stale, _, _ = correr(['--answers', respuestas_json], [reviewed_case])
    assert stale[reviewed_case['url']]['result']['outcome'] == 'earl:cantTell'

    # Un fallo del informe se parece a una lista vacía: tiene su propio outcome.
    failed_case = dict(reviewed_case, expected='passed')
    with open(os.path.join(activos, 'testcases.json'), 'w', encoding='utf-8') as f:
        json.dump({'testcases': [failed_case]}, f)
    args = ['act_report.py', '--repo', repo, '--out-dir', salida]
    with patch.object(sys, 'argv', args), patch.object(
        act_report, 'audit_html', return_value={'error': 'test capture failed'}
    ):
        assert act_report.main() == 1
    with open(os.path.join(salida, 'act-implementation-report.json'), encoding='utf-8') as f:
        result = json.load(f)['@graph'][1]['assertions'][0]['result']
    assert result['outcome'] == 'earl:untested' and result['info'] == 'test capture failed'
print('9. informe ACT: sin respuestas cantTell/inapplicable (nunca passed); con respuestas earl:semiAuto + info ✓')

print('ORACLE OK ✓ (preguntas exactas fuera de la nota, registro sellado con evidencia, '
      'verify_record, herramienta 38, expected invertido no cambia nada, informe ACT semiautomático)')
