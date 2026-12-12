#!/usr/bin/env python3
"""Evidencia visual del foco (revisión externa 12-dic, tercera parte).

Tres condiciones que dejan un control alcanzable por teclado sin evidencia
visual suficiente, cada una reproducida antes de tocar código (los tres
salían limpios):
  1. una máscara CSS desvanece la zona donde está el botón: la captura del
     componente mide UN solo color (ocultación completa) — 2.4.11;
  2. el indicador de foco vive solo en un box-shadow: bajo forced-colors
     Chromium deja la sombra del autor en none (medido) — 2.4.7;
  3. reading-flow separa el orden visual del DOM — 1.3.2, revisión.
Con controles negativos: un botón FUERA de la franja transparente no se
acusa, un foco con outline sobrevive a forced-colors, y una rejilla sin
reading-flow no dispara nada.
"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP test_focus_visual_evidence: Playwright no instalado')
    sys.exit(0)

from a11y_toolkit.a11ydom import audit_dom_url, audit_forced_colors  # noqa: E402

PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>'
        '<style>{css}</style></head><body>{body}</body></html>')

MASKED = PAGE.format(css='''
#scrollbox { width:240px; height:150px; overflow:auto;
  mask-image:linear-gradient(to bottom,transparent 58px,black 74px); }
#masked { background:#173754; color:white; width:150px; height:42px; }''',
    body='<div id="scrollbox" aria-label="Filtered results">'
         '<button id="masked">First result</button>'
         '<p>Additional results</p><p>More</p><p>More</p><p>End</p></div>')

# la MISMA máscara, pero el botón vive DEBAJO del corte (zona opaca)
MASKED_OK = MASKED.replace('transparent 58px,black 74px', 'transparent 8px,black 12px')

FORCED_SHADOW = PAGE.format(css='#f:focus { outline:none; box-shadow:0 0 0 5px #0034ff }',
                            body='<button id="f">Focus me</button>')
# outline propio: sobrevive a forced-colors, no se acusa
FORCED_OUTLINE = PAGE.format(css='#f:focus { outline:3px solid #0034ff }',
                             body='<button id="f">Focus me</button>')

FLOW = PAGE.format(css='.g { display:grid; grid-template-columns:auto auto; gap:6px; '
                       'reading-flow:grid-rows; }',
                   body='<div class="g"><button id="a">A</button>'
                        '<button id="b">B</button><button id="c">C</button></div>')
NO_FLOW = FLOW.replace('reading-flow:grid-rows;', '')

failures = []


def check(name, ok, detail=''):
    print(('  ✓ ' if ok else '  ✗ ') + name + ((' — %s' % detail) if detail and not ok else ''))
    if not ok:
        failures.append(name)


with tempfile.TemporaryDirectory(prefix='a11y-t4-') as work:
    def aud(body, name):
        p = os.path.join(work, name + '.html')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(body)
        return p

    # 1. máscara completa: el botón mide un color uniforme → high 2.4.11
    r = audit_dom_url('file://' + aud(MASKED, 'masked'), timeout=25, lang='en')
    sig = [f for f in r.get('findings', []) if f['signal'] == 'focus_masked_out']
    check('máscara: focus_masked_out (high) con el componente medido',
          sig and sig[0]['severity'] == 'high' and '#masked' in str(sig[0].get('examples')),
          json.dumps([f['signal'] for f in r.get('findings', [])]))
    check('máscara: nada de focus_masked_partial en la ocultación completa',
          not [f for f in r.get('findings', []) if f['signal'] == 'focus_masked_partial'])

    # 1b. la misma máscara con el botón en la zona opaca: silencio
    r = audit_dom_url('file://' + aud(MASKED_OK, 'masked-ok'), timeout=25, lang='en')
    check('máscara que no pisa al botón: sin acusación',
          not [f for f in r.get('findings', []) if f['signal'].startswith('focus_masked')],
          json.dumps([f['signal'] for f in r.get('findings', [])]))

    # 2. foco solo-box-shadow: forced-colors lo tira (medido)
    r = audit_forced_colors('file://' + aud(FORCED_SHADOW, 'fshadow'), lang='en')
    sig = [f for f in r.get('findings', []) if f['signal'] == 'forced_colors_focus_shadow']
    check('forced-colors: indicador solo-sombra acusado (medium)',
          sig and sig[0]['severity'] == 'medium' and '#f' in str(sig[0].get('examples')),
          json.dumps([f['signal'] for f in r.get('findings', [])]))
    r = audit_forced_colors('file://' + aud(FORCED_OUTLINE, 'foutline'), lang='en')
    check('forced-colors: foco con outline sobrevive, sin acusación',
          not [f for f in r.get('findings', []) if f['signal'] == 'forced_colors_focus_shadow'])

    # 3. reading-flow declarado: revisión 1.3.2
    r = audit_dom_url('file://' + aud(FLOW, 'flow'), timeout=25, lang='en')
    sig = [f for f in r.get('findings', []) if f['signal'] == 'reading_flow_reorder']
    check('reading-flow: revisión 1.3.2 con el contenedor citado',
          sig and sig[0]['severity'] == 'low' and 'div' in str(sig[0].get('examples')),
          json.dumps([f['signal'] for f in r.get('findings', [])]))
    r = audit_dom_url('file://' + aud(NO_FLOW, 'noflow'), timeout=25, lang='en')
    check('rejilla sin reading-flow: sin acusación',
          not [f for f in r.get('findings', []) if f['signal'] == 'reading_flow_reorder'])

    # 4. los textos existen en las dos lenguas (paridad la vela solido)
    from a11y_toolkit import a11yi18n
    pair = a11yi18n.pair('dom')
    for s2 in ('focus_masked_out', 'focus_masked_partial', 'reading_flow_reorder',
               'forced_colors_focus_shadow'):
        check('catálogo es/en de %s' % s2,
              s2 in pair['es'] and s2 in pair['en'] and s2 + '_rem' in pair['es'])

if failures:
    print('FOCUS VISUAL EVIDENCE: %d fallos — %s' % (len(failures), failures))
    sys.exit(1)
print('FOCUS VISUAL EVIDENCE OK ✓ (máscara completa/parcial por píxeles, '
      'forced-colors tira la sombra del foco, reading-flow de revisión; '
      'controles negativos limpios)')
