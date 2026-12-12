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

    # Each candidate must resolve to its own node, including in child frames.
    from a11y_toolkit.a11yaudit import completed_report_pages
    from unittest.mock import patch

    style = ('button{width:100px;height:60px;border:none;background:navy;color:white}'
             '.cut{clip-path:inset(100%)}')
    cut = '<button class="cut">Skip</button>'
    good = '<button>Next</button>'

    def masks(name, body, css=''):
        url = 'file://' + aud(PAGE.format(body=body, css=style + css), name)
        report = audit_dom_url(url, browser='chromium')
        assert 'error' not in report, report
        hits = [h for h in report['findings'] if h['signal'].startswith('focus_masked')]
        measured = [row for row in report['coverage'] if row['selector'] == 'focus masks']
        return report, hits, measured

    r, hits, rows = masks('seventh', good * 6 + cut, 'body{clip-path:inset(0)}')
    assert hits[0]['signal'] == 'focus_masked_out' and hits[0]['count'] == 1
    assert rows[0]['examined'] == 7 and not rows[0]['truncated'], rows
    r, hits, rows = masks('ninth', good * 8 + cut, 'body{clip-path:inset(0)}')
    assert not hits and rows[0]['found'] == 9 and rows[0]['examined'] == 8
    assert rows[0]['skipped'] == 1 and r['coverage_truncated'] and completed_report_pages(r)[1]
    frame = '<iframe title="Test" srcdoc=\'<style>' + style + '</style>' + cut + '\'></iframe>'
    r, hits, rows = masks('frame', frame)
    assert 'iframe 1' in hits[0]['examples'][0] and rows[0]['frame'] == 1
    with patch('a11y_toolkit.a11ydom._mask_verdict', side_effect=RuntimeError('capture')):
        r, hits, rows = masks('unavailable', frame)
    assert not hits and rows[0]['unavailable'] == 1 and r['coverage_truncated']
    assert completed_report_pages({'reports': [r]})[1]
    r, hits, rows = masks('striped', cut, 'body{background:repeating-linear-gradient('
                          '45deg,white,white 6px,#bbb 6px,#bbb 9px)}')
    assert hits[0]['signal'] == 'focus_masked_out' and hits[0]['severity'] == 'high'
    r, hits, rows = masks('partial', good, 'button{clip-path:inset(20px 0 0)}')
    assert hits[0]['signal'] == 'focus_masked_partial' and hits[0]['severity'] == 'low'
    r, hits, rows = masks('revealed', cut + good, '.cut:focus{clip-path:none}')
    assert not hits and rows[0]['examined'] == 1
    r, hits, rows = masks('padded', good + '<button aria-label="Navy"></button>',
                          'button{clip-path:inset(0);padding:20px 0}')
    assert not hits and rows[0]['examined'] == 2
    r, hits, rows = masks('disabled', '<fieldset disabled>' + cut + '</fieldset>')
    assert not hits and not rows
    print('Mask coverage, partial loss, restored focus, swatches and disabled controls OK')

    shadow = '<button class="shadow">Save</button>'
    css = ('.shadow:focus{outline:none;box-shadow:0 0 0 5px navy}'
           'button:focus{outline:2px solid navy}')
    scores = []
    for i, body in enumerate((shadow + good, good + shadow, shadow.replace('class=', 'id="x" class=') + good)):
        url = 'file://' + aud(PAGE.format(body=body, css=css), 'order' + str(i))
        r = audit_forced_colors(url, lang='es' if i == 1 else 'en', browser='chromium')
        scores.append(r['score'])
        hit = r['findings'][0]
        assert hit['signal'] == 'forced_colors_focus_shadow' and hit['count'] == 1
        assert ('sombra' if i == 1 else 'shadow') in hit['issue']
        assert hit['remediation'] != hit['signal'] + '_rem' and r['coverage'][0]['examined'] == 2
    assert len(set(scores)) == 1, scores
    for extra in ('.shadow{box-shadow:0 0 0 5px navy}',
                  '@media(forced-colors:active){.shadow:focus{border:6px solid Highlight}}'):
        url = 'file://' + aud(PAGE.format(body=shadow, css=css + extra), 'decoration')
        r = audit_forced_colors(url, browser='chromium')
        assert not r['findings'] and r['coverage'][0]['examined'] == 1, r
    url = 'file://' + aud(PAGE.format(body=good * 8 + shadow, css=css), 'forced-limit')
    r = audit_forced_colors(url, browser='chromium')
    assert r['coverage_truncated'] and r['coverage'][0]['examined'] == 8
    print('Forced colors match by node, account for other indicators and report the limit')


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
