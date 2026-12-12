#!/usr/bin/env python3
"""Puerta de precisión (lo prometido al W3C en el issue 486): los casos oficiales
corren y CUALQUIER falso positivo (caso conforme acusado) rompe. Además, los
pares (regla, caso) hoy detectados están CERRADOS en tests/act_failures_locked.json:
perder una detección confirmada también rompe (cero falsos positivos nuevos,
cero detecciones confirmadas perdidas).

Requiere un clon del repo de reglas ACT (el espejo GitHub, jamás w3.org) en
A11Y_ACT_REPO, y Playwright con chromium Y webkit: 0ssw9k corre en WebKit,
la configuración con la que se publicó su medición (en Chromium da 0/2 y la
puerta no protegería nada). Sin A11Y_ACT_REPO se omite con un aviso, igual
que test_act_algorithm. La clave de la puerta es la precisión, no la
cobertura: un fallo esperado perdido que no está cerrado baja la cifra de
'complete' pero no acusa a nadie; un falso positivo sí.

Las aserciones se casan por el identifier de regla (el título une varias
señales y casaba solo las reglas de señal única: 98 pares quedaban sin
proteger — revisión externa 11-dic).
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
CLON = os.environ.get('A11Y_ACT_REPO', '')
CIERRE = os.path.join(ROOT, 'tests', 'act_failures_locked.json')

if not CLON or not os.path.isdir(CLON):
    print('puerta de precisión: OMITIDA (sin A11Y_ACT_REPO; fija un clon del espejo GitHub)')
    sys.exit(0)

import act_report  # noqa: E402  (el generador sabe leer su propio informe)

# Fixtures cuya APICABILIDAD o resultado depende de métricas de layout del SO
# (fuente por defecto, rasterizado sub-píxel). La medición publicada y el
# cierre por caso nacen en macOS; en ubuntu x86 estos dos casos cambian de
# resultado y la puerta los acusaría sin que nada haya regresado en el motor.
# Se saltan del control de FP UNO A UNO y la puerta los imprime cada corrida:
# nada silencioso. Si el motor cambia su forma de medirlos, revisar esta lista.
LAYOUT_FRAGILE = {
    # el contenido solo desborda (scroll distance > padding) si la fuente por
    # defecto renderiza el texto más alto; en ubuntu x86 desborda y la regla
    # aplica (fallaría de verdad ahí), en macOS no: inaplicable como espera
    # el corpus
    ('0ssw9k',
     'https://www.w3.org/WAI/content-assets/wcag-act-rules/testcases/0ssw9k/'
     '8f9b5bf5fc8345b8e7aa016621fb5dee6c13c8f2.html'),
    # texto #ccc sobre #000 con imagen desplazada -20px y sombra negra: pasa
    # con margen; el muestreo sub-píxel del borde de la imagen en x86 encuentra
    # un píxel brillante bajo el texto
    ('afw4f7',
     'https://www.w3.org/WAI/content-assets/wcag-act-rules/testcases/afw4f7/'
     'dc170fd015758b62d8e0141e086893a116ee724e.html'),
}

with tempfile.TemporaryDirectory(prefix='a11y-gate-') as salida:
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'act_report.py'),
                        '--repo', CLON, '--out-dir', salida,
                        '--scroll-browser', 'webkit'],
                       capture_output=True, text=True, timeout=1200)
    assert r.returncode == 0, r.stdout[-400:] + r.stderr[-400:]
    informe = json.load(open(os.path.join(salida, 'act-implementation-report.json'),
                             encoding='utf-8'))['@graph']
    casos = json.load(open(os.path.join(CLON, 'content-assets', 'wcag-act-rules',
                                        'testcases.json'), encoding='utf-8'))['testcases']

    observed = act_report.automatic_pairs(informe, casos)
    fp, perdidos, evaluados, detectados, sin_id = act_report.evaluar_pares(informe, casos)
    assert evaluados == len(observed)
    assert not sin_id, ('%d aserciones sin identifier: regenera el informe con '
                        'el act_report.py de este árbol' % sin_id)

    # los layout-fragile saltan del control de FP, pero NUNCA en silencio:
    # cada corrida nombra lo que no está controlando (la razón vive arriba)
    saltados = [f for f in fp
                if any(f.split(' ', 2)[0] == r and f.split(' ', 2)[1] == u.rsplit('/', 1)[-1]
                       for r, u in LAYOUT_FRAGILE)]
    fp = [f for f in fp if f not in saltados]
    if saltados:
        print('layout-fragile (documentado, fuera del control de FP): %s'
              % ' | '.join(' '.join(s.split(' ', 2)[:2]) for s in saltados))

    assert not fp, ('FALSOS POSITIVOS: la puerta de precisión bloquea (%d): %s'
                    % (len(fp), ', '.join(fp[:6])))
    # cierre por caso: cada detección confirmada hoy debe SEGUIR detectándose.
    # El cierre vale para SU commit del corpus; si el clon es otro, avisar y
    # saltar (el workflow corre el gate sobre el commit fijado en PIN)
    if os.path.isfile(CIERRE):
        cierre = json.load(open(CIERRE, encoding='utf-8'))
        commit_actual = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=CLON,
                                       capture_output=True, text=True).stdout.strip()
        if cierre.get('corpus_commit') and commit_actual != cierre['corpus_commit']:
            print('aviso: el cierre por caso es del corpus %s y este clon es %s; '
                  'se omite (corre el gate sobre el corpus fijado o regenera con '
                  'scripts/act_lock_update.py)' % (cierre['corpus_commit'][:12], commit_actual[:12]))
        else:
            # W3C consistency permits swapping passed and inapplicable. For
            # deterministic targets protect the distinction as well.
            protected = act_report._STATIC_RULES | {'a1b64e', 'ff89c9', 'bc4a75', 'kb1m8s', 'd0f69e'}
            mismatches = [(c['ruleId'], c['url']) for c in casos if c['ruleId'] in protected
                          and observed[c['ruleId'], c['url']] != c['expected']]
            assert not mismatches, 'ACT outcome regressions: %s' % mismatches[:6]
            records, rejected = act_report._cargar_respuestas(
                os.path.join(ROOT, 'docs', 'act-oracle-review-records.json'))
            assert not rejected, rejected
            used = set()
            for case in casos:
                rid = case['ruleId']
                if rid in act_report.REGLAS_SEMIAUTO:
                    expected = 'inapplicable' if case['expected'] == 'inapplicable' else 'cantTell'
                    assert observed[rid, case['url']] == expected, ('ACT question scope', rid, case['url'])
                    if expected == 'inapplicable':
                        continue
                    path = os.path.join(CLON, 'content-assets', 'wcag-act-rules', case['relativePath'])
                    with open(path, 'rb') as fixture:
                        report = act_report.audit_html(fixture.read().decode('utf-8', 'replace'),
                                                       url=case['url'], lang='en')
                    signals = act_report.REGLA_SEÑALES[rid]
                    record = act_report._current_record(records, report, signals)
                    assert record, ('Missing or ambiguous review', rid, case['url'])
                    result, _, mode = act_report._outcome_oraculo(
                        record, signals, act_report._omitted_questions(report, signals))
                    assert mode == 'earl:semiAuto' and result == 'earl:' + case['expected'], case['url']
                    used.add(record['sha256'])
            assert used == {sha for group in records.values() for sha in group}
            print('Verified assisted reviews (separate from automatic results):', len(used))
            sensibles = cierre.get('environment_sensitive', [])
            en_cierre = [p for p in cierre.get('pairs', []) if p[0] not in sensibles]
            perdidos_cerrados = [p for p in en_cierre if tuple(p) not in detectados]
            assert not perdidos_cerrados, \
                ('DETECCIONES CONFIRMADAS PERDIDAS (%d): %s'
                 % (len(perdidos_cerrados),
                    ', '.join('%s %s' % (r, u.rsplit('/', 1)[-1]) for r, u in perdidos_cerrados[:6])))
            saltadas = sum(1 for p in cierre.get('pairs', []) if p[0] in sensibles)
            print('cierre por caso: %d detecciones confirmadas intactas | '
                  '%d pares de reglas medidas por píxeles fuera del cierre '
                  '(entorno-sensible: %s; las fija test_act_sprint_r)'
                  % (len(en_cierre), saltadas, ', '.join(sensibles)))
    else:
        print('aviso: sin tests/act_failures_locked.json; genéralo con scripts/act_lock_update.py')
    counts = act_report.failure_breakdown(informe, casos)
    assert counts['assisted'] == 0 and counts['awaiting'] + counts['missed'] == perdidos
    print(f'Precision gate: {evaluados} pairs, {len(saltados)} excluded alerts. '
          'Automatic detections {automatic}, awaiting content review {awaiting}, '
          'other missed failures {missed}'.format(**counts))
print('OK test_precision_gate')
