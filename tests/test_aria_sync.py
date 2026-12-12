#!/usr/bin/env python3
"""Paridad contra las specs ARIA del W3C, pineadas en corpus/aria.

El snapshot se congela a commits concretos de w3c/aria (roleInfo.js, el JSON
oficial que genera su workflow) y w3c/html-aria (semántica implícita por
elemento). La deriva de las tablas transcritas a mano era arqueología
(revisión axe 11-dic: role="text", abstractos, etiquetables); con esto es un
rojo con diff. Nada se actualiza solo: scripts/aria_sync.py --update mueve el
pin a propósito y el diff se revisa en el commit.

Divergencias INTENCIONALES del motor, todas con su porqué:
- aceptamos 2 roles del borrador ARIA 1.3 que los autores de páginas ya usan;
- los roles ABSTRACTOS cuentan como desconocidos (decisión de la 5.58.0);
- el motor EXIGE 3 atributos que la 1.2 deja como soportados-no-requeridos;
- el motor asigna implícito meter al elemento (html-aria lista el elemento
  sin rol correspondiente); se usa para el nombre y los atributos requeridos.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import (  # noqa: E402
    _GRAPHICS_ROLES, _IMPLICIT_ROLE, _IMPLICIT_ROLE_FIXED, _INPUT_ROLE,
    _ROLE_REQUIRED, _ROLES_ARIA)

ROLEINFO = json.load(open(os.path.join(ROOT, 'corpus', 'aria', 'roleinfo.json'),
                          encoding='utf-8'))['roles']
HTML_ARIA = json.load(open(os.path.join(ROOT, 'corpus', 'aria', 'html-aria.json'),
                           encoding='utf-8'))['elements']

# ARIA 1.3 (borrador): searchfield ya se usa en la web real y text se aceptó
# en la ronda del oráculo axe (5.58.0). Si la 1.3 se publican y roleInfo los
# trae, esta lista debe vaciarse.
ROLES_BORRADOR_13 = {'searchfield', 'text'}

# La spec los define solo para herencia: un role="command" en una página es
# un error de autor, no un rol que validar (5.58.0).
ABSTRACTOS = {'command', 'composite', 'input', 'landmark', 'range', 'roletype',
              'section', 'sectionhead', 'select', 'structure', 'widget', 'window'}

# La 1.2 deja estos como soportados-no-requeridos; el motor los exige porque
# sin ellos el control no comunica su estado (árbol accesible incompleto).
MAS_ESTRICTO = {
    'combobox': ('aria-controls',),   # sin referencia al popup no hay relación
    'scrollbar': ('aria-controls',),  # ídem: contenido que controla
    'treeitem': ('aria-selected',),   # sin selección, el árbol no comunica
}

failures = []


def check(name, ok, detail=''):
    print(('  ✓ ' if ok else '  ✗ ') + name + ((' — %s' % detail) if detail and not ok else ''))
    if not ok:
        failures.append(name)


# 0. el snapshot casa con su MANIFEST (sin red: hashes locales)
r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'aria_sync.py')],
                   capture_output=True, text=True, timeout=60)
check('snapshot íntegro contra MANIFEST', r.returncode == 0, r.stdout.strip())

upstream = set(ROLEINFO)
sinonimos = {s for v in ROLEINFO.values() for s in v.get('synonyms', [])}

# 1. cada rol que el motor valida existe upstream (o es borrador documentado)
sin_amparo = _ROLES_ARIA - upstream - sinonimos - ROLES_BORRADOR_13
check('todos los roles del motor existen en roleInfo (o son borrador 1.3 documentado)',
      not sin_amparo, 'sin amparo: %s' % sorted(sin_amparo))

# 2. lo único que upstream tiene y el motor no son los abstractos, EXACTOS
no_motor = upstream - _ROLES_ARIA - _GRAPHICS_ROLES
check('los roles de upstream ausentes del motor son EXACTAMENTE los abstractos',
      no_motor == ABSTRACTOS,
      'extra: %s | faltan: %s' % (sorted(no_motor - ABSTRACTOS), sorted(ABSTRACTOS - no_motor)))

# 3. atributos requeridos: nada exigido fuera de lo upstream + excepciones
for role, props in sorted(_ROLE_REQUIRED.items()):
    base = set(ROLEINFO.get(role, {}).get('required', []))
    estrictos = set(MAS_ESTRICTO.get(role, ()))
    fuera = set(props) - base - estrictos
    check('requeridos de %s amparados por roleInfo (o excepción documentada)' % role,
          not fuera, 'sin amparo: %s' % sorted(fuera))

# 4. semántica implícita: elemento → rol, contra la tabla de html-aria
tabla = dict(_IMPLICIT_ROLE)
tabla.update(_IMPLICIT_ROLE_FIXED)
EXCEPCIONES_IMPLICITO = {
    # html-aria lista el elemento sin rol correspondiente; el motor lo trae
    # porque la pila de nombres y los atributos requeridos se deciden por rol
    'meter': 'meter',
}
for tag, role in sorted(tabla.items()):
    esperado = EXCEPCIONES_IMPLICITO.get(tag, role)
    up = (HTML_ARIA.get(tag) or {}).get('implicit')
    check('implícito de <%s>: %s' % (tag, esperado), up == esperado,
          'upstream dice %r' % up)

# 5. inputs por tipo: los que html-aria declara, amparados
for itype, role in sorted(_INPUT_ROLE.items()):
    up = (HTML_ARIA.get('input (type=%s)' % itype) or {}).get('implicit')
    if up is not None:
        check('implícito de input type=%s: %s' % (itype, role), up == role,
              'upstream dice %r' % up)

if failures:
    print('ARIA SYNC: %d fallos — %s' % (len(failures), failures))
    sys.exit(1)
print('ARIA SYNC OK ✓ (roles amparados por roleInfo %s, abstractos exactos, '
      'requeridos e implícitos contra html-aria %s; pin en corpus/aria/MANIFEST.json)'
      % (sorted(ROLEINFO)[0] + '…%d roles' % len(ROLEINFO),
         '…%d elementos' % len(HTML_ARIA)))
