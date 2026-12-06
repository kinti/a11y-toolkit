#!/usr/bin/env python3
"""Puerta de precisión (lo prometido al W3C en el issue 486): los casos oficiales
corren y CUALQUIER falso positivo (caso conforme acusado) rompe.

Requiere un clon del repo de reglas ACT (el espejo GitHub, jamás w3.org) en
A11Y_ACT_REPO. Sin esa variable se omite con un aviso, igual que test_act_algorithm.
La clave de la puerta es la precisión, no la cobertura: un fallo esperado perdido
baja la cifra de 'complete' pero no acusa a nadie; un falso positivo sí.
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
                elif por_par == 'failed' and resultado != 'failed':
                    perdidos += 1

    assert not fp, ('FALSOS POSITIVOS: la puerta de precisión bloquea (%d): %s'
                    % (len(fp), ', '.join(fp[:6])))
    print('puerta de precisión: 0 falsos positivos en %d pares (regla, caso) | '
          'fallos esperados perdidos: %d (cobertura, no precisión)' % (evaluados, perdidos))
print('OK test_precision_gate')
