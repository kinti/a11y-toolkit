#!/usr/bin/env python3
"""a11y_trace — the behavioral trace: what a keyboard user LIVES, step by step.

The deterministic core of the journey-replay idea family (replayable journeys,
screen-reader release gates, behavioral debugging): one walk of the page
recording, PER TAB STEP, the focused element's stable signature (the same
key doctrine as the snapshot), the aria-live announcements the step
triggered, and the url — plus the accessibility tree at the end.
`trace diff` compares two traces: FOCUS BEHAVIOR IS THE GATE (a forked or
lost tab sequence blocks, exit 2); announcements are reported, not gated unless a script action declares
`expect_announcement` (4.1.3: a missed announcement blocks, exit 2; an
inconclusive one exits 1)
(content changes legitimately between builds — a collapsed announcement
layer is flagged informationally).

Honesty: this captures the accessibility-tree / live-region layer — what a
screen reader would have AVAILABLE, not the synthesized speech of NVDA/JAWS
(real AT is a different beast; the agent-side complement is
a11y_journey_verdict). The collector is SILENT (no panel injected): a trace
must not mutate the page it measures.

CLI (infrastructure, not a tool — D17, like corpus/mutants/engines):
  a11ytrace.py https://web [--steps 25] [-o trace.json]      # needs Playwright
  a11ytrace.py https://web --script journey.json -o t.json   # scripted real journey
  a11ytrace.py diff before.json after.json                   # exit 0 ok / 1 invalid / 2 regression

Script file: a JSON list of actions — {"kind":"click","selector":"#pay"},
{"kind":"fill","selector":"#email","value":"…"}, {"kind":"select",…},
{"kind":"press","key":"Enter"}, {"kind":"wait","ms":300}, {"kind":"goto","url":…}.
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone

from . import a11ydiff, a11yi18n
from .a11ydom import _NavigationHTTPError, _load_page

_TRACE_MESSAGES = a11yi18n.pair('trace_cli')
# Silent live-region collector: accumulates announcements and exposes a
# drain() so each trace step reads EXACTLY the announcements it triggered.
# Same selector set as the arialive monitor, but no DOM panel — the trace
# must not mutate the page it measures.
_COLLECTOR = r'''() => {
  if (window.__a11yTraceDrain) return window.__a11yTraceDrain();
  const SEL = '[aria-live],[role=alert],[role=status],[role=log],[role=marquee],[role=timer]';
  const seen = new WeakMap(); const log = [];
  const documentId = performance.timeOrigin;
  let nextRegion = 0;
  const politeness = el => (el.getAttribute('aria-live') || '').trim().toLowerCase() ||
    ({ alert: 'assertive', status: 'polite', log: 'polite',
       marquee: 'off', timer: 'off' })[el.getAttribute('role')] || 'none';
  const target = el => el.id ? '#' + el.id
    : (el.className && typeof el.className === 'string'
       ? el.tagName.toLowerCase() + '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.')
       : el.tagName.toLowerCase());
  const unavailable = el => {
    if (!el.isConnected) return 'disconnected';
    if (el.closest('[hidden], [inert], [aria-hidden="true" i]')) return 'hidden';
    if (el.closest('[aria-busy="true" i]')) return 'busy';
    const style = getComputedStyle(el);
    if (style.visibility !== 'visible' ||
        (style.display !== 'contents' && el.checkVisibility && !el.checkVisibility())) return 'invisible';
    return null;
  };
  // Restrict evidence to exposed text. innerText alone includes aria-hidden
  // content and falling back to textContent resurrects display:none children.
  const exposedText = root => {
    if (root.nodeType === Node.TEXT_NODE)
      return root.parentElement && !unavailable(root.parentElement) ? root.data : '';
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let text = '';
    for (let node = walker.nextNode(); node && text.length < 220; node = walker.nextNode()) {
      const part = node.data.trim();
      if (part && node.parentElement && !unavailable(node.parentElement))
        text += part.replace(/\s+/g,' ').slice(0, 220) + ' ';
    }
    return text.trim().slice(0, 220);
  };
  const push = (el, reason, changes) => {
    if (log.length >= 500) return;
    const level = politeness(el);
    const text = exposedText(el);
    // POR QUÉ no es elegible: el veredicto (4.1.3) distingue una región
    // oculta o apagada (no puede anunciar: fallo) de una ocupada (el
    // navegador/AT puede entregarla luego: sin concluir)
    let why = unavailable(el);
    if (!why && level === 'off') why = 'off';
    if (!why && !['polite', 'assertive'].includes(level)) why = 'not_live';
    if (!why && !text) why = 'empty';
    if (!why && changes && !changes.some(m => {
      const nodes = m.type === 'characterData' ? [m.target] : m.addedNodes;
      return Array.from(nodes).some(n => el.contains(n) && exposedText(n).trim());
    })) why = 'no_exposed_update';
    const uid = documentId + ':' + seen.get(el);
    const entry = { politeness: level,
                    role: el.getAttribute('role') || 'aria-live',
                    target: target(el),
                    text,
                    _uid: uid,
                    ...(why ? { _why: why } : { _region: uid }),
                    reason: reason || 'update' };
    log.push(entry);
  };
  const watch = el => {
    if (!el || el.nodeType !== 1 || seen.has(el)) return;
    if (!el.matches || !el.matches(SEL)) return;
    seen.set(el, ++nextRegion);
    if (el.getAttribute('role') === 'alert') push(el, 'inserted');
    new MutationObserver(changes => push(el, 'update', changes))
      .observe(el, { childList: true, characterData: true, subtree: true });
  };
  document.querySelectorAll(SEL).forEach(watch);
  new MutationObserver(muts => muts.forEach(m => m.addedNodes.forEach(n => {
    if (n.nodeType !== 1) return;
    watch(n);
    if (n.querySelectorAll) n.querySelectorAll(SEL).forEach(watch);
  }))).observe(document.body, { childList: true, subtree: true });
  // ariaNotify (Chromium 134+): los anuncios hechos con la API NO pasan por
  // el DOM — sin este gancho, el viaje sería ciego a toda una vía de
  // anuncios. Se registra la llamada y se deja pasar a la original. La API
  // vive en Element Y en Document (MDN): el gancho cubre las dos, y el
  // evento de documento se distingue por target 'document'
  const hookNotify = (proto, isDoc) => {
    if (!proto || !proto.ariaNotify || proto.__a11yNotifyHooked) return;
    const __orig = proto.ariaNotify;
    proto.ariaNotify = function(text, opts) {
      // Only a successful native call can supply evidence. Preserve exceptions
      // and the original argument list (including missing arguments).
      const result = Reflect.apply(__orig, this, arguments);
      // un ariaNotify sobre CUALQUIER elemento es un anuncio de ese nodo:
      // entra al registro para que el selector del guion lo resuelva
      if (!seen.has(this)) seen.set(this, ++nextRegion);
      const uid = isDoc ? 'document-notify' : documentId + ':' + seen.get(this);
      const message = typeof text === 'string' ? text.trim().slice(0, 220) : '';
      const why = !message ? 'empty' : isDoc ? null : unavailable(this)
        || (politeness(this) === 'off' ? 'off' : null);
      let level = 'polite';
      try {
        const value = opts && opts.politeness;
        if (typeof value === 'string') level = value;
      } catch (e) { /* instrumentation must not turn a delivered call into an error */ }
      if (log.length < 500) log.push({
        politeness: level,
        role: 'ariaNotify',
        target: isDoc ? 'document' : target(this),
        text: message,
        _uid: uid,
        ...(why ? { _why: why } : { _region: uid }),
        reason: 'ariaNotify' });
      return result;
    };
    proto.__a11yNotifyHooked = true;
  };
  if (typeof Element !== 'undefined') hookNotify(Element.prototype, false);
  if (typeof Document !== 'undefined') hookNotify(Document.prototype, true);
  // identidad de región para el veredicto: el guion apunta con un selector,
  // el evento lleva el uid del nodo — dos selectores equivalentes resuelven
  // al mismo uid y una región oculta no puede satisfacer la expectativa
  window.__a11yRegionUid = sel => {
    try {
      const el = document.querySelector(sel);
      return el && seen.has(el) ? documentId + ':' + seen.get(el) : null;
    } catch (e) { return null; }
  };
  window.__a11yTraceDrain = () => log.splice(0);
  return [];
}'''

# Drenaje defensivo: un `goto` destruye window.__a11yTraceDrain (navegación =
# contexto nuevo); pedirlo sin guardia tronaría el paso entero. La expresión
# es estática (nada del page entra aquí) y devuelve [] cuando el recolector
# aún no existe — el paso se graba, simplemente sin anuncios de ese instante.
_DRAIN = '() => window.__a11yTraceDrain ? window.__a11yTraceDrain() : []'

# (issue #16) estado de diálogo TRAS cada acción — mínimo y no sensible: el
# CONTEO de modales abiertos (role=dialog/alertdialog con aria-modal, o
# dialog[open]) y si el foco está dentro de uno. Nada de contenido, ids ni
# texto: dos builds con el mismo viaje deben poder comparar este estado sin
# que nada de la página viaje al JSON
_DIALOG_STATE_JS = '''() => {
  const modals = [...document.querySelectorAll(
    '[role="dialog"][aria-modal="true"], [role="alertdialog"][aria-modal="true"], dialog[open]')]
    .filter(el => el.getClientRects().length > 0);   // display:none (hidden) no cuenta,
                                                      // aunque el CSS fije position (getClientRects mide lo real)
  const a = document.activeElement;
  return {open: modals.length, focus_inside: modals.some(m => m === a || m.contains(a))};
}'''


def _run_script_action(page, act):
    """One scripted action → (label, ok). Selector-valued actions target CSS."""
    kind = act.get('kind', '')
    sel = act.get('selector') or act.get('target') or ''
    if kind == 'click':
        loc = page.locator(sel).first
        loc.click(timeout=5000)
        return f'click:{sel}', True
    if kind == 'fill':
        page.locator(sel).first.fill(str(act.get('value', '')), timeout=5000)
        return f'fill:{sel}', True
    if kind == 'select':
        page.locator(sel).first.select_option(str(act.get('value', '')), timeout=5000)
        return f'select:{sel}', True
    if kind == 'press':
        page.keyboard.press(act.get('key', 'Enter'))
        return f'press:{act.get("key", "Enter")}', True
    if kind == 'wait':
        page.wait_for_timeout(int(act.get('ms', 300)))
        return f'wait:{act.get("ms", 300)}', True
    if kind == 'goto':
        _load_page(page, act.get('url', ''), timeout=30000)
        # la navegación destruye el recolector (contexto nuevo): re-inyectarlo
        # o el drain de ESTE paso y de los siguientes tronaría/volvería vacío
        page.evaluate(_COLLECTOR)
        return f'goto:{act.get("url", "")}', True
    return f'unknown:{kind or sel}', False


# (4.1.3) expectativa por paso: ¿está la región esperada PRESENTE y dibujada?
# 'missing' | 'hidden' | 'rendered'. Se mide ANTES de la acción (una región que
# se muestra y se rellena en el mismo paso no tiene anuncio fiable: el
# recolector la registra, un lector de pantalla puede perderla) y DESPUÉS.
_EXPECT_STATE_JS = '''sel => {
  const el = document.querySelector(sel);
  if (!el) return 'missing';
  return (el.offsetWidth || el.offsetHeight || el.getClientRects().length) ? 'rendered' : 'hidden';
}'''

# identidad del nodo esperado según el registro del recolector: dos
# selectores equivalentes resuelven al mismo uid, y una región que el
# recolector no vigila (no es región viva ni recibió ariaNotify) no puede
# anunciar nada — el veredicto deja de comparar CADENAS de selector
_REGION_UID_JS = 'sel => window.__a11yRegionUid ? window.__a11yRegionUid(sel) : null'


def _expect_uid(page, selector):
    try:
        return page.evaluate(_REGION_UID_JS, selector)
    except Exception:  # noqa: BLE001 — contexto destruido: sin identidad
        return None


def _expected_selector(act):
    """Región que el paso DEBE hacer anunciar (`expect_announcement` en una
    acción del guion, selector CSS), o '' si no declara ninguna."""
    if not isinstance(act, dict):
        return ''
    return ' '.join(str(act.get('expect_announcement') or '').split())


def _expect_state(page, selector):
    """Estado de la región esperada en este instante; 'unknown' sin dato (un
    contexto destruido no tira el paso: la expectativa quedará sin concluir)."""
    if not selector:
        return None
    try:
        return page.evaluate(_EXPECT_STATE_JS, selector)
    except Exception:  # noqa: BLE001
        return 'unknown'


def _judge_expectation(selector, before, after, anns, action_ok, uid=None):
    """(4.1.3) Resultado de la expectativa de un paso.

    Devuelve {'selector', 'status', 'reason', 'before', 'announced'} con status
    passed | failed | inconclusive. Nunca un falso PASS:
    - la acción falló, o el paso no tiene datos (anuncios o estado de la
      región) → inconclusive
    - la región no existía o no era visible ANTES del paso → inconclusive
    - la región sigue sin existir DESPUÉS → failed (la página no la tiene)
    - el selector no resuelve a un nodo anunciador (región viva o receptor
      de ariaNotify) → failed: no puede anunciar
    - el nodo anunció (evento ELEGIBLE con su identidad) → passed
    - sus eventos no son elegibles: oculta o apagada → failed; ocupada
      (aria-busy) → inconclusive, el navegador/AT puede entregarla luego
    - era visible antes y no tiene eventos → failed

    La comparación es por IDENTIDAD del nodo (uid del recolector), no por
    la cadena del selector: `#status` y `[role="status"]` son la misma
    región, y una mutación dentro de un nodo oculto jamás satisface la
    expectativa de otro. `announced` son los destinos elegibles del paso:
    lo que un lector de pantalla tenía DISPONIBLE, no lo que dijo."""
    out = {'selector': selector, 'status': 'inconclusive', 'reason': 'no_data',
           'before': before,
           'announced': [a.get('target') for a in anns
                         if isinstance(a, dict) and a.get('_region')][:8]
           if isinstance(anns, list) else []}
    if not action_ok:
        out['reason'] = 'action_failed'
    elif not isinstance(anns, list) or 'unknown' in (before, after):
        out['reason'] = 'no_data'
    elif after == 'missing':
        out.update(status='failed', reason='region_missing')
    elif before != 'rendered':
        out['reason'] = 'not_rendered'
    elif uid is None:
        # existe y se ve, pero el recolector no lo vigila: ni región viva
        # ni receptor de ariaNotify — no hay vía de anuncio
        out.update(status='failed', reason='not_announcing_node')
    else:
        mine = [a for a in anns if isinstance(a, dict) and a.get('_uid') == uid]
        if any(a.get('_region') == uid for a in mine):
            out.update(status='passed', reason='announced')
        elif any(a.get('_why') == 'busy' for a in mine):
            out['reason'] = 'busy_pending'
        elif any(a.get('_why') == 'off' for a in mine):
            out.update(status='failed', reason='live_off')
        elif any(a.get('_why') == 'not_live' for a in mine):
            out.update(status='failed', reason='not_announcing_node')
        elif any(a.get('_why') in ('hidden', 'invisible') for a in mine):
            out.update(status='failed', reason='region_hidden')
        else:
            out.update(status='failed', reason='not_announced')
    return out


def _expectation_gate(a, b, messages):
    """(4.1.3) Expectativas del guion en una comparación, o None si ninguna traza
    las trae. Una expectativa FALLIDA en el candidato es una regresión medida
    (bloquea, como el foco perdido); una SIN CONCLUIR en el candidato impide
    concluir ese paso (error: revisión a mano). Lo de la referencia solo se
    informa: que el candidato arregle lo que la referencia fallaba no es
    regresión."""
    def picks(t):
        return [dict(s['expectation'], step=s.get('step'))
                for s in t.get('steps', []) if isinstance(s.get('expectation'), dict)]

    def count(xs):
        return {k: sum(1 for x in xs if x.get('status') == k)
                for k in ('passed', 'failed', 'inconclusive')}
    before, after = picks(a), picks(b)
    if not before and not after:
        return None
    # An unchanged action can have lost its assertion. Compare by position,
    # including the selector in the script contract across distinct documents.
    def required(trace):
        return [(i, s['expectation'].get('selector')) for i, s in enumerate(trace['steps'])
                if isinstance(s.get('expectation'), dict)]

    changed = required(a) != required(b)
    doubt = [x for x in after if x.get('status') not in ('passed', 'failed')]
    return {'before': count(before), 'after': count(after),
            'regressions': [x for x in after if x.get('status') == 'failed'],
            'inconclusive': doubt,
            **({'error': messages['expect_changed']} if changed else
               {'error': messages['expect_inconclusive_diff']} if doubt else {})}


def _expectation_lines(trace, messages):
    """Una línea por expectativa que no pasó, para quien lee la consola."""
    lines = []
    for s in trace.get('steps', []):
        e = s.get('expectation')
        if not isinstance(e, dict) or e.get('status') == 'passed':
            continue
        reason = messages.get('expect_reason_' + str(e.get('reason')), e.get('reason'))
        text = messages['expect_inconclusive' if e['status'] == 'inconclusive' else 'expect_failed']
        lines.append(text.format(step=s.get('step'), action=s.get('action', ''),
                                 selector=e.get('selector'), reason=reason,
                                 announced=', '.join(str(x) for x in e.get('announced') or []) or 'none'))
    return lines


def _run_script(page, script, dialog_state=False, check_navigation=None):
    """Scripted actions → (walk, navigations). Factored out of trace() so the
    loop is testable against a fake page (no Playwright needed)."""
    walk = []
    navigations = 0
    url_now = page.url
    for i, act in enumerate(script):
        expect_sel = _expected_selector(act)
        before = _expect_state(page, expect_sel)
        try:
            if isinstance(act, dict):
                label, succeeded = _run_script_action(page, act)
            else:
                label, succeeded = 'invalid action', False
        except _NavigationHTTPError:
            raise
        except Exception as e:  # noqa: BLE001 — a failed action is a recorded step too
            label = f'{act.get("kind", "?")}:{act.get("selector") or act.get("key") or ""}'
            label += f' (failed: {str(e)[:60]})'
            succeeded = False
        page.wait_for_timeout(200)
        if check_navigation is not None:
            check_navigation()
        info = page.evaluate(a11ydiff.FOCUS_KEY_JS)
        anns = page.evaluate(_DRAIN)
        full_nav = False
        if page.url != url_now:
            navigations += 1
            # ¿murió el contexto JS? = navegación COMPLETA (no ruta SPA):
            # el colector de anuncios quedó destruido — se re-arma para que
            # el RESTO del viaje siga capturando, y el paso se marca para
            # no confundir «silencio» con «contexto nuevo»
            if not page.evaluate('() => !!window.__a11yTraceDrain'):
                full_nav = True
                try:
                    page.evaluate(_COLLECTOR)
                except Exception:  # noqa: BLE001
                    pass
            url_now = page.url
        step = {'step': i + 1, 'action': label, 'action_succeeded': succeeded, 'focus': info,
                'announcements': anns, 'url': page.url, 'full_nav': full_nav}
        if expect_sel:
            # juzgada AQUÍ, sobre lo que este paso anunció de verdad; la
            # identidad del nodo sale del registro del recolector
            step['expectation'] = _judge_expectation(
                expect_sel, before, _expect_state(page, expect_sel), anns, succeeded,
                _expect_uid(page, expect_sel))
        if dialog_state:
            try:
                step['dialog'] = page.evaluate(_DIALOG_STATE_JS)
            except Exception:  # noqa: BLE001 — contexto destruido: sin dato
                step['dialog'] = None
        walk.append(step)
    return walk, navigations


def trace(url, steps=25, output=None, auth_state=None, timeout=45, script=None, browser='auto',
          capture_dialog_state=False, lang='en'):
    """One url → the behavioral trace (replayable JSON).

    script: optional list of scripted actions (click/fill/select/press/wait/
    goto, each with a CSS selector where applicable) — a REAL journey instead
    of the keyboard walk. Each action becomes a recorded step; the announcement
    collector and the focus signature stay identical, so trace diff works the
    same over scripted traces.

    capture_dialog_state (issue #16): graba tras cada paso el estado mínimo
    de diálogo (cuántos modales abiertos + foco dentro de uno) — nada de
    contenido. Para trace diff --gate-dialog-state: un Escape que devuelve
    el foco al opener pero DEJA el modal abierto es una divergencia de
    estado que el foco solo no ve."""
    from .a11ydom import _get_browser, _pooled_page
    messages = _TRACE_MESSAGES.get(lang, _TRACE_MESSAGES['en'])
    if script is None:
        if type(steps) is not int or steps < 1:
            return {'error': messages['invalid_steps']}
    elif not isinstance(script, list) or not script:
        return {'error': messages['invalid_script']}
    nav = _get_browser(preferred=browser)
    page, close_page = _pooled_page(nav, auth_state)
    navigation_error = None

    def observe_response(response):
        nonlocal navigation_error
        request = response.request
        if (navigation_error is None and response.status >= 400
                and request.is_navigation_request() and request.frame == page.main_frame):
            navigation_error = _NavigationHTTPError(response.status, response.url)

    def check_navigation():
        if navigation_error is not None:
            raise navigation_error

    try:
        page.on('response', observe_response)
        try:
            _load_page(page, url, timeout=timeout * 1000)
        except _NavigationHTTPError:
            raise
        except Exception as e:  # noqa: BLE001
            return {'error': messages['load_failed'].format(error=e)}
        page.wait_for_timeout(400)
        check_navigation()
        page.evaluate(_COLLECTOR)

        walk = []
        navigations = 0
        url_now = page.url
        # estado PRE-script: la primera acción se compara contra esto
        pre_url = url_now
        try:
            pre_focus = page.evaluate(a11ydiff.FOCUS_KEY_JS)
        except Exception:  # noqa: BLE001
            pre_focus = None
        if script:
            ended_by = 'script_done'
            walk, navigations = _run_script(page, script, dialog_state=capture_dialog_state,
                                            check_navigation=check_navigation)
        else:
            ended_by = 'step_cap'
            for i in range(steps):
                page.keyboard.press('Tab')
                check_navigation()
                info = page.evaluate(a11ydiff.FOCUS_KEY_JS)
                if info is None:
                    ended_by = 'no_more_focusables'
                    break
                page.wait_for_timeout(150)   # let the observers flush
                check_navigation()
                anns = page.evaluate(_DRAIN)
                if page.url != url_now:
                    navigations += 1
                    url_now = page.url
                step = {'step': i + 1, 'focus': info,
                        'announcements': anns, 'url': page.url}
                if capture_dialog_state:
                    try:
                        step['dialog'] = page.evaluate(_DIALOG_STATE_JS)
                    except Exception:  # noqa: BLE001
                        step['dialog'] = None
                walk.append(step)

        tree = None
        try:
            tree = page.locator('body').aria_snapshot()
            if len(tree) > 60_000:
                tree = tree[:60_000] + '\n… (truncated)'
        except Exception:  # noqa: BLE001
            tree = None
        check_navigation()
    except _NavigationHTTPError as e:
        return e.report(lang)
    finally:
        close_page()

    judged = [s['expectation'] for s in walk if isinstance(s.get('expectation'), dict)]
    # 4.1.3 (dato): rutas SPA silenciosas — la URL cambió sin navegación
    # completa, NADA se anunció y el foco no se movió: el cambio de vista es
    # invisible para quien no la ve. La primera acción se compara contra el
    # estado PRE-script (url y foco capturados antes del bucle)
    _prev = {'url': pre_url, 'focus': pre_focus}
    silent_routes = []
    for s in walk:
        _act = str(s.get('action') or '')
        # selector del propio paso ('click:#nav'): que el foco quede en el
        # elemento actuado NO es mover el foco a la vista nueva
        _own = ':' in _act and s.get('focus') == _act.split(':', 1)[1].split(' ')[0]
        if (s.get('action_succeeded') is not False
                and s.get('url') != _prev.get('url')
                and not s.get('full_nav') and not any(a.get('_region') for a in s.get('announcements') or [])
                and (s.get('focus') == _prev.get('focus') or _own)):
            silent_routes.append(s['step'])
        _prev = s
    # doble anuncio (dato): ariaNotify y una región viva anunciando el MISMO
    # texto en el mismo paso — el usuario lo oye dos veces; el autor elige
    # un solo canal
    duplicate_announcements = []
    announcement_storms = []
    for s in walk:
        _texts = [(a.get('role') == 'ariaNotify', ' '.join(str(a.get('text') or '').split()))
                  for a in (s.get('announcements') or []) if a.get('_region')]
        _notify = {t for is_n, t in _texts if is_n and t}
        _live = {t for is_n, t in _texts if not is_n and t}
        for t in sorted(_notify & _live):
            duplicate_announcements.append({'step': s['step'], 'text': t[:120]})
    # tormenta de anuncios (dato): una misma región soltando >=8 anuncios en
    # el viaje: el patrón del chat en streaming (token a token) que convierte
    # 4.1.3 en ruido insoportable para un lector. Por región y viaje entero:
    # el drenaje por paso trocea el flujo y un umbral por paso lo perdía
    per_region = {}
    for s in walk:
        for a in (s.get('announcements') or []):
            region = a.pop('_region', None)
            a['eligible'] = region is not None
            if region is not None:
                target, region_steps = per_region.setdefault(region, (a['target'], []))
                region_steps.append(s['step'])
    for target, region_steps in per_region.values():
        if len(region_steps) >= 8:
            announcement_storms.append({'target': target, 'count': len(region_steps),
                                        'steps': list(dict.fromkeys(region_steps))[:8]})
    # 3.3.7 (dato, candidatura a confirmación humana): el MISMO campo
    # rellenado en dos tramos separados por un envío — pedir dos veces lo
    # ya dado es entrada redundante
    _submit_rx = re.compile(r'submit|next|siguiente|enviar|send|continue|continuar', re.I)
    segments = [set()]
    for s in walk:
        act = str(s.get('action') or '')
        if act.startswith('click') and _submit_rx.search(act):
            segments.append(set())
        elif act.startswith('fill:'):
            segments[-1].add(act.split(':', 1)[1].split(' ')[0])
    redundant_entries = [{'field': f, 'fills': sum(f in seg for seg in segments)}
                         for f in sorted({f for seg in segments for f in seg})
                         if sum(f in seg for seg in segments) >= 2]
    data = {'mode': 'trace', 'url': url,
            'ts': datetime.now(timezone.utc).isoformat(),
            **({'dialog_state_captured': True} if capture_dialog_state else {}),
            'steps': walk,
            **({'silent_routes': silent_routes} if silent_routes else {}),
            **({'duplicate_announcements': duplicate_announcements}
               if duplicate_announcements else {}),
            **({'announcement_storm': announcement_storms}
               if announcement_storms else {}),
            **({'redundant_entries': redundant_entries} if redundant_entries else {}),
            'summary': {'steps_taken': len(walk),
                        'failed_actions': sum(s.get('action_succeeded') is False for s in walk),
                        'announcements': sum(len(s.get('announcements') or [])
                                             for s in walk),
                        'navigations': navigations,
                        'ended_by': ended_by,
                        # (4.1.3) solo cuando el guion declara expectativas
                        **({'expectations': {k: sum(1 for e in judged if e['status'] == k)
                                             for k in ('passed', 'failed', 'inconclusive')}}
                           if judged else {})}}
    if tree is not None:
        data['tree'] = tree
    if output:
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    return data


def _has_dialog_state(state):
    return (isinstance(state, dict)
            and type(state.get('open')) is int and state['open'] >= 0
            and isinstance(state.get('focus_inside'), bool))


def _dialog_gate(a, b, messages):
    """(issue #16) comparación OPT-IN del estado de diálogo por paso.

    Devuelve {'status': 'off'|'inconclusive'|'pass'|'regression', ...}:
    - off: no se pidió el gate
    - inconclusive: falta estado (alguna traza sin dialog_state_captured,
      un paso sin 'dialog') o las SECUENCIAS DE ACCIÓN divergen (el estado
      solo es comparable paso a paso cuando el viaje es el mismo) — JAMÁS
      un falso PASS
    - regression: mismas acciones y foco, pero el estado de diálogo difiere
      en algún paso (p. ej. el Escape dejó el modal abierto en el candidato)
    - pass: estado idéntico en todos los pasos
    """
    sa = a.get('steps', [])
    sb = b.get('steps', [])
    if not (a.get('dialog_state_captured') and b.get('dialog_state_captured')):
        return {'status': 'inconclusive', 'reason': messages['dialog_not_captured']}
    acts_a = [s.get('action') for s in sa]
    acts_b = [s.get('action') for s in sb]
    if acts_a != acts_b or len(sa) != len(sb):
        return {'status': 'inconclusive', 'reason': messages['dialog_actions']}
    if not sa:
        return {'status': 'inconclusive', 'reason': messages['dialog_no_steps']}
    state_divergences = []
    for i, (x, y) in enumerate(zip(sa, sb)):
        if not (_has_dialog_state(x.get('dialog')) and _has_dialog_state(y.get('dialog'))):
            return {'status': 'inconclusive', 'reason': messages['dialog_no_state'].format(step=i + 1)}
        if x['dialog'] != y['dialog']:
            state_divergences.append({'step': i + 1, 'before': x['dialog'],
                                 'after': y['dialog']})
    if state_divergences:
        return {'status': 'regression', 'divergences': state_divergences}
    return {'status': 'pass', 'steps_compared': len(sa)}


def _trace_error(trace, messages):
    if not isinstance(trace, dict):
        return messages['expected_trace']
    if 'error' in trace or (
            type(trace.get('http_status')) is int and trace['http_status'] >= 400):
        return messages['capture_failed']
    if not isinstance(trace.get('steps'), list):
        return messages['expected_steps']
    for index, step in enumerate(trace['steps'], 1):
        if (not isinstance(step, dict) or 'focus' not in step
                or (step['focus'] is not None and not isinstance(step['focus'], str))
                or (step.get('announcements') is not None
                    and not isinstance(step['announcements'], list))):
            return messages['invalid_step'].format(step=index)
        if 'expectation' in step:
            expected = step['expectation']
            if (not isinstance(expected, dict) or not isinstance(expected.get('selector'), str)
                    or not expected['selector'].strip()
                    or expected.get('status') not in ('passed', 'failed', 'inconclusive')):
                return messages['invalid_step'].format(step=index)
        succeeded = step.get('action_succeeded')
        if 'action_succeeded' in step and type(succeeded) is not bool:
            return messages['invalid_action_status'].format(step=index)
        action = step.get('action')
        if 'action' in step and (not isinstance(action, str) or not action):
            return messages['invalid_action'].format(step=index)
        legacy_failure = (succeeded is None and isinstance(action, str)
                          and (action.startswith('unknown:') or ' (failed:' in action))
        if succeeded is False or legacy_failure:
            return messages['failed_action'].format(step=index)
    return None


def trace_diff(a, b, gate_dialog_state=False, lang='en'):
    """Compare focus only across compatible traces and require requested evidence.

    gate_dialog_state (issue #16): OPT-IN — compara también el estado de
    diálogo capturado (trace --capture-dialog-state). Sin foco perdido ni
    reordenado pero con el modal ABIERTO donde antes cerraba: regresión.
    Evidencia faltante o acciones distintas → INCONCLUSIVE, nunca un falso
    PASS. El foco se compara después de validar la ejecución."""
    messages = _TRACE_MESSAGES.get(lang, _TRACE_MESSAGES['en'])
    for label, capture in (('reference', a), ('candidate', b)):
        error = _trace_error(capture, messages)
        if error:
            return {'ok': False, 'error': messages[f'{label}_error'].format(error=error)}
    fa = [s['focus'] for s in a['steps']]
    fb = [s['focus'] for s in b['steps']]
    set_a, set_b = set(fa), set(fb)
    common_a = [x for x in fa if x in set_b]
    common_b = [x for x in fb if x in set_a]
    lost = [x for x in fa if x not in set_b]
    gained = [x for x in fb if x not in set_a]
    reordered = common_a != common_b
    first_divergence = next((i for i, (x, y) in enumerate(zip(common_a, common_b))
                             if x != y), None)
    ann_a = sum(len(s.get('announcements') or []) for s in a['steps'])
    ann_b = sum(len(s.get('announcements') or []) for s in b['steps'])
    collapsed = ann_a > 0 and ann_b == 0
    gate = _dialog_gate(a, b, messages) if gate_dialog_state else {'status': 'off'}
    actions_a = [step.get('action') for step in a['steps']]
    actions_b = [step.get('action') for step in b['steps']]
    error = None
    if actions_a != actions_b and (any(actions_a) or any(actions_b)):
        error = messages['different_actions']
    elif gate['status'] == 'inconclusive':
        error = gate['reason']
    expect = _expectation_gate(a, b, messages)
    if error is None and expect and expect.get('error'):
        error = expect['error']
    ok = not (error or lost or reordered or gate['status'] == 'regression'
              or bool(expect and expect['regressions']))
    return {
        'ok': ok,
        **({'error': error} if error else {}),
        **({'expectations': {k: v for k, v in expect.items() if k != 'error'}} if expect else {}),
        'summary': {'steps': {'before': len(fa), 'after': len(fb)},
                    'focus_lost': len(lost), 'focus_gained': len(gained),
                    'reordered': reordered,
                    'dialog_gate': gate['status'],
                    'announcements': {'before': ann_a, 'after': ann_b,
                                      'collapsed': collapsed}},
        'focus': {'before': fa, 'after': fb, 'lost': lost, 'gained': gained,
                  'first_divergence': first_divergence},
        **({'dialog_gate': gate} if gate_dialog_state else {}),
        'note': messages['comparison_note'] + (' ' + messages['dialog_note'] if gate_dialog_state else '')
                + (' ' + messages['expect_note'] if expect else ''),
    }


def main(argv):
    # el hub del CLI pasa el argv SIN el subcomando (['url', …]): el parser
    # exige trace|diff — prepend 'trace' cuando el primer token no es subcmd
    if argv and argv[0] not in ('trace', 'diff') and not argv[0].startswith('-'):
        argv = ['trace'] + argv
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    s1 = sub.add_parser('trace')
    s1.add_argument('url')
    s1.add_argument('--steps', type=int, default=25)
    s1.add_argument('--script', help='JSON file: scripted journey (click/fill/select/press/wait/goto); '
                                     'an action may carry expect_announcement: selector of the live '
                                     'region that must announce after it (4.1.3)')
    s1.add_argument('--auth-state', help='Playwright storage_state JSON (session)')
    s1.add_argument('--timeout', type=int, default=45)
    s1.add_argument('--lang', choices=('en', 'es'), default='en')
    s1.add_argument('--capture-dialog-state', action='store_true',
                    help='record minimal dialog state per step (open modal '
                         'count + focus inside) for diff --gate-dialog-state')
    s1.add_argument('-o', '--out', default='trace.json')
    s2 = sub.add_parser('diff')
    s2.add_argument('a')
    s2.add_argument('b')
    s2.add_argument('--gate-dialog-state', action='store_true',
                    help='opt-in: compare captured dialog state (focus stays '
                         'the only default gate; missing evidence = INCONCLUSIVE)')
    s2.add_argument('--lang', choices=('en', 'es'), default='en')
    a = p.parse_args(argv)
    messages = _TRACE_MESSAGES[a.lang]

    if a.cmd == 'trace':
        script = None
        if a.script:
            try:
                with open(a.script, encoding='utf-8') as f:
                    script = json.load(f)
            except (OSError, ValueError) as e:
                print(json.dumps({'error': messages['bad_script_file'].format(error=e)}, ensure_ascii=False))
                return 1
            if script is None:
                print(json.dumps({'error': messages['invalid_script']}, ensure_ascii=False))
                return 1
        try:
            d = trace(a.url, steps=a.steps, output=a.out, auth_state=a.auth_state,
                      timeout=a.timeout, script=script,
                      capture_dialog_state=a.capture_dialog_state, lang=a.lang)
        except ImportError:
            print(json.dumps({'error': messages['browser_missing']}, ensure_ascii=False))
            return 1
        if 'error' in d:
            print(json.dumps(d, ensure_ascii=False))
            return 1
        # (4.1.3) una expectativa FALLIDA del guion es una regresión medida
        # (código 2, igual que en diff); una sin concluir pide revisión (código 1)
        judged = d['summary'].get('expectations') or {}
        lines = _expectation_lines(d, messages)
        print(json.dumps({'url': d['url'], 'summary': d['summary'], 'out': a.out,
                          **({'expectations': lines, 'note': messages['expect_note']} if lines else {})},
                         ensure_ascii=False, indent=1))
        if judged.get('failed'):
            return 2
        if judged.get('inconclusive'):
            return 1
        return 0
    try:
        with open(a.a, encoding='utf-8') as f:
            ja = json.load(f)
        with open(a.b, encoding='utf-8') as f:
            jb = json.load(f)
    except (OSError, ValueError) as e:
        print(json.dumps({'ok': False, 'error': messages['bad_trace_file'].format(error=e)}, ensure_ascii=False))
        return 1
    verdict = trace_diff(ja, jb, gate_dialog_state=a.gate_dialog_state, lang=a.lang)
    print(json.dumps(verdict, ensure_ascii=False, indent=1))
    if 'error' in verdict:
        return 1
    return 0 if verdict['ok'] else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
