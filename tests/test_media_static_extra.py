#!/usr/bin/env python3
"""Señales estáticas de medios y movimiento (tanda dic-2026).

- audio_no_transcript (1.2.1): <audio> con reproductor visible y sin pista
  ni descripción asociada. 1.2.1 pide alternativa textual para el audio.
  La evidencia no prueba la ausencia total (la transcripción puede enlazarse
  en otra página): severity low, nota honesta.
- live_region_hidden (4.1.3): región viva oculta (hidden, aria-hidden,
  display:none). Oculta no anuncia en ninguna combinación AT medida; si
  recibe contenido antes de revelarse, es silencio. Low con el porqué.
- view_transitions_motion (2.3.3): la API de View Transitions ignora
  prefers-reduced-motion por diseño; el CSS de la página opta a nombre de
  transición y no lleva override de movimiento reducido (AAA, low)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from a11y_toolkit.a11yaudit import audit_html


def _sig(html, **kw):
    r = audit_html(html, **kw)
    assert not r.get('error'), r.get('error')
    return r['findings']


BASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<title>Medios</title>%s</head><body><main><h1>Medios</h1>%s'
        '</main></body></html>')

# ── audio_no_transcript ────────────────────────────────────────────────────
f = _sig(BASE % ('', '<audio controls src="charla.mp3"></audio>'))
hits = [h for h in f if h['signal'] == 'audio_no_transcript']
assert hits, [h['signal'] for h in f]
assert hits[0]['criterion'].startswith('1.2.1'), hits[0]['criterion']
assert hits[0]['severity'] == 'low', hits[0]['severity']

# aria-describedby asociado o <track> hijo: exentos
f = _sig(BASE % ('', '<audio controls src="a.mp3" aria-describedby="tr"></audio>'
                 '<p id="tr">Transcripción completa…</p>'
                 '<audio controls src="b.mp3"><track kind="chapters" src="c.vtt">'
                 '</audio>'))
assert not [h for h in f if h['signal'] == 'audio_no_transcript'], 'FP transcript'

# sin controls (ambiente) no se exige transcripción al estilo
f = _sig(BASE % ('', '<audio src="ambiente.mp3" autoplay muted></audio>'))
assert not [h for h in f if h['signal'] == 'audio_no_transcript'], 'FP sin controls'

# ── live_region_hidden ─────────────────────────────────────────────────────
f = _sig(BASE % ('', '<div role="alert" id="al">.</div>'
                 '<div aria-live="polite" style="display:none" id="lr">.</div>'
                 '<div role="status" aria-hidden="true" id="st">.</div>'))
hits = [h for h in f if h['signal'] == 'live_region_hidden']
assert hits, [h['signal'] for h in f]
assert hits[0]['criterion'].startswith('4.1.3'), hits[0]['criterion']
assert len(hits[0].get('examples', [])) >= 2, hits[0].get('examples')

# visibles no acusan; aria-live="off" es el autor diciendo «no anuncies»
f = _sig(BASE % ('', '<div role="status" id="ok">Listo</div>'
                 '<div aria-live="off" hidden id="apagada">.</div>'))
assert not [h for h in f if h['signal'] == 'live_region_hidden'], 'FP live region'

# ── view_transitions_motion ────────────────────────────────────────────────
f = _sig(BASE % ('<style>.card { view-transition-name: card-x; }</style>', ''))
hits = [h for h in f if h['signal'] == 'view_transitions_motion']
assert hits, [h['signal'] for h in f]
assert hits[0]['criterion'].startswith('2.3.3'), hits[0]['criterion']
assert hits[0]['severity'] == 'low', hits[0]['severity']

# con el override de movimiento reducido en el CSS de la página, pasa
f = _sig(BASE % ('<style>.card { view-transition-name: card-x; }\n'
                 '@media (prefers-reduced-motion: reduce) {\n'
                 '  ::view-transition-group(*) { animation: none; }\n'
                 '}</style>', ''))
assert not [h for h in f if h['signal'] == 'view_transitions_motion'], 'FP VT guard'

# startViewTransition en script inline sin override en toda la página
f = _sig(BASE % ('<script>document.addEventListener("click", () => {'
                 'document.startViewTransition(actualizar);});</script>', ''))
hits = [h for h in f if h['signal'] == 'view_transitions_motion']
assert hits, [h['signal'] for h in f]

# …y con la guarda matchMedia en el mismo script, no acusa
f = _sig(BASE % ('<script>const prm = matchMedia("(prefers-reduced-motion: '
                 'reduce)").matches; if (!prm) '
                 'document.startViewTransition(actualizar);</script>', ''))
assert not [h for h in f if h['signal'] == 'view_transitions_motion'], 'FP VT JS'

print('TEST MEDIOS WAVE ESTATICO PASA ✓ (audio, live region oculta, VT motion)')
