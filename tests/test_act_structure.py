"""ACT target selection, coverage integrity and rendered structure regressions."""
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
import act_report as act
from a11y_toolkit import a11ydom as dom
from a11y_toolkit.a11yact import act_rules_for, earl
from a11y_toolkit.a11yaudit import audit_html

RULES = {'role_orphan': 'ff89c9', 'aria_owned_invalid': 'bc4a75',
         'aria_global_prohibited': 'kb1m8s', 'table_header_unassigned': 'd0f69e'}
for signal, rid in RULES.items():
    rule, = act_rules_for(signal)
    assert rule['id'] == rid and rule['status'] == 'proposed'
    assert rule['url'].endswith('/' + rid + '/proposed/')
    assert rid in act.REGLAS_RENDERIZADAS
    result = earl({'url': 'https://example.org/', 'findings': [{'signal': signal, 'severity': 'medium'}]})
    assert result['@graph'][0]['earl:test']['url'] == rule['url']


def outcome(rule, markup):
    return act._outcome(act.REGLA_SEÑALES[rule], set(), markup.encode(), rule)[0]


for rule, positive, negative in [
    ('97a4e1', '<div role="custom button">Go</div>', '<button role="link">Go</button>'),
    ('c487ae', '<area href="/" alt="Home">', '<a>Here</a>'),
    ('2t702h', '<details><summary>More</summary></details>', '<details><p><summary>X</summary></p></details>'),
    ('e086e5', '<span role="checkbox">A</span>', '<button>Click</button>'),
    ('2ee8b8', '<button aria-label="X"><b>X</b></button>', '<a href="/" aria-label="X"><img alt="X"></a>'),
    ('7d6734', '<svg><g role="graphics-symbol"></g></svg>', '<img alt="Boat">'),
    ('23a2a8', '<div role="img"></div>', '<svg role="img"></svg>'),
    ('4e8ab6', '<div role="switch"></div>', '<input type="checkbox" role="checkbox">'),
    ('5c01ea', '<span aria-live="polite"></span>', '<p hidden aria-sort="x"></p>'),
    ('6a7281', '<section aria-label="News"></section>', '<div aria-live=""></div>'),
    ('674b10', '<div role="button"></div>', '<input role="   ">'),
    ('73f2c2', '<input autocomplete="name">', '<input autocomplete=" OFF ">'),
    ('73f2c2', '<textarea autocomplete="email"></textarea>', '<fieldset disabled><input autocomplete="email"></fieldset>'),
    ('bc659a', '<meta http-equiv="refresh" content="0;url=/">', '<meta http-equiv="refresh" content="0: url=/">'),
    ('b4f0c3', '<meta name="viewport" content="maximum-scale=5">', '<meta name="viewport" content="width=device-width">'),
    ('de46e4', '<body lang="en">Here</body>', '<html lang="en"><p lang="es"><span hidden>X</span></p></html>'),
    ('a25f45', '<table><tr><td headers="h">A</td></tr></table>', '<div role="cell" headers="h">A</div>'),
    ('8fc3b6', '<object data="music.mp3"></object>', '<object data="text.html"></object>'),
    ('24afc2', '<p style="letter-spacing:1em!important">Wide</p>', '<p style="line-height:2!important">Tall</p>'),
    ('78fd32', '<p style="line-height:2!important">Many words here</p>', '<p style="line-height:2!important"></p>'),
    ('b33eff', '<style>@media (orientation: portrait){body{transform:rotate(0deg)}}</style>',
     '<style>@media (orientation: portrait){body{transform:translateX(1px)}}</style>'),
]:
    assert outcome(rule, positive) == 'earl:passed', (rule, positive)
    for absent in (negative, '<!--' + positive + '-->', '<script>const text = `' + positive + '`</script>'):
        assert outcome(rule, absent) == 'earl:inapplicable', (rule, absent)
assert act._outcome(['ctrl_name'], {'ctrl_name'}, b'', '97a4e1')[0] == 'earl:failed'
assert act._outcome(['contrast_fail'], set(), b'<html>', 'afw4f7', {'afw4f7': 0})[0] == 'earl:inapplicable'
for counts in (None, {}, {'ff89c9': -1}, {'ff89c9': True}):
    try:
        act._outcome(['role_orphan'], set(), b'<html>', 'ff89c9', counts)
    except ValueError:
        continue
    raise AssertionError('missing or malformed rendered measurement was accepted')

# A raster resource inside SVG or object still needs a content judgment.
# Neither its file name nor its title establishes what the pixels contain.
images = """<svg><image href="chart.jpg" xlink:href="old.jpg"/><image xlink:href="flag.png"/>
<image hidden href="absent.png"/></svg><object data="map.JPEG?size=2"></object>
<object type="image/webp" data="/asset"></object>
<object data="movie.mp4"></object><object type="text/html" data="page.png"></object>
<object data="data:image/gif;base64,AAAA"></object>
<object data="screen.png" style="display:none"></object>"""
questions = []
for lang in ('es', 'en'):
    report = audit_html(images, lang=lang)
    assert not any(f['signal'] == 'image_no_text' for f in report['findings'])
    assert act._outcome_preguntas(report, ['image_no_text'])[0] == 'earl:cantTell'
    items = [q for q in report['questions'] if q['rule'] == '0va7u6']
    assert [(q['src'], q['resource_origin']) for q in items] == [
        ('chart.jpg', 'href'), ('flag.png', 'xlink:href'), ('map.JPEG?size=2', 'data'),
        ('/asset', 'data'), ('data:image/gif;base64,AAAA', 'data')]
    questions.append([q['question_id'] for q in items])
assert questions[0] == questions[1] and len(set(questions[0])) == 5

# The precision gate must reject incomplete, duplicate, foreign or assisted runs.
cases = [{'ruleId': 'ff89c9', 'url': 'u1'}, {'ruleId': 'qt1vmo', 'url': 'u2'}]
graph = [{'@type': 'Assertor'}] + [
    {'source': case['url'], 'assertions': [{'test': {'identifier': case['ruleId']},
     'result': {'outcome': result}, 'mode': 'earl:automatic'}]}
    for case, result in zip(cases, ('earl:passed', 'earl:cantTell'))]
assert len(act.automatic_pairs(graph, cases)) == 2
invalid = [graph[:-1], graph + graph[-1:], graph[:1] + [graph[1], graph[1]]]
for index, key, value in [(1, 'mode', 'earl:semiAuto'), (1, 'result', {'outcome': 'earl:untested'}),
                          (1, 'test', {'identifier': 'other'}), (2, 'result', {'outcome': 'earl:passed'})]:
    changed = deepcopy(graph)
    changed[index]['assertions'][0][key] = value
    invalid.append(changed)
for broken in invalid:
    try:
        act.automatic_pairs(broken, cases)
    except ValueError:
        continue
    raise AssertionError(broken)

groups = '<div role="group"><div role="group"><span role="menuitem">X</span></div></div>'
for body, expected in [('<div role="menu">' + groups + '</div>', False), (groups, True),
                       ('<div role="unknown tab">X</div>', True)]:
    assert any(h['signal'] == 'role_orphan' for h in audit_html(body)['findings']) == expected

base = dom.audit_dom({})['score']
for key, signal, penalty in [('roleOrphans', 'role_orphan', 6), ('badOwned', 'aria_owned_invalid', 6),
                             ('badGlobals', 'aria_global_prohibited', 2),
                             ('unassignedHeaders', 'table_header_unassigned', 6)]:
    data = {key: ['#item'], key + 'Total': 24, 'actTargets': {RULES[signal]: 32},
            'iframes_data': [{key: ['#nested'], key + 'Total': 4, 'actTargets': {RULES[signal]: 5}}]}
    dom._merge_iframes(data)
    messages = set()
    for lang in ('es', 'en'):
        report = dom.audit_dom(data, lang=lang)
        h, = [f for f in report['findings'] if f['signal'] == signal]
        assert h['count'] == 28 and h['examples'] == ['#item', 'iframe: #nested']
        assert report['score'] == base - penalty and report['act_targets'][RULES[signal]] == 37
        messages.add((h['issue'], h['remediation']))
    assert len(messages) == 2

print('ACT target selection, EARL integrity, scoring and localization OK')

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print('Browser checks skipped (Playwright unavailable)')
    sys.exit(0)

with sync_playwright() as pw:
    if not Path(pw.chromium.executable_path).exists():
        print('Browser checks skipped (Chromium unavailable)')
        sys.exit(0)
    browser = pw.chromium.launch()
    page = browser.new_page()

    def check(markup, expected=()):
        page.set_content('<!doctype html><html lang="en"><title>Tests</title><body>' + markup + '</body></html>')
        data = page.evaluate(dom._JS, 6)
        report = dom.audit_dom(data)
        found = {f['signal']: f for f in report['findings'] if f['signal'] in RULES}
        assert set(found) == set(expected), (markup, found)
        return report['act_targets'], found

    check('<ol><li role="listitem">One</li></ol><select multiple><optgroup label="A"><option>X</option></optgroup></select>')
    check('<div role="menu">' + groups + '</div>')
    check('<div role="tablist"><span role="none"><b role="tab">A</b></span></div>')
    check('<div aria-busy="true"><div role="list"><span>Loading</span></div></div>')
    check('<p hidden aria-label="x"></p><div inert role="tab"></div><div style="display:none"><ul><p>X</p></ul></div>')
    check('<a href="/" aria-label="Home"></a><my-control aria-label="Count"></my-control>')
    check('<p aria-braillelabel="Read"></p><div aria-roledescription="Banner"></div>', ['aria_global_prohibited'])
    check('<div role="list" aria-owns="x"></div><div role="tablist"><div id="x" role="listitem"></div></div>')
    check('<div role="menu"><div role="group"><div role="group"><span role="link">X</span></div></div></div>',
          ['aria_owned_invalid'])
    check('<div role="tablist"><span role="option">X</span></div>', ['aria_owned_invalid', 'role_orphan'])
    check('<div role="list" id="a" aria-owns="b"></div><div role="list" id="b" aria-owns="a"></div>')
    check('<div role="list" id="host"><span role="listitem">Item</span></div>'
          '<script>document.getElementById("host").attachShadow({mode:"open"}).innerHTML="<slot></slot>"</script>')
    check('<div role="list" aria-owns="x"></div><div id="host"></div>'
          '<script>document.getElementById("host").attachShadow({mode:"open"}).innerHTML='
          '"<span role=listitem id=x>X</span>"</script>', ['role_orphan'])
    check('<table><tr><th>A</th><th>B</th></tr><tr><td colspan="2">Both</td></tr></table>')
    check('<table><tr><th scope="row">A</th><td>12</td></tr></table>')
    check('<table><tr><th rowspan="2" scope="col">A</th><th>B</th></tr>'
          '<tr><td>1</td></tr><tr><td>2</td><td>3</td></tr></table>')
    check('<table role="presentation"><tr><th>No data</th></tr></table>')
    check('<div role="grid" aria-rowcount="100"><div role="row"><div role="columnheader">Virtual</div></div></div>')
    partial = page.evaluate(dom._JS, 6)
    partial['iframes_data'] = [{'actSkipped': {'d0f69e': 2}}]
    dom._merge_iframes(partial)
    assert dom.audit_dom(partial)['act_skipped'] == {'d0f69e': 3}
    _, found = check('<table><tr><th id="one">A</th><th id="two">B</th></tr>'
                     '<tr><td>1</td><td headers="one">2</td></tr></table>', ['table_header_unassigned'])
    assert found['table_header_unassigned']['examples'][0].startswith('#two ')
    check('<table><tr><th>A</th><th>B</th></tr><tr><td><table><tr><td>1</td><td>2</td></tr>'
          '</table></td></tr></table>', ['table_header_unassigned'])
    counts, many = check('<div role="tab">A</div>' * 31, ['role_orphan'])
    assert many['role_orphan']['count'] == counts['ff89c9'] == 31
    assert len(many['role_orphan']['examples']) <= 6
    counts, _ = check('<section tabindex="0" style="height:25px;overflow:auto">'
                      '<div style="height:100px">Article</div></section>'
                      '<dialog id="modal">Details</dialog><script>modal.showModal()</script>')
    assert counts['0ssw9k'] == 1
    page.set_content('<span style="display:block;width:1px;height:1px;overflow:hidden">Hidden</span>')
    assert page.evaluate(dom._JS_TEXT_CLIP)['targets'] == 0
    page.set_content('<p style="overflow:hidden">Visible text</p>')
    assert page.evaluate(dom._JS_TEXT_CLIP)['targets'] == 1
    browser.close()
print('ACT rendered structure regressions OK')
