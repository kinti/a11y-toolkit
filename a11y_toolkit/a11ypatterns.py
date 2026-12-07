#!/usr/bin/env python3
"""a11y_patterns — APG keyboard contracts for high-risk ARIA widgets, tested live.

The deterministic piece of "screen-reader regression testing for web
components": detect the widget pattern in the rendered page and PROVE its
keyboard contract against the ARIA Authoring Practices Guide:

  dialog / alertdialog   Esc closes it; focus stays inside while open
                         (modal), focus returns after close
  tablist                ArrowRight/Left move focus between tabs (roving
                         tabindex); the tab becomes selected — by focus
                         (automatic) or by Enter/Space (manual)
  disclosure             activating the button FLIPS aria-expanded (the
                         state must be exposed, not just the visual)

Findings are family `pattern_*` with bilingual remediation. Honesty (what
v1 deliberately does NOT do): only patterns VISIBLE at load are tested —
opening a closed dialog means guessing a trigger flow (side effects on a
real site are never acceptable); nesting/corner cases (combobox, menu,
slider) are future operators, not silent gaps — this is a filter, not a
verdict.

CLI (infrastructure, not a tool — D17, like corpus/mutants/engines):
  a11ypatterns.py https://web [--lang en] [-o report.json]
"""

import argparse
import json
import sys
from datetime import datetime, timezone

from . import a11yi18n

_P = a11yi18n.pair('patterns')  # locales/<lang>.json — community-editable

# patterns visibles en carga: dialogs abiertos, tablists, disclosures, combobox,
# menu buttons y sliders (widgets ARIA de alto riesgo, contratos APG v1+v2)
_COUNTS = r'''() => {
  const vis = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
  return {
    dialogs: [...document.querySelectorAll('[role=dialog], [role=alertdialog], dialog[open]')]
      .filter(vis).length,
    tablists: [...document.querySelectorAll('[role=tablist]')].filter(vis)
      .map(l => l.querySelectorAll('[role=tab]').length),
    disclosures: [...document.querySelectorAll('button[aria-expanded]:not([aria-haspopup="menu"]), [role=button][aria-expanded]:not([aria-haspopup="menu"])')]
      .filter(vis).length,
    comboboxes: [...document.querySelectorAll('[role=combobox]')].filter(vis).length,
    menus: [...document.querySelectorAll('button[aria-haspopup="menu"], [role="button"][aria-haspopup="menu"]')]
      .filter(vis).length,
    sliders: [...document.querySelectorAll('[role="slider"]')].filter(vis).length,
  };
}'''

_INSIDE = r'''() => {
  const el = document.activeElement;
  return !!el && !!el.closest('[role=dialog], [role=alertdialog], dialog');
}'''


def _num_or_none(v):
    try:
        return float((v or '').strip())
    except ValueError:
        return None


def _finding(findings, lang, severity, criterion, key, **fmt):
    cat = _P['es' if lang == 'es' else 'en']
    findings.append({'severity': severity, 'criterion': criterion,
                     'signal': key,
                     'issue': cat[key].format(**fmt),
                     'remediation': cat[key + '_rem']})


def _test_dialogs(page, findings, lang, cap=3):
    """Visible dialogs: Esc closes; focus stays inside (modal); returns after.
    (6a pasada) identidad FIJADA por handle -- un Locator se re-resuelve y, al
    cerrar el primer dialogo, apuntaba al siguiente y lo acusaba de no
    cerrar. Y el ciclo de foco se recorre ENTERO (ida con Tab y vuelta con
    Shift+Tab, hasta el doble de paradas + 3): un unico Tab dejaba escapar
    el foco en el segundo salto."""
    loc = page.locator('[role="dialog"]:visible, [role="alertdialog"]:visible, '
                       'dialog[open]:visible')
    n = min(loc.count(), cap)
    _inside_js = ('(dlg) => { const a = document.activeElement;'
                  ' return dlg === a || dlg.contains(a); }')
    # (7a pasada) TODOS los handles ANTES de tocar nada: cerrar el primer
    # dialogo cambiaba los indices de la lista visible y el segundo quedaba
    # SIN PROBAR
    handles = []
    for i in range(n):
        try:
            h = loc.nth(i).element_handle()
        except Exception:  # noqa: BLE001
            h = None
        handles.append(h)
    for d in handles:
        if d is None:
            continue
        # lanzador identificable (para el retorno de foco tras cerrar):
        # el control que apunta al diálogo por cualquiera de las vías
        # declarativas. Sin lanzador identificable no se juzga el retorno
        try:
            _launch_sel = d.evaluate(
                'el => el.id ? `[aria-controls="${el.id}"],'
                ' [popovertarget="${el.id}"], [commandfor="${el.id}"]` : null')
            launcher = page.query_selector(_launch_sel) if _launch_sel else None
        except Exception:  # noqa: BLE001
            launcher = None
        try:
            d.evaluate('el => (el.querySelector("a[href],button,input,select,textarea,[tabindex]") '
                       '|| el).focus()')
        except Exception:  # noqa: BLE001
            continue
        # primero Escape con el foco DENTRO (estado limpio): cierre y
        # retorno. El walk de contención vendría después y movería el foco
        # por la página, contaminando la lectura del retorno
        page.keyboard.press('Escape')
        page.wait_for_timeout(250)
        try:
            still_open = d.is_visible()
        except Exception:  # noqa: BLE001
            still_open = False
        if still_open:
            is_modal = (d.get_attribute('aria-modal') or '').lower() == 'true'
            if is_modal:
                stops = d.evaluate(
                    'el => el.querySelectorAll('
                    '"a[href],button,input,select,textarea,[tabindex]").length')
                leaked = False
                for _step in range(min(stops * 2 + 3, 12)):
                    page.keyboard.press('Tab')
                    page.wait_for_timeout(90)
                    try:
                        inside = page.evaluate(_inside_js, d)
                    except Exception:  # noqa: BLE001
                        inside = True
                    if not inside:
                        leaked = True
                if not leaked:
                    for _step in range(3):
                        page.keyboard.press('Shift+Tab')
                        page.wait_for_timeout(90)
                        try:
                            inside = page.evaluate(_inside_js, d)
                        except Exception:  # noqa: BLE001
                            inside = True
                        if not inside:
                            leaked = True
                if leaked:
                    _finding(findings, lang, 'medium', '2.4.3', 'pattern_modal_focus_escapes')
            _finding(findings, lang, 'high', '2.1.2', 'pattern_dialog_esc_no_close')
        elif launcher is not None:
            # 2.4.3: cerrado con Escape, el foco vuelve al lanzador (APG).
            # El foco perdido en <body> es el fallo clásico del cierre
            try:
                back = launcher.evaluate(
                    'l => { const a = document.activeElement;'
                    ' return a === l || l.contains(a); }')
            except Exception:  # noqa: BLE001
                back = None
            if back is False:
                _finding(findings, lang, 'medium', '2.4.3',
                         'pattern_dialog_no_focus_return')


def _test_tablists(page, findings, lang, cap=3):
    """Visible tablists: arrows move focus (roving tabindex); activation follows."""
    locs = page.locator('[role="tablist"]:visible')
    n = min(locs.count(), cap)
    for i in range(n):
        tabs = locs.nth(i).locator('[role="tab"]')
        total = tabs.count()
        if total < 2:
            continue
        # APG tablist: horizontal usa Right/Left; VERTICAL (aria-orientation)
        # prescribe Up/Down — acusar de HIGH una tablist vertical correcta era
        # un FP. Se acepta que CUALQUIERA de las dos flechas mueva el foco
        try:
            tabs.nth(0).evaluate('el => el.focus()')
            page.keyboard.press('ArrowRight')
            page.wait_for_timeout(120)
            is_second = page.evaluate(
                '''(tab) => document.activeElement === tab''',
                tabs.nth(1).element_handle())
            if not is_second:
                page.keyboard.press('ArrowDown')
                page.wait_for_timeout(120)
                is_second = page.evaluate(
                    '''(tab) => document.activeElement === tab''',
                    tabs.nth(1).element_handle())
            if not is_second:
                _finding(findings, lang, 'high', '2.1.1', 'pattern_tabs_arrows_dead',
                         n=total)
                continue
            # selección: automática (aria-selected sigue al foco) o manual
            # (Enter/Space activa) — ninguna = estado expuesto muerto
            if (tabs.nth(1).get_attribute('aria-selected') or '').lower() != 'true':
                page.keyboard.press('Enter')
                page.wait_for_timeout(150)
                if (tabs.nth(1).get_attribute('aria-selected') or '').lower() != 'true':
                    page.keyboard.press(' ')   # Space, la otra vía manual
                    page.wait_for_timeout(150)
                    if (tabs.nth(1).get_attribute('aria-selected') or '').lower() != 'true':
                        _finding(findings, lang, 'medium', '4.1.2',
                                 'pattern_tabs_no_activation')
        except Exception:  # noqa: BLE001 — un widget roto no debe matar el pase
            continue


def _panel_visible(page, b):
    """(6a pasada) activar un disclosure consiste en MOSTRAR contenido, no
    en voltear un atributo: el panel es el aria-controls y su VISIBILIDAD
    decide. None cuando no hay panel identificable."""
    cid = (b.get_attribute('aria-controls') or '').strip()
    if not cid:
        return None
    try:
        return page.locator('#' + cid).first.is_visible()
    except Exception:  # noqa: BLE001
        return None


def _test_disclosures(page, findings, lang, cap=8):
    """Disclosure buttons: KEYBOARD activation (Enter, then Space) must open
    the panel -- un disclosure que solo reacciona al raton es teclado-muerto
    y la prueba antigua (solo click) lo aprobaba (6a pasada). Menu buttons
    are excluded -- they are the menu pattern's subject."""
    loc = page.locator('button[aria-expanded]:visible:not([aria-haspopup="menu"]), '
                       '[role="button"][aria-expanded]:visible:not([aria-haspopup="menu"])')
    n = min(loc.count(), cap)
    for i in range(n):
        b = loc.nth(i)
        try:
            name = ((b.get_attribute('aria-label') or '') or b.inner_text()
                    or 'disclosure').strip().replace('\n', ' ')[:40]
            before = (b.get_attribute('aria-expanded') or '').lower()
            panel_before = _panel_visible(page, b)
            b.evaluate('el => el.focus()')
            worked = None
            for key in ('Enter', ' '):
                page.keyboard.press(key)
                page.wait_for_timeout(220)
                after = (b.get_attribute('aria-expanded') or '').lower()
                panel = _panel_visible(page, b)
                if after != before or (panel is True and panel_before is not True):
                    worked = (key, after, panel)
                    break
            if worked is None:
                if before in ('true', 'false'):
                    _finding(findings, lang, 'high', '2.1.1',
                             'pattern_disclosure_keyboard_dead', name=name)
                continue
            _key, after, panel = worked
            if after in ('true', 'false') and panel is False and panel_before is False:
                # voltorea el estado pero el panel NUNCA se muestra
                _finding(findings, lang, 'medium', '4.1.2',
                         'pattern_disclosure_state_frozen', name=name)
            page.keyboard.press(_key)   # dejar la página como estaba (toggle)
            page.wait_for_timeout(150)
        except Exception:  # noqa: BLE001
            continue


def _visible_open(page, sel):
    """Is a matching element visible right now?"""
    try:
        return page.locator(sel).first.is_visible()
    except Exception:  # noqa: BLE001
        return False


def _test_comboboxes(page, findings, lang, cap=3):
    """Comboboxes: activation opens the popup; Escape closes it."""
    loc = page.locator('[role="combobox"]:visible')
    n = min(loc.count(), cap)
    for i in range(n):
        c = loc.nth(i)
        try:
            c.evaluate('el => el.focus()')
            before = (c.get_attribute('aria-expanded') or '').lower()
            # (6a pasada) el popup es el del PROPIO control (aria-controls):
            # un listbox AJENO visible hacia fracasar el Escape de un
            # combobox correcto -- y aprobar su apertura
            cid = (c.get_attribute('aria-controls') or '').strip()
            popup_sel = ('#' + cid) if cid else '[role="listbox"]:visible'
            page.keyboard.press('ArrowDown')
            page.wait_for_timeout(300)
            after = (c.get_attribute('aria-expanded') or '').lower()
            opened = after == 'true' or _visible_open(page, popup_sel)
            if not opened and before != 'true':
                _finding(findings, lang, 'medium', '2.1.1', 'pattern_combobox_no_open')
                continue
            page.keyboard.press('Escape')
            page.wait_for_timeout(250)
            closed = (c.get_attribute('aria-expanded') or '').lower() != 'true' \
                and not _visible_open(page, popup_sel)
            if not closed:
                _finding(findings, lang, 'medium', '2.1.1', 'pattern_combobox_esc_no_close')
        except Exception:  # noqa: BLE001
            continue


def _test_menu_buttons(page, findings, lang, cap=3):
    """Menu buttons: activation opens the menu; Escape closes + refocuses."""
    loc = page.locator('button[aria-haspopup="menu"]:visible, '
                       '[role="button"][aria-haspopup="menu"]:visible')
    n = min(loc.count(), cap)
    for i in range(n):
        b = loc.nth(i)
        try:
            # (6a pasada) apertura por TECLADO (Enter/ArrowDown/Space): un
            # menu que solo abre con raton es teclado-muerto; y «abierto» es
            # el MENU VISIBLE (o su panel aria-controls) -- voltorear
            # aria-expanded sin mostrar nada ya no aprueba
            cid = (b.get_attribute('aria-controls') or '').strip()
            menu_sel = ('#' + cid) if cid else '[role="menu"]:visible'
            b.evaluate('el => el.focus()')
            opened = False
            for key in ('Enter', 'ArrowDown', ' '):
                page.keyboard.press(key)
                page.wait_for_timeout(250)
                if _visible_open(page, menu_sel):
                    opened = True
                    break
            if not opened:
                _finding(findings, lang, 'medium', '2.1.1', 'pattern_menu_no_open')
                continue
            page.keyboard.press('Escape')
            page.wait_for_timeout(250)
            closed = not _visible_open(page, menu_sel) \
                and (b.get_attribute('aria-expanded') or '').lower() != 'true'
            if not closed:
                _finding(findings, lang, 'medium', '2.1.1', 'pattern_menu_esc_no_close')
        except Exception:  # noqa: BLE001
            continue


def _test_sliders(page, findings, lang, cap=3):
    """Custom sliders: arrows change the value; the state trio must be exposed."""
    loc = page.locator('[role="slider"]:visible')
    n = min(loc.count(), cap)
    for i in range(n):
        s = loc.nth(i)
        try:
            has_state = all((s.get_attribute(a) or '').strip() not in ('', None)
                            for a in ('aria-valuenow', 'aria-valuemin', 'aria-valuemax'))
            if not has_state:
                _finding(findings, lang, 'medium', '4.1.2', 'pattern_slider_no_state',
                         name=((s.get_attribute('aria-label') or '') or 'slider')[:40])
            now = (s.get_attribute('aria-valuenow') or '').strip()
            # (6a pasada) la direccion sale del VALOR y sus LIMITES: en el
            # maximo las teclas que INCREMENTAN no pueden mover nada y el
            # slider correcto fallaba -- se prueba una tecla que PUEDA mover
            _mn = _num_or_none(s.get_attribute('aria-valuemin'))
            _mx = _num_or_none(s.get_attribute('aria-valuemax'))
            _nv = _num_or_none(now)
            if _nv is not None and _mx is not None and _nv >= _mx:
                _keys = ('ArrowLeft', 'ArrowDown')      # en el tope: decrementar
            elif _nv is not None and _mn is not None and _nv <= _mn:
                _keys = ('ArrowRight', 'ArrowUp')       # en el suelo: incrementar
            else:
                _keys = ('ArrowRight', 'ArrowUp')
            s.evaluate('el => el.focus()')
            value_changed = False
            for _k in _keys:
                page.keyboard.press(_k)
                page.wait_for_timeout(150)
                if (s.get_attribute('aria-valuenow') or '').strip() != now:
                    value_changed = True
                    break
            if not value_changed:
                _finding(findings, lang, 'high', '2.1.1', 'pattern_slider_arrows_dead')
                continue
            # devolver el valor original (dejar la página como estaba)
            if now and (s.get_attribute('aria-valuenow') or '').strip() != now:
                s.evaluate('(el, v) => el.setAttribute("aria-valuenow", v)', now)
        except Exception:  # noqa: BLE001
            continue


# 2.2.2: carrusel con auto-avance. La detección es MEDIDA (ventana de
# mutaciones), no estructural: un carrusel que solo cambia con interacción
# no dispara. El control de pausa se IDENTIFICA por vocabulario y se CLICA:
# un botón que no para nada es la mitad de la promesa rota.
_JS_CAROUSEL_WATCH = r"""(ms) => {
  const SEL = '[aria-roledescription="carousel" i], .carousel, .slider, '
            + '[data-carousel], [class*="carousel" i]';
  const nodes = [...new Set(document.querySelectorAll(SEL))]
    .filter(el => el.getClientRects().length > 0).slice(0, 2);
  return (async () => {
    const found = [];
    for (const el of nodes) {
      let muts = 0;
      const obs = new MutationObserver(() => { muts++; });
      obs.observe(el, { childList: true, characterData: true, subtree: true });
      await new Promise(r => setTimeout(r, ms));
      obs.disconnect();
      found.push({ sel: el.tagName.toLowerCase() + (el.id ? '#' + el.id : ''),
                   muts, id: el.id || '' });
    }
    return found;
  })();
}"""
_PAUSE_RX = 'paus|stop|detener|parar|halt'


def _pause_control(page, car_id):
    """Busca el botón de pausa (vocabulario) y lo CLICA; devuelve bool.
    El clic vive en el mismo JS: un evaluate no devuelve nodos utilizables."""
    _js = r"""(rx) => {
  const RX = new RegExp(rx, 'i');
  const named = b => ((b.getAttribute('aria-label') || '') + ' '
    + (b.innerText || '')).trim();
  const buttons = [...document.querySelectorAll('button, [role="button"]')]
    .filter(b => b.getClientRects().length > 0);
  const b = buttons.find(b => RX.test(named(b)));
  if (!b) return false;
  try { b.click(); } catch (e) { return false; }
  return true;
}"""
    try:
        return page.evaluate(_js, _PAUSE_RX)
    except Exception:  # noqa: BLE001
        return False


def _test_carousels(page, findings, lang, cap=2, window_ms=2000):
    """Auto-avance medido; pausa identificada por vocabulario y VERIFICADA."""
    try:
        cars = page.evaluate(_JS_CAROUSEL_WATCH, window_ms) or []
    except Exception:  # noqa: BLE001 — página que reacciona mal: sin dato
        return
    for car in cars[:cap]:
        if (car.get('muts') or 0) < 2:
            continue   # sin auto-avance observado: nada que acusar
        btn = _pause_control(page, car.get('id') or '')
        if not btn:
            _finding(findings, lang, 'medium', '2.2.2', 'carousel_autoplay_no_pause')
            continue
        # clic real ya hecho por _pause_control: segunda ventana de mutaciones
        try:
            after = page.evaluate(_JS_CAROUSEL_WATCH, window_ms) or []
            same = next((c for c in after if c.get('sel') == car.get('sel')), None)
        except Exception:  # noqa: BLE001
            same = None
        if same is None or (same.get('muts') or 0) >= 2:
            _finding(findings, lang, 'medium', '2.2.2', 'carousel_pause_ineffective')


def audit_patterns(url, timeout=45, lang='en', auth_state=None, browser='auto'):
    """One url → widget patterns found + contract findings (filter, not verdict)."""
    from .a11ydom import _get_browser, _load_error, _load_page, _pooled_page
    lang = 'es' if lang == 'es' else 'en'
    nav = _get_browser(preferred=browser)
    page, close_page = _pooled_page(nav, auth_state)
    try:
        try:
            _load_page(page, url, timeout * 1000)
            page.wait_for_timeout(400)
        except Exception as e:  # noqa: BLE001
            return _load_error(e, lang, 'could not load: {e}')

        counts = page.evaluate(_COUNTS)
        findings = []
        _test_dialogs(page, findings, lang)
        _test_tablists(page, findings, lang)
        _test_disclosures(page, findings, lang)
        _test_comboboxes(page, findings, lang)
        _test_menu_buttons(page, findings, lang)
        _test_sliders(page, findings, lang)
        _test_carousels(page, findings, lang)
    finally:
        close_page()

    limits = ('Only patterns VISIBLE at page load are tested: opening a closed '
              'dialog means guessing a trigger flow — never acceptable on a '
              'live site. Operators: dialog (Esc + modal containment), '
              'tablist (arrows + activation), disclosure (aria-expanded flips), '
              'combobox (opens + Esc closes), menu button (opens + Esc closes), '
              'slider (arrows change value + value trio exposed). A '
              'clean pass proves THESE contracts at THIS moment — not full '
              'APG conformance.'
              if lang == 'en' else
              'Solo se prueban patrones VISIBLES en carga: abrir un diálogo '
              'cerrado exige adivinar un disparador — jamás aceptable en un '
              'sitio real. Operadores: dialog (Esc + contención modal), '
              'tablist (flechas + activación), disclosure (aria-expanded '
              'cambia), combobox (abre + Esc cierra), menu button (abre + Esc '
              'cierra), slider (flechas cambian el valor + trío de estado '
              'expuesto). Un pase limpio prueba ESTOS contratos en '
              'ESTE momento — no conformidad APG completa.')
    return {'mode': 'patterns', 'url': url,
            'ts': datetime.now(timezone.utc).isoformat(),
            'patterns_seen': {'dialog': counts.get('dialogs', 0),
                              'tablist': len(counts.get('tablists', [])),
                              'tabs': sum(counts.get('tablists', [])),
                              'disclosure': counts.get('disclosures', 0),
                              'combobox': counts.get('comboboxes', 0),
                              'menu': counts.get('menus', 0),
                              'slider': counts.get('sliders', 0)},
            'findings': findings,
            'limits': limits}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('url')
    ap.add_argument('--lang', default='en', choices=['en', 'es'])
    ap.add_argument('--timeout', type=int, default=45)
    ap.add_argument('--auth-state', help='Playwright storage_state JSON (session)')
    ap.add_argument('-o', '--out', help='write the report here (default: stdout)')
    a = ap.parse_args(argv)
    try:
        res = audit_patterns(a.url, timeout=a.timeout, lang=a.lang,
                             auth_state=a.auth_state)
    except ImportError:
        print(json.dumps({'error': 'Playwright not installed: pip install '
                                   'playwright && playwright install chromium'}))
        return 1
    out = json.dumps(res, ensure_ascii=False, indent=1)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(out + '\n')
        print(json.dumps({'url': a.url,
                          'patterns_seen': res.get('patterns_seen'),
                          'findings': len(res.get('findings', [])),
                          'out': a.out}, ensure_ascii=False))
    else:
        print(out)
    return 1 if 'error' in res else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
