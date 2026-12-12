#!/usr/bin/env python3
"""Oráculo semiautomático: el motor pregunta, alguien responde con evidencia.

Tres reglas ACT aprobadas (qt1vmo, c4a8a4, 0va7u6) y la propuesta b49b2e exigen juzgar el contenido
y ningún motor automático las decide. La auditoría estática las saca como
preguntas (informe['questions'], separadas de los hallazgos y fuera de la
nota). Este módulo registra las respuestas en un registro sellado
`a11y-oracle/1` y vuelve a derivar los resultados para detectar manipulación.

Reglas de honestidad:
  - passed / failed SOLO si la respuesta cita un question_id del informe y
    trae una observación no vacía y distinta del nombre accesible (o del
    título): una observación que se limita a repetir el texto no miró nada.
  - Una respuesta que trae la clave `expected` se rechaza: vendría del
    fichero de casos oficiales, y el oráculo juzga lo que alguien vio, nunca
    lo que un caso espera.
  - Sin respuesta, observación vacía o repetida, respuesta inválida o dos
    respuestas contradictorias: cantTell.

El registro es evidencia, nunca conformidad: no decide por sí solo, no
firma y no entra en la nota.
"""

import hashlib
import json
from datetime import datetime, timezone

from . import a11yi18n

ORACLE_FORMAT = 'a11y-oracle/1'
MODE = 'semiAuto'
ANSWERS = ('yes', 'no')
RESULTS = ('passed', 'failed', 'cantTell')

_OR = a11yi18n.pair('oraclerec')


def _note(lang, key):
    return _OR.get(lang, _OR['en']).get(key, key)


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      default=str).encode('utf-8')


def _fold(text):
    """Texto comparable: sin espacio de sobra, sin mayúsculas y sin signos."""
    return ''.join(ch for ch in ' '.join(str(text or '').split()).casefold()
                   if ch.isalnum())


def _echo(question):
    """Lo que la observación no puede limitarse a repetir: el nombre accesible
    juzgado o, en la pregunta del título, el propio título."""
    if question.get('signal') == 'title_descriptive':
        return _fold(question.get('title'))
    return _fold(question.get('accessible_name'))


def _judge(questions, answers, answered_by):
    """Resultados por pregunta, en el orden del informe.

    Devuelve (resultados, respuestas_rechazadas, respuestas_sin_pregunta): las
    rechazadas son las que traen `expected` y las sin pregunta las que citan
    un question_id que el informe no contiene."""
    by_id, seen = {}, set()
    for question in questions:
        if not isinstance(question, dict) or not isinstance(question.get('question_id'), str) \
                or not question['question_id'] or question['question_id'] in seen:
            continue
        seen.add(question['question_id'])
        by_id[question['question_id']] = question
    given, rejected, unmatched = {}, [], []
    for item in answers:
        if not isinstance(item, dict):
            continue
        qid = item.get('question_id')
        if not isinstance(qid, str) or qid not in by_id:
            unmatched.append(qid if isinstance(qid, str) else None)
        elif 'expected' in item:
            rejected.append(qid)
        else:
            given.setdefault(qid, []).append(item)
    results = []
    for qid, question in by_id.items():
        result = {'question_id': qid, 'rule': question.get('rule'),
                  'criterion': question.get('criterion'), 'signal': question.get('signal'),
                  'selector': question.get('selector'), 'result': 'cantTell',
                  'reason': 'expected_present' if qid in rejected else 'no_answer',
                  'answer': None, 'observation': '',
                  'mode': MODE, 'answered_by': answered_by, 'question': question}
        judged = []
        for item in given.get(qid, []):
            answer = _fold(item.get('answer'))
            raw_observation = item.get('observation')
            observation = ' '.join(raw_observation.split()) if isinstance(raw_observation, str) else ''
            if answer not in ANSWERS:
                judged.append(('invalid_answer', None, ''))
            elif not _fold(observation):
                judged.append(('empty_observation', answer, ''))
            elif _fold(observation) == _echo(question):
                judged.append(('observation_repeats_name', answer, observation))
            else:
                judged.append(('answered', answer, observation))
        valid = [j for j in judged if j[0] == 'answered']
        if valid:
            reason, answer, observation = valid[0]
            # dos respuestas que dicen lo contrario no son evidencia de nada
            if len({a for _r, a, _o in valid}) > 1:
                result.update(reason='conflicting_answers', answer=answer,
                              observation=observation)
            else:
                result.update(result='passed' if answer == 'yes' else 'failed',
                              reason=reason, answer=answer, observation=observation)
        elif judged:
            result.update(reason=judged[0][0], answer=judged[0][1],
                          observation=judged[0][2])
        results.append(result)
    return results, rejected, unmatched


def _summary(results):
    return {r: sum(1 for x in results if x['result'] == r) for r in RESULTS}


def oracle(report, answers, lang='en', answered_by='human'):
    """Preguntas de un informe + respuestas → registro sellado a11y-oracle/1.

    `answers`: [{question_id, answer: yes|no, observation}]. Cada pregunta del
    informe recibe una entrada con su resultado; `answered_by` dice quién
    miró el contenido (una persona, un agente con visión, un nombre)."""
    lang = 'es' if lang == 'es' else 'en'
    if not isinstance(report, dict) or not isinstance(report.get('questions'), list):
        return {'error': _note(lang, 'no_questions')}
    questions = report['questions']
    answers = [a for a in (answers if isinstance(answers, list) else []) if isinstance(a, dict)]
    answered_by = ' '.join(str(answered_by or 'human').split())[:120] or 'human'
    results, rejected, unmatched = _judge(questions, answers, answered_by)
    from .server import VERSION   # lazy: server imports this module
    record = {
        'format': ORACLE_FORMAT,
        'engine_version': VERSION,
        'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'lang': lang,
        'mode': MODE,
        'answered_by': answered_by,
        'subject': {'url': report.get('url'), 'mode': report.get('mode'),
                    'source_sha256': report.get('source_sha256')},
        'questions': questions,
        'answers': answers,
        'results': results,
        'summary': _summary(results),
        'rejected_answers': rejected,
        'unmatched_answers': unmatched,
        'note': _note(lang, 'note'),
    }
    for key in ('questions_truncated', 'heading_questions_truncated'):
        omitted = report.get(key)
        if type(omitted) is int and omitted > 0:
            record[key] = omitted
    record['sha256'] = hashlib.sha256(_canonical(record)).hexdigest()
    return record


def verify_record(record, lang='en'):
    """Vuelve a derivar los resultados desde las preguntas y respuestas
    guardadas y comprueba el sello.

    Devuelve {'status': 'verified'|'tampered'|'invalid', ...}: `tampered`
    significa que el sello ya no cubre el registro o que los resultados
    guardados no se desprenden de lo guardado; `invalid`, que no es un
    registro a11y-oracle/1."""
    lang = 'es' if lang == 'es' else 'en'
    if not isinstance(record, dict) or record.get('format') != ORACLE_FORMAT \
            or not isinstance(record.get('sha256'), str):
        return {'status': 'invalid', 'note': _note(lang, 'bad_format')}
    body = {k: v for k, v in record.items() if k != 'sha256'}
    sha_ok = hashlib.sha256(_canonical(body)).hexdigest() == record['sha256']
    reproducible, recomputed = False, None
    if isinstance(record.get('questions'), list) and isinstance(record.get('answers'), list):
        results, rejected, unmatched = _judge(record['questions'], record['answers'],
                                              record.get('answered_by'))
        recomputed = _summary(results)
        reproducible = (results == record.get('results')
                        and rejected == record.get('rejected_answers')
                        and unmatched == record.get('unmatched_answers')
                        and recomputed == record.get('summary'))
    if sha_ok and reproducible:
        return {'status': 'verified', 'sha256': record['sha256'],
                'summary': record.get('summary')}
    return {'status': 'tampered', 'sha_intact': sha_ok,
            'results_reproducible': reproducible, 'recomputed': recomputed,
            'note': _note(lang, 'tampered')}
