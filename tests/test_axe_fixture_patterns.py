#!/usr/bin/env python3
"""Engine behavior measured against the published axe-core rule fixtures.

scripts/axe_fixtures.py runs every axe-core rule fixture through the static
and rendered passes and compares node by node. These tests pin the patterns
that comparison showed: naming prohibited by the role, role fallback tokens
and abstract roles, required ARIA attributes satisfied by their text value,
unnamed button inputs, a label that wraps a button, invalid lang values on
any element, element paths on findings that used to carry only a value or a
role name, ARIA values and ranges, broken ARIA relationships, contrast
findings that locate every failing element, and three accessible-name
computations that Chromium resolves differently.

The rendered part is skipped when Playwright is not installed.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_html  # noqa: E402

PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>%s</title>'
        '</head><body><main>%s</main></body></html>')


def _report(body, lang='en'):
    return audit_html(PAGE % ('patterns', body), lang=lang)


def _finding(report, signal):
    return next((f for f in report.get('findings', []) if f['signal'] == signal), None)


def _signals(report):
    return {f['signal'] for f in report.get('findings', [])}


def _nth(tag, index):
    """The static pass locates an element by its position, not by its id."""
    return 'html:nth-of-type(1)>body:nth-of-type(1)>main:nth-of-type(1)>%s:nth-of-type(%d)' % (tag, index)


def _located(report, signal):
    """The finding exists, carries its element and says which one."""
    finding = _finding(report, signal)
    assert finding and finding.get('paths'), (signal, report.get('findings'))
    return finding


PROHIBITED_ROLES = ('caption', 'code', 'deletion', 'emphasis', 'generic', 'insertion', 'mark',
                    'paragraph', 'strong', 'subscript', 'superscript', 'suggestion')
PROHIBITED_TAGS = ('div', 'span', 'p', 'strong', 'em', 'b', 'i', 'u', 's', 'small', 'code',
                   'kbd', 'samp', 'var', 'cite', 'q', 'mark', 'ins', 'del', 'sub', 'sup',
                   'pre', 'label', 'legend', 'dd', 'time', 'data', 'abbr', 'bdi', 'bdo',
                   'caption', 'figcaption', 'rt')

# ── 1. naming a role that forbids a name (aria-prohibited-attr, 4.1.2) ───────
for role in PROHIBITED_ROLES:
    report = _report('<div role="%s" aria-label="x" id="r"></div>' % role)
    finding = _located(report, 'aria_name_prohibited')
    assert finding['count'] == 1 and finding['severity'] == 'medium', finding
    assert finding['criterion'].startswith('4.1.2'), finding
    assert finding['examples'] == ['div[role=%s][aria-label]' % role], finding
    assert finding['paths'] == [_nth('div', 1)], finding
body = ''.join('<%s aria-label="x"></%s>' % (tag, tag) for tag in PROHIBITED_TAGS)
body += '<a aria-label="x"></a><area aria-label="x">'
report = _report(body)
finding = _located(report, 'aria_name_prohibited')
assert finding['count'] == len(PROHIBITED_TAGS) + 2, finding
# the public cap stays: five examples and five paths name the element, the total is the count
assert len(finding['examples']) == 5 and 'p[aria-label]' in finding['examples'], finding
assert len(finding['paths']) == 5, finding.get('paths')
# no valid token in role: the element has no role, and generic forbids a name
report = _report('<div role="foo bar" aria-label="x"></div>')
assert _finding(report, 'aria_name_prohibited'), report['findings']
print('1. aria-label on a role that forbids a name (%d roles, %d tags, links without href) '
      'is a finding with its element ✓' % (len(PROHIBITED_ROLES), len(PROHIBITED_TAGS)))

# aria-labelledby: the name depends on what the reference holds
report = _report('<div role="caption" aria-labelledby="h"></div><h1 id="h" hidden>Hello</h1>'
                 '<div role="code" aria-labelledby="empty" aria-label="Name"></div>'
                 '<p id="empty"></p>')
finding = _located(report, 'aria_name_prohibited')
assert finding['count'] == 2, finding
assert not _finding(report, 'aria_name_prohibited_review'), report['findings']
report = _report('<div role="paragraph" aria-labelledby="t"></div><span id="t">Title</span>'
                 '<div role="mark" aria-labelledby="missing"></div>'
                 '<div role="term" aria-labelledby="nowhere"></div>'
                 '<div aria-labelledby="self" id="self"></div>')
assert not _finding(report, 'aria_name_prohibited'), report['findings']
assert _finding(report, 'aria_name_prohibited_review')['count'] == 3, report['findings']
print('   labelledby to a hidden reference fails; to visible text, to nothing or to an empty '
      'reference goes to review ✓')

# ── 2. what the rule leaves alone ─────────────────────────────────────────────
clean = ('<div aria-label="  "></div><div aria-labelledby=" "></div>'
         '<div role="foo dialog" aria-label="x"></div><div role="button" aria-label="x"></div>'
         '<button><span aria-label="x"></span></button>'
         '<a href="#" aria-label="Home"></a><img aria-label="Logo" alt="Logo">'
         '<nav aria-label="Main"></nav><section aria-label="News"></section>'
         '<ul aria-label="Steps"><li aria-label="One">1</li></ul>'
         '<div role="presentation" aria-label="x"></div><h2 aria-label="x"></h2>'
         '<my-chip aria-label="Close"></my-chip>'
         '<a href="#"><h1 role="none"><span aria-label="x"></span></h1></a>'
         '<div role="alert" aria-label="Alert"></div><form aria-label="Search"></form>'
         '<div aria-label="x" hidden></div><div aria-label="x" style="display:none"></div>'
         '<template><div aria-label="x"></div></template>')
report = _report(clean)
assert 'aria_name_prohibited' not in _signals(report), [f for f in report['findings']
                                                        if 'prohibited' in f['signal']]
assert 'aria_name_prohibited_review' not in _signals(report), [f for f in report['findings']
                                                               if 'prohibited' in f['signal']]
# the nearest ancestor WITH a role decides: a grid does not absorb the name, a button does
report = _report('<div role="grid"><span><span aria-label="x" id="g"></span></span></div>'
                 '<button><span role="grid"><span aria-label="x" id="b"></span></span></button>')
assert _finding(report, 'aria_name_prohibited')['count'] == 2, report['findings']
assert [path.rsplit('main:nth-of-type(1)>', 1)[1] for path in _finding(report, 'aria_name_prohibited')['paths']] == [
    'div:nth-of-type(1)>span:nth-of-type(1)>span:nth-of-type(1)',
    'button:nth-of-type(1)>span:nth-of-type(1)>span:nth-of-type(1)'], report['findings']
# an element WITH text goes to review, not to the finding: its own, a descendant's
# (at any depth), sr-only text, or text left unterminated at the end of the document
report = _report('<div aria-label="Section" id="with-text">Visible text</div>'
                 '<div aria-label="Wrap" id="nested"><span>Deep text</span></div>'
                 '<p aria-label="Download" id="deep"><span><b>Download</b></span></p>'
                 '<span aria-label="Clip" id="sr" class="sr-only">Screen-reader text</span>'
                 '<p aria-label="Lead" id="unclosed">Trailing')
assert not _finding(report, 'aria_name_prohibited'), report['findings']
review = _finding(report, 'aria_name_prohibited_review')
assert review['severity'] == 'low' and review['criterion'].startswith('4.1.2'), review
assert review['count'] == 5 and len(review['paths']) == 5, review
# hidden text (display:none) is NOT visible text: the name is lost, hard finding
report = _report('<p aria-label="Hint" id="h"><span style="display:none">Full hint</span></p>'
                 '<div aria-label="Gone" id="g" aria-hidden="true">Invisible</div>')
finding = _finding(report, 'aria_name_prohibited')
assert finding and finding['count'] == 1, report['findings']
assert not _finding(report, 'aria_name_prohibited_review'), report['findings']
report = audit_html('<html lang="en"><body><div aria-label="x">Trailing text')
assert _finding(report, 'aria_name_prohibited_review'), report['findings']
print('2. empty value, fallback role, custom element, child of a control, named roles and '
      'hidden elements stay quiet; text content goes to review ✓')

# ── 3. role tokens (aria-roles): the first VALID token wins ──────────────────
report = _report('<div role="foo button"></div><div role="none foo"></div>'
                 '<div role="button alert"></div><div role="menuitem foo"></div>'
                 '<div role="sectionheader"></div><div role="graphics-document"></div>')
assert 'role_unknown' not in _signals(report), [f['signal'] for f in report['findings']]
report = _report('<div role="foo bar" id="a"></div><div role="command"></div>'
                 '<div role="lol" id="c"></div>')
finding = _located(report, 'role_unknown')
assert finding['examples'] == ['foo', 'command', 'lol'], finding
assert finding['paths'] == [_nth('div', 1), _nth('div', 2), _nth('div', 3)], finding
# a present but whitespace-only role has no tokens: nothing to report, nothing to crash
report = _report('<div role=" ">x</div>')
assert not _finding(report, 'role_unknown'), report['findings']
# abstract roles are not for authors: the browser ignores them
report = _report(''.join('<div role="%s"></div>' % role for role in (
    'command', 'composite', 'input', 'landmark', 'range', 'roletype', 'section',
    'sectionhead', 'select', 'structure', 'widget', 'window')))
assert _finding(report, 'role_unknown')['count'] == 12, report['findings']
assert _finding(_report('<div role="btn"></div>'), 'role_unknown')
print('3. role="foo button" is a button; no valid token is an unknown role with its path; '
      'the 12 abstract roles are unknown ✓')

# ── 4. required attribute satisfied by its text value (aria-required-attr) ────
assert not _finding(_report('<div role="slider" aria-valuetext="3 minutes"></div>'), 'role_required_attr')
assert not _finding(_report('<div role="spinbutton" aria-valuetext="five"></div>'), 'role_required_attr')
assert _finding(_report('<div role="slider"></div>'), 'role_required_attr')
assert _finding(_report('<div role="slider" aria-valuetext="  "></div>'), 'role_required_attr')
print('4. aria-valuetext provides the value a range role requires ✓')

# ── 5. unnamed button inputs (input-button-name, 4.1.2) ───────────────────────
report = _report('<input type="button" id="b1"><input type="submit" value="" id="b2">'
                 '<input type="reset" value="" id="b3"><input type="button" value="Save">'
                 '<input type="submit"><input type="reset"><input type="image" alt="Sign in">'
                 '<input type="button" value="" aria-label="Close" id="b4">'
                 '<input type="button" value="  " disabled>')
finding = _located(report, 'ctrl_name')
assert finding['count'] == 3, finding
assert finding['paths'] == [_nth('input', 1), _nth('input', 2), _nth('input', 3)], finding
print('5. <input type=button> without value and empty submit/reset values are unnamed; '
      'a value, the default submit label, an alt, an aria-label and disabled name them ✓')

# ── 6. a label that wraps its button is not an orphan (label, 3.3.2) ──────────
assert not _finding(_report('<label>Name<button id="b"></button></label>'), 'label_orphan')
assert not _finding(_report('<label>Name<button>Save</button></label>'), 'label_orphan')
assert not _finding(_report('<label>Name<output id="o">42</output></label>'), 'label_orphan')
assert _finding(_report('<label>Name</label>'), 'label_orphan')
print('6. a label wrapping a button or an output labels it; a label with no control is '
      'still orphan ✓')

# ── 7. invalid lang where a passage of text is read (valid-lang, 3.1.2) ────
report = _report('<p lang="gibberish-US" id="l1">Unknown words</p>'
                 '<p xml:lang="gibberish-US" id="l2">Unknown words</p>'
                 '<p lang=" " id="l3">Spaced out</p><article lang="english" id="l4">Text</article>'
                 '<p lang="es-MX">ok</p><p lang=""></p><span lang="en">ok</span>'
                 '<p lang="en-US-GB">extra subtags do not change the language</p>'
                 '<p lang="invalid" id="l0"></p>')
finding = _located(report, 'element_lang_invalid')
assert finding['count'] == 4 and len(finding['paths']) == 4, finding
assert finding['criterion'].startswith('3.1.2'), finding
assert 'lang="gibberish-US"' in finding['examples'][0] and 'xml:lang' in finding['examples'][1], finding
assert all('#l0' not in path for path in finding['paths']), finding
print('7. lang / xml:lang with an invalid value where text is read, with its path; an empty '
      'element, valid and empty values stay quiet ✓')

# ── 8. element paths on findings that only carried a value ────────────────────
report = _report('<div aria-expanded="yes" id="v1"></div><div aria-level="2.5" id="v2"></div>'
                 '<input type="checkbox" id="v3" aria-checked="maybe">')
finding = _located(report, 'aria_value_invalid')
assert finding['count'] == 3 and len(finding['paths']) == 3, finding
assert finding['paths'] == [_nth('div', 1), _nth('div', 2), _nth('input', 1)], finding
assert _located(_report('<input type="text" id="f1">'), 'field_label')
assert _located(_report('<button aria-labelledby="nowhere" id="r1">Go</button>'), 'aria_ref_missing')
print('8. aria_value_invalid, field_label and aria_ref_missing locate their elements ✓')

# ── 9. ARIA values: token lists and ranges (aria-valid-attr-value, 4.1.2) ─────
report = _report('<div aria-haspopup="stuff" id="a1"></div><div aria-invalid="stuff" id="a2"></div>'
                 '<div aria-dropeffect="stuff" id="a3"></div><div aria-atomic="blah" id="a4"></div>'
                 '<div aria-busy="blah" id="a5"></div>')
finding = _located(report, 'aria_value_invalid')
assert finding['count'] == 5 and len(finding['paths']) == 5, finding
valid = ('<div aria-haspopup="menu"></div><div aria-haspopup="true"></div><div aria-haspopup=""></div>'
         '<input aria-invalid="true"><input aria-invalid="spelling"><div aria-dropeffect="copy move">'
         '</div><div aria-atomic="true"></div><div aria-busy="false"></div>')
assert not _finding(_report(valid), 'aria_value_invalid'), valid
# integers: positions, levels and sizes start at 1; -1 in the three totals means unknown
report = _report('<div role="row" aria-level="0" id="i1"></div><div aria-posinset="-1" id="i2"></div>'
                 '<div aria-setsize="-22" id="i3"></div><div aria-level="x" id="i4"></div>')
finding = _located(report, 'aria_value_invalid')
assert finding['count'] == 4 and finding['paths'] == [_nth('div', i) for i in range(1, 5)], finding
report = _report('<div role="row" aria-level="22"></div><div aria-posinset="1"></div>'
                 '<div aria-setsize="-1"></div><div role="grid" aria-rowcount="-1"></div>'
                 '<div role="grid" aria-colcount="-1"></div><div aria-colindex="1"></div>')
assert not _finding(report, 'aria_value_invalid'), report['findings']
print('9. aria-haspopup, aria-invalid, aria-dropeffect, aria-atomic and aria-busy are '
      'validated, and so are the integer ranges ✓')

# ── 10. broken ARIA relationships (aria-valid-attr-value, 4.1.2) ──────────────
report = _report('<div aria-controls="missing" id="c1"></div><div aria-owns="missing" id="c2">'
                 '</div><div aria-flowto="missing" id="c3"></div>'
                 '<div aria-activedescendant="listed gone" id="c4" role="combobox"></div>'
                 '<ul id="listed"><li>Item</li></ul>')
finding = _located(report, 'aria_relation_missing')
assert finding['count'] == 4 and finding['severity'] == 'medium', finding
assert finding['criterion'].startswith('4.1.2'), finding
assert finding['paths'] == [_nth('div', i) for i in range(1, 5)], finding
assert finding['examples'][0] == 'aria-controls="#missing"', finding
# one resolved reference is enough for a list; a collapsed control creates its panel on open
report = _report('<div aria-controls="panel"></div><div aria-controls="gone panel"></div>'
                 '<div aria-owns="gone panel"></div><div aria-flowto="panel gone"></div>'
                 '<div aria-controls="later" aria-expanded="false"></div>'
                 '<div aria-controls="later" aria-haspopup="true"></div>'
                 '<div id="panel">Panel</div>')
assert not _finding(report, 'aria_relation_missing'), report['findings']
# the reference may be defined further down the document
assert not _finding(_report('<div aria-controls="below"></div><div id="below"></div>'),
                    'aria_relation_missing')
# a broken control relationship is not a broken name
report = _report('<button aria-controls="missing" id="b">Go</button>')
assert _finding(report, 'aria_relation_missing') and not _finding(report, 'aria_ref_missing'), \
    report['findings']
print('10. aria-controls, aria-owns, aria-flowto and aria-activedescendant to ids that do '
      'not exist are a finding with their elements; the panel of a collapsed control is '
      'not required ✓')

# ── 11. a broken error message only matters on an invalid field ───────────────
assert not _finding(_report('<input type="text" aria-errormessage="missing">'), 'aria_ref_missing')
assert not _finding(_report('<input type="text" aria-errormessage="missing" aria-invalid="false">'),
                    'aria_ref_missing')
report = _report('<input type="text" aria-errormessage="missing" aria-invalid="true" id="e">')
assert _located(report, 'aria_ref_missing')['paths'] == [_nth('input', 1)], report['findings']
print('11. a dangling aria-errormessage is reported only while the field is invalid ✓')

# ── 12. the three new signals speak both languages ────────────────────────────
samples = {'aria_name_prohibited': '<p aria-label="x"></p>',
           'aria_name_prohibited_review': '<p aria-label="x">Text</p>',
           'aria_relation_missing': '<div aria-controls="missing"></div>'}
for signal, body in samples.items():
    for lang in ('en', 'es'):
        finding = _finding(_report(body, lang), signal)
        assert finding and finding['issue'] != signal and finding['remediation'], (signal, lang)
        assert finding['issue'] != _finding(_report(body, 'es' if lang == 'en' else 'en'),
                                            signal)['issue'], (signal, lang)
print('12. aria_name_prohibited, aria_name_prohibited_review and aria_relation_missing '
      'carry a message and a remediation in English and Spanish ✓')

# ── 13. roles that require a name (aria-progressbar-name and siblings, 4.1.2) ─
report = _report('<div role="progressbar"></div><div role="meter"></div>'
                 '<div role="tab" tabindex="0"></div><div role="tooltip"></div>'
                 '<div role="slider" aria-valuemin="0" aria-valuemax="10" aria-valuenow="5"></div>'
                 '<li role="menuitemcheckbox" aria-checked="true"></li>'
                 '<li role="menuitemradio" aria-checked="false"></li>'
                 '<div role="option" title="" aria-label="" aria-labelledby="nowhere"></div>'
                 '<div role="progressbar">50%</div>')
unnamed = {f['issue'].split(' <')[1].split('>')[0]: (f['count'], f.get('paths'))
           for f in report['findings'] if f['signal'] == 'ctrl_name'}
assert {kind: count for kind, (count, _) in unnamed.items()} == {
    'role:progressbar': 2, 'role:meter': 1, 'role:tab': 1, 'role:tooltip': 1, 'role:slider': 1,
    'role:menuitemcheckbox': 1, 'role:menuitemradio': 1, 'role:option': 1}, unnamed
assert all(paths for _, paths in unnamed.values()), unnamed
# named by the author or, where the role allows it, by the content; hidden elements stay out
report = _report('<div role="progressbar" title="Loading"></div><div role="meter" aria-label="CPU"></div>'
                 '<div role="progressbar" aria-labelledby="lbl"></div><span id="lbl">Loading</span>'
                 '<div role="tab" tabindex="0">Tab name</div><div role="tooltip" aria-label="Hint"></div>'
                 '<div role="tab"><img alt="Close" src="x.png"></div><div role="tooltip">Copy this</div>'
                 '<div role="slider" aria-label="Volume" aria-valuenow="5"></div>'
                 '<li role="menuitemcheckbox" aria-checked="true">Word wrap</li><div role="option">Choice</div>'
                 '<div role="progressbar" hidden></div><div role="tooltip" style="display:none"></div>'
                 '<template><div role="tab"></div></template>')
assert not _finding(report, 'ctrl_name'), [f['issue'] for f in report['findings'] if f['signal'] == 'ctrl_name']
# the roles tracked as fields keep their own signal
assert _finding(_report('<div role="checkbox" aria-checked="true"></div>'), 'field_label')
# label-in-name stays with links and form controls (ACT 2ee8b8 applicability):
# a tooltip or tab with an aria-label beside visible text is not its concern
report = _report('<div role="tooltip" aria-label="OK">Next</div>'
                 '<div role="tab" tabindex="0" aria-label="OK">Next</div>')
assert not _finding(report, 'label_in_name'), report['findings']
assert _finding(_report('<button aria-label="OK">Next</button>'), 'label_in_name')
print('13. progressbar, meter, tab, tooltip, slider, menuitemcheckbox, menuitemradio and option '
      'without a name are unnamed controls; progressbar and meter are not named by content ✓')

# ── 16. an iframe marked decorative but still exposed needs a title ───────────
report = _report('<iframe src="a.html" id="f1" role="presentation" tabindex="0"></iframe>'
                 '<iframe src="b.html" id="f2" role="none" aria-live="polite"></iframe>'
                 '<iframe src="c.html" id="f3" role="none"></iframe>'
                 '<iframe src="d.html" id="f4" role="presentation" tabindex="-1"></iframe>'
                 '<iframe src="e.html" id="f5" role="none" title="Named"></iframe>')
finding = _located(report, 'iframe_title')
assert finding['count'] == 2, finding
assert [path.rsplit('main:nth-of-type(1)>', 1)[1] for path in finding['paths']] == [
    'iframe:nth-of-type(1)', 'iframe:nth-of-type(2)'], finding
# still exempt: not exposed, out of the tab order, hidden, or genuinely named
print('16. an iframe with role none/presentation plus tabindex or a global aria-* needs '
      'its title again; without exposure it stays exempt ✓')

# ── 17. labels: dead for, hidden label text, control content is not label text ─
assert _finding(_report('<label for="missing">Name</label>'), 'label_orphan')
assert not _finding(_report('<label for="real">Name</label><input id="real" type="text">'), 'label_orphan')
report = _report('<label for="f7" style="display: none">Text</label>'
                 '<input type="text" id="f7">'
                 '<label><textarea id="t12"> value</textarea></label>'
                 '<label><select id="s7"><option>val</option></select></label>'
                 '<label for="s8"><select id="s8"><option>val</option></select></label>'
                 '<label>Enter your name <input id="ok1" type="text"></label>'
                 '<label>Name <select id="ok2"><option>A</option></select></label>')
finding = _located(report, 'field_label')
assert finding['count'] == 4, finding
assert not _finding(report, 'label_orphan'), report['findings']
print('17. a dead for=, a hidden label and control content inside the label leave the field '
      'unlabeled; real text still labels ✓')

try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP rendered part of test_axe_fixture_patterns: Playwright is not installed')
    print('OK test_axe_fixture_patterns (static)')
    sys.exit(0)

from a11y_toolkit.a11ydom import audit_dom_url  # noqa: E402

_tmp = tempfile.mkdtemp(prefix='a11y_patterns_')


def _render(name, head, body):
    path = os.path.join(_tmp, name + '.html')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>%s</title>'
                     '%s</head><body>%s</body></html>' % (name, head, body))
    report = audit_dom_url('file://' + path, timeout=60, lang='en')
    assert not report.get('error'), report.get('error')
    return report


# ── 14. contrast: every failing element is locatable ──────────────────────────
groups = ''.join('<p class="%s" id="%s%d">Sample text %d</p>' % (cls, cls, i, i)
                 for cls in ('gray', 'yellow') for i in range(1, 5))
report = _render('contrast_paths',
                 '<style>.gray{color:#777;background:#fff}.yellow{color:#fff;background:#ff0}'
                 '.fine{color:#000;background:#fff}</style>',
                 groups + '<p class="fine" id="fine">Fine text</p>')
finding = _finding(report, 'contrast_fail')
assert finding and finding['count'] == 8, finding
paths = finding.get('paths') or []
assert sorted(paths) == sorted('#%s%d' % (cls, i) for cls in ('gray', 'yellow') for i in range(1, 5)), paths
assert '#fine' not in paths, paths
print('14. contrast_fail locates all 8 failing elements in 2 color groups (it located one '
      'per group before) ✓')

# ── 15. names Chromium computes (reviewer cases on real pages) ────────────────
report = _render('names', '', '''
<span id="t1">Color <select id="s"><option label="The color red" selected>red</option>
  <option label="Blue">blue</option></select></span>
<button id="b1" aria-labelledby="t1">Go</button>
<button id="b2" aria-labelledby="s">Go</button>
<button id="b3" aria-labelledby="q">Go</button>
<input id="q" value="peach" type="text">
<textarea id="ta">area text</textarea><button id="b4" aria-labelledby="ta">Go</button>
<input id="rg" type="range" value="42" min="0" max="100"><button id="b5" aria-labelledby="rg">Go</button>
<input id="se" type="search" value="query"><button id="b6" aria-labelledby="se">Go</button>
<input id="empty" type="number" value=""><button id="b7" aria-labelledby="empty">Go</button>
<label for="named">Field label</label><input id="named" value="peach" type="text">
<button id="b8" aria-labelledby="named">Go</button>
''')
names = {item['target']: item['name'] for item in report.get('computed_names', [])}
assert names.get('#b1') == 'Color The color red', names
assert names.get('#b2') == 'The color red', ('a labelledby reference to a select contributes '
                                             'the chosen option', names.get('#b2'))
assert names.get('#b3') == 'peach', ('a labelledby reference to a text field contributes '
                                     'its value', names.get('#b3'))
assert [names.get(t) for t in ('#b4', '#b5', '#b6', '#b7')] == ['area text', '42', 'query', 'Go'], names
# a control that has its own name still contributes that name (measured limit:
# Chromium takes the value here too; that would move the WPT corpus calibration)
assert names.get('#b8') == 'Field label', names
options = {target: name for target, name in names.items() if 'option' in target}
assert options == {'#s > option:nth-of-type(1)': 'The color red', '#s > option:nth-of-type(2)': 'Blue'}, options
assert not _finding(report, 'ctrl_name'), [f['signal'] for f in report['findings']]
print('15. labelledby to a control without its own name contributes its value (chosen '
      'option, field, area, range); <option label> names the option ✓')

print('OK test_axe_fixture_patterns')
