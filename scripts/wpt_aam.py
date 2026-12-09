"""Run the computed-role fixtures under WPT html-aam and core-aam.

Run the upstream testharness and assertions twice, using the toolkit's
rendered role resolver and Chromium's CDP accessibility tree respectively.
Label-only subtests, platform API mappings, manual tests and accessibility-tree
or property assertions are outside this computed-role comparison.
"""

import argparse
import asyncio
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote

from wpt_fase2b import _serve

from a11y_toolkit.a11ydom import _JS_NAMEOF, _JS_ROLEOF


SUITES = ('html-aam', 'core-aam')
ROLE_TEST = re.compile(r'\b(?:get_computed_role|(?:verifyRoles(?:AndLabels)?|verifyGenericRoles|'
                       r'verifyRoleOrVariantRoles)BySelector|assignAndVerifyRolesByRoleNames)\s*\(')
WINDOW_SCRIPT = re.compile(r'^// META: script=(\S+)', re.M)

_DRIVER = '''
window.a11yWptTargets = [];
const nativeAX = async (el, field) => {
  if (!el.isConnected) return '';
  const index = window.a11yWptTargets.push(el) - 1;
  try { return await window.a11yReadAX(index, field); }
  finally { delete window.a11yWptTargets[index]; }
};
test_driver_internal.get_computed_label = __LABEL_READER__;
test_driver_internal.get_computed_role = __ROLE_READER__;
add_completion_callback((tests, harness) => {
  window.a11yWptResults = {status: harness.status, message: harness.message,
    tests: tests.filter(test => !test.name.startsWith('Label: '))
      .map(({name, status, message}) => ({name, status, message}))};
});
'''


def _fixtures(root, suite):
    for path in sorted((root / suite).rglob('*')):
        fixture = path.relative_to(root)
        if {'manual', 'aamtests', 'resources'}.intersection(fixture.parts):
            continue
        if (path.suffix == '.html' and not path.name.endswith('-manual.html')
                or path.name.endswith('.window.js')):
            if ROLE_TEST.search(path.read_text(encoding='utf-8')):
                yield fixture.as_posix()


def _window_page(root, fixture):
    """Serve the usual WPT window wrapper around the original JS fixture."""
    sources = ['/resources/testharness.js', '/resources/testharnessreport.js']
    sources += WINDOW_SCRIPT.findall((root / fixture).read_text(encoding='utf-8'))
    scripts = '\n'.join(f'<script src="{escape(source, quote=True)}"></script>' for source in sources)
    return (f'<!doctype html><meta charset="utf-8">\n{scripts}\n<body>\n'
            f'<script src="/{quote(fixture)}"></script>')


async def _native_ax(cdp, index, field):
    remote = (await cdp.send('Runtime.evaluate', {
        'expression': f'window.a11yWptTargets[{index}]',
    }))['result']
    object_id = remote['objectId']
    try:
        nodes = (await cdp.send('Accessibility.getPartialAXTree', {
            'objectId': object_id, 'fetchRelatives': False,
        }))['nodes']
        value = nodes[0].get(field, {}).get('value', '') if nodes and not nodes[0]['ignored'] else ''
        return 'image' if field == 'role' and value == 'img' else value
    finally:
        await cdp.send('Runtime.releaseObject', {'objectId': object_id})


async def _measure(browser, root, origin, fixtures, toolkit):
    context = await browser.new_context(service_workers='block')
    page = await context.new_page()
    if not toolkit:
        cdp = await context.new_cdp_session(page)

        async def read_ax(_, index, field):
            return await _native_ax(cdp, index, field)

        await page.expose_binding('a11yReadAX', read_ax)
    prefix = _JS_NAMEOF + _JS_ROLEOF if toolkit else ''
    role_reader = 'async el => computedRoleOf(el)' if toolkit else "el => nativeAX(el, 'role')"
    label_reader = 'async el => nameOf(el)' if toolkit else "el => nativeAX(el, 'name')"
    driver = _DRIVER.replace('__ROLE_READER__', role_reader).replace('__LABEL_READER__', label_reader)
    vendor = '(() => {' + prefix + driver + '})();'
    window_pages = {f'{origin}/{quote(fixture[:-3])}.html': fixture for fixture in fixtures
                    if fixture.endswith('.window.js')}

    async def route_local(route):
        url = route.request.url
        if not url.startswith(origin + '/'):
            await route.abort()
        elif url == origin + '/resources/testdriver-vendor.js':
            await route.fulfill(content_type='application/javascript', body=vendor)
        elif url in window_pages:
            await route.fulfill(content_type='text/html', body=_window_page(root, window_pages[url]))
        else:
            await route.continue_()

    await context.route('**/*', route_local)
    results = {}
    try:
        for fixture in fixtures:
            url = quote(fixture) if not fixture.endswith('.window.js') else quote(fixture[:-3] + '.html')
            response = await page.goto(f'{origin}/{url}', timeout=15000)
            if not response or not response.ok:
                raise RuntimeError(f'{fixture}: fixture failed to load')
            await page.wait_for_function('window.a11yWptResults', timeout=15000)
            result = await page.evaluate('window.a11yWptResults')
            if not result['tests'] or any(test['status'] not in (0, 1) for test in result['tests']):
                raise RuntimeError(f'{fixture}: incomplete testharness run')
            if result['status'] and 'duplicate test name' not in (result['message'] or ''):
                raise RuntimeError(f'{fixture}: {result["message"]}')
            results[fixture] = result
    finally:
        await context.close()
    return results


def _report(fixtures, toolkit, chromium):
    totals = {suite: Counter() for suite in SUITES}
    results = []
    for fixture in fixtures:
        engine, browser = toolkit[fixture], chromium[fixture]
        if [t['name'] for t in engine['tests']] != [t['name'] for t in browser['tests']]:
            raise RuntimeError(f'{fixture}: subtests differed between passes')
        disagreements = []
        counts = totals[fixture.split('/', 1)[0]]
        for left, right in zip(engine['tests'], browser['tests']):
            counts['tests'] += 1
            counts['toolkit_passed'] += left['status'] == 0
            counts['chromium_passed'] += right['status'] == 0
            counts['both_passed'] += left['status'] == right['status'] == 0
            if left['status'] or right['status']:
                disagreements.append({'test': left['name'], 'toolkit': left['message'] or None,
                                      'chromium': right['message'] or None})
        entry = {'fixture': fixture, 'tests': len(engine['tests']), 'disagreements': disagreements}
        if engine['status'] or browser['status']:
            entry['harness_message'] = engine['message'] or browser['message']
        results.append(entry)
    return totals, results


async def _compare(root, origin, fixtures, toolkit_browser):
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        chromium_browser = await pw.chromium.launch()
        engine_browser = await pw.webkit.launch() if toolkit_browser == 'webkit' else chromium_browser
        chromium = await _measure(chromium_browser, root, origin, fixtures, toolkit=False)
        toolkit = await _measure(engine_browser, root, origin, fixtures, toolkit=True)
        totals, results = _report(fixtures, toolkit, chromium)
        versions = {'chromium_version': chromium_browser.version,
                    'toolkit_browser': toolkit_browser, 'toolkit_browser_version': engine_browser.version}
        if engine_browser is not chromium_browser:
            await engine_browser.close()
        await chromium_browser.close()
    return versions, totals, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', default=os.environ.get('A11Y_WPT_REPO'),
                        help='Local web-platform-tests checkout with both AAM suites')
    parser.add_argument('--toolkit-browser', choices=('chromium', 'webkit'), default='chromium',
                        help='Browser hosting the toolkit role resolver (reference is Chromium CDP)')
    parser.add_argument('--output', type=Path, default=Path('/tmp/a11y-audit/wpt-aam.json'))
    args = parser.parse_args()
    if not args.repo:
        parser.error('specify --repo or A11Y_WPT_REPO')
    root = Path(args.repo).resolve()
    fixtures = []
    for suite in SUITES:
        paths = list(_fixtures(root, suite))
        if not paths:
            parser.error(f'no computed-role fixtures found under {suite}')
        fixtures.extend(paths)
    if not (root / 'resources/testharness.js').is_file():
        parser.error('missing WPT resources/testharness.js')

    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True)
    with _serve(root) as origin:
        versions, totals, results = asyncio.run(_compare(root, origin, fixtures, args.toolkit_browser))
    report = {'wpt_commit': commit.stdout.strip() or None, **versions,
              'suites': totals, 'fixtures': results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for suite, counts in totals.items():
        print(f'{suite}: toolkit on {args.toolkit_browser} {counts["toolkit_passed"]}/{counts["tests"]}, '
              f'Chromium CDP {counts["chromium_passed"]}/{counts["tests"]}')
    print(args.output)
    return 0


if __name__ == '__main__':
    sys.exit(main())
