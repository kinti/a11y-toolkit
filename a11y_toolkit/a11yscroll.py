#!/usr/bin/env python3
"""Infinite-scroll auditor — the documented a11y disaster nobody automates.

Sources: Deque's "Infinite Scrolling & Role=Feed Accessibility Issues" and the
WAI-ARIA APG Feed pattern. NO official W3C failure technique exists
(verified 2026-09); applicable criteria: 2.4.3 (focus order), 4.1.3 (status
messages) and 2.2.2 (auto-updating content).

What it measures, with real focus and a live-region observer:
  1. Does focus SURVIVE each loading batch? (re-rendering the container
     destroys it — the documented failure)
  2. Is new content ANNOUNCED? (aria-live/status regions receiving text
     during loading; role="feed" container)
  3. Does the feed END or offer an alternative? ("load more" button, footer
     reachability, detectable end)
  4. Structure: role="feed" + role="article" (APG pattern) as positive signal.

Requires local Playwright. A filter with honest judgment, not a verdict.

CLI:
  a11yscroll.py https://medium.com/section [--max-batches 5] [--lang es]
"""

import argparse
import json
import sys

from .a11yaudit import CRIT, T, compute_score

from . import a11yi18n
_TD = a11yi18n.pair('scroll')  # locales/<lang>.json — community-editable

_MON = r"""() => {
  window.__a11yscroll = { events: [], n: 0 };
  const esViva = el => el.closest && el.closest('[aria-live], [role="status"], [role="alert"], [role="log"], [role="feed"]');
  const anota = (tipo, texto) => {
    if (window.__a11yscroll.events.length < 50)
      window.__a11yscroll.events.push({ type: tipo, text: (texto || '').trim().slice(0, 80) });
  };
  new MutationObserver(muts => {
    for (const m of muts) {
      if (m.type === 'characterData' || m.type === 'childList') {
        const el = m.target.nodeType === 1 ? m.target : m.target.parentElement;
        if (el && esViva(el)) {
          const vivo = el.closest('[aria-live], [role="status"], [role="alert"], [role="log"], [role="feed"]');
          anota('anuncio', vivo.innerText || vivo.textContent || '');
        }
      }
    }
  }).observe(document.body, { subtree: true, childList: true, characterData: true });
}"""

_STATE = r"""() => {
  const items = document.querySelectorAll('article, [role="article"]').length
    || document.querySelectorAll('main li').length;
  const feed = document.querySelector('[role="feed"]');
  const activo = document.activeElement;
  const fuera = activo && activo !== document.body
    ? (() => { const r = activo.getBoundingClientRect();
        return r.bottom < -8 || r.top > innerHeight + 8 || (r.width === 0 && r.height === 0); })()
    : false;
  const mas = [...document.querySelectorAll('button, a')]
    .some(b => /más|more|cargar|load/i.test((b.innerText || '').trim()) && b.offsetParent);
  return { items, hasFeed: !!feed, hasFooter: !!document.querySelector('footer, [role="contentinfo"]'),
           focus: activo && activo !== document.body
             ? (activo.tagName.toLowerCase() + (activo.id ? '#' + activo.id : '')) : null,
           focus_offscreen: !!fuera, hasMore: mas,
           scroll: document.documentElement.scrollHeight,
           events: window.__a11yscroll ? window.__a11yscroll.events : [] };
}"""


def _add(findings, lang, sev, code, key, **fmt):
    findings.append({
        'severity': sev, 'criterion': CRIT.get(lang, CRIT['es']).get(code, code),
        'signal': key, 'issue': _TD.get(lang, _TD['es'])[key].format(**fmt),
        'remediation': _TD.get(lang, _TD['es'])[key + '_rem'].format(**fmt),
    })


def _txt(lang, key, **fmt):
    """Fragmento de catálogo en el idioma del informe (no es un hallazgo: no
    lleva `_rem`). Antes `where`/`detail` nacían en inglés fijo."""
    return _TD.get(lang, _TD['es'])[key].format(**fmt)


def audit_scroll(url, max_batches=5, lang='en', timeout=45, auth_state=None, browser='auto',
                 interactive=False, load_more=None):
    from .a11ydom import _LOAD_ERR, _get_browser, _load_error, _load_page, _pooled_page
    nav = _get_browser(preferred=browser)
    # BrowserContext.new_page() NO acepta viewport: _pooled_page lo manda al
    # new_context cuando hay auth_state
    page, close_page = _pooled_page(nav, auth_state, viewport={'width': 1280, 'height': 800})
    try:
        try:
            _load_page(page, url, timeout * 1000)
            page.wait_for_timeout(500)
        except Exception as e:  # noqa: BLE001
            # the bilingual template of the rendered family: the old hard-coded
            # Spanish text came out in English reports (review 2026-11-25)
            return _load_error(e, lang, _LOAD_ERR.get(lang, _LOAD_ERR['en']))
        page.evaluate(_MON)
        page.evaluate("(() => { const c = document.querySelector("
                      "  'article a[href], [role=article] a[href], main li a[href]');"
                      " if (c) c.focus(); })()")
        before = page.evaluate(_STATE)
        initial_focus = before['focus']

        batches = []
        end_reached = False
        via_click = False
        for _t in range(max_batches):
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            grew = False
            for _wait in range(6):   # hasta ~3 s esperando nueva tanda
                page.wait_for_timeout(500)
                e = page.evaluate(_STATE)
                if e['items'] > (batches[-1]['items'] if batches else before['items']) \
                        or e['scroll'] > (batches[-1]['scroll'] if batches else before['scroll']):
                    grew = True
                    break
            if not grew and not via_click and interactive and load_more:
                # (5ª pasada) la prueba ACTIVA exige un control IDENTIFICADO:
                # texto visible EXACTO del «cargar más», nada de subcadenas —
                # /load/ clicaba «Download monthly report» en un feed ajeno al
                # botón. El modo por defecto es PASIVO (solo scroll, jamás
                # click) y el MCP lo declara
                target_found = page.evaluate(
                    "(txt) => { const b = [...document.querySelectorAll('button, a')]"
                    " .find(b => (b.innerText || '').trim() === txt && b.offsetParent);"
                    " return b ? 1 : 0; }", load_more.strip())
                if target_found:
                    page.evaluate(
                        "(txt) => { const b = [...document.querySelectorAll('button, a')]"
                        " .find(b => (b.innerText || '').trim() === txt && b.offsetParent);"
                        " if (b) b.click(); }", load_more.strip())
                    via_click = True
                    for _wait in range(6):
                        page.wait_for_timeout(500)
                        e2 = page.evaluate(_STATE)
                        if e2['items'] > (batches[-1]['items'] if batches else before['items']):
                            grew = True
                            break
            e = page.evaluate(_STATE)
            batches.append(e)
            if not grew:
                end_reached = True
                break
    finally:
        close_page()

    findings = []
    last = batches[-1] if batches else before

    # 1. foco (2.4.3), con la causa separada de la observación (5ª pasada):
    # PERDIDO (activeElement → body) es hallazgo siempre; FUERA DE PANTALLA
    # solo lo es si el feed creció de verdad (el contenido nuevo dejó atrás a
    # un foco quieto) — en un feed estático es el PROPIO scrollTo de la
    # prueba quien lo sacó del viewport, y eso no es un fallo de la página
    focus_tracking = {'initial': initial_focus, 'final': last.get('focus'),
                      'lost': bool(initial_focus) and last.get('focus') is None,
                      'offscreen': bool(last.get('focus_offscreen')),
                      'feed_grew': bool(last.get('items', 0) > before.get('items', 0))}
    if initial_focus:
        if last['focus'] is None:
            _add(findings, lang, 'high', '2.4.3', 'scroll_focus',
                 where=_txt(lang, 'scroll_focus_where_lost'),
                 detail=_txt(lang, 'scroll_focus_detail_was_on', focus=initial_focus))
        elif last['focus_offscreen'] and focus_tracking['feed_grew']:
            _add(findings, lang, 'medium', '2.4.3', 'scroll_focus',
                 where=_txt(lang, 'scroll_focus_where_offscreen'), detail=initial_focus)

    # Guardián de honestidad: sin ítems detectados no hay feed que auditar
    hay_feed_real = before['items'] > 0 or last['items'] > before['items']
    note = None
    if not hay_feed_real:
        note = ('no standard items detected (article, role=article, li in main): the feed is '
                'behind a login/bot wall or uses non-standard markup. Announcement/end signals '
                'are skipped; audit feeds you own with known markup.' if lang == 'en' else
                'no se detectaron ítems con los selectores estándar (article, role=article, '
                'li en main): o el feed está tras login/muro de bots, o usa marcado no estándar. '
                'Las señales de anuncios/fin se omiten; valida feeds propios con marcado conocido.')

    if not interactive:
        _passive_note = ('passive walk: the load-more alternative was NOT '
                        'clicked (read-only default). Re-run with '
                        'interactive=true and load_more="exact visible text" '
                        'to test it.' if lang == 'en' else
                        'recorrido pasivo: la alternativa «cargar más» NO se '
                        'pulsó (por defecto solo lectura). Re-ejecuta con '
                        'interactive=true y load_more="texto exacto visible" '
                        'para probarla.')
        note = (note + ' ' + _passive_note) if note else _passive_note

    # 2. anuncios (4.1.3) — solo si hubo feed real
    if hay_feed_real and batches and not last['hasFeed'] and not last['events']:
        _add(findings, lang, 'medium', '4.1.3', 'scroll_no_announce',
                n=len(batches))

    # 3. fin/alternativa — solo si hubo feed real
    if hay_feed_real and not end_reached and not last['hasMore']:
        _add(findings, lang, 'medium', '2.2.2', 'scroll_no_end', n=len(batches))

    # 4. patrón APG
    if not last['hasFeed']:
        _add(findings, lang, 'low', '1.3.1', 'scroll_no_feed')

    order = {'high': 0, 'medium': 1, 'low': 2}
    findings.sort(key=lambda h: order[h['severity']])
    return {
        'url': url,
        'mode': 'scroll',
        'score': compute_score(findings),
        'summary': {s_: sum(1 for h in findings if h['severity'] == s_)
                    for s_ in ('high', 'medium', 'low')},
        'items': {'before': before['items'], 'after': last['items']},
        'batches': len(batches),
        'end_reached': end_reached,
        'live_announcements': [e['text'] for e in last['events'][:5]],
        'focus': {'initial': initial_focus, 'final': last['focus'],
                 'offscreen': last['focus_offscreen']},
        'focus_tracking': focus_tracking,
        'interactive': bool(interactive),
        'load_more_alternative': last['hasMore'],
        'note': note,
        'findings': findings,
        'limits': _TD.get(lang, _TD['es'])['limits'].format(n=len(batches)),
    }


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('url')
    ap.add_argument('--max-batches', type=int, default=5)
    ap.add_argument('--lang', default='en', choices=['en', 'es'])
    ap.add_argument('--timeout', type=int, default=45)
    a = ap.parse_args(argv)
    try:
        res = audit_scroll(a.url, max_batches=a.max_batches, lang=a.lang, timeout=a.timeout)
    except ImportError:
        print(json.dumps({'error': 'Playwright not installed'}))
        return 1
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 1 if 'error' in res else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
