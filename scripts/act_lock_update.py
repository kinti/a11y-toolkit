#!/usr/bin/env python3
"""Regenera tests/act_failures_locked.json: el cierre por caso de la puerta de
precisión. Cada par (regla, caso) hoy detectado como fallo queda cerrado; la
puerta rompe si una detección confirmada deja de salir.

Corre 0ssw9k en WebKit, la misma configuración que la puerta y que la
medición publicada (en Chromium da 0/2 y no hay nada que cerrar).

Correr tras una MEJORA de cobertura (nuevas detecciones se añaden) o cuando el
corpus ACT cambie de commit (verifica el cambio a propósito). Jamás para tapar
una regresión: el diff del cierre se revisa en el commit.

Uso: A11Y_ACT_REPO=<clon> python3 scripts/act_lock_update.py
"""
import json
import os
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
CLON = os.environ.get('A11Y_ACT_REPO', '')

if not CLON or not os.path.isdir(CLON):
    print('act_lock_update: falta A11Y_ACT_REPO (clon del espejo GitHub)')
    sys.exit(1)

from a11y_toolkit.server import VERSION  # noqa: E402
import act_report  # noqa: E402  (evaluar_pares: la misma lectura que la puerta)

# Reglas que el motor mide POR PÍXELES sobre el renderizado: su detección
# depende del entorno (renderizado de fuentes, escala del dispositivo), así
# que un par detectado en macOS puede no salir en ubuntu CON EL MISMO MOTOR.
# El cierre por caso las deja fuera (su comportamiento lo fija test_act_sprint_r
# con fixtures propios y navegador); la puerta las lista para que el salto sea
# visible.
ENV_SENSIBLES = ['oj04fd']

with tempfile.TemporaryDirectory(prefix='a11y-lock-') as salida:
    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'act_report.py'),
                        '--repo', CLON, '--out-dir', salida,
                        '--scroll-browser', 'webkit'],
                       capture_output=True, text=True, timeout=1200)
    assert r.returncode == 0, r.stdout[-300:] + r.stderr[-300:]
    informe = json.load(open(os.path.join(salida, 'act-implementation-report.json'),
                             encoding='utf-8'))['@graph']
casos = json.load(open(os.path.join(CLON, 'content-assets', 'wcag-act-rules',
                                    'testcases.json'), encoding='utf-8'))['testcases']

act_report.automatic_pairs(informe, casos)
_fp, _perdidos, _evaluados, detectados, sin_id = act_report.evaluar_pares(informe, casos)
assert not sin_id, '%d aserciones sin identifier' % sin_id
assert not _fp, ('hay %d falsos positivos: arréglalos antes de cerrar (%s)'
                 % (len(_fp), ', '.join(_fp[:5])))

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
if not commit:
    raise ValueError('Cannot lock ACT results without the corpus revision')
if dest.exists():
    previous = json.loads(dest.read_text(encoding='utf-8'))
    if previous.get('corpus_commit') == commit:
        lost = set(map(tuple, previous['pairs'])) - detectados
        if lost:
            raise ValueError(f'Refusing to discard {len(lost)} confirmed ACT detections')
dest.write_text(json.dumps(cierre, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print('act_lock_update: %d detecciones confirmadas cerradas sobre %d pares '
      '(corpus %s, motor %s) → %s'
      % (len(detectados), _evaluados, commit[:12], VERSION, dest.relative_to(ROOT)))
