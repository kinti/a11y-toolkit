#!/usr/bin/env python3
"""Precisión frente a la referencia conductual axe-core (4.14.1).

Cubre las causas raíz documentadas en docs/PRECISION.md:
  - presupuesto de candidatos y cobertura declarada
  - totales reales separados de los ejemplos recortados
  - contraste contado por ELEMENTOS, no por grupos fg/bg
  - estructura de listas de descripción (<dl>/<dt>/<dd>)
  - aplicabilidad y geometría de target-size (círculo de 24 px)
  - aria-hidden solo si el descendiente entra de verdad en la tabulación
  - foco tapado con evidencia (elementFromPoint), no por geometría de header

El pase renderizado se auto-omite si Playwright no está instalado.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_html          # noqa: E402
from a11y_toolkit.a11ydom import audit_dom_url        # noqa: E402

PAGE = '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{t}</title>{css}</head><body>{body}</body></html>'


def _finding(rep, signal):
    return next((h for h in rep.get('findings', []) if h['signal'] == signal), None)


def _write(tmpdir, name, body, css=''):
    path = os.path.join(tmpdir, name + '.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(PAGE.format(t=name, css=css, body=body))
    return 'file://' + path


# ── 1. <dl> estático: grupos, div envolvente, hijos ilegales ────────────────
def _dl(body):
    rep = audit_html(PAGE.format(t='dl', css='', body=body))
    return _finding(rep, 'dl_structure')


assert _dl('<dl><dt>A</dt><dd>a</dd></dl>') is None
assert _dl('<dl><div><dt>A</dt><dd>a</dd></div></dl>') is None
assert _dl('<dl><dt>A<dd>a<dt>B<dd>b</dl>') is None          # cierre implícito
for _bad in ('<dl><dt>A</dt></dl>', '<dl><dd>a</dd></dl>',
             '<dl><p>x</p><dt>A</dt><dd>a</dd></dl>',
             '<dl><dd>a</dd><dt>A</dt><dd>b</dd></dl>'):
    _f = _dl(_bad)
    assert _f and _f.get('count') == 1, (_bad, _f)
print('1. dl_structure: grupos válidos, div envolvente y cierres implícitos; '
      'dt sin dd, dd sin dt e hijos ilegales acusan ✓')

# ── 2. presupuesto de candidatos: 650 enlaces, el último sin nombre ──────────
try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP test_precision_axe renderizado: Playwright no instalado')
    sys.exit(0)

import tempfile  # noqa: E402

_tmp = tempfile.mkdtemp(prefix='a11y_precision_')

# 1b. la misma estructura <dl> en el pase renderizado
_rep = audit_dom_url(_write(
    _tmp, 'dl_render',
    '<dl><dt>A</dt></dl><dl><div><dt>B</dt><dd>b</dd></div></dl>'), lang='en')
_f = _finding(_rep, 'dl_structure')
assert _f and _f.get('count') == 1, _rep.get('summary')
print('1b. dl_structure también en el pase renderizado: dt sin dd acusa, '
      'div envolvente válido ✓')

_links = ''.join('<a href="#x%d">ok</a> ' % i for i in range(649))
_rep = audit_dom_url(_write(
    _tmp, 'links650',
    _links + '<a href="#last"><span aria-hidden="true" style="display:inline-block;'
             'width:12px;height:12px"></span></a>'), lang='en')
_f = _finding(_rep, 'ctrl_name')
assert _f and _f.get('count') == 1, _rep.get('summary')
_cov = [c for c in (_rep.get('coverage') or [])
        if 'a[href]' in c.get('selector', '') and 'button' in c.get('selector', '')]
assert _cov and _cov[0]['found'] >= 650 and not _cov[0]['truncated'], _cov
print('2. 650 enlaces: el último sin nombre se detecta; coverage declara found>=650 '
      'sin truncar (el tope de 600 ya no oculta) ✓')

# ── 3. 40 imágenes sin alt: count real, ejemplos recortados ─────────────────
_rep = audit_dom_url(_write(_tmp, 'imgs40', ''.join('<img src="x%d.png">' % i
                                                   for i in range(40))), lang='en')
_f = _finding(_rep, 'img_no_alt')
assert _f and _f.get('count') == 40, _f
assert len(_f.get('examples') or []) <= 6, _f
print('3. 40 imágenes sin alt: count=40 y examples<=6 (total y presentación separados) ✓')

# ── 4. contraste: 3 elementos del MISMO par fg/bg cuentan 3, no 1 grupo ─────
_p = '<p style="color:#999;background:#fff">same failing pair</p>'
_rep = audit_dom_url(_write(_tmp, 'contrast3', _p * 3), lang='en')
_f = _finding(_rep, 'contrast_fail')
assert _f and _f.get('count') == 3, _f
print('4. contraste: count=3 elementos del mismo par (antes count=1 grupo) ✓')

# ── 5. target-size: círculo de 24, separación e inline ──────────────────────
_m = '<style>.t{width:20px;height:20px;padding:0;border:0}</style>'
_rep = audit_dom_url(_write(_tmp, 'target_gap0',
                            _m + '<button class="t">a</button><button class="t">b</button>'),
                     lang='en')
_f = _finding(_rep, 'target_small')
assert _f and _f.get('count') == 2, _f
assert all('spacing' in e for e in _f.get('examples') or []), _f
_rep = audit_dom_url(_write(_tmp, 'target_gap30',
                            _m + '<button class="t">a</button>'
                                 '<button class="t" style="margin-left:30px">b</button>'),
                     lang='en')
assert _finding(_rep, 'target_small') is None, _rep.get('summary')
_rep = audit_dom_url(_write(_tmp, 'target_inline',
                            '<p>Read <a href="#x" style="font-size:10px">this link</a> now</p>'),
                     lang='en')
assert _finding(_rep, 'target_small') is None, _rep.get('summary')
print('5. target-size: dos 20×20 pegados fallan; 30 px de hueco e inline en frase pasan ✓')

# ── 6. aria-hidden: solo cuenta si entra en la tabulación real ──────────────
_rep = audit_dom_url(_write(_tmp, 'ah_neg',
                            '<div aria-hidden="true"><button tabindex="-1">x</button></div>'
                            '<div aria-hidden="true" style="display:none">'
                            '<button>y</button></div>'), lang='en')
assert _finding(_rep, 'aria_hidden_focusable') is None, _rep.get('summary')
_rep = audit_dom_url(_write(_tmp, 'ah_pos',
                            '<div aria-hidden="true"><button>z</button></div>'), lang='en')
_f = _finding(_rep, 'aria_hidden_focusable')
assert _f and _f.get('count') == 1, _rep.get('summary')
print('6. aria-hidden: tabindex=-1 y display:none exentos; botón tabulable visible acusa ✓')

# ── 7. foco tapado (2.4.11): oclusión comprobada acusa; cabecera alta sola
#    es solo dato de revisión; scroll-padding adecuado no acusa nada ──────────
_capa = ('<div style="position:fixed;top:0;left:0;width:100vw;height:200px;'
         'background:#333;z-index:50" aria-hidden="true"></div>')
_rep = audit_dom_url(_write(_tmp, 'focus_ocluido',
                            _capa
                            + '<a href="#uno" style="position:absolute;top:260px">'
                              'Enlace libre</a>'
                            + '<a href="#dos" style="position:absolute;top:80px">'
                              'Enlace tapado</a>'), lang='en')
_f = _finding(_rep, 'focus_obscured')
assert _f and _f.get('count') == 1, _rep.get('summary')
assert '100% of the visible area' in (_f.get('examples') or [''])[0], _f
assert _finding(_rep, 'focus_obscured_review') is None, _rep.get('summary')

_rep = audit_dom_url(_write(_tmp, 'focus_cabecera',
                            '<style>header{position:fixed;top:0;left:0;width:100%;'
                            'height:200px;background:#eee;z-index:10}</style>'
                            '<header>Cabecera</header>'
                            '<a href="#x" style="position:absolute;top:260px">'
                            'Enlace bajo la cabecera</a>'), lang='en')
assert _finding(_rep, 'focus_obscured') is None, _rep.get('summary')
_f = _finding(_rep, 'focus_obscured_review')
assert _f and _f.get('severity') == 'low', _rep.get('summary')

_rep = audit_dom_url(_write(_tmp, 'focus_cabecera_sp',
                            '<style>html{scroll-padding-top:210px}'
                            'header{position:fixed;top:0;left:0;width:100%;'
                            'height:200px;background:#eee;z-index:10}</style>'
                            '<header>Cabecera</header>'
                            '<a href="#x" style="position:absolute;top:260px">'
                            'Enlace bajo la cabecera</a>'), lang='en')
assert _finding(_rep, 'focus_obscured') is None, _rep.get('summary')
assert _finding(_rep, 'focus_obscured_review') is None, _rep.get('summary')
print('7. foco tapado: oclusión real acusa (medium); cabecera alta sola es '
      'revisión low; scroll-padding adecuado limpia todo ✓')

print('OK test_precision_axe: cobertura, totales, dl, contraste, target-size, '
      'aria-hidden y foco tapado')
