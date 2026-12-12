#!/usr/bin/env python3
"""Sincronización pineada con las specs ARIA del W3C (patrón corpus ACT).

El motor es stdlib y determinista por release: JAMÁS consulta la red en
producción. «Sincronizar con aria» = congelar las tablas oficiales en
`corpus/aria/` a un commit concreto y verificar la PARIDAD contra las tablas
transcritas a mano del motor (`tests/test_aria_sync.py`); cuando upstream se
mueve, la puerta de CI se pone roja y el diff dice qué cambió.

Fuentes (SOLO el espejo GitHub, jamás w3.org — política de servicio):
- w3c/aria `common/script/roleInfo.js`: JSON oficial generado por su
  workflow; 100 roles con jerarquía y propiedades (flags required/disallowed)
- w3c/aria `index.html` + w3c/html-aria `index.html`: semántica implícita
  por elemento, parseado con NUESTRO HTMLParser (cero dependencias)

Uso:
  aria_sync.py --update              # pinea HEAD de ambos repos, reescribe corpus/aria
  aria_sync.py                       # verifica el snapshot contra su MANIFEST
"""
import argparse
import hashlib
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'corpus' / 'aria'
SOURCES = {
    'aria': {
        'repo': 'https://github.com/w3c/aria',
        'files': [('common/script/roleInfo.js', 'roleinfo')],
    },
    'html-aria': {
        'repo': 'https://github.com/w3c/html-aria',
        'files': [('index.html', 'html-aria-raw')],
    },
}
RAW = 'https://raw.githubusercontent.com/%s/%s/%s'


def _fetch(url):
    # UNA petición por fichero, sin reintentos: la política de servicio manda
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode('utf-8')


def _remote_head(repo):
    out = _fetch('https://api.github.com/repos/%s/commits/HEAD' % repo)
    return json.loads(out)['sha']


def _js_literal_to_json(text):
    """roleInfo.js es un literal JS: claves sin comillas y comas colgantes."""
    cuerpo = text[text.index('{'):]
    cuerpo = re.sub(r'^(\s*)([A-Za-z_][\w-]*)\s*:', r'\1"\2":', cuerpo, flags=re.M)
    cuerpo = re.sub(r',(\s*[}\]])', r'\1', cuerpo)
    return json.loads(cuerpo.rstrip().rstrip(';'))


def distill_roleinfo(text):
    """Proyección del JSON oficial a lo que la paridad necesita: jerarquía,
    sinónimos, propiedades REQUERIDAS y PROHIBIDAS por rol."""
    full = _js_literal_to_json(text)
    out = {}
    for role, info in full.items():
        required, disallowed = [], []
        for p in info.get('allprops', []):
            name = p.get('name')
            if not name:
                continue
            if p.get('required'):
                required.append(name)
            if p.get('disallowed'):
                disallowed.append(name)
        out[role] = {
            'parents': info.get('parentRoles', []),
            **({'synonyms': info['synonymRoles']} if info.get('synonymRoles') else {}),
            **({'required': sorted(required)} if required else {}),
            **({'disallowed': sorted(disallowed)} if disallowed else {}),
        }
    return {'format': 'aria-sync/1', 'roles': out}


# — html-aria: las tablas de semántica implícita, con NUESTRO parser —
from html.parser import HTMLParser  # noqa: E402


class _TableParser(HTMLParser):
    """Filas de las tablas de index.html; el markup de código del W3C
    (`[^el^]` en el texto) se conserva y se limpia al extraer el elemento.
    El texto de los ENLACES se marca («…»): el rol implícito real siempre va
    enlazado a su definición y la prosa puede mencionar roles ajenos antes
    (la fila de li menciona role=list antes del listitem que la define)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self._row, self._cell = [], None, None
        self._in_a = 0

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self._row = []
        elif tag == 'a':
            self._in_a += 1
        elif tag in ('td', 'th') and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag == 'a':
            self._in_a = max(0, self._in_a - 1)
        elif tag in ('td', 'th') and self._cell is not None:
            self._row.append(' '.join(''.join(self._cell).split()))
            self._cell = None
        elif tag == 'tr' and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._cell is not None:
            if self._in_a:
                self._cell.append('«' + data + '»')
            else:
                self._cell.append(data)


_ELEMENTO = re.compile(r'\[\^([\w-]+)\^]')


def distill_html_aria(text):
    """`[^button^]` → {'implicit': 'button', 'allowed_raw': '…'} por fila.

    `allowed_raw` se conserva tal cual (con el markup de código del W3C):
    es la columna de referencia para quien lea el diff de un sync; la paridad
    del motor usa `implicit` (el rol ENLAZADO a su definición; la prosa puede
    mencionar otros roles antes). Las filas agrupadas («h1 to h6») se
    expanden a una clave por elemento; las variantes («img with empty alt»)
    viven bajo su propia clave para no pisar la fila principal."""
    p = _TableParser()
    p.feed(text)
    out = {}
    for row in p.rows:
        if len(row) < 2 or row[0].startswith('HTML element'):
            continue
        spec = row[0]
        elems = _ELEMENTO.findall(spec)
        if elems:
            base = elems[0]
        else:
            m = re.search(r'`?([\w-]+)\s+to\s+([\w-]+)`?', spec)
            if not m:
                continue
            base = m.group(1)          # «h1 to h6»: una clave por elemento
            # expandir debajo
        variante = 'with' in spec or 'without' in spec or 'type=' in spec.lower()
        claves = []
        if len(elems) > 1 or (' to ' in spec and not elems):
            m2 = re.search(r'`?([\w-]+)\s+to\s+([\w-]+)`?', spec)
            if m2 and m2.group(1)[:-1] == m2.group(2)[:-1]:
                pref = m2.group(1)[:-1]
                claves = [pref + c for c in '123456789']
        if not claves:
            if variante:
                slug = re.sub(r'[^\w]+', '-', spec.split('with')[-1] if 'with' in spec
                              else spec).strip('-')[:28].lower()
                claves = ['%s (%s)' % (base, slug)]
            else:
                claves = [base]
        implicit = None
        # «img or image»: el primero es el rol, el segundo su sinónimo oficial;
        # el texto del enlace puede llevar sus backticks de código dentro
        m = re.search(r'role[=:]\s*«\s*`?\s*([\w-]+)(?:\s+or\s+[\w` -]+)?[\s`]*»', row[1])
        if m:
            implicit = m.group(1)
        else:
            m = re.search(r'role[=:]`\s*«?([\w-]+)', row[1])
            if m:
                implicit = m.group(1)
        for clave in claves:
            out[clave] = {'spec': spec, 'implicit': implicit,
                          'allowed_raw': row[2] if len(row) > 2 else ''}
    return {'format': 'aria-sync/1', 'elements': out}


def _sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def update():
    DEST.mkdir(parents=True, exist_ok=True)
    manifest = {'format': 'aria-sync/1', 'date': date.today().isoformat(),
                'sources': {}, 'files': {}}
    for repo_key, spec in SOURCES.items():
        repo_path = spec['repo'].replace('https://github.com/', '')
        head = _remote_head(repo_path)
        manifest['sources'][repo_key] = {'repo': spec['repo'], 'commit': head}
        for path, stem in spec['files']:
            raw = _fetch(RAW % (repo_path, head, path))
            if stem == 'roleinfo':
                distilled = distill_roleinfo(raw)
            elif stem == 'html-aria-raw':
                distilled = distill_html_aria(raw)
                stem = 'html-aria'
            else:
                raise SystemExit('fuente sin destilar: %s' % stem)
            body = json.dumps(distilled, ensure_ascii=False, indent=1,
                              sort_keys=True) + '\n'
            (DEST / (stem + '.json')).write_text(body, encoding='utf-8')
            manifest['files'][stem + '.json'] = _sha256(body)
            print('%s: %s (%d entradas)' % (repo_key, stem,
                                            len(distilled.get('roles') or distilled.get('elements'))))
    (DEST / 'MANIFEST.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + '\n',
        encoding='utf-8')
    print('corpus/aria actualizado al pin %s' %
          ', '.join('%s@%s' % (k, v['commit'][:10]) for k, v in manifest['sources'].items()))


def verify():
    """El snapshot local casa con su MANIFEST (lo usa la suite, sin red)."""
    manifest = json.loads((DEST / 'MANIFEST.json').read_text(encoding='utf-8'))
    problemas = []
    for name, digest in manifest['files'].items():
        path = DEST / name
        if not path.is_file():
            problemas.append('falta %s' % name)
            continue
        if _sha256(path.read_text(encoding='utf-8')) != digest:
            problemas.append('%s no casa con el MANIFEST (¿edición a mano?)' % name)
    if problemas:
        print('aria_sync: %s' % '; '.join(problemas))
        return 1
    print('aria_sync: snapshot íntegro (pin %s)' %
          ', '.join('%s@%s' % (k, v['commit'][:10]) for k, v in manifest['sources'].items()))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--update', action='store_true',
                    help='pinea HEAD de las fuentes y reescribe corpus/aria')
    a = ap.parse_args()
    if a.update:
        update()
        return 0
    return verify()


if __name__ == '__main__':
    sys.exit(main())
