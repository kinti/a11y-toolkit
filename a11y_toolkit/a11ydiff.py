#!/usr/bin/env python3
"""Accessibility regression diff between builds — catch regressions before production.

Two commands:

  snapshot   Capture a URL: interactive elements (tag, role, accessible name,
             href) in DOM order + the REAL tab order + the computed
             accessibility tree. Requires Playwright.

  diff       Compare two snapshots: added/removed/renamed interactives,
             focus-order and accessibility-tree changes.

Usage:
  a11ydiff.py snapshot https://jquin.net --out before.json
  # …deploy…
  a11ydiff.py snapshot https://jquin.net --out after.json
  a11ydiff.py diff before.json after.json     # exit 0 ok / 2 regressions
"""

import argparse
import json
import sys
from datetime import datetime, timezone

COLLECTOR = r'''() => {
  const sel = 'a[href], button, input, select, textarea, summary, [tabindex], ' +
              '[contenteditable], video[controls], audio[controls]';
  const visible = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
  return [...document.querySelectorAll(sel)].filter(visible).map((el, i) => {
    let name = el.getAttribute('aria-label') || '';
    if (!name && el.labels && el.labels[0]) name = el.labels[0].innerText;
    if (!name) name = el.getAttribute('title') || '';
    if (!name && el.tagName === 'INPUT' && ['submit', 'button', 'reset'].includes(el.type))
      name = el.value || '';
    if (!name) name = (el.innerText || '').replace(/\s+/g, ' ').trim();
    if (!name) name = el.getAttribute('alt') || '';
    const link = el.closest('a[href]');
    return {
      key: el.id ? '#' + el.id
                 : el.tagName.toLowerCase() + ':' + name.slice(0, 60).toLowerCase() +
                   (link ? ':' + link.getAttribute('href') : ''),
      tag: el.tagName.toLowerCase(),
      id: el.id || null,
      role: el.getAttribute('role') || el.tagName.toLowerCase(),
      name: name.trim().slice(0, 90),
      href: link ? link.getAttribute('href') : null,
      dom: i,
    };
  });
}'''


_LAUNCHERS = {
    'chromium': lambda p: p.chromium.launch(),
    'firefox': lambda p: p.firefox.launch(),
    'webkit': lambda p: p.webkit.launch(),
    'chrome': lambda p: p.chromium.launch(channel='chrome'),
    'msedge': lambda p: p.chromium.launch(channel='msedge'),
}


# firma estable del elemento enfocado — la MISMA doctrina de claves que el
# snapshot (#id o tag:nombre:href); compartida con a11ytrace.
# PRIVACIDAD (revisión externa 2026-11-22): JAMÁS el value de campos
# editables — input.value llevaba al JSON exportado (snapshot/trace/engines)
# lo que la persona hubiera tecleado, contraseñas incluidas. Solo inputs-botón
# (submit/button/reset), cuyo value es el rótulo estático de la página — la
# misma regla que ya seguía el COLLECTOR.
# FOCO PROFUNDO: document.activeElement es el HOST cuando el foco vive en un
# shadow root abierto — la firma baja por la cadena de shadowRoot.activeElement
# para nombrar la parada REAL (revisión externa 12-dic: dos botones internos
# quedaban como «#host» y el recorrido daba por cerrado el ciclo). Un id
# interno solo es único DENTRO de su raíz: la firma compuesta anfitrión→hijo
# no colisiona entre raíces.
FOCUS_KEY_JS = r'''() => {
  const sig = el => {
    const link = el.closest ? el.closest('a[href]') : null;
    let name = el.getAttribute('aria-label') || (el.innerText || '')
      .replace(/\s+/g,' ').trim() || el.getAttribute('title') ||
      (el.tagName==='INPUT' && ['submit','button','reset'].includes(el.type)
        ? el.value : '') || '';
    return el.id ? '#'+el.id : el.tagName.toLowerCase()+':'+name.slice(0,60).toLowerCase()+
      (link ? ':'+link.getAttribute('href') : '');
  };
  let el = document.activeElement;
  if (!el || el === document.body) return null;
  const parts = [sig(el)];
  while (el.shadowRoot && el.shadowRoot.activeElement) {
    el = el.shadowRoot.activeElement;
    parts.push(sig(el));
  }
  return parts.length > 1 ? parts.join('→') : parts[0];
}'''

# Pase de foco por IDENTIDAD de elemento, no por firma: dos enfocables
# distintos pueden compartir firma (dos botones-icono sin name, un Edit por
# fila) y la firma repetida truncaba el pase a la segunda aparición. El primer
# enfocable se marca con un data-attribute (token estático) y la vuelta se
# detecta cuando el ACTIVO es ese mismo elemento; el cap de iteraciones es la
# red de seguridad si el JS del sitio borra el sello. La estampa y la lectura
# usan el foco PROFUNDO (dentro de shadow roots abiertos).
_WALK_DEEP_ACTIVE_JS = r'''() => {
  let el = document.activeElement;
  while (el && el.shadowRoot && el.shadowRoot.activeElement)
    el = el.shadowRoot.activeElement;
  return el;
}'''

_WALK_STAMP_JS = r'''() => {
  let el = document.activeElement;
  while (el && el.shadowRoot && el.shadowRoot.activeElement)
    el = el.shadowRoot.activeElement;
  if (!el || el === document.body) return false;
  try { el.dataset.__a11yWalk = '0'; } catch (e) {}
  return true;
}'''

_WALK_IS_STAMPED_JS = r'''() => {
  let el = document.activeElement;
  while (el && el.shadowRoot && el.shadowRoot.activeElement)
    el = el.shadowRoot.activeElement;
  return !!(el && el.dataset && el.dataset.__a11yWalk === '0');
}'''

_WALK_CLEAN_JS = r'''() => {
  const find = root => {
    let el = root.querySelector('[data-__a11y-walk]');
    if (el) return el;
    for (const r of root.querySelectorAll('*'))
      if (r.shadowRoot && (el = find(r.shadowRoot))) return el;
    return null;
  };
  const el = find(document);
  if (el) el.removeAttribute('data-__a11y-walk');
}'''


def _walk_focus(page, cap):
    """Tab walk → (focus order, coverage). Stops on wrap by element identity
    (the stamped first focusable) and on the iteration cap. The old secondary
    «signature repeats» stop TRUNCATED the walk at the second of two
    same-named controls (Edit, Edit, Continue → one stop): a repeated
    signature is a duplicate control, not a wrap — only the stamped node (or
    the cap, if the site's JS eats the stamp) closes the circle.

    A repeated CONTAINER identity is not wrap proof either (CSS-generated
    controls — a carousel's ::scroll-button stops — all report the ORIGIN
    element as activeElement): the walk only closes on the stamp when some
    DISTINCT identity was seen in between, walks to the cap otherwise and
    declares coverage 'identity-incomplete' (several stops may share one
    signature in the recorded order)."""
    order = []
    page.keyboard.press('Tab')
    if not page.evaluate(_WALK_STAMP_JS):
        return order, 'complete'   # nothing focusable (body stayed active)
    first = page.evaluate(FOCUS_KEY_JS)
    if first is None:
        return order, 'complete'
    order.append(first)
    distinct_seen = False
    collapsed = 0
    for _ in range(cap):
        page.keyboard.press('Tab')
        info = page.evaluate(FOCUS_KEY_JS)
        if info is None:
            break
        if page.evaluate(_WALK_IS_STAMPED_JS):
            if distinct_seen:
                break   # focus returned to the FIRST element: full circle
            # the stamped identity AGAIN without anything distinct in
            # between: controles generados por CSS comparten el elemento
            # origen — el "círculo" no está probado, se sigue andando
            collapsed += 1
            continue
        order.append(info)
        if len(set(order)) > 1:
            distinct_seen = True
    try:
        page.evaluate(_WALK_CLEAN_JS)   # leave the page as we found it
    except Exception:  # noqa: BLE001 — best-effort cleanup
        pass
    coverage = 'identity-incomplete' if (collapsed or not distinct_seen) else 'complete'
    return order, coverage


def snapshot(url, output=None, auth_state=None, engine='chromium'):
    """Captura una URL. Con salida=None devuelve los datos sin escribir fichero.
    engine: chromium (default), firefox, webkit, chrome, msedge — la misma
    captura en otro motor es la materia prima de la matriz cross-engine."""
    from playwright.sync_api import sync_playwright
    # The browser pool leaves its own loop as this thread's «running loop»
    # after a11y_audit_dom and friends; opened on top of it, this second sync
    # session died with «Playwright Sync API inside the asyncio loop».
    # Detach the pool loop first, re-attach it when this session is over.
    from .a11ydom import _OwnSyncSession
    with _OwnSyncSession(), sync_playwright() as p:
        launch = _LAUNCHERS.get(engine or 'chromium', _LAUNCHERS['chromium'])
        nav = launch(p)
        ctx = nav.new_context(storage_state=auth_state) if auth_state else nav
        page = ctx.new_page() if auth_state else nav.new_page()
        from .a11ydom import _NavigationHTTPError, _load_page
        try:
            _load_page(page, url, timeout=45000, wait_until='networkidle')
        except _NavigationHTTPError as error:
            nav.close()
            return error.report()
        elements = page.evaluate(COLLECTOR)

        # Árbol de accesibilidad REAL (roles/nombres computados, lo que anuncia
        # un lector de pantalla). Playwright ≥1.49; si no está, se omite.
        tree = None
        try:
            tree = page.locator('body').aria_snapshot()
            if len(tree) > 60_000:
                tree = tree[:60_000] + '\n… (truncado)'
        except Exception:  # noqa: BLE001
            tree = None

        order, coverage = _walk_focus(page, len(elements) * 2 + 10)
        nav.close()

    data = {'url': url, 'ts': datetime.now(timezone.utc).isoformat(),
             'elements': elements, 'focus_order': order,
             'focus_coverage': coverage}
    if tree is not None:
        data['accessibility_tree'] = tree
    if output:
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    return data


_NOTE = {
    'es': ('Elementos sin id se casan por tag+nombre+href: renombrar produce '
           'eliminado+añadido, no un diff fino. Usa ids estables para trazabilidad.'),
    'en': ('Elements without ids are matched by tag+name+href: renaming shows as '
           'removed+added, not a fine-grained diff. Use stable ids for traceability.'),
}


def diff(a, b, lang='en'):
    for capture in (a, b):
        if 'error' in capture:
            return {**capture, 'ok': False}
    # multiset por firma: dos controles con el MISMO nombre (Edit por fila,
    # botones-icono sin name) son dos elementos — un dict por clave los
    # colapsaba y el diff decía «sin cambios» ante una duplicación
    from collections import Counter
    ca = Counter(x['key'] for x in a['elements'])
    cb = Counter(x['key'] for x in b['elements'])
    aniadidos = sorted((cb - ca).elements())
    removed = sorted((ca - cb).elements())
    ea = {x['key']: x for x in a['elements']}
    eb = {x['key']: x for x in b['elements']}
    renamed = []
    for k in set(ea) & set(eb):
        if ea[k]['name'] != eb[k]['name']:
            renamed.append({'key': k, 'before': ea[k]['name'], 'after': eb[k]['name']})

    oa, ob = a['focus_order'], b['focus_order']
    # conjuntos UNA vez (revisión externa 2026-11-22): rebuilds por parada
    # eran O(a·b) — 646 ms con 4.800 stops; ahora O(a+b) y el orden de las
    # listas resultantes se conserva igual (filtro sobre la lista original)
    sa, sb = set(oa), set(ob)
    common_a = [x for x in oa if x in sb]
    common_b = [x for x in ob if x in sa]
    focus_removed = [x for x in oa if x not in sb]   # perdió el Tab: regresión real
    focus_added = [x for x in ob if x not in sa]    # nuevo enfocable: cambio, no pérdida
    focus_changed = common_a != common_b
    first_divergence = next((i for i, (x, y) in enumerate(zip(common_a, common_b)) if x != y), None)

    # Árbol de accesibilidad: si ambos snapshots lo traen, detecta cambios en
    # roles/nombres computados que la lista de interactivos no ve.
    tree_changed = None
    tree_diff = None
    _ta = a.get('accessibility_tree', a.get('arbol_accesible'))   # clave vieja: compat
    _tb = b.get('accessibility_tree', b.get('arbol_accesible'))
    if _ta is not None and _tb is not None:
        la, lb = _ta.splitlines(), _tb.splitlines()
        tree_changed = la != lb
        if tree_changed:
            tree_diff = [f'- {la[i]}' for i in range(min(len(la), len(lb)))
                          if la[i] != lb[i]][:5]
            tree_diff += [f'+ {lb[i]}' for i in range(min(len(la), len(lb)))
                           if i < len(lb) and la[i] != lb[i]][:5]

    # perder un elemento del orden de foco ES la regresión que este diff
    # existe para cazar (p. ej. tabindex="-1" añadido al botón de pago):
    # el elemento sigue existiendo, pero ya no es alcanzable por teclado.
    ok = not (aniadidos or removed or renamed or focus_changed
              or focus_removed or tree_changed)
    # captura con identidad de foco incompleta (controles generados por CSS
    # que comparten el elemento origen): las diferencias que SE ven siguen
    # siendo hallazgos, pero secuencias IGUALES no prueban igualdad real
    focus_inconclusive = any(c.get('focus_coverage') == 'identity-incomplete'
                             for c in (a, b))
    return {
        'ok': ok,
        **({'focus_inconclusive': True} if focus_inconclusive else {}),
        'summary': {
            'elements': {'before': len(a['elements']), 'after': len(b['elements'])},
            'added': len(aniadidos), 'removed': len(removed),
            'renamed': len(renamed),
            'focus_order_changed': focus_changed or bool(focus_removed),
        },
        'added': aniadidos, 'removed': removed, 'renamed': renamed,
        'focus': {'before': oa, 'after': ob, 'first_divergence': first_divergence,
                  'removed': focus_removed, 'added': focus_added,
                  'reordered': bool(focus_changed and not focus_removed and not focus_added)},
        'tree': {'changed': tree_changed, 'first_differences': tree_diff},
        'note': _NOTE.get(lang, _NOTE['en']),
    }


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    s1 = sub.add_parser('snapshot')
    s1.add_argument('url')
    s1.add_argument('--out', default='snapshot.json')
    s2 = sub.add_parser('diff')
    s2.add_argument('a')
    s2.add_argument('b')
    a = p.parse_args(argv)

    if a.cmd == 'snapshot':
        try:
            d = snapshot(a.url, a.out)
        except ImportError:
            print(json.dumps({'error': 'Playwright not installed: pip install playwright && playwright install chromium'}))
            return 1
        if 'error' in d:
            print(json.dumps(d, ensure_ascii=False))
            return 1
        print(json.dumps({'url': d['url'], 'elements': len(d['elements']),
                          'focus_steps': len(d['focus_order']), 'out': a.out},
                         ensure_ascii=False, indent=1))
        return 0
    def _load_snapshot(path, label):
        try:
            with open(path, encoding='utf-8') as f:
                return json.load(f)
        except OSError as e:
            print(json.dumps({'error': f'could not read {label}: {e}'}))
            return None
        except json.JSONDecodeError as e:
            print(json.dumps({'error': f'invalid JSON in {label}: {e}'}))
            return None

    ja = _load_snapshot(a.a, a.a)
    if ja is None:
        return 1
    jb = _load_snapshot(a.b, a.b)
    if jb is None:
        return 1
    verdict = diff(ja, jb)
    print(json.dumps(verdict, ensure_ascii=False, indent=1))
    if 'error' in verdict:
        return 1
    return 0 if verdict['ok'] else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
