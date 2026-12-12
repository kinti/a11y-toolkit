"""Missing measurements must never resolve earlier findings."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from a11y_toolkit.a11yaudit import audit_html, completed_report_pages
from a11y_toolkit.a11ybudget import compare, init
from a11y_toolkit.a11ydisprove import disprove
from a11y_toolkit.a11ydom import _same_mask_paint, audit_dom
from a11y_toolkit.a11yevidence import build_pack
from a11y_toolkit.a11yledger import record
from a11y_toolkit.a11ysarif import from_report

url = 'https://test.example/shop'
before = audit_html('<img src="diagram.png">', url)
after = audit_html('<img alt="Diagram" src="diagram.png">', url)
assert 'img_no_alt' in compare(init(before), after)['resolved']
for gap in [{'coverage_truncated': True}, {'budget_exhausted': True},
            {'coverage': [{'truncated': True}]}, {'frame_coverage': {'skipped': 1}},
            {'page_errors': [{'url': url, 'error': 'partial'}]}]:
    partial = dict(after, **gap)
    with patch('a11y_toolkit.a11ydisprove.audit_url', return_value=partial):
        result = disprove(url, report=before)
        assert not result['disprover']['executed'] and result['findings'] == before['findings']
    for report in (partial, {'reports': [partial]}, dict(reports=[after], **gap)):
        assert completed_report_pages(report)[1], report
        assert 'error' in init(report) and 'error' in compare(init(before), report)
        assert 'error' in from_report(report)
        assert build_pack([report])['artifacts'][0]['report_status'] == 'partial'
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'ledger.json'
            record(url, before, path=str(path))
            previous = path.read_bytes()
            assert 'error' in record(url, report, path=str(path))
            assert path.read_bytes() == previous
assert not completed_report_pages(dict(after, coverage=[{'truncated': False}]))[1]
assert not completed_report_pages(dict(before, findings=[dict(before['findings'][0], count=20,
                                                            examples=['only a sample'])]))[1]
print('Coverage gaps block comparisons, including in child reports. Example caps stay comparable.')

# Two channels of a painted edge varied by one across Chromium captures.
edge = bytes([179, 207, 240])
rounded = bytes([180, 208, 240])
white = bytes([255] * 3)
assert _same_mask_paint(edge, rounded, white)
assert not _same_mask_paint(edge, rounded, edge)
assert not _same_mask_paint(edge, rounded, rounded)
assert not _same_mask_paint(edge, bytes([181, 207, 240]), white)
assert not _same_mask_paint(edge, edge, b'')


def refresh(delay):
    return '<meta http-equiv="refresh" content="' + delay + ';url=/next">'

for delay, expected in [('0', None), ('30', 'meta_refresh'), ('72000', 'meta_refresh'),
                        ('72001', 'meta_refresh_long'), ('9' * 4301, 'meta_refresh_long'),
                        ('0' * 5000 + '1', 'meta_refresh'), ('0' * 5000, None)]:
    result = audit_html(refresh(delay))
    hits = [h['signal'] for h in result['findings'] if h['signal'].startswith('meta_refresh')]
    assert hits == ([expected] if expected else []), hits
    rendered = audit_dom({'refresh': [delay], 'viewport': 'maximum-scale=1..5'})
    assert ('meta_refresh' in [f['signal'] for f in rendered['findings']]) == (expected == 'meta_refresh')
with tempfile.TemporaryDirectory() as work:
    src = Path(work) / 'refresh.html'
    src.write_text(refresh('9' * 4301), encoding='utf-8')
    data = subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11y', 'audit', '--file', str(src)],
                          cwd=ROOT, capture_output=True, timeout=30, check=True)
    assert 'findings' in json.loads(data.stdout) and not data.stderr
print('Refresh times preserve the 20-hour boundary and the CLI JSON contract.')
