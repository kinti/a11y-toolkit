"""Independent field-name and orientation evidence, including negative controls."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from a11y_toolkit import a11ydom as dom
from a11y_toolkit.a11yaudit import audit_html
from a11y_toolkit.a11yact import act_ids, earl


def findings(report, signal):
    return [h for h in report['findings'] if h['signal'] == signal]


for key, signal, criterion, rid, cost in [
        ('fields', 'field_name_missing', '4.1.2', 'e086e5', 12),
        ('orientationRotation', 'orientation_rotation', '1.3.4', 'b33eff', 6)]:
    assert act_ids(signal) == [rid]
    messages = set()
    for lang in ('es', 'en'):
        base = dom.audit_dom({}, lang=lang)
        report = dom.audit_dom({key: ['example']}, lang=lang)
        finding, = findings(report, signal)
        assert finding['criterion'].startswith(criterion)
        assert finding['remediation'] and finding['examples'] == ['example']
        assert report['score'] == base['score'] - cost
        assert not findings(report, 'field_label')
        messages.add(finding['issue'])
        assert any(a['earl:test']['url'].endswith('/' + rid + '/') and
                   a['earl:result']['outcome'] == 'earl:failed' for a in earl(report)['@graph'])
    assert len(messages) == 2

source = '<style>@media (orientation:portrait){body {transform:rotate(90deg)}}</style><body><input>'
assert findings(audit_html(source), 'orientation_lock')[0]['severity'] == 'low'
assert findings(audit_html(source), 'field_label')[0]['criterion'].startswith('3.3.2')

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print('Rendered checks skipped without Playwright')
    sys.exit(0)

with sync_playwright() as pw:
    if not Path(pw.chromium.executable_path).exists():
        print('Rendered checks skipped without Chromium')
        sys.exit(0)
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.set_content("""<!doctype html><html lang="en"><title>Booking</title><body>
      <label for="native">Name</label><input id="native">
      <input placeholder="Location"><input type="hidden"><input disabled id="disabled">
      <span id="lbl" hidden>Date</span><div role="textbox" aria-labelledby="lbl"></div>
      <div role="future checkbox" aria-checked="true">Terms</div>
      <div role="textbox" id="value">Some value</div>
      <label for="widget">Notes</label><div role="textbox" id="widget"></div>
      <div role="textbox" hidden></div><div role="textbox" inert></div>
      <details><summary>More</summary><input></details><div aria-hidden="true"><input></div>
      <div id="host"></div><script>
      document.getElementById('host').attachShadow({mode:'open'}).innerHTML =
        '<div role="slider" id="price"></div>';
      </script></body></html>""")
    raw = page.evaluate(dom._JS, 6)
    assert raw['fieldsTotal'] == 4 and set(raw['fields']) == {'#disabled', '#widget', '#value', '#price'}, raw['fields']
    page.set_content('<input>' * 35)
    raw = page.evaluate(dom._JS, 6)
    assert raw['fieldsTotal'] == 35 and len(raw['fields']) == 30
    assert findings(dom.audit_dom(raw), 'field_name_missing')[0]['count'] == 35

    def measure(css, width=1000, height=600, body='Read the agenda'):
        size = dict(width=width, height=height)
        page.set_viewport_size(size)
        page.set_content('<!doctype html><style>' + css + '</style><body>' + body + '</body>')
        data = {}
        dom._probe_orientation(page, data)
        assert page.viewport_size == size
        return data.get('orientationRotation')

    portrait = '@media (orientation:portrait){body{transform:rotate(-90deg)}}'
    assert measure(portrait) and measure(portrait, 600, 1000)
    assert measure('@media (orientation:landscape){html{rotate:0.25turn}}')
    assert measure('body{transform:rotate(5deg)}@media (orientation:portrait){body{transform:rotate(95deg)}}')
    for css in (
        'body{transform:rotate(90deg)}',
        '@media (max-width:750px){body{transform:rotate(90deg)}}',
        portrait + 'body{transform:none!important}',
        portrait + '@media (orientation:portrait){html{rotate:90deg}}',
        portrait + 'body{visibility:hidden}',
        portrait + 'body{transform:scaleX(-1)!important}',
        '@media (orientation:portrait){body{transform:rotate(45deg)}}',
        '@media (orientation:portrait){body{transform:rotate(180deg)}}',
        '@media (orientation:portrait){body{transform:rotate(360deg)}}',
        '@media (orientation:portrait){body{transform:rotateX(90deg)}}',
        '@media (orientation:portrait){body{transform:translateX(10px)}}'
        '@media (max-width:750px){body{transform:rotate(90deg)}}',
        '@media (orientation:portrait){body{transform:translateX(10px)}}'
        '@media (min-height:850px){body{transform:rotate(90deg)}}',
    ):
        assert not measure(css), css
    assert not measure(portrait, body='')
    assert not measure('@media (orientation:portrait){span{transform:rotate(90deg)}}', body='<span>Icon</span>')
    browser.close()

print('Rendered field names, quarter-turn evidence, controls, score and EARL OK')
