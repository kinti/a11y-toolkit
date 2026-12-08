#!/usr/bin/env python3
"""Puerta de precisión (lo prometido al W3C en el issue 486): los casos oficiales
corren y CUALQUIER falso positivo (caso conforme acusado) rompe. Además, los
pares (regla, caso) hoy detectados están CERRADOS en tests/act_failures_locked.json:
perder una detección confirmada también rompe (cero falsos positivos nuevos,
cero detecciones confirmadas perdidas).

Requiere un clon del repo de reglas ACT (el espejo GitHub, jamás w3.org) en
A11Y_ACT_REPO. Sin esa variable se omite con un aviso, igual que test_act_algorithm.
La clave de la puerta es la precisión, no la cobertura: un fallo esperado perdido
que no está cerrado baja la cifra de 'complete' pero no acusa a nadie; un falso
positivo sí.
"""
import collections
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
CLON = os.environ.get('A11Y_ACT_REPO', '')
CIERRE = os.path.join(ROOT, 'tests', 'act_failures_locked.json')

if not CLON or not os.path.isdir(CLON):
    print('puerta de precisión: OMITIDA (sin A11Y_ACT_REPO; fija un clon del espejo GitHub)')
    sys.exit(0)

from a11y_toolkit import a11yact as A  # noqa: E402

senales_a_reglas = collections.defaultdict(set)
for senal, pares in A.ACT_MAP.items():
    for rid, _nombre in pares:
        senales_a_reglas[senal].add(rid)

with tempfile.TemporaryDirectory(prefix='a11y-gate-') as salida:
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'act_report.py'),
                        '--repo', CLON, '--out-dir', salida],
                       capture_output=True, text=True, timeout=1200)
    assert r.returncode == 0, r.stdout[-400:] + r.stderr[-400:]
    informe = json.load(open(os.path.join(salida, 'act-implementation-report.json'),
                             encoding='utf-8'))['@graph']
    casos = json.load(open(os.path.join(CLON, 'content-assets', 'wcag-act-rules',
                                        'testcases.json'), encoding='utf-8'))['testcases']
    previsto = {c['url']: c for c in casos}

    fp, perdidos, evaluados = [], 0, 0
    detectados = set()
    for sujeto in informe[1:]:
        url = sujeto.get('source', '')
        for a in sujeto.get('assertions', []):
            salida_esperada = (previsto.get(url) or {}).get('expected')
            if salida_esperada is None:
                continue
            resultado = a['result']['outcome'].rsplit(':', 1)[-1]
            for rid in senales_a_reglas.get(a['test'].get('title'), ()):
                # el previsto es por (regla, url): una misma url prevé distinto
                # según la regla; el par exacto manda
                por_par = next((c['expected'] for c in casos
                                if c['ruleId'] == rid and c['url'] == url), None)
                if por_par is None:
                    continue
                evaluados += 1
                if por_par != 'failed' and resultado == 'failed':
                    fp.append('%s %s' % (rid, url.rsplit('/', 1)[-1]))
                elif por_par == 'failed':
                    if resultado == 'failed':
                        detectados.add((rid, url))
                    else:
                        perdidos += 1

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
    print('puerta de precisión: 0 falsos positivos en %d pares (regla, caso) | '
          'fallos esperados perdidos: %d (cobertura, no precisión)' % (evaluados, perdidos))
print('OK test_precision_gate')
