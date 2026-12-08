#!/usr/bin/env python3
"""Regenera tests/act_failures_locked.json: el cierre por caso de la puerta de
precisión. Cada par (regla, caso) hoy detectado como fallo queda cerrado; la
puerta rompe si una detección confirmada deja de salir.

Correr tras una MEJORA de cobertura (nuevas detecciones se añaden) o cuando el
corpus ACT cambie de commit (verifica el cambio a propósito). Jamás para tapar
una regresión: el diff del cierre se revisa en el commit.

Uso: A11Y_ACT_REPO=<clon> python3 scripts/act_lock_update.py
"""
import collections
import json
import os
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CLON = os.environ.get('A11Y_ACT_REPO', '')

if not CLON or not os.path.isdir(CLON):
    print('act_lock_update: falta A11Y_ACT_REPO (clon del espejo GitHub)')
    sys.exit(1)

from a11y_toolkit import a11yact as A  # noqa: E402
from a11y_toolkit.server import VERSION  # noqa: E402

# Reglas que el motor mide POR PÍXELES sobre el renderizado: su detección
# depende del entorno (renderizado de fuentes, escala del dispositivo), así
# que un par detectado en macOS puede no salir en ubuntu CON EL MISMO MOTOR.
# El cierre por caso las deja fuera (su comportamiento lo fija test_act_sprint_r
# con fixtures propios y navegador); la puerta las lista para que el salto sea
# visible.
ENV_SENSIBLES = ['oj04fd']

senales_a_reglas = collections.defaultdict(set)
for senal, pares in A.ACT_MAP.items():
    for rid, _nombre in pares:
        senales_a_reglas[senal].add(rid)

with tempfile.TemporaryDirectory(prefix='a11y-lock-') as salida:
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'act_report.py'),
                        '--repo', CLON, '--out-dir', salida],
                       capture_output=True, text=True, timeout=1200)
    assert r.returncode == 0, r.stdout[-300:] + r.stderr[-300:]
    informe = json.load(open(os.path.join(salida, 'act-implementation-report.json'),
                             encoding='utf-8'))['@graph']
casos = json.load(open(os.path.join(CLON, 'content-assets', 'wcag-act-rules',
                                    'testcases.json'), encoding='utf-8'))['testcases']

detectados = set()
for sujeto in informe[1:]:
    url = sujeto.get('source', '')
    for a in sujeto.get('assertions', []):
        resultado = a['result']['outcome'].rsplit(':', 1)[-1]
        if resultado != 'failed':
            continue
        for rid in senales_a_reglas.get(a['test'].get('title'), ()):
            por_par = next((c for c in casos if c['ruleId'] == rid and c['url'] == url), None)
            if por_par and por_par['expected'] == 'failed':
                detectados.add((rid, url))

commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=CLON,
                        capture_output=True, text=True).stdout.strip()
cierre = {
    'corpus_commit': commit,
    'engine_version': VERSION,
    'generated': date.today().isoformat(),
    'environment_sensitive': ENV_SENSIBLES,
    'pairs': sorted(detectados),
}
dest = ROOT / 'tests' / 'act_failures_locked.json'
dest.write_text(json.dumps(cierre, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print('act_lock_update: %d detecciones confirmadas cerradas (corpus %s, motor %s) → %s'
      % (len(detectados), commit[:12], VERSION, dest.relative_to(ROOT)))
