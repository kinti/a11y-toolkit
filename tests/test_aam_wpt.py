#!/usr/bin/env python3
"""Rendered role regressions derived from WPT HTML-AAM and Core-AAM."""

from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from a11y_toolkit.a11ydom import audit_dom_url

try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP test_aam_wpt: Playwright is unavailable')
    sys.exit(0)

PAGE = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>Role mappings</title>
<header id="banner">Directory</header>
<main id="main">
  <article>
    <header id="article-head">Directory entry</header>
    <aside id="plain-aside">Contact</aside>
    <aside id="named-aside" title="Contact">Contact</aside>
  </article>
  <section id="region" aria-labelledby="section-title"><h2 id="section-title">Search</h2></section>
  <section id="plain-section" aria-labelledby="blank">Visible text is insufficient</section>
  <span id="blank"></span>
  <div id="explicit-region" role="region" aria-label="Directory"></div>
  <div id="plain-region" role="region" aria-labelledby="missing">Directory</div>
  <a id="link" href="">Home</a><a id="placeholder">Placeholder</a>
  <input id="search" type="search" aria-label="Search">
  <input id="with-list" list="suggestions" aria-label="Office"><datalist id="suggestions"><option>Madrid</option></datalist>
  <input id="email-list" type="email" list="emails" aria-label="Email"><datalist id="emails"><option>a@example.com</option></datalist>
  <input id="no-list" list="missing" aria-label="Office address">
  <input id="switch" type="checkbox" switch aria-label="Open now">
  <input id="explicit-checkbox" type="checkbox" switch role="bogus checkbox switch" aria-label="Available">
  <select id="select" aria-label="City"><option>Madrid</option></select>
  <select id="listbox" multiple aria-label="Cities"><option>Madrid</option></select>
  <img id="decorative" alt="" title="Decoration" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">
  <img id="named-img" alt="" aria-labelledby="section-title">
  <button id="presentation-conflict" role="presentation">Save</button>
  <div id="ignored" role="presentation"></div>
  <table id="table"><caption id="caption">Offices</caption>
    <thead><tr><th id="column">City</th><th>Telephone</th></tr></thead>
    <tbody><tr><th id="row">Madrid</th><td id="cell">123</td></tr></tbody>
  </table>
  <table role="grid"><tr><td id="gridcell">Office</td></tr></table>
  <ul aria-owns="owned"><li id="listed">First</li></ul>
  <ul><div><li id="wrapped-item">Wrapped item</li></div></ul>
  <ul role="none"><li id="presentational-item">Marker</li></ul>
  <li id="owned">Second</li><li id="orphan-item">Orphan item</li>
  <details><summary id="summary">Hours</summary><button id="collapsed">Edit</button></details>
  <summary id="orphan">Orphan summary</summary>
  <div id="minimum-role" role="none" draggable="true">Draggable group</div>
  <cite id="citation" draggable="true">Office directory</cite>
  <div id="not-draggable" draggable="false">Plain content</div>
  <iframe srcdoc="&lt;button id='inside'&gt;Inside&lt;/button&gt;"></iframe>
</main></html>'''

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'roles.html'
    path.write_text(PAGE, encoding='utf-8')
    report = audit_dom_url(path.as_uri(), browser='chromium')

assert not report.get('error'), report.get('error')
roles = {item['target']: item['role'] for item in report['computed_roles']}
for target, expected in {
    '#banner': 'banner', '#main': 'main', '#article-head': 'sectionheader',
    '#named-aside': 'complementary', '#region': 'region', '#explicit-region': 'region',
    '#link': 'link', '#search': 'searchbox', '#with-list': 'combobox', '#email-list': 'combobox',
    '#no-list': 'textbox',
    '#switch': 'switch', '#explicit-checkbox': 'checkbox', '#select': 'combobox',
    '#listbox': 'listbox', '#named-img': 'image', '#presentation-conflict': 'button',
    '#table': 'table', '#caption': 'caption', '#column': 'columnheader', '#row': 'rowheader',
    '#cell': 'cell', '#gridcell': 'gridcell', '#summary': 'html-summary',
    '#listed': 'listitem', '#owned': 'listitem', '#wrapped-item': 'listitem',
    '#minimum-role': 'group', '#citation': 'html-cite',
    'iframe 1: #inside': 'button',
}.items():
    assert roles.get(target) == expected, (target, roles.get(target), expected)
for target in ('#placeholder', '#plain-aside', '#plain-section', '#plain-region', '#decorative',
               '#ignored', '#collapsed', '#orphan', '#orphan-item', '#presentational-item', '#not-draggable'):
    assert target not in roles, (target, roles.get(target))
print('OK test_aam_wpt: native roles, contextual roles and rendered diagnostic')
