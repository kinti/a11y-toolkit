#!/usr/bin/env python3
"""Measure the toolkit against the published axe-core rule fixtures.

axe-core ships one integration suite per rule: an HTML snippet plus the
selectors that must fail, pass or need review when that rule runs. This
script builds each snippet the way the axe runner does (assigned to a
#fixture element), runs the toolkit's static and rendered passes on the
same DOM and compares node by node.

- Expected failures count when a finding reports the same element: by any
  finding, and by a finding on one of the rule's WCAG criteria.
- Expected passes are counted when a finding reports the element under one
  of the rule's WCAG criteria. Those are candidates for review, not proven
  false positives: the two engines scope their rules differently.

Suites of deprecated rules are skipped, as the axe runner does. Selectors
are resolved through same-origin frames. The output is a JSON file with
every expected node and a per-rule table sorted by undetected failures.
"""
import argparse
from collections import Counter, defaultdict
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import sys
import threading
from urllib.parse import parse_qs, unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

WCAG_TAG = re.compile(r'^wcag(\d)(\d)(\d{1,2})$')
AA_TAGS = ('wcag2a', 'wcag2aa')
PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<title>axe-core rule fixture</title></head><body><div id="fixture"></div>'
        '<script type="application/json" id="axe-fixture">%s</script>'
        '<script>document.getElementById("fixture").innerHTML = '
        'JSON.parse(document.getElementById("axe-fixture").textContent);</script>'
        '</body></html>')

_TAG_EXPECTED = '''chains => chains.map((chain, index) => {
  let node = null, scope = document;
  for (const selector of chain) {
    node = scope.querySelector(selector);
    if (!node) return 0;
    scope = node.contentDocument;
  }
  node.setAttribute('data-axe-expected', String(index));
  return chain.length;
})'''

_RESOLVE = r'''entries => {
  const hits = [];
  for (const entry of entries) {
    let nodes;
    try { nodes = document.querySelectorAll(entry[0]); } catch (error) { continue; }
    if (!nodes) continue;
    nodes.forEach(node => {
      const above = node.closest('[data-axe-expected]');
      if (above) hits.push([above.getAttribute('data-axe-expected'), entry[1], entry[2],
                            above === node ? 'self' : 'descendant']);
      node.querySelectorAll('[data-axe-expected]').forEach(below => hits.push(
        [below.getAttribute('data-axe-expected'), entry[1], entry[2], 'ancestor']));
    });
  }
  return hits;
}'''


class _Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed = urlsplit(self.path)
        if parse_qs(parsed.query).get('harness') != ['1']:
            return SimpleHTTPRequestHandler.do_GET(self)
        suite = unquote(parsed.path).lstrip('/')
        if not suite.endswith('.html'):
            suite += '.html'
        # containment: the requested path may only read INSIDE the served
        # clone (CodeQL py/uncontrolled-data-used-in-path-expression); a
        # ../… used to read files outside the local corpus
        base = Path(self.directory).resolve()
        target = (base / suite).resolve()
        if base != target and base not in target.parents:
            self.send_error(404)
            return
        snippet = target.read_text(encoding='utf-8')
        # the snippet travels as JSON so its markup is parsed exactly as axe's
        # runner parses it, and no </script> inside it can close the holder
        body = PAGE % json.dumps(snippet).replace('<', '\\u003c').replace('&', '\\u0026')
        data = body.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def _quiet(directory):
    return partial(_Handler, directory=str(directory))


def _criteria(tags):
    return sorted({'%s.%s.%s' % (m.group(1), m.group(2), m.group(3))
                   for m in map(WCAG_TAG.match, tags) if m})


def _suites(root):
    base = root / 'test' / 'integration' / 'rules'
    for spec in sorted(base.glob('*/*.json')):
        if spec.with_suffix('.html').is_file():
            yield spec, json.loads(spec.read_text(encoding='utf-8')).get('rule') or spec.stem


_ID = re.compile(r'^(#[\w.-]+)')
_PATH_LIKE = re.compile(r'^(?:html\b|[a-z][\w-]*\s*(?:>|:nth))')
_ANNOTATION = re.compile(r'^(.*?)(?:\s+\(.*\)|\s+=\s+.*|\s+\u2192.*)$', re.S)


def _selector(value):
    """The element selector inside an example, or None. Examples carry either a
    path ("#id", "html:nth-of-type(1)>body>button"), a path plus a measurement
    ("#id (worst 1.45:1)", "#id = 1:1") or a description that is not a selector
    ("div[role=slider] (aria-valuenow)", a role or attribute name)."""
    found = _ID.match(value)
    if found:
        return found.group(1)
    if _PATH_LIKE.match(value):
        return value
    stripped = _ANNOTATION.match(value)
    if stripped:
        found = _ID.match(stripped.group(1))
        return found.group(1) if found else (
            stripped.group(1) if _PATH_LIKE.match(stripped.group(1)) else None)
    return None


def _selectors(report):
    """(locatable, unlocatable): selector entries of every finding, and the
    findings that carry no element selector at all (aggregated by value or
    role), which cannot be matched to a node."""
    locatable, unlocatable = [], []
    for section in ('findings', 'aaa'):
        for finding in report.get(section) or []:
            if not isinstance(finding, dict):
                continue
            entries = []
            for field in ('paths', 'stable_paths', 'examples'):
                values = finding.get(field)
                if isinstance(values, list):
                    entries.extend((selector, finding.get('signal'), finding.get('criterion'))
                                   for selector in (_selector(value) for value in values
                                                    if isinstance(value, str)) if selector)
            if entries:
                locatable.extend(entries)
            else:
                unlocatable.append((finding.get('signal'), str(finding.get('criterion')).split(' ')[0]))
    return locatable, unlocatable


def _build(page, origin, suite, chains):
    url = '%s/test/integration/rules/%s.html?harness=1' % (origin, suite)
    page.goto(url, wait_until='load', timeout=20000)
    return url, page.evaluate(_TAG_EXPECTED, chains)


def _measure(specs, origin):
    """Three passes: build every DOM and read its HTML, audit it (the rendered
    audit starts its own browser), then rebuild each DOM to resolve nodes."""
    from playwright.sync_api import sync_playwright
    from a11y_toolkit.a11yaudit import audit_html
    from a11y_toolkit.a11ydom import audit_dom_url

    os.environ.setdefault('A11Y_BROWSER_POOL', '0')
    built = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for spec, rule in specs:
            suite = spec.parent.name + '/' + spec.stem
            expectation = json.loads(spec.read_text(encoding='utf-8'))
            chains, kinds = [], []
            for kind, label in (('violations', 'violation'), ('passes', 'pass'),
                                ('incomplete', 'review')):
                for chain in expectation.get(kind) or []:
                    if isinstance(chain, list):
                        chains.append(chain)
                        kinds.append(label)
            url, depth = _build(page, origin, suite, chains)
            built.append({'rule': rule, 'suite': suite, 'chains': chains, 'kinds': kinds,
                          'url': url, 'depth': depth, 'html': page.content()})
        browser.close()

    rows, errors = [], []
    for item in built:
        reports = []
        try:
            reports = [audit_html(item['html'], url=item['url'], lang='en'),
                       audit_dom_url(item['url'], timeout=60, lang='en')]
            errors.extend('%s: %s' % (item['suite'], r['error']) for r in reports if r.get('error'))
        except Exception as exc:  # noqa: BLE001 - a crashing suite is a result
            errors.append('%s: %r' % (item['suite'], exc))
        item['selectors'], item['unlocatable'] = [], []
        for report in reports:
            locatable, unlocatable = _selectors(report)
            item['selectors'].extend(locatable)
            item['unlocatable'].extend(unlocatable)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for item in built:
            page.goto(item['url'], wait_until='load', timeout=20000)
            page.evaluate(_TAG_EXPECTED, item['chains'])
            hits = defaultdict(list)
            for index, signal, criterion, relation in page.evaluate(_RESOLVE, item['selectors']):
                hits[int(index)].append((signal, criterion, relation))
            for index, (chain, kind) in enumerate(zip(item['chains'], item['kinds'])):
                depth = item['depth'][index] or 0
                rows.append({
                    'rule': item['rule'], 'suite': item['suite'],
                    'selector': ' >> '.join(chain), 'expected': kind,
                    'in_frame': depth > 1, 'resolved': bool(depth),
                    'found': sorted(set(hits.get(index, [])),
                                    key=lambda hit: (hit[0], str(hit[1]), hit[2])),
                })
        browser.close()
    return rows, errors, [dict(rule=item['rule'], **{'signal': signal, 'criterion': criterion})
                          for item in built for signal, criterion in item['unlocatable']]


def _rule_details(root):
    details = {}
    for path in sorted((root / 'lib' / 'rules').glob('*.json')):
        rule = json.loads(path.read_text(encoding='utf-8'))
        details[rule['id']] = rule
    return details


def _summary(rows, root):
    rules = defaultdict(lambda: defaultdict(int))
    details = _rule_details(root)
    for row in rows:
        tags = (details.get(row['rule']) or {}).get('tags', [])
        bucket = rules[row['rule']]
        bucket['aa'] = any(tag in tags for tag in AA_TAGS)
        bucket['criteria'] = _criteria(tags)
        # the toolkit reports the criterion with its title ("4.1.2 Name, Role,
        # Value"): the code is the first token
        same = [hit for hit in row['found']
                if str(hit[1]).split(' ')[0] in bucket['criteria']]
        if not row['resolved']:
            bucket['unresolved'] += 1
        elif row['expected'] == 'violation':
            bucket['failures'] += 1
            bucket['failures_any'] += bool(row['found'])
            bucket['failures_same'] += bool(same)
        elif row['expected'] == 'pass':
            bucket['passes'] += 1
            bucket['passes_flagged_same'] += bool(same)
            bucket['passes_flagged_any'] += bool(row['found'])
        else:
            bucket['review'] += 1
            bucket['review_flagged_same'] += bool(same)
    return rules


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--repo', default=os.environ.get('A11Y_AXE_REPO', ''))
    parser.add_argument('--output', type=Path, default=Path('/tmp/a11y-audit/axe-fixtures.json'))
    parser.add_argument('--rules', default='', help='Comma-separated rule ids (default: all)')
    parser.add_argument('--top', type=int, default=25, help='Rules to print (default: 25)')
    parser.add_argument('--raised-caps', action='store_true',
                        help='Raise the report caps in memory (paths 5→60, examples 5→60) '
                             'to separate misses from localization limits')
    args = parser.parse_args()
    if args.raised_caps:
        from a11y_toolkit import a11yaudit, a11ydom
        a11yaudit.MAX_PATHS = 60
        a11yaudit.MAX_EXAMPLES = 60
        a11ydom.MAX_EXAMPLES = 60
    if not args.repo:
        print('axe_fixtures: skipped (missing --repo, an axe-core checkout)')
        return 0
    root = Path(args.repo).resolve()
    wanted = {name.strip() for name in args.rules.split(',') if name.strip()}
    deprecated = {rule['id'] for rule in _rule_details(root).values()
                  if 'deprecated' in rule.get('tags', [])}
    specs = [(spec, rule) for spec, rule in _suites(root)
             if rule not in deprecated and (not wanted or rule in wanted)]
    server = ThreadingHTTPServer(('127.0.0.1', 0), _quiet(root))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = 'http://127.0.0.1:%d' % server.server_port
    try:
        rows, errors, unlocatable = _measure(specs, origin)
    finally:
        server.shutdown()
    rules = _summary(rows, root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'rows': rows, 'errors': errors,
                                      'unlocatable': unlocatable}, ensure_ascii=False,
                                     indent=1) + '\n', encoding='utf-8')
    totals = defaultdict(int)
    for rule, bucket in rules.items():
        for key in ('failures', 'failures_any', 'failures_same', 'passes',
                    'passes_flagged_same', 'review', 'review_flagged_same', 'unresolved'):
            totals[key] += bucket[key]
    print('axe_fixtures: %d suites | expected failures %d: reported by any finding %d, '
          'by one of the rule criteria %d | expected passes %d: flagged under the rule '
          'criteria %d | needs review %d: flagged %d | unresolved selectors %d%s'
          % (len(specs), totals['failures'], totals['failures_any'], totals['failures_same'],
             totals['passes'], totals['passes_flagged_same'], totals['review'],
             totals['review_flagged_same'], totals['unresolved'],
             ' | errors %d' % len(errors) if errors else ''))
    ranked = sorted(rules.items(), key=lambda item: (not item[1]['aa'],
                                                     item[1]['failures_same'] - item[1]['failures'],
                                                     -item[1]['failures']))
    print('%-42s %-3s %7s %7s %7s %7s %7s' % (
        'rule', 'AA', 'fail', 'any', 'same', 'pass', 'flag'))
    for rule, bucket in ranked[:args.top]:
        print('%-42s %-3s %7d %7d %7d %7d %7d' % (
            rule, 'AA' if bucket['aa'] else '-', bucket['failures'], bucket['failures_any'],
            bucket['failures_same'], bucket['passes'], bucket['passes_flagged_same']))
    print('findings without an element selector (not matched to nodes):')
    for signal, count in sorted(Counter(entry['signal'] for entry in unlocatable).items(),
                                key=lambda pair: -pair[1])[:12]:
        print('  %-34s %5d findings' % (signal, count))
    print('→ %s' % args.output)
    return 0


if __name__ == '__main__':
    sys.exit(main())
