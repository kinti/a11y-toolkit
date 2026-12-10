#!/usr/bin/env python3
"""Humo del CLI: CADA subcomando de a11y.py ejecutado de verdad por subprocess.

Nació tras la revisión de solidificación de 2026-09: el dispatcher llevaba dos
versiones roto (import olvidado) y ninguna suite lo notó porque todas testean
el servidor. Este test ejecuta la vía pública real (python3 a11y.py …, que es
lo que instala el entry point a11ytoolkit) contra fixtures.
"""
import json
import os
import subprocess
import sys
from io import StringIO
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = None  # CLI runs as a module: python3 -m a11y_toolkit.a11y
FIX = os.path.join('/tmp', 'a11ycli_ok.html')
FIX_MAL = os.path.join('/tmp', 'a11ycli_mal.html')


def run(*args, stdin=None, cwd=ROOT):
    # fuera de ROOT, el paquete del repo debe ganar al instalado en site-packages
    env = None if cwd == ROOT else dict(os.environ, PYTHONPATH=ROOT)
    return subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11y', *args], cwd=cwd,
                          capture_output=True, text=True, timeout=180, input=stdin, env=env)


class Terminal(StringIO):
    def isatty(self):
        return True


sys.path.insert(0, ROOT)
from a11y_toolkit.a11y import _TERMINAL_ART, main  # noqa: E402

# The terminal banner goes to stderr, while stdout still carries valid JSON.
for columns, no_color in (('80', ''), ('80', '1'), ('40', '')):
    stdout, stderr = Terminal(), Terminal()
    with patch.dict(os.environ, COLUMNS=columns, NO_COLOR=no_color, TERM='xterm'), \
            patch.multiple(sys, stdin=Terminal(), stdout=stdout, stderr=stderr):
        assert main(['pair', '#767676', '#ffffff']) == 0
    assert abs(json.loads(stdout.getvalue())['ratio'] - 4.54) < 0.02
    banner = stderr.getvalue()
    assert banner.count('Achander by a11y.es') == 1
    assert (_TERMINAL_ART in banner) == (columns == '80')
    assert banner.startswith('\x1b[1;32m') == (not no_color)
    if not no_color:
        assert banner.endswith('\x1b[0m\n\n')


with open(FIX, 'w', encoding='utf-8') as f:
    f.write('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>T</title></head>'
            '<body><main><h1>Informe principal</h1><button>ok</button></main></body></html>')
with open(FIX_MAL, 'w', encoding='utf-8') as f:
    f.write('<!doctype html><html><head><meta name="viewport" content="width=device-width, '
            'user-scalable=no"><title></title></head><body><main><h1>Informe principal</h1>'
            '<img src="x.png"><input type="email" name="correo"></main></body></html>')

# 1. subcomandos puros (sin Playwright)
r = run('pair', '#767676', '#ffffff')
assert r.returncode == 0, r.stderr[-300:]
assert abs(json.loads(r.stdout)['ratio'] - 4.54) < 0.02
assert r.stderr == '', r.stderr
r = run('audit', '--file', FIX)
assert r.returncode == 0 and json.loads(r.stdout)['score'] == 100, r.stderr[-300:]
r = run('audit', '--file', FIX_MAL, '--lang', 'en')
signals = {h['signal'] for h in json.loads(r.stdout)['findings']}
assert {'img_no_alt', 'zoom_no', 'autocomplete', 'title_missing'} <= signals, signals
r = run('criterion', '2.5.8', '--lang', 'en')
assert r.returncode == 0 and 'Target Size' in r.stdout
r = run('criterion', '--signal', 'kbd_trap')
assert r.returncode == 0 and '2.1.2' in r.stdout and 'no-keyboard-trap' in r.stdout, r.stderr[-200:]
import tempfile
_d = tempfile.mkdtemp()
open(os.path.join(_d, 'AGENTS.md'), 'w').write('# My project\n\nSome rules.\n')
r = run('init', _d)
assert r.returncode == 0 and 'agent hook' in r.stdout, r.stderr[-200:]
_agents = open(os.path.join(_d, 'AGENTS.md')).read()
assert _agents.startswith('# My project') and 'Accessibility guardrails' in _agents
run('init', _d)
assert open(os.path.join(_d, 'AGENTS.md')).read().count('BEGIN a11y-toolkit') == 1
r = run('init', _d, '--check')
assert r.returncode == 0 and json.loads(r.stdout)['hook_present'] is True
print('INIT (AGENTS.md hook, merge, idempotente, --check) + criterion --signal ✓')

# 5.12: --changed (gate CI) — repo git temporal con modificada + nueva + css
import subprocess as _sp, tempfile as _tf
_d = _tf.mkdtemp()
def _git(*args):
    _sp.run(['git', '-C', _d] + list(args), capture_output=True, check=True)
_git('init', '-q'); _git('config', 'user.email', 't@t'); _git('config', 'user.name', 't')
open(os.path.join(_d, 'good.html'), 'w').write('<!doctype html><html lang="en"><head><title>G</title></head><body><main><h1>OK</h1></main></body></html>')
open(os.path.join(_d, 'bad.html'), 'w').write('<!doctype html><html><head><title>t</title></head><body><main><h1>B</h1></main></body></html>')
_git('add', '-A'); _git('commit', '-qm', 'init')
open(os.path.join(_d, 'bad.html'), 'a').write('<img src="x.png">')              # tracked modificada (sin alt)
open(os.path.join(_d, 'new.html'), 'w').write('<!doctype html><html><head><title>n</title></head><body><main><h1>N</h1><img src="n.png"></main></body></html>')  # untracked
open(os.path.join(_d, 'style.css'), 'w').write('body{}')                        # web-touched no auditable
r = run('audit', '--changed', '--lang', 'en', cwd=_d)
assert r.returncode == 2, (r.returncode, r.stdout[-300:])
_ch = json.loads(r.stdout)
assert _ch['files']['audited'] == 2 and _ch['files']['web_touched_not_auditable'] == ['style.css'], _ch['files']
assert _ch['blocking'] >= 2 and 'good.html' not in ' '.join(x['url'] for x in _ch['reports'])
# arreglado → exit 0
open(os.path.join(_d, 'bad.html'), 'w').write('<!doctype html><html lang="en"><head><title>t</title></head><body><main><h1>B</h1><img src="x.png" alt=""></main></body></html>')
open(os.path.join(_d, 'new.html'), 'w').write('<!doctype html><html lang="en"><head><title>n</title></head><body><main><h1>N</h1><img src="n.png" alt=""></main></body></html>')
r = run('audit', '--changed', '--lang', 'en', cwd=_d)
assert r.returncode == 0 and json.loads(r.stdout)['blocking'] == 0, r.stdout[-300:]
print('AUDIT --changed (CI gate: exit 2/0, untracked cubiertos, css listado) ✓')

_git('add', '-A'); _git('commit', '-qm', 'clean files')
_git('config', 'core.quotePath', 'true')
_names = ('catálogo.html', 'página\tnueva.html')
for _name in _names:
    with open(os.path.join(_d, _name), 'w', encoding='utf-8') as _file:
        _file.write('<html lang="en"><head><title>Fixture</title></head>'
                    '<body><main><h1>Fixture</h1><img src="picture.png"></main></body></html>')
_git('add', '--', _names[0])
r = run('audit', '--changed', '--lang', 'en', cwd=_d)
_unicode = json.loads(r.stdout)
assert r.returncode == 2 and _unicode['files']['audited'] == 2, _unicode
assert {page['url'] for page in _unicode['reports']} == set(_names), _unicode
print('AUDIT --changed: Git staged and untracked paths with accents and tabs ✓')
r = run('badge', '--score', '90', '--lang', 'en')
assert r.returncode == 0 and r.stdout.startswith('<svg') and '90/100' in r.stdout
r = run('fix', '--file', FIX_MAL, '--lang', 'es', '--title', 'T', '-o', os.path.join('/tmp', 'cli_fixed.html'))
assert r.returncode == 0, r.stderr[-300:]
fx = json.loads(r.stdout)
assert sorted(a['signal'] for a in fx['applied']) == ['autocomplete', 'lang_missing', 'title_missing', 'zoom_no']
r = run('sarif', '--file', FIX_MAL, '-o', os.path.join('/tmp', 'cli.sarif'))
assert r.returncode == 0 and os.path.exists(os.path.join('/tmp', 'cli.sarif'))
# budget: init desde audit por stdin + comparación
aud = subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11yaudit', '--file', FIX_MAL], cwd=ROOT,
                     capture_output=True, text=True, timeout=60).stdout
r = run('budget', '--init', stdin=aud)
assert r.returncode == 0 and 'signals' in r.stdout, r.stderr[-300:]
with open(os.path.join('/tmp', 'cli_budget.json'), 'w') as f:
    f.write(r.stdout)
with open(os.path.join('/tmp', 'cli_audit.json'), 'w') as f:
    f.write(aud)
r = run('budget', '--budget', os.path.join('/tmp', 'cli_budget.json'),
        '--audit', os.path.join('/tmp', 'cli_audit.json'))
assert r.returncode == 0 and json.loads(r.stdout)['ok'] is True

# 2. subcomandos con Playwright (se omiten sin él)
try:
    import playwright  # noqa: F401
    TIENE_PW = True
except ImportError:
    TIENE_PW = False

if TIENE_PW:
    r = run('reflow', 'file://' + FIX)
    assert r.returncode == 0 and json.loads(r.stdout)['mode'] == 'reflow', r.stderr[-300:]
    r = run('kbd', 'file://' + FIX)
    assert r.returncode == 0 and json.loads(r.stdout)['mode'] == 'keyboard', r.stderr[-300:]
    r = run('scroll', 'file://' + FIX)
    assert r.returncode == 0 and 'mode' in json.loads(r.stdout), r.stderr[-300:]
else:
    print('SKIP reflow/kbd/scroll: Playwright no instalado')

r = run('evidence', '/tmp/cli_audit.json', '-o', os.path.join('/tmp', 'cli_pack.json'))
assert r.returncode == 0, r.stderr[-300:]
pk = json.loads(r.stdout)
assert pk['sha256'] and 4 <= pk['summary']['manual-only'] <= 8  # genuinely human-only criteria  # shrank from 27 as signals landed

# 3. seguridad: nada de lo que escribe este toolkit es vector de inyección
from a11y_toolkit.a11yfix import autofix  # noqa: E402
from a11y_toolkit.a11ybadge import badge  # noqa: E402
mal = autofix('<html><head><title></title></head><body></body></html>',
              title='x</title><script>alert(1)</script>')
assert '<script>' not in mal['fixed_html'], 'XSS vía title'
mal2 = autofix('<html><head><title>t</title></head><body></body></html>',
               lang='es" onclick="evil')
assert 'onclick' not in mal2['fixed_html'], 'rompe atributo vía lang'
b = badge(90, date='2026"><script>x</script>')
assert '<script>' not in b and '<' not in b[b.find('2026'):b.find('2026') + 20], 'inyección SVG vía fecha'

# 4. la afirmación del README («51 de 55 A/AA») queda clavada CONTRA el catálogo
from a11y_toolkit.a11yaudit import CRIT  # noqa: E402
from a11y_toolkit.a11ycrit import _C  # noqa: E402
# 18-nov (lección del release): CRIT lleva 52 criterios PERO 3.2.5 es AAA (el
# bonus blank_no_warning): el claim del README cuenta SOLO A/AA. Se clava la
# partición real, no len(): los rangos compactos del README escondieron un
# 1.4.12 fantasma (listado sin señal) durante semanas.
_aa = {k for k, v in _C.items() if v[0] in ('A', 'AA')}
_cubiertos = set(CRIT['es']) & _aa
assert len(_aa) == 55 and len(_cubiertos) == 52 and len(_aa - _cubiertos) == 3, \
    f'partición A/AA: 55={len(_aa)}, cubiertos={len(_cubiertos)}, faltan={sorted(_aa - _cubiertos)}'
assert len(CRIT['es']) == 54, f'CRIT perdió el bonus AAA (3.2.5 + 2.3.3): {len(CRIT["es"])}'

print('CLI SMOKE OK ✓ (todos los subcomandos, inyección bloqueada, 26 criterios verificados)')

# ── star nudge: una vez por máquina, stderr, jamás en CI, silenciable ────────
# (revisión 31-oct: el gate explícito se descartó — sería starjacking con
# extra pasos; lo ético máximo es el aviso post-valor, una vez, no bloqueante)
_tmp_nudge = tempfile.mkdtemp()
_env_nudge = dict(os.environ, PYTHONPATH=ROOT, TMPDIR=_tmp_nudge)
_del_env = {k: _env_nudge.pop(k) for k in ('A11Y_NO_STAR_NUDGE', 'CI',
            'GITHUB_ACTIONS', 'GITLAB_CI', 'CONTINUOUS_INTEGRATION', 'TF_BUILD')
            if k in _env_nudge}
_nudge_out = os.path.join(_tmp_nudge, 'fixed.html')

_r1 = subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11y', 'fix', '--file', FIX,
                      '-o', _nudge_out], capture_output=True, text=True,
                     timeout=180, env=_env_nudge)
assert _r1.returncode == 0 and 'star helps other auditors' in _r1.stderr, _r1.stderr[-200:]
_j = json.loads(_r1.stdout)   # el stdout JSON queda LIMPIO: el aviso va a stderr
assert _j.get('file') == _nudge_out
_r2 = subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11y', 'fix', '--file', FIX,
                      '-o', _nudge_out + '.2'], capture_output=True, text=True,
                     timeout=180, env=_env_nudge)
assert 'star helps' not in _r2.stderr, 'el aviso se repite (marcador no funciona)'
_env_silent = dict(_env_nudge, A11Y_NO_STAR_NUDGE='1', TMPDIR=tempfile.mkdtemp())
_r3 = subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11y', 'fix', '--file', FIX,
                      '-o', os.path.join(_tmp_nudge, 'fixed3.html')], capture_output=True,
                     text=True, timeout=180, env=_env_silent)
assert 'star helps' not in _r3.stderr, 'A11Y_NO_STAR_NUDGE no silencia'
_env_ci = dict(_env_nudge, CI='1', TMPDIR=tempfile.mkdtemp())
_r4 = subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11y', 'fix', '--file', FIX,
                      '-o', os.path.join(_tmp_nudge, 'fixed4.html')], capture_output=True,
                     text=True, timeout=180, env=_env_ci)
assert 'star helps' not in _r4.stderr, 'el aviso no debe disparar en CI'
print('STAR NUDGE OK ✓ (una vez por máquina, stderr limpio para JSON, silenciable, CI mudo)')

# ── badge hardening (revisión externa 4-nov): comillas, orden escape, brand ──
import xml.etree.ElementTree as _ET                                     # noqa: E402
_b_q = badge(90, scope='x" onload="evil')
assert 'onload="evil' not in _b_q, 'payload con comilla rompe el aria-label'
_start = _b_q.find('aria-label="') + len('aria-label="')
_val = _b_q[_start:_b_q.find('"', _start)]
assert 'evil' in _val and '&quot;' in _val and '"' not in _val, \
    'la comilla viaja escapada DENTRO del atributo'
_ET.fromstring(_b_q)   # strict XML: la inyección no rompe el documento
_b_amp = badge(90, scope='&' * 25)   # 25 '&': la truncación no puede cortar una entidad
_ET.fromstring(_b_amp)
assert '&amp;' in _b_amp, 'el & del scope viaja escapado'
# límite 60: cortar DESPUÉS de escapar dejaba una entidad a medias (&am) o un
# doble-escape (&amp;amp;) — ahora se trunca primero y se escapa UNA vez
_b_cut = badge(90, scope='x' * 52 + '&' * 8)
_ET.fromstring(_b_cut)
_cut_start = _b_cut.find('aria-label="') + len('aria-label="')
_cut_val = _b_cut[_cut_start:_b_cut.find('"', _cut_start)]
assert _cut_val.count('&amp;') == 8 and '&amp;amp;' not in _b_cut, \
    'entidad cortada a medias o doble escape en la truncación'
_b_brand = badge(90, brand='A<B&C')
_ET.fromstring(_b_brand)
assert '&lt;B&amp;C' in _b_brand, 'el brand se interpola escapado'
import a11y_toolkit.a11ybadge as _bm                                    # noqa: E402
assert not hasattr(_bm, '_color'), 'el _color muerto a nivel de módulo no vuelve'
print('BADGE HARDENING OK ✓ (payload de comilla contenido, sin entidades cortadas, '
      'brand escapado, XML estricto, sin _color muerto)')

# ── 5.26.1: subcomandos del README hechos reales + criterio exit 1 en error ──
# criteria = alias de criterion; --standard/--target/--json ya no se ignoran
r = run('criteria', '--list', '--level', 'AA', '--new-in', '2.2')
assert r.returncode == 0 and json.loads(r.stdout)['count'] == 4, r.stderr[-300:]
r = run('criteria', '--list', '--standard', 'en301549', '--target', 'documents', '--json')
d = json.loads(r.stdout)
assert r.returncode == 0 and all('clause' in c for c in d['criteria']), d['criteria'][:2]
assert d['criteria'][0]['clause'].startswith('10.'), d['criteria'][0]['clause']  # target documents
# error de lookup → exit 1 (antes 0), y bilingüe
r = run('criterion', '9.9.9')
assert r.returncode == 1 and 'unknown criterion' in r.stdout, (r.returncode, r.stdout[-200:])
r = run('criterion', '--signal', 'zzz_noexiste', '--lang', 'en')
assert r.returncode == 1 and 'unknown signal' in r.stdout
r = run('criterion', '--signal', 'zzz_noexiste', '--lang', 'es')
assert r.returncode == 1 and 'señal desconocida' in r.stdout

# wizard por stdin canalizado (--file: sin red) — registrado en el hub
_wd = tempfile.mkdtemp()
r = run('wizard', '--file', FIX, '--lang', 'en', '-o', os.path.join(_wd, 'scope.json'),
        stdin='1\n2\nn\n')
assert r.returncode == 0 and os.path.exists(os.path.join(_wd, 'scope.json')), \
    (r.returncode, r.stdout[-300:], r.stderr[-300:])

# dom: el score_note del estático lo anuncia; hover: el README lo anuncia
if TIENE_PW:
    r = run('dom', 'file://' + FIX)
    assert r.returncode == 0 and json.loads(r.stdout)['mode'] == 'rendered', r.stderr[-300:]
else:
    r = run('dom', 'file://' + FIX)
    assert r.returncode == 1 and 'Playwright not installed' in r.stdout, r.stdout[-200:]
    r = run('hover', 'file://' + FIX)
    assert r.returncode == 1 and 'Playwright not installed' in r.stdout, r.stdout[-200:]
    print('SKIP dom/hover rendered: Playwright no instalado — camino limpio verificado')

# init: BEGIN sin END ya no lanza ValueError (merge_block) — mensaje claro
from a11y_toolkit import a11yinit  # noqa: E402
_md = tempfile.mkdtemp()
with open(os.path.join(_md, 'AGENTS.md'), 'w') as f:
    f.write('# Proyecto\n\n' + a11yinit.MARKER_BEGIN + '\nfragmento huérfano\n')
r = run('init', _md)
assert r.returncode == 0 and 'BEGIN without END' in r.stdout, (r.returncode, r.stdout[-200:])
_txt = open(os.path.join(_md, 'AGENTS.md')).read()
assert 'fragmento huérfano' in _txt and _txt.count(a11yinit.MARKER_END) == 1
print('HUB 5.26.1 OK ✓ (criteria/wizard/hover/dom reales, criterio exit 1, init sin crash)')

# ── badge predica con el ejemplo: la paleta por defecto pasa AA consigo misma ──
from a11y_toolkit import contrast as _ct
from a11y_toolkit.a11ybadge import _COLORS as _PAL
for _th, _c in _PAL:
    _r = _ct.pair(_c, '#ffffff')['ratio']
    assert _r >= 4.5, f'badge color {_c} (≥{_th}) no pasa AA con texto blanco: {_r}'
print('badge: paleta por defecto AA (4.5:1 con blanco) ✓')

# ── 5.35.5: el CLI escribe siempre UTF-8 (discusión #1: Windows redirigido) ──
# En Windows una tubería o un `> informe.json` heredan la página de códigos
# antigua del sistema (cp949, cp1252): el signo menos de score_note mataba la
# ejecución a mitad del informe. Se simula la condición REAL: las tres
# corrientes son tuberías cp949 y el proceso NO lleva PYTHONIOENCODING.
_LEGACY = (
    "import io, sys\n"
    "sys.stdin = io.TextIOWrapper(sys.stdin.detach(), encoding='cp949')\n"
    "sys.stdout = io.TextIOWrapper(sys.stdout.detach(), encoding='cp949')\n"
    "sys.stderr = io.TextIOWrapper(sys.stderr.detach(), encoding='cp949')\n"
    "from a11y_toolkit import a11y\n"
    "sys.exit(a11y.main(sys.argv[1:]))\n")
_sin_io = {k: v for k, v in os.environ.items() if k != 'PYTHONIOENCODING'}
r = subprocess.run([sys.executable, '-c', _LEGACY, 'audit', '--file', FIX], cwd=ROOT,
                   capture_output=True, timeout=180, env=_sin_io)
assert r.returncode == 0, (r.returncode, r.stderr.decode('utf-8', 'replace')[-400:])
_bytes_utf8 = r.stdout                                   # antes: UnicodeEncodeError '\u2212'
assert '\u2212' in json.loads(_bytes_utf8.decode('utf-8'))['score_note']

# la entrada estándar también: `audit | wcag3 --from-audit -` leía bytes UTF-8
# como cp949 y moría en la lectura
r = subprocess.run([sys.executable, '-c', _LEGACY, 'wcag3', '--from-audit', '-'], cwd=ROOT,
                   input=_bytes_utf8, capture_output=True, timeout=180, env=_sin_io)
assert r.returncode == 0, (r.returncode, r.stderr.decode('utf-8', 'replace')[-400:])

# PYTHONIOENCODING explícito es decisión del usuario: se respeta su codificación
# y un carácter sin codificar sale escapado en vez de matar la ejecución
r = subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11y', 'audit', '--file', FIX],
                   cwd=ROOT, capture_output=True, timeout=180,
                   env=dict(os.environ, PYTHONIOENCODING='cp949'))
assert r.returncode == 0, r.stderr.decode('utf-8', 'replace')[-400:]
_explicito = r.stdout.decode('cp949')                   # sigue siendo cp949
assert '\\u2212' in _explicito and '\u2212' not in _explicito
print('CLI UTF-8: pipe cp949 sin PYTHONIOENCODING sale en UTF-8; explícito se respeta y no es fatal ✓')
