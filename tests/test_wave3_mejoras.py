#!/usr/bin/env python3
"""Regressions for embedded names, multilevel headers, clamping and live regions."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from a11y_toolkit.a11yaudit import audit_html  # noqa: E402

BASE = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<title>Accessibility checks</title><style>{style}</style></head>'
        '<body><main><h1 id="heading">Accessibility checks</h1>{body}</main></body></html>')


def _findings(report, signal):
    assert not report.get('error'), report.get('error')
    return [finding for finding in report['findings'] if finding['signal'] == signal]


SIMPLE = ('<table><tr><th>Time</th><th>Mon</th><th>Tue</th></tr>'
          '<tr><th>10:00</th><td>A</td><td>B</td></tr>'
          '<tr><th>11:00</th><td>C</td><td>D</td></tr></table>')
COMPLEX = ('<table><tr><th rowspan="2">Time</th><th colspan="2" id="week">Week</th></tr>'
           '<tr><th>Mon</th><th>Tue</th></tr>'
           '<tr><th>10:00</th><td>A</td><td>B</td></tr></table>')
ROWS = ('<table><tr><th>Team</th><th>Member</th><th>Points</th></tr>'
        '<tr><th rowspan="2">Red</th><th>Ana</th><td>10</td></tr>'
        '<tr><th>Ben</th><td>11</td></tr></table>')

assert audit_html(BASE.format(style='', body=SIMPLE))['score'] == 100
for body in (SIMPLE, COMPLEX.replace('<table>', '<table hidden>'),
             COMPLEX.replace('<table>', '<table role="presentation table">'),
             COMPLEX.replace('id="week"', 'scope="colgroup"'),
             COMPLEX.replace('<td>A', '<td headers="week">A')):
    assert not _findings(audit_html(BASE.format(style='', body=body)), 'table_complex_no_assoc')
for body in (COMPLEX, ROWS, COMPLEX.replace('id="week"', 'scope=""'),
             COMPLEX.replace('<td>A', '<td headers="missing">A'),
             COMPLEX.replace('<table>', '<table width="100%">')):
    hits = _findings(audit_html(BASE.format(style='', body=body)), 'table_complex_no_assoc')
    assert len(hits) == 1 and hits[0]['criterion'].startswith('1.3.1') and hits[0]['severity'] == 'low', hits
print('multilevel table review: native edge headers and hidden tables exempt ✓')

try:
    import playwright  # noqa: F401
except ImportError:
    print('Browser checks skipped without Playwright')
    sys.exit(0)

from a11y_toolkit.a11ydom import audit_dom_url  # noqa: E402
from a11y_toolkit.a11ytrace import trace  # noqa: E402


with tempfile.TemporaryDirectory(prefix='a11y-wave3-') as directory:
    folder = Path(directory)

    def fixture(name, body, style=''):
        path = folder / (name + '.html')
        path.write_text(BASE.format(style=style, body=body), encoding='utf-8')
        return path.as_uri()

    report = audit_dom_url(fixture('unlabeled', '<label><input id="email" type="email" '
                                   'style="min-height:32px" value="example@example.test"></label>'))
    fields = _findings(report, 'field_name_missing')
    assert report['score'] == 88 and len(fields) == 1 and fields[0]['examples'] == ['#email'], report

    url = fixture('names', '''
<label><input id="self" type="email" value="example@example.test"></label>
<label><input id="self-role" role="textbox" value="private-value"></label>
<label>Name <input id="wrapped" value="Ada"></label>
<label for="native">Message</label><textarea id="native"></textarea>
<label>Size <select id="size"><option>Large</option></select></label>
<div id="filter">Filter: <input value="red"> and <select>
  <option selected>Spain</option><option>France</option>
</select></div>
<button id="apply" aria-labelledby="filter">Apply</button>
<input id="direct" value="peach" aria-label="Flavor">
<button id="direct-button" aria-labelledby="direct">Action</button>
<span id="custom">Time <span role="slider" aria-valuetext="five" aria-valuenow="5"></span> minutes</span>
<button id="custom-button" aria-labelledby="custom">Action</button>
<span id="sensitive">Code <input type="password" value="password-value"></span>
<button id="sensitive-button" aria-labelledby="sensitive">Continue</button>
<img alt="First image" width="20" height="20"><img alt="Second image" width="20" height="20">
<div id="host"><button slot="action">Slotted action</button></div>
<iframe title="Example" srcdoc="<button id='inside'>Frame action</button>"></iframe>
<script>
document.querySelector('#host').attachShadow({mode:'open'}).innerHTML =
  '<h2 id="shadow">Shadow heading</h2><slot name="action"></slot>';
</script>''')
    report = audit_dom_url(url, timeout=30, lang='en')
    fields = _findings(report, 'field_name_missing')
    assert fields and {'#self', '#self-role'} <= set(fields[0]['examples']), fields
    assert not _findings(report, 'ctrl_name')
    names = {item['target']: item['name'] for item in report['computed_names']}
    expected = {
        '#heading': 'Accessibility checks',
        '#wrapped': 'Name',
        '#native': 'Message',
        '#size': 'Size',
        '#apply': 'Filter: red and Spain',
        # la referencia a un control aporta SU nombre accesible: aria-label
        # gana sobre el value (WPT comp_embedded_control, «Checkbox ARIA
        # Label»); el value entra como contribución embebida (#apply)
        '#direct-button': 'Flavor',
        '#custom-button': 'Time five minutes',
        '#sensitive-button': 'Code',
        '#host ::slotted> #shadow': 'Shadow heading',
        'iframe 1: #inside': 'Frame action',
    }
    assert {target: names.get(target) for target in expected} == expected, names
    assert {'First image', 'Second image', 'Slotted action'} <= set(names.values()), names
    assert '#self' not in names and '#self-role' not in names, names
    assert all('password-value' not in name and 'private-value' not in name for name in names.values()), names
    print('computed names: owner exclusion, direct reference, native elements, distinct targets and frames ✓')

    style = ('.clamp { display:-webkit-box; -webkit-line-clamp:4; -webkit-box-orient:vertical; '
             'overflow:hidden; width:15ch; font:16px/20px sans-serif; }'
             '.inactive { display:block; height:80px }'
             '.decoration { display:block; position:absolute; top:200px; width:1px; height:2px }')
    lines = 'Line 1<br>Line 2<br>Line 3<br>Line 4<br>Line 5'
    clamp_body = f"""
<p class="clamp" id="one-line">{lines}</p>
<p class="clamp" id="disclosed">{lines}<br>Line 6</p>
<button aria-controls="disclosed" onclick="document.querySelector('#disclosed').classList.remove('clamp')">Read more</button>
<p class="clamp inactive" id="inactive">{lines}<br>Line 6</p>
<p class="clamp" id="fits">One line</p>
<p class="clamp" id="decorated" style="position:relative">One line<span class="decoration"></span></p>
<p class="clamp" id="disabled-disclosure">{lines}</p>
<button disabled aria-controls="disabled-disclosure">Read more</button>
"""
    report = audit_dom_url(fixture('clamp', clamp_body, style), timeout=30, lang='en')
    hits = _findings(report, 'line_clamp_truncation')
    assert len(hits) == 1 and hits[0]['criterion'].startswith('1.4.10') and hits[0]['severity'] == 'low', hits
    assert hits[0]['count'] == 2, hits
    assert {example.split()[0] for example in hits[0]['examples']} == {'#one-line', '#disabled-disclosure'}, hits
    assert 'ocultos' not in str(hits), hits
    many = '<p class="clamp">' + lines + '</p>'
    report = audit_dom_url(fixture('clamp-count', many * 14, style), timeout=30)
    hits = _findings(report, 'line_clamp_truncation')
    assert hits[0]['count'] == 14 and len(hits[0]['examples']) == 6, hits
    print('line-clamp: one hidden line, inactive clamp, disclosure and total count ✓')

    url = fixture('storm', '''
<button id="stream">Stream</button>
<div role="log" class="feed"></div>
<script>
let batch = 0;
document.querySelector('#stream').onclick = () => {
  const feed = document.querySelector('[role=log]');
  const current = batch++;
  if (current === 1) feed.className = 'feed-new';
  for (let i = 0; i < 4; i++) setTimeout(() => {
    feed.textContent = 'token ' + (current * 4 + i);
  }, i * 65);
};
</script>''')
    actions = [{'kind': 'click', 'selector': '#stream'}, {'kind': 'wait', 'ms': 750}]
    report = trace(url, script=actions * 2)
    assert 'error' not in report, report.get('error')
    storms = report.get('announcement_storm')
    assert len(storms or []) == 1 and storms[0]['target'] == 'div.feed' and storms[0]['count'] == 8, report
    assert min(storms[0]['steps']) <= 2 and max(storms[0]['steps']) > 2, storms
    assert not any('_region' in event for step in report['steps'] for event in step['announcements'])

    url = fixture('quiet', '''
<button id="stream">Stream</button>
<div aria-live="off" id="off"></div><div role="log" id="log"></div>
''' + '<div role="status" class="status"></div>' * 8 + '''
<script>
document.querySelector('#stream').onclick = () => {
  document.querySelectorAll('.status').forEach(el => { el.textContent = 'Ready'; });
  for (let i = 0; i < 8; i++) setTimeout(() => {
    document.querySelector('#off').textContent = 'silent ' + i;
    if (i < 4) document.querySelector('#log').textContent = 'live ' + i;
  }, i * 65);
};
</script>''')
    report = trace(url, script=actions + [{'kind': 'goto', 'url': url}] + actions)
    assert 'error' not in report, report.get('error')
    assert report['summary']['announcements'] == 40 and not report.get('announcement_storm'), report
    print('announcement storms: actual node identity, repeated destinations across navigation, aria-live=off ✓')

    corpus = folder / 'wpt'
    (corpus / 'accname').mkdir(parents=True)
    (corpus / 'support.js').write_text("document.querySelector('#label').textContent = 'First';", encoding='utf-8')
    (corpus / 'accname/first.html').write_text('''<!doctype html>
<span id="label">Placeholder</span>
<button id="shared" aria-labelledby="label" data-expectedlabel="First"></button>
<script src="/support.js"></script>''', encoding='utf-8')
    (corpus / 'accname/second.html').write_text('''<!doctype html>
<button id="shared" data-expectedlabel='Second &quot;name&quot;'>Second "name"</button>
<h1 data-expectedlabel="Heading">Heading</h1>''', encoding='utf-8')
    output = folder / 'wpt.json'
    command = [sys.executable, str(ROOT / 'scripts/wpt_fase2b.py'), '--repo', str(corpus), '--salida', str(output)]
    calibration = subprocess.run(command, capture_output=True, text=True)
    assert calibration.returncode == 0, calibration.stderr
    records = json.loads(output.read_text(encoding='utf-8'))
    assert [row['estado'] for row in records] == ['ok', 'ok', 'ok'], records
    assert [row['motor'] for row in records] == ['First', 'Second "name"', 'Heading'], records
    calibration = subprocess.run(command + ['--max', '1'], capture_output=True, text=True)
    assert calibration.returncode == 0, calibration.stderr
    assert len(json.loads(output.read_text(encoding='utf-8'))) == 1
    print('WPT benchmark: authored IDs, assets, quote handling, duplicate IDs across fixtures and pair limit ✓')
