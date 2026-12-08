"""Measure rendered toolkit names against the original WPT AccName fixtures.

Compare only expectations that Chromium's accessibility tree confirms. The
toolkit's diagnostic contains non-empty names, so a missing entry is counted
as uncovered. Serve the corpus from its root to keep IDs and dependencies
intact and run the two browser passes separately.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import threading
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_EXPECTATIONS = """(() => {
  const elements = [];
  const roots = [document];
  for (const root of roots) {
    elements.push(...root.querySelectorAll('[data-expectedlabel]'));
    for (const el of root.querySelectorAll('*')) {
      if (el.shadowRoot) roots.push(el.shadowRoot);
    }
  }
  return elements;
})()"""


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@contextmanager
def _serve(root):
    handler = partial(_QuietHandler, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        worker = threading.Thread(target=server.serve_forever)
        worker.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            worker.join()


def _expectations(cdp, limit, name_target):
    group = 'accname-expectations'
    metadata = f"""function() {{
        const target = ({name_target})(this);
        return {{target, expected: this.dataset.expectedlabel, test: this.dataset.testname || ''}};
    }}"""
    try:
        remote = cdp.send('Runtime.evaluate', {'expression': _EXPECTATIONS, 'objectGroup': group})
        properties = cdp.send('Runtime.getProperties', {
            'objectId': remote['result']['objectId'], 'ownProperties': True,
        })
        elements = [prop['value']['objectId'] for prop in properties['result'] if prop['name'].isdigit()]
        for element in elements[:limit]:
            item = cdp.send('Runtime.callFunctionOn', {
                'objectId': element, 'functionDeclaration': metadata, 'returnByValue': True,
            })['result']['value']
            nodes = cdp.send('Accessibility.getPartialAXTree', {
                'objectId': element, 'fetchRelatives': False,
            })['nodes']
            item['native'] = nodes[0].get('name', {}).get('value', '') if nodes and not nodes[0]['ignored'] else None
            yield item
    finally:
        cdp.send('Runtime.releaseObjectGroup', {'objectGroup': group})


def _norm(name):
    return ' '.join(name.split())


def _classify(fixture, expectation, names):
    target = expectation['target']
    expected = _norm(expectation['expected'])
    native = expectation['native']
    engine = names.get(target)
    if native is None:
        status = 'navegador_sin_nodo'
    elif _norm(native) != expected:
        status = 'navegador_diverge'
    elif engine is None:
        status = 'fuera_de_cobertura'
    elif _norm(engine) == expected:
        status = 'ok'
    else:
        status = 'ko'
    return {'fichero': fixture, 'mid': target.removeprefix('#'), 'testname': expectation['test'],
            'esperado': expected, 'nativo': native, 'motor': engine or '', 'estado': status}


def _measure(origin, fixtures, limit):
    from playwright.sync_api import sync_playwright
    from a11y_toolkit.a11ydom import _JS_NAME_TARGET, audit_dom_url

    by_fixture = []
    remaining = limit
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        cdp = page.context.new_cdp_session(page)
        for fixture in fixtures:
            url = f'{origin}/{quote(fixture)}'
            page.goto(url, wait_until='load', timeout=20000)
            expectations = list(_expectations(cdp, remaining, _JS_NAME_TARGET))
            by_fixture.append((fixture, url, expectations))
            if remaining is not None:
                remaining -= len(expectations)
                if remaining == 0:
                    break
        browser.close()

    results = []
    os.environ.setdefault('A11Y_BROWSER_POOL', '0')
    for fixture, url, expectations in by_fixture:
        if not expectations:
            continue
        report = audit_dom_url(url, timeout=60, browser='chromium')
        if report.get('error'):
            raise RuntimeError(f'{fixture}: {report["error"]}')
        names = {item['target']: item['name'] for item in report.get('computed_names', [])}
        results.extend(_classify(fixture, item, names) for item in expectations)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', default=os.environ.get('A11Y_WPT_REPO', ''))
    parser.add_argument('--salida', type=Path, default=Path('/tmp/a11y-audit/wpt-fase2b.json'))
    parser.add_argument('--max', type=int, default=0, help='Maximum expectations, or 0 for all')
    args = parser.parse_args()
    if args.max < 0:
        parser.error('--max must be non-negative')
    if not args.repo:
        print('wpt_fase2b: skipped (missing --repo)')
        return 0
    root = Path(args.repo).resolve()
    fixtures = sorted(file.relative_to(root).as_posix() for file in (root / 'accname').rglob('*.html')
                      if b'data-expectedlabel' in file.read_bytes())
    if not fixtures:
        parser.error('no AccName fixtures found under --repo')
    with _serve(root) as origin:
        results = _measure(origin, fixtures, args.max or None)
    if not results:
        parser.error('no AccName expectations found in the rendered fixtures')
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(results, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    counts = Counter(item['estado'] for item in results)
    covered = counts['ok'] + counts['ko']
    confirmed = covered + counts['fuera_de_cobertura']
    print(f'wpt_fase2b: {len(results)} expectations | Chromium confirmed {confirmed} | '
          f'engine matched {counts["ok"]} of {covered} covered | '
          f'uncovered {counts["fuera_de_cobertura"]} | '
          f'Chromium diverged {counts["navegador_diverge"]}, no AX node {counts["navegador_sin_nodo"]}')
    print(f'→ {args.salida}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
