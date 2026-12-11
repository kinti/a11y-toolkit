#!/usr/bin/env python3
"""Tests del auditor exprés con fixtures HTML (es/en, remediación incluida)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from a11y_toolkit.a11yaudit import audit_html
from a11y_toolkit.a11ycrit import RENDERED_ONLY

# Página limpia: sin findings (present <main> → 2.4.1 covered)
limpia = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Ok</title></head>
<body><main><h1>Página de inicio</h1><p><img src="a.png" alt="descripción"></p>
<a href="/x">Enlace con text</a> <button>Botón</button>
<label>Nombre <input type="text" name="q"></label></main></body></html>'''
r = audit_html(limpia)
assert r['findings'] == [], [(h['criterion'], h['issue']) for h in r['findings']]

# Página problemática: todos los failures new + antiguos, output en inglés
mala = '''<!doctype html><html><head><meta charset="utf-8">
<meta http-equiv="refresh" content="30">
<meta name="viewport" content="width=device-width, user-scalable=no">
<title></title></head><body>
<h1>Uno</h1><h3>Salto</h3><h4></h4>
<img src="x.png"><a href="/y"></a><button></button>
<input type="text" name="sin"><select name="sel"><option>1</option></select><textarea></textarea>
<input type="image" src="b.png"><label>Suelto</label>
<div onclick="x()">clic</div><button aria-hidden="true">oculto</button>
<video src="v.mp4"></video>
<table><tr><td>a</td></tr></table>
<a href="https://x" target="_blank">Más info</a>
<div id="d"></div><div id="d"></div>
<iframe src="e.html"></iframe>
<button tabindex="3">raro</button>
</body></html>'''
r2 = audit_html(mala, lang='en')
crit = {h['criterion'] for h in r2['findings']}
for esperado in ['1.1.1', '1.2.2', '1.3.1', '1.4.4', '2.1.1', '2.2.1', '2.4.1', '2.4.2',
                 '2.4.3', '3.1.1', '3.2.5', '3.3.2', '4.1.2']:
    assert any(c.startswith(esperado + ' ') for c in crit), f'falta {esperado}: {sorted(crit)}'
assert all('remediation' in h and h['remediation'] for h in r2['findings'])
assert r2['findings'][0]['criterion'].endswith('Non-text Content')  # alta primero, en inglés
assert r2['summary']['high'] >= 6
print('TESTS AUDITOR PASAN ✓ (13 criterios, remediación, order por severidad, output EN)')

# Botón cuyo name es solo una imagen con alt (válido)
img_alt = '<html lang="es"><head><title>t</title></head><body><button><img src="i.png" alt="Buscar"></button></body></html>'
r3 = audit_html(img_alt)
assert not any(h['criterion'].startswith('4.1.2') for h in r3['findings'])

# select y textarea SÍ se auditan now (before solo input)
st = audit_html('<html lang="es"><head><title>t</title></head><body>'
                '<select name="s"></select><textarea name="ta"></textarea></body></html>')
assert any(h['criterion'].startswith('3.3.2') and '2' in h['issue'] for h in st['findings']), st['findings']

# lang inválido vs válido
li = audit_html('<html lang="xx-YY"><head><title>t</title></head><body><h1>Informe principal</h1><main></main></body></html>')
assert any('BCP-47' in h['issue'] for h in li['findings'])
lv = audit_html('<html lang="pt-BR"><head><title>t</title></head><body><h1>Informe principal</h1><main></main></body></html>')
assert not any(h['criterion'].startswith('3.1.1') for h in lv['findings'])

# ISO 639-1 completo: gd/eo/yi, los legacy ji/jw/mo/sh y los que la fuente
# débil había perdido (aa/io/kl/lg/kv) NO son inválidos (FP de la revisión
# externa 2026-11: la lista corta de la era v3, 77 códigos, los rechazaba);
# la tabla nueva son los 190 subtags del registro IANA de BCP-47.
for _lg in ('gd', 'eo', 'yi', 'ji', 'jw', 'mo', 'sh', 'gv', 'oc', 'aa', 'io', 'kl', 'lg', 'kv', 'in'):
    _rok = audit_html(f'<html lang="{_lg}"><head><title>t</title></head><body>'
                      f'<h1>Informe principal</h1><main></main></body></html>')
    assert not any(h['criterion'].startswith('3.1.1') for h in _rok['findings']), _lg
# 3.1.2 por-elemento con el mismo criterio: gd válido, zz sigue inválido
_gd_el = audit_html('<html lang="es"><head><title>t</title></head><body><main><h1>k</h1>'
                    '<blockquote lang="gd">cita</blockquote></main></body></html>')
assert not any(h['signal'] == 'element_lang_invalid' for h in _gd_el['findings'])
_zz_el = audit_html('<html lang="es"><head><title>t</title></head><body><main><h1>k</h1>'
                    '<blockquote lang="zz">cita</blockquote></main></body></html>')
assert any(h['signal'] == 'element_lang_invalid' for h in _zz_el['findings'])

# saltar contenido: con <main> already no hay finding 2.4.1; ancla interna con text tampoco
sk = audit_html('<html lang="es"><head><title>t</title></head><body>'
                '<a href="#c">Saltar al contenido</a><h1>Informe principal</h1><div id="c"></div></body></html>')
assert not any(h['criterion'].startswith('2.4.1') for h in sk['findings'])

# target=_blank CON aviso: sin finding 3.2.5
tb = audit_html('<html lang="es"><head><title>t</title></head><body><h1>Informe principal</h1><main>'
                '<a href="https://x" target="_blank">Docs (new ventana)</a></main></body></html>')
assert not any(h['criterion'].startswith('3.2.5') for h in tb['findings'])

# FP bench gov.uk: aria-hidden con tabindex="-1" NO se reporta (no es tabulable)
ah = audit_html('<html lang="es"><head><title>t</title></head><body><h1>Informe principal</h1><main>'
                '<button aria-hidden="true" tabindex="-1">x</button>'
                '<button aria-hidden="true">y</button></main></body></html>')
n_ah = [h for h in ah['findings'] if h['signal'] == 'aria_hidden_focusable']
assert len(n_ah) == 1 and '1 ' in n_ah[0]['issue'], ah['findings']

# FP bench: un único enlace genérico NO se reporta (el contexto suele bastar); dos, sí
g1 = audit_html('<html lang="es"><head><title>t</title></head><body><h1>Informe principal</h1><main>'
                '<a href="/x">Más información…</a></main></body></html>')
assert not any(h['signal'] == 'generic_link' for h in g1['findings'])
g2 = audit_html('<html lang="es"><head><title>t</title></head><body><h1>Informe principal</h1><main>'
                '<a href="/x">Más</a><a href="/y">leer más</a></main></body></html>')
assert any(h['signal'] == 'generic_link' for h in g2['findings'])

# v3.9: 2.5.3 label-in-name, 3.1.2 language de parts, 2.5.2 down-event, 3.3.8 captcha
v39 = '''<html lang="es"><head><title>t</title></head><body><main><h1>Informe principal</h1>
<a href="/x" aria-label="Más información promocional">Ver ofertas</a>
<a href="/y" aria-label="Ver ofertas y más">Ver ofertas</a>
<blockquote lang="xx">cita</blockquote>
<button onmousedown="go()">Rápido</button>
<form action="/login"><input type="password" name="pw"><script src="https://www.google.com/recaptcha/api.js"></script></form>
</main></body></html>'''
rv39 = audit_html(v39, lang='en')
sv39 = {x['signal'] for x in rv39['findings']}
for esperada in ('label_in_name', 'element_lang_invalid', 'down_event', 'captcha'):
    assert esperada in sv39, f'falta {esperada}: {sorted(sv39)}'
# 3.3.8 SOLO aplica en proceso de autenticación: un captcha en un form de
# contacto NO es fallo de Accessible Authentication (FP corregido)
cap_fp = audit_html('<html lang="es"><head><title>t</title></head><body><main><h1>I</h1>'
                    '<form action="/contacto"><input type="text" name="msg">'
                    '<script src="https://www.google.com/recaptcha/api.js"></script></form>'
                    '</main></body></html>')
assert not any(h['signal'] == 'captcha' for h in cap_fp['findings'])
ok253 = audit_html('<html lang="es"><head><title>t</title></head><body><main><h1>Informe principal</h1>'
                   '<a href="/x" aria-label="Ver ofertas y más">Ver ofertas</a></main></body></html>')
assert not any(h['signal'] == 'label_in_name' for h in ok253['findings'])

# labels huérfanos detectados (el label for= el de verdad; el suelto, no)
lo = audit_html('<html lang="es"><head><title>t</title></head><body><h1>Informe principal</h1><main>'
                '<label>Sin campo</label><input id="ok" type="text"><label for="ok">Ok</label>'
                '</main></body></html>')
hu = [h for h in lo['findings'] if h['criterion'].startswith('3.3.2')]
assert len(hu) == 1 and '1 ' in hu[0]['issue'], lo['findings']

# v3.1: ARIA válido, autocomplete, enlaces genéricos, landmarks dup, accesskey, autoplay, score
v31 = '''<html lang="es"><head><title>t</title></head><body><main><h1>Uno</h1>
<div role="bottun">clic</div>
<button aria-labelledby="noexiste">X</button>
<input type="email" name="correo">
<nav></nav><nav></nav>
<a href="/a">Más</a><a href="/a">leer más</a>
<a href="/1">Informes</a><a href="/2">Informes</a>
<span accesskey="k">a</span><span accesskey="k">b</span>
<video src="v.mp4" autoplay></video>
<input type="text" name="name" id="i1">
<label for="i1">Nombre</label><label for="i1">Nombre otra vez</label>
</main></body></html>'''
rv = audit_html(v31, lang='en')
critv = {h['criterion'].split(' ')[0] for h in rv['findings']}
for esperado in ['4.1.2', '1.3.5', '1.4.2', '2.4.4', '2.1.1', '3.3.2', '1.3.1']:
    assert esperado in critv, f'falta {esperado}: {sorted(critv)}'
va = audit_html('<html lang="es"><head><title>t</title></head><body><main><h1>Informe principal</h1>'
                '<div aria-hidden="focusable">x</div><div aria-level="cero">y</div>'
                '<div aria-live="polite">ok</div></main></body></html>', lang='en')
fv = [x for x in va['findings'] if x['signal'] == 'aria_value_invalid']
assert fv and '2' in fv[0]['issue'] and 'aria-live' not in fv[0]['issue']
assert 0 <= rv['score'] < 100 and 'score_note' in rv
assert audit_html('<html lang="es"><head><title>t</title></head><body><main><h1>Informe de results Q3</h1></main></body></html>')['score'] == 100

print('CASOS LIMITE AUDITOR OK ✓ (name por imagen, select/textarea, lang, skip, _blank avisado, label huérfano)')
# v3.12: partial signals on previously manual-only criteria
v312 = '''<html lang="es"><head><title>t</title></head><body><main><h1>Informe principal</h1>
<marquee>oferta</marquee>
<div ontouchmove="swipe()">card</div>
<script>screen.orientation.lock('portrait'); addEventListener('devicemotion', s);</script>
<p>haz clic en el botón de la derecha</p>
<video src="v.mp4"></video>
</main></body></html>'''
rv312 = audit_html(v312, lang='en')
sv312 = {x['signal'] for x in rv312['findings']}
for esperada in ('motion_moving', 'gesture_no_click', 'motion_actuation',
                 'orientation_lock', 'audio_desc_missing', 'sensory_text'):
    assert esperada in sv312, f'{esperada} missing: {sorted(sv312)}'
limpio312 = audit_html('<html lang="es"><head><title>t</title></head><body><main><h1>Informe principal</h1><p>x</p></main></body></html>', lang='en')
assert not (sv312 & {x['signal'] for x in limpio312['findings']})
# 18-nov calibración del propio perro (a11y.es /checklist los destapó): la CITA
# de un anti-patrón es mención, no instrucción; «SVG» es título técnico, como CSS
r_q = audit_html('<!doctype html><html lang="es"><head><title>t</title></head><body><main>'
                 '<h2>SVG</h2>'
                 '<p>«El botón de la derecha» no basta: nombra el elemento.</p>'
                 '<p>Pulsa el botón de la derecha para continuar.</p>'
                 '</main></body></html>')
_s = [(f['signal'], f['severity']) for f in r_q['findings']
      if f['signal'] in ('sensory_text', 'heading_quality')]
assert ('sensory_text', 'low') in _s, _s          # la instrucción REAL dispara
assert not any(s == 'heading_quality' for s, _ in _s), 'SVG ya no es vago (como CSS)'
assert len([s for s, _ in _s if s == 'sensory_text']) == 1, 'la CITA queda fuera'
# site-level: pure function separates consistent from drifting nav.
# (4ª pasada) 3.2.3 evalúa el ORDEN RELATIVO de los enlaces repetidos: dos
# enlaces INTERCAMBIADOS dispara; un enlace contextual INSERTADO sin mover a
# los demás NO; y un enlace sustituido por otro (solo 1 compartido) queda
# fuera de la letra del criterio — antes comparaba conjuntos y las tres
# cosas leían al revés
from a11y_toolkit.a11yaudit import _Auditor, evaluate_site
pages = ['<nav><a href="/">H</a><a href="/x">X</a><a href="/c">C</a></nav>' for _ in range(2)] \
    + ['<nav><a href="/">H</a><a href="/c">C</a><a href="/x">X</a></nav>']
parsers = []
for body in pages:
    p = _Auditor(); p.feed(f'<html lang="en"><head><title>t</title></head><body>{body}<main><h1>Informe principal</h1></main></body></html>'); p.close(); parsers.append(p)
sen_sitio = {f['signal'] for f in evaluate_site(parsers, lang='en')}
assert {'nav_inconsistent', 'no_multiple_ways'} <= sen_sitio, sen_sitio
# inserción contextual: mismo orden de los compartidos → silencio en 3.2.3
pages_ins = ['<nav><a href="/">H</a><a href="/x">X</a></nav>' for _ in range(2)] \
    + ['<nav><a href="/">H</a><a href="/promo">P</a><a href="/x">X</a></nav>']
parsers_ins = []
for body in pages_ins:
    p = _Auditor(); p.feed(f'<html lang="en"><head><title>t</title></head><body>{body}<main><h1>Informe principal</h1></main></body></html>'); p.close(); parsers_ins.append(p)
sen_ins = {f['signal'] for f in evaluate_site(parsers_ins, lang='en')}
assert 'nav_inconsistent' not in sen_ins, sen_ins
parsers_ok = [_p for _p in [(_Auditor()) for _ in range(3)]]
for _p, body in zip(parsers_ok, ['<nav><a href="/">H</a></nav><input type="search">' for _ in range(3)]):
    _p.feed(f'<html lang="en"><head><title>t</title></head><body>{body}<main><h1>Informe principal</h1></main></body></html>'); _p.close()
assert evaluate_site(parsers_ok, lang='en') == []

# v3.9.2: pureza de language — la output EN no contiene español
import re as _re
_ES = _re.compile(r'\b(sobre|entero|número|revisar|elementos|enlaces|ventana|fields)\b')
kitchen = audit_html('''<html lang="es"><head><title>t</title></head><body><main><h1>Informe principal</h1>
<div aria-level="cero">x</div><div aria-valuenow="height">y</div>
<table><tr><td>a</td></tr></table></main></body></html>''', lang='en')
for _h in kitchen['findings']:
    for _campo in ('issue', 'remediation'):
        assert not _ES.search(_h[_campo]), f"fuga ES en {_h['signal']}.{_campo}: {_h[_campo][:80]}"
    for _e in _h.get('examples', []):
        assert not _ES.search(str(_e)), f"fuga ES en ej de {_h['signal']}: {_e}"
# v3.9.2: audit_url rechaza esquemas no http(s) (lectura local vía URL bloqueada)
from a11y_toolkit.a11yaudit import audit_url as _au
_r = _au('file:///etc/passwd', lang='en')
assert 'error' in _r and 'http/https' in _r['error'], _r
_r2 = _au('ftp://x/y', lang='es')
assert 'error' in _r2

print('V3.1 OK ✓ (ARIA roto/desconocido, autocomplete 1.3.5, autoplay 1.4.2, enlaces 2.4.4, landmarks, accesskey, multi-label, score 0-100, valores ARIA)')


# honradez estática: el report declara lo que NO midió (crítica externa:
# un 100 estático se leía como "contraste bien" con CSS de clases invisible)
r_nm = audit_html('<html><head><style>.btn{background:var(--g);color:#fff}</style></head>'
                  '<body><button class="btn">Buy</button></body></html>', lang='en')
criterios_nm = {x['criterion'].split(' ')[0] for x in r_nm['not_measured']}
assert '1.4.3' in criterios_nm and '2.5.8' in criterios_nm, sorted(criterios_nm)[:5]
assert criterios_nm == set(RENDERED_ONLY), 'not_measured debe ser exactamente RENDERED_ONLY'
assert all(x['reason'] for x in r_nm['not_measured'])
assert 'did NOT measure contrast' in r_nm['score_note']
r_nm_es = audit_html('<button>x</button>', lang='es')
assert 'NO midió contraste' in r_nm_es['score_note']
print('honradez estática: not_measured (17) + score_note explícito ✓')


# ── 1.3.5 contradicción de propósito: type y autocomplete de familias distintas ──
r_mm = audit_html('<!doctype html><html lang="es"><head><title>t</title></head><body>'
                  '<form><input type="email" name="cp" autocomplete="postal-code">'
                  '<input type="tel" name="em" autocomplete="email">'
                  '<input type="email" name="usuario" autocomplete="username">'
                  '<input type="url" name="org" autocomplete="organization">'
                  '</form></body></html>')
_mm = [f['signal'] for f in r_mm['findings'] if f['signal'] == 'autocomplete_mismatch']
assert _mm == ['autocomplete_mismatch'], r_mm['findings']
f_mm = next(f for f in r_mm['findings'] if f['signal'] == 'autocomplete_mismatch')
assert f_mm['severity'] == 'medium' and f_mm['criterion'].startswith('1.3.5')
assert len(f_mm.get('examples') or []) == 3, f_mm  # email+postal, tel+email, url+org; email+username EXENTO
_ej = str(f_mm.get('examples') or f_mm.get('issue'))
assert 'postal-code' in _ej, _ej
# el score no se toca más de lo que toca un medium legítimo: el hallazgo viaja
# con criterio y severidad como cualquier otro


# ── 1.3.1 encabezado anulado por rol (la primera regla de ARIA) ─────────────
r_hr = audit_html('<!doctype html><html lang="es"><head><title>t</title></head><body>'
                  '<h1>Tienda</h1>'
                  '<h2 role="button" aria-label="Añadir al carrito">Añadir</h2>'
                  '<h2 role="heading">Ofertas</h2>'
                  '<h2 role="presentation">Decorativo</h2>'
                  '<h2>Servicio</h2></body></html>')
_hr = next(f for f in r_hr['findings'] if f['signal'] == 'heading_role_removed')
assert _hr['severity'] == 'medium' and _hr['criterion'].startswith('1.3.1')
assert len(_hr.get('examples') or []) == 1, _hr        # SOLO el role=button
assert 'role="button"' in _hr['examples'][0] and 'Añadir al carrito' in _hr['examples'][0]
# el heading sustituido YA no cuenta en la estructura: saltos de nivel sin él
assert not any(f['signal'] == 'heading_skips' for f in r_hr['findings'])

# ── 1.4.12 spacing !important inline (ACT 24afc2/78fd32/9e45ec) ────────────
r_ts = audit_html('<!doctype html><html lang="es"><head><title>t</title></head><body>'
                  '<main><p style="line-height: 1.2 !important">uno</p>'
                  '<p style="letter-spacing:0.5px !important; color:#333">dos</p>'
                  '<p style="word-spacing: 2px">tres</p>'
                  '<p style="line-height: 1.6">cuatro</p></main></body></html>')
_ts = next(f for f in r_ts['findings'] if f['signal'] == 'text_spacing_important')
assert _ts['severity'] == 'medium' and _ts['criterion'].startswith('1.4.12')
assert len(_ts.get('examples') or []) == 2, _ts        # line + letter; sin !important NO


# ── seis señales de patrón estático + ACT ──────────────────────────────────
R_D2 = audit_html('<!doctype html><html lang="es"><head><title>t</title></head><body>'
                  '<nav><a href="/">h</a></nav><main><h1>t</h1>'
                  '<a tabindex="0" onclick="f()">Login</a>'
                  '<section><main><p>x</p></main></section>'
                  '<p>• item one<br>• item two<br>• item three</p>'
                  '<div role="alert" aria-live="polite">Error</div>'
                  '<p lang="es" xml:lang="en">x</p>'
                  '<table><tr><th id="h1b">A</th><td headers="h1b noexiste">x</td></tr></table>'
                  '</main></body></html>')
_d2 = {f['signal'] for f in R_D2['findings']}
for esperada in ('a_no_href', 'nested_main', 'fake_list', 'alert_polite',
                 'lang_xml_mismatch', 'headers_attr_bad'):
    assert esperada in _d2, f'{esperada} missing: {sorted(_d2)}'
# exentos: a con href, ancla tabindex=-1, main legítimo, una viñeta, headers ok
R_OK = audit_html('<!doctype html><html lang="es"><head><title>t</title></head><body>'
                  '<nav><a href="/">h</a></nav><main><h1>t</h1>'
                  '<a href="/l">Link real</a>'
                  '<a id="destino" tabindex="-1">Destino</a>'
                  '<table><tr><th id="ok2">A</th></tr><tr><td headers="ok2">x</td></tr></table>'
                  '<p>Use • para separar y aquí va prosa normal suficiente.</p>'
                  '</main></body></html>')
_ok = {f['signal'] for f in R_OK['findings']}
for prohibida in ('a_no_href', 'nested_main', 'fake_list', 'alert_polite',
                  'lang_xml_mismatch', 'headers_attr_bad'):
    assert prohibida not in _ok, f'{prohibida} en página limpia: {sorted(_ok)}'

def table_findings(fragment):
    report = audit_html('<!doctype html><html lang="en"><head><title>Tables</title></head>'
                        f'<body><main><h1>Tables</h1>{fragment}</main></body></html>')
    return {finding['signal']: finding for finding in report['findings']}


# El séptimo token también se comprueba y apunta a la celda que lo declara.
headers = ''.join(f'<th id="h{i}">Column {i}</th>' for i in range(1, 7))
result = table_findings(f'<table><tr>{headers}'
                        '<td headers="h1 h2 h3 h4 h5 h6 absent">Data</td></tr></table>')
assert result['headers_attr_bad']['examples'] == ['headers="absent"']
assert result['headers_attr_bad']['paths'][0].endswith(
    'table:nth-of-type(1)>tbody:nth-of-type(1)>tr:nth-of-type(1)>td:nth-of-type(1)')
assert 'table_no_th' not in result

# Cabeceras adelantadas válidas, y separación entre tablas externas,
# anidadas, consecutivas, de maquetación y dentro de template.
result = table_findings(
    '<table><tr><td headers="outer">Valid</td><th id="outer">Outer</th>'
    '<td headers="inner"><table><tr><th id="inner">Inner</th>'
    '<td headers="outer">Invalid</td></tr></table>'
    '<table role="presentation"><tr><th id="presentation">Layout</th></tr></table>'
    '<template><table><tr><th id="inert">Inert</th></tr></table></template></td>'
    '<td headers="presentation">Invalid</td><td headers="inert">Invalid</td></tr></table>'
    '<table><tr><th id="consecutive">Other</th><td headers="outer">Invalid</td></tr></table>')
assert result['headers_attr_bad']['examples'] == [
    'headers="outer"', 'headers="inner"', 'headers="presentation"',
    'headers="inert"', 'headers="outer"']
assert 'table_no_th' not in result
result = table_findings('<table><tr><td><table role="presentation">'
                        '<tr><th>Layout</th></tr></table></td></tr></table>')
assert result['table_no_th']['paths'][0].endswith('>table:nth-of-type(1)')
print('table headers: full token list, exact paths and nested isolation ✓')


# ── title deja de salvar el aviso de ventana nueva (hover-only) ──────────────
for _frag, _debe in (
        ('<a href="/a" target="_blank" title="se abre en ventana nueva">doc</a>', True),
        ('<a href="/a" target="_blank">doc (ventana nueva)</a>', False),
        ('<a href="/a" target="_blank" aria-label="doc, se abre en nueva ventana">doc</a>', False)):
    _r = audit_html('<!doctype html><html lang="es"><head><title>t</title></head>'
                    f'<body><main><h1>x</h1></main><footer>{_frag}</footer></body></html>')
    _tiene = any(f['signal'] == 'blank_no_warning' for f in _r['findings'])
    assert _tiene == _debe, _frag


# ── password 1.3.5, select autofocus, roles huérfanos, skip roto ────────────
# el select[autofocus] SOLO es hallazgo con un script de cambio de contexto: el
# atributo solo no cambia nada (Chromium 147: foco en el control, opción
# inicial intacta) y antes bloqueaba CI sin incumplir 3.2.1. El evento que
# ejecuta el script decide el criterio, como WCAG los separa: al recibir el
# foco es 3.2.1; al cambiar la opción o al pulsar una tecla es 3.2.2
_r = audit_html('<!doctype html><html lang="es"><head><title>t</title></head><body>'
                '<nav><a href="/">h</a></nav><main><h1>x</h1>'
                '<form><input type="password" name="pw">'
                '<select autofocus onfocus="window.open(\'/ayuda\')"><option>a</option></select>'
                '<select autofocus onchange="location=this.value"><option>a</option></select></form>'
                '<div role="listitem">cosa</div>'
                '<a href="#no-existe">Saltar al contenido</a>'
                '</main></body></html>')
_s = {f['signal'] for f in _r['findings']}
for _esp in ('autocomplete', 'select_auto_focus', 'select_auto_focus_input', 'role_orphan',
             'skip_broken'):
    assert _esp in _s, f'{_esp} falta: {sorted(_s)}'
_af = next(f for f in _r['findings'] if f['signal'] == 'select_auto_focus')
assert _af['severity'] == 'medium' and _af['criterion'].startswith('3.2.1')
assert 'onfocus="window.open' in _af['examples'][0], _af
assert 'script' in _af['issue'] and _af['paths'], _af
_afi = next(f for f in _r['findings'] if f['signal'] == 'select_auto_focus_input')
assert _afi['severity'] == 'low' and _afi['criterion'].startswith('3.2.2'), _afi
assert 'onchange="location=this.value"' in _afi['examples'][0] and _afi['paths'], _afi
_r_ok = audit_html('<!doctype html><html lang="es"><head><title>t</title></head><body>'
                   '<nav><a href="/">h</a></nav><main><h1>x</h1>'
                   '<form><input type="password" name="pw" autocomplete="current-password">'
                   '<select><option>a</option></select></form>'
                   '<div role="list"><div role="listitem">cosa</div></div>'
                   '<ul><li role="listitem">dos</li></ul>'
                   '<a href="#principal">Saltar al contenido</a><p id="principal">x</p>'
                   '<a href="#roto">nota al pie</a>'
                   '</main></body></html>')
_ok = {f['signal'] for f in _r_ok['findings']}
for _pro in ('select_auto_focus', 'select_auto_focus_input', 'role_orphan', 'skip_broken'):
    assert _pro not in _ok, f'{_pro} en página limpia: {sorted(_ok)}'
assert 'autocomplete' not in _ok, 'password con token correcto no debe acusar'


# ── casos VÁLIDOS que antes bloqueaban CI: el select
# con autofocus sin script de contexto, la opción asociada a su listbox por
# aria-owns, el treeitem cuyo group vive dentro de un árbol, el fragmento
# codificado y el destino clásico <a name>. Medido en Chromium 147 sin
# interfaz: #secci%C3%B3n y #<a name> SÍ navegan a su objetivo.
def _mk_ctx(frag, lang='es'):
    return audit_html('<!doctype html><html lang="es"><head><title>t</title></head>'
                      f'<body><main id="principal"><h1>x</h1>{frag}</main></body></html>',
                      lang=lang)


def _tres(frag, lang='es'):
    return {f['signal'] for f in _mk_ctx(frag, lang)['findings']} & {
        'select_auto_focus', 'select_auto_focus_input', 'role_orphan', 'skip_broken'}


_SEL = '<form><label for="s">Elige</label><select id="s" %s><option>a</option></select></form>'
for _frag in (
        _SEL % 'autofocus',                                   # el atributo solo: no cambia nada
        _SEL % 'autofocus onchange="guardar(this.value)"',   # script sin cambio de contexto
        _SEL % 'autofocus onfocus="if (location.hash) logger(1)"',   # lee, no navega
        # LEER la URL al recibir el foco no cambia el contexto: antes acusaba
        _SEL % 'autofocus onfocus="logger(location.href)"',
        _SEL % 'autofocus onfocus="if(location.href.indexOf(\'/a\')>0) mark()"',
        _SEL % 'autofocus onfocus="if(location.href==\'/x\') mark()"',
        _SEL % 'autofocus onchange="if(location.href) guardar()"',
        _SEL % 'onchange="location=this.value"',             # sin autofocus: no es señal estática
        '<div role="listbox" aria-label="Opciones" aria-owns="op1"></div>'
        '<div role="option" id="op1">Uno</div>',             # dueño declarado por aria-owns
        '<div role="listbox" aria-owns="g1"></div>'
        '<div role="group" id="g1" aria-owns="op1"></div>'
        '<div role="option" id="op1">Uno</div>',             # propiedad en cadena
        '<div role="tree"><div role="group"><div role="treeitem">a</div></div></div>',
        '<div role="tree"><div role="treeitem"><div role="group">'
        '<div role="treeitem">a</div></div></div></div>',
        '<div role="listbox"><div role="group"><div role="option">a</div></div></div>',
        '<ul><li role="listitem">a</li></ul>',
        '<div role="list"><div role="presentation"><div role="listitem">a</div></div></div>',
        '<a href="#secci%C3%B3n">Saltar al contenido</a><p id="sección">x</p>',
        '<a href="#inicio-contenido">Saltar al contenido</a><a name="inicio-contenido"></a>'):
    assert not _tres(_frag), f'caso válido acusado: {_frag[:70]} → {_tres(_frag)}'
for _frag, _sig, _crit in (
        # al cambiar la opción (o al pulsar una tecla) el cambio de contexto
        # lo dispara la ENTRADA: 3.2.2
        (_SEL % 'autofocus onchange="location=this.value"', 'select_auto_focus_input', '3.2.2'),
        (_SEL % 'autofocus onchange="this.form.submit()"', 'select_auto_focus_input', '3.2.2'),
        (_SEL % 'autofocus onkeydown="location=\'/x\'"', 'select_auto_focus_input', '3.2.2'),
        (_SEL % 'autofocus oninput="window.open(\'/ayuda\')"', 'select_auto_focus_input', '3.2.2'),
        # al recibir el foco: 3.2.1 (con autofocus el foco llega solo al cargar)
        (_SEL % 'autofocus onfocus="window.open(\'/ayuda\')"', 'select_auto_focus', '3.2.1'),
        (_SEL % 'autofocus onfocus="location.href=\'/x\'"', 'select_auto_focus', '3.2.1'),
        (_SEL % 'autofocus onfocus="document.getElementById(\'otro\').focus()"',
         'select_auto_focus', '3.2.1'),
        ('<div role="group"><div role="treeitem">a</div></div>', 'role_orphan', '1.3.1'),   # group fuera de árbol
        ('<div role="menu"><div role="listitem">cosa</div></div>', 'role_orphan', '1.3.1'),  # menu no es list
        ('<div role="region" aria-owns="op1"></div><div role="option" id="op1">Uno</div>',
         'role_orphan', '1.3.1'),                            # el dueño no es el rol de contexto
        ('<a href="#secci%C3%B3nn">Saltar al contenido</a><p id="sección">x</p>', 'skip_broken',
         '2.4.1'),
        # el salto roto va DETRÁS de doce enlaces internos ordinarios: antes
        # el límite de 12 cortaba antes de examinarlo
        ('<nav>' + ''.join(f'<a href="#nota{i}">nota {i}</a>' for i in range(12)) + '</nav>'
         '<a href="#no-existe">Saltar al contenido principal</a>', 'skip_broken', '2.4.1')):
    _t = _tres(_frag)
    assert _sig in _t, f'fallo real sin acusar: {_frag[:70]} → {_t}'
    _f = next(f for f in _mk_ctx(_frag)['findings'] if f['signal'] == _sig)
    assert _f['criterion'].startswith(_crit), (_sig, _f['criterion'])
# cada señal con SU evento y solo con él: un onchange no sale como 3.2.1
# ni un onfocus como 3.2.2
for _frag, _ausente in (
        (_SEL % 'autofocus onchange="location=this.value"', 'select_auto_focus'),
        (_SEL % 'autofocus onfocus="window.open(\'/ayuda\')"', 'select_auto_focus_input')):
    assert _ausente not in _tres(_frag), (_ausente, _frag)
# con onfocus Y onchange que cambian el contexto hay DOS hallazgos, uno por criterio
_ambos = {f['signal']: f['criterion'].split(' ')[0] for f in _mk_ctx(
    _SEL % 'autofocus onfocus="window.open(\'/ayuda\')" onchange="location=this.value"')['findings']
    if f['signal'].startswith('select_auto_focus')}
assert _ambos == {'select_auto_focus': '3.2.1', 'select_auto_focus_input': '3.2.2'}, _ambos
# el ejemplo del rol huérfano es técnico y neutral: el mismo texto en los dos
# idiomas (antes decía «sin su» también en el informe en inglés)
for _lang in ('es', 'en'):
    _ro = next(f for f in _mk_ctx('<div role="listbox" aria-label="x"></div>'
                                  '<div role="option" id="op1">Uno</div>', _lang)['findings']
               if f['signal'] == 'role_orphan')
    assert _ro['examples'] == ['role="option": group/listbox'] and _ro['paths'], (_lang, _ro)
assert 'sin su' not in str(_ro), _ro      # _ro es ya el informe en inglés
# el mensaje en inglés nombra la evidencia (el script) y el evento que lo
# ejecuta, no un comportamiento del lector que no está demostrado
_en = {f['signal']: f['issue'] for f in _mk_ctx(
    _SEL % 'autofocus onfocus="window.open(\'/ayuda\')" onchange="location=this.value"',
    'en')['findings'] if f['signal'].startswith('select_auto_focus')}
assert 'as soon as they receive focus' in _en['select_auto_focus'], _en
assert 'when the option changes or a key is pressed' in _en['select_auto_focus_input'], _en
_warned = audit_html('<p id="warning">Changing the city opens a new page.</p>'
                     '<label>City <select autofocus aria-describedby="warning" '
                     'onchange="location.href=this.value"><option>Paris</option>'
                     '</select></label>')
_review = next(f for f in _warned['findings'] if f['signal'] == 'select_auto_focus_input')
assert _review['severity'] == 'low' and 'advance notice' in _review['issue'], _review

_valid_list = '<div role="list">' + '<div role="listitem">a</div>' * 400 + '</div>'
_late_orphans = audit_html(_valid_list + '<div role="listitem">b</div>' * 12)
_orphan = next(f for f in _late_orphans['findings'] if f['signal'] == 'role_orphan')
assert _orphan['count'] == 12 and len(_orphan['paths']) == len(_orphan['examples']) == 5, _orphan
_hidden_owner = audit_html('<template><div role="list" aria-owns="b"></div></template>'
                           '<div role="listitem" id="b">Orphan</div>')
assert 'role_orphan' in {f['signal'] for f in _hidden_owner['findings']}, _hidden_owner
for _attrs in ('multiple', 'size="4"', 'size="+2"', 'size="2 trailing"'):
    _select_listbox = audit_html(f'<label for="colors">Pick colors</label><select id="colors" {_attrs}>'
                                '<optgroup label="Primary"><option role="option">Red</option>'
                                '</optgroup></select>')
    assert 'role_orphan' not in {f['signal'] for f in _select_listbox['findings']}, _select_listbox
_outside_listbox = audit_html('<div role="option">Red</div>')
assert 'role_orphan' in {f['signal'] for f in _outside_listbox['findings']}, _outside_listbox
_inert_skip = audit_html('<a href="#target">Skip to content</a>'
                         '<template><a name="target"></a></template>')
assert 'skip_broken' in {f['signal'] for f in _inert_skip['findings']}, _inert_skip
# un ciclo de aria-owns (A posee B posee A) corta sin colgar y no salva nada
assert 'role_orphan' in _tres('<div role="group" id="a" aria-owns="b"></div>'
                              '<div role="group" id="b" aria-owns="a op1"></div>'
                              '<div role="option" id="op1">Uno</div>')


# ── anidado + invokers + aria-level: la tanda de las listas recientes ────────
def _mk_d3(frag):
    return audit_html('<!doctype html><html lang="es"><head><title>t</title></head>'
                      f'<body><main><h1>x</h1>{frag}</main></body></html>')
_r = _mk_d3('<a href="/c">Tarjeta <button>Favorito</button></a>')
assert any(f['signal'] == 'nested_interactive' and f['severity'] == 'medium'
           for f in _r['findings']), sorted({f['signal'] for f in _r['findings']})
# el informe sale en inglés (lang por defecto): el ejemplo nace del catálogo,
# así que ya no lleva «dentro de» en un informe en
assert '<button> inside <a>' in str(next(f for f in _r['findings']
                                        if f['signal'] == 'nested_interactive')['examples'])
assert any(f['signal'] == 'nested_interactive' for f in
           _mk_d3('<button><a href="/x">dentro</a></button>')['findings'])
assert any(f['signal'] == 'nested_interactive' for f in
           _mk_d3('<button><input type="text"></button>')['findings'])
# exentos: hermanos, a>a puro (reparado a hermanos por los navegadores), ancla destino
for _frag in ('<a href="/a">uno</a><a href="/b">dos</a>',
              '<a href="/a">uno <a href="/b">dos</a></a>',
              '<a id="dest">Destino</a><button>ok</button>'):
    assert not any(f['signal'] == 'nested_interactive'
                   for f in _mk_d3(_frag)['findings']), _frag
# invokers: roto/tipo-mal disparan; correctos limpios
assert any(f['signal'] == 'invoker_command_bad' for f in
           _mk_d3('<button commandfor="no-existe" command="show-modal">A</button><dialog id="d"></dialog>')['findings'])
assert any(f['signal'] == 'invoker_command_bad' for f in
           _mk_d3('<button commandfor="p" command="show-modal">A</button><p id="p">x</p>')['findings'])
assert any(f['signal'] == 'invoker_command_bad' for f in
           _mk_d3('<button commandfor="pp" command="toggle-popover">A</button><div id="pp">x</div>')['findings'])
for _frag in ('<button commandfor="d" command="show-modal">A</button><dialog id="d"></dialog>',
              '<button commandfor="pp" command="toggle-popover">A</button><div id="pp" popover>x</div>'):
    assert not any(f['signal'] == 'invoker_command_bad'
                   for f in _mk_d3(_frag)['findings']), _frag
# aria-level > 6: dispara y el 4 limpio (ambas ramas: h-tag y role=heading)
assert any(f['signal'] == 'aria_level_gt6' for f in _mk_d3('<h2 aria-level="9">S</h2>')['findings'])
assert any(f['signal'] == 'aria_level_gt6' for f in _mk_d3('<div role="heading" aria-level="8">S</div>')['findings'])
assert not any(f['signal'] == 'aria_level_gt6' for f in _mk_d3('<h2 aria-level="4">S</h2>')['findings'])


# ── enlace a la declaración de accesibilidad: DATO legal (WAD art.7/RD 1112) ──
def _mk_stmt(txt, lang='es'):
    return audit_html(f'<!doctype html><html lang="{lang}"><head><title>t</title></head>'
                      f'<body><main><h1>x</h1></main><footer><a href="/d">{txt}</a></footer></body></html>')
for _txt, _lang in (('Declaración de accesibilidad', 'es'),
                    ('Accessibility statement', 'en'),
                    ('Declaración de accesibilidade', 'gl'),
                    ('Erklärung zur Barrierefreiheit', 'de'),
                    ('Declaração de acessibilidade', 'pt'),
                    ('Toegankelijkheidsverklaring', 'nl')):
    _r = _mk_stmt(_txt, _lang)
    assert _r['accessibility_statement']['found'], _txt
    assert _r['accessibility_statement']['links'][0]['href'] == '/d'
_r_sin = audit_html('<!doctype html><html lang="es"><head><title>t</title></head>'
                    '<body><main><h1>x</h1></main><footer><a href="/">Inicio</a></footer></body></html>')
assert _r_sin['accessibility_statement'] == {'found': False, 'links': []}
assert _r_sin.get('accessibility_statement_note'), 'falta la nota de ausencia'
assert not any('statement' in f['signal'] for f in _r_sin['findings']), 'JAMÁS hallazgo'


# ── overlays de terceros: dato del informe, JAMÁS un finding ──────────────────
# detección por dominio del script (UserWay/accessiBe/…): diligencia de compra
con_overlay = ('<!doctype html><html lang="es"><head><title>t</title></head><body>'
               '<main><h1>Inicio</h1></main>'
               '<script src="https://cdn.userway.org/widget.js"></script>'
               '</body></html>')
r_ov = audit_html(con_overlay)
assert 'overlay_widgets' in r_ov, 'UserWay no detectado'
assert r_ov['overlay_widgets'][0]['vendor'] == 'UserWay'
# codeql[py/incomplete-url-substring-sanitization]: a test assertion about
# evidence text, not URL validation
assert 'userway.org' in r_ov['overlay_widgets'][0]['evidence']
assert 'overlayfact' in r_ov['overlay_widgets_note']
# ronda 17-nov: los históricos del sector público entran en la misma lista
con_texthelp = con_overlay.replace('cdn.userway.org/widget.js',
                                   'wwwbrowsealoud.com/bridge/app.js')
assert audit_html(con_texthelp)['overlay_widgets'][0]['vendor'] == 'Texthelp (Browsealoud/ReachDeck)'
for _dom, _vend in (('api.recite.me/sdk.js', 'Recite Me'),
                    ('cdn.user1st.com/widget.js', 'User1st'),
                    ('cdn.usablenet.com/wt.js', 'UsableNet'),
                    ('cdn.eye-able.com/assist.js', 'Eye-Able'),
                    ('widget.accessiway.com/w.js', 'AccessiWay'),
                    ('cdn.equally.ai/equally.js', 'Equally AI')):
    _h = con_overlay.replace('cdn.userway.org/widget.js', _dom)
    assert audit_html(_h)['overlay_widgets'][0]['vendor'] == _vend, _vend
# NO es un hallazgo: ni findings, ni score, ni señal — ningún criterio WCAG dice
# "no uses overlays"; la posición pública es comunitaria (overlayfactsheet.com)
assert not any('overlay' in h['signal'] for h in r_ov['findings'])
limpia_mismo_score = audit_html(con_overlay.replace(
    '<script src="https://cdn.userway.org/widget.js"></script>', ''))
assert r_ov['score'] == limpia_mismo_score['score'], 'el dato de overlay tocó el score'
assert 'overlay_widgets' not in limpia_mismo_score, 'falso positivo sin overlay'
# segundo vendor (accessiBe vía acsbapp) + nota en inglés
r_acsb = audit_html('<html><head><title>t</title></head><body>'
                    '<script src="https://acsbapp.com/js/app.js"></script></body></html>',
                    lang='en')
assert r_acsb['overlay_widgets'][0]['vendor'] == 'accessiBe'
assert 'Overlay Fact Sheet' in r_acsb['overlay_widgets_note']
# dedupe: dos scripts del mismo vendor cuentan una vez
r_dos = audit_html('<html><body><script src="https://x.userway.org/a.js"></script>'
                   '<script src="https://cdn.userway.org/b.js"></script></body></html>')
assert len(r_dos['overlay_widgets']) == 1, r_dos['overlay_widgets']
# un script normal (analytics) no dispara nada
r_ga = audit_html('<html><body><script src="https://www.googletagmanager.com/gtm.js">'
                  '</script></body></html>')
assert 'overlay_widgets' not in r_ga
print('overlays: detección por dominio (dato, no finding, score intacto, dedupe) ✓')

# ── Revisión externa 2026-11: FP/FN del motor estático, todos pineados ──────
BASE = '<html lang="en"><head><meta charset="utf-8"><title>t</title></head><body>{}</body></html>'

# FP1: role="search" es un LANDMARK, no un campo — el patrón del tutorial W3C
r = audit_html(BASE.format('<form role="search" action="/s"><label>Search '
                           '<input type="search" name="q"></label></form>'))
assert not any(h['signal'] == 'field_label' for h in r['findings']), \
    'role=search tratado como campo sin label (era HIGH 3.3.2 falso)'

# FP2: <template> es inerte — ni img sin alt ni campo sin label
r = audit_html(BASE.format('<template><img src="x"><input type="text"></template>'))
assert not any(h['signal'] in ('img_no_alt', 'field_label') for h in r['findings'])

# FP3: <title> de svg = nombre del svg — el botón-icono del W3C tiene nombre
r = audit_html(BASE.format('<button><svg><title>Save</title><use href="#i"/></svg></button>'))
assert not any(h['signal'] == 'ctrl_name' for h in r['findings']), 'svg title invisible para el nombre'
r = audit_html(BASE.format('<h1>k</h1><main><svg role="img"><title>Chart</title></svg></main>'))
assert not any(h['signal'] == 'img_no_alt' for h in r['findings']), 'svg[role=img] con title ≠ sin alt'

# FP4: hero muted no es 1.4.2 (ni 1.2.2/1.2.3: no hay audio)
r = audit_html(BASE.format('<h1>k</h1><main><video autoplay muted playsinline src="h.mp4"></video></main>'))
assert not any(h['signal'] in ('video_autoplay', 'video_captions', 'audio_desc_missing')
               for h in r['findings'])
# ...y un autoplay AUDIBLE sigue siendo fallo
r = audit_html(BASE.format('<h1>k</h1><main><video autoplay src="h.mp4"></video></main>'))
assert any(h['signal'] == 'video_autoplay' for h in r['findings'])

# FP5: no_status_regions ya no dispara por scripts/analytics ni campos
r = audit_html(BASE.format('<h1>k</h1><main><p>x</p></main>'
                           '<script>dataLayer.push({});</script>'))
assert not any(h['signal'] == 'no_status_regions' for h in r['findings'])

# FP6: menú hamburguesa (.menu{display:none} + aria-hidden) NO es 4.1.2 high
r = audit_html('<html lang="en"><head><title>t</title><style>.menu{display:none}</style>'
               '</head><body><div class="menu" aria-hidden="true"><button>x</button></div>'
               '<h1>T</h1><main><p>y</p></main></body></html>')
assert not any(h['signal'] == 'aria_hidden_focusable' for h in r['findings'])

# FP7: track SIN kind = subtitles (default del spec): hay captions
r = audit_html(BASE.format('<h1>k</h1><main><video controls src="v.mp4">'
                           '<track src="cc.vtt"></video></main>'))
assert not any(h['signal'] == 'video_captions' for h in r['findings'])

# FP8: tabla de maquetación declarada presentation: sin th exigido
r = audit_html(BASE.format('<h1>k</h1><main><table role="presentation"><tr><td>a</td></tr></table></main>'))
assert not any(h['signal'] == 'table_no_th' for h in r['findings'])

# FP9: aria-rowcount="-1" es OBLIGATORIO con total desconocido (ARIA 1.2)
r = audit_html(BASE.format('<h1>k</h1><main><div role="grid" aria-rowcount="-1">x</div></main>'))
assert not any(h['signal'] == 'aria_value_invalid' for h in r['findings'])

# FP10: <div onclick> con <button> dentro = delegación, no 2.1.1 high
r = audit_html(BASE.format('<h1>k</h1><main><div onclick="track()"><button>Buy</button></div></main>'))
assert not any(h['signal'] == 'click_nonfocusable' for h in r['findings'])
# ...y un onclick huérfano REAL sigue contando
r = audit_html(BASE.format('<h1>k</h1><main><div onclick="go()">Home</div></main>'))
assert any(h['signal'] == 'click_nonfocusable' for h in r['findings'])

# FP11: captcha fuera de autenticación (contacto) → sin 3.3.8 (arriba, test v39)
# FP12: accesskey ya no es char_shortcut (2.1.4 exige SIN modificador)
r = audit_html(BASE.format('<h1>k</h1><main><input type="text" accesskey="a"></main>'))
assert not any(h['signal'] == 'char_shortcut' for h in r['findings'])

# FP13: img dentro de heading NO es "imagen de texto" (logotipos exentos 1.4.5)
r = audit_html(BASE.format('<h1><img alt="Acme logotype"></h1><main><p>x</p></main>'))
assert not any(h['signal'] == 'images_of_text' for h in r['findings'])

# FN1: role=button sin tabindex → señal de revisión 2.1.1
r = audit_html(BASE.format('<h1>k</h1><main><span role="button" aria-label="Open">menu</span></main>'))
assert any(h['signal'] == 'role_no_tabindex' for h in r['findings'])

# FN2: label[for=otro] que ENVUELVE un campo no lo etiqueta
r = audit_html(BASE.format('<h1>k</h1><main><label for="email">Email</label>'
                           '<label for="email"><input id="pw" type="password"></label></main>'))
assert any(h['signal'] == 'field_label' for h in r['findings']), \
    'el label envolvente con for ajeno etiquetaba de mentira (FN 3.3.2)'

# FN3: radios agrupados por role=group CON nombre: sin fieldset_missing
r = audit_html(BASE.format('<h1>k</h1><main><div role="group" aria-label="Plan">'
                           '<input type="radio" name="p" id="p1"><label for="p1">A</label>'
                           '<input type="radio" name="p" id="p2"><label for="p2">B</label>'
                           '</div></main>'))
assert not any(h['signal'] == 'fieldset_missing' for h in r['findings'])

# severidades honestas: no_bypass/no_h1/no_headings son best-practice (low)
r = audit_html(BASE.format('<p>x</p>'))
for s in ('no_bypass', 'no_headings'):
    f = [h for h in r['findings'] if h['signal'] == s]
    assert f and f[0]['severity'] == 'low', f'{s} debe ser low (best-practice), no medium'

# paths del kernel: los hallazgos de elemento llevan DÓNDE (annotate los usa)
r = audit_html(BASE.format('<h1>k</h1><main><button></button><video autoplay src="v.mp4"></video></main>'))
for sig in ('ctrl_name', 'video_autoplay'):
    f = [h for h in r['findings'] if h['signal'] == sig]
    assert f and f[0].get('paths'), f'{sig} sin paths: annotate no puede marcar'

# plurales: n=1 en singular, ambos idiomas
r = audit_html(BASE.format('<h1>k</h1><main><button></button></main>'), lang='en')
_i = [h['issue'] for h in r['findings'] if h['signal'] == 'ctrl_name'][0]
assert '1 <button> with' in _i, f'plural roto: {_i!r}'
r = audit_html(BASE.format('<h1>k</h1><main><button></button></main>'), lang='es')
_i = [h['issue'] for h in r['findings'] if h['signal'] == 'ctrl_name'][0]
assert '1 <button> sin nombre' in _i, f'plural roto ES: {_i!r}'
print('revisión externa 2026-11: 13 FP + 3 FN del estático pineados ✓')

# ── ronda 2 (mismo día): paths en señales de atributo + tabla de maquetación ──
# zoom/meta_refresh/tabindex/blank/field_label llevan SU elemento (annotate)
r = audit_html(BASE.format('<h1>k</h1><main><input type="tel" name="phone">'
                           '<a href="/x" target="_blank">no aviso</a>'
                           '<a href="/y" tabindex="5">orden</a></main>'), lang='en')
for sig in ('field_label', 'blank_no_warning', 'tabindex_pos'):
    f = [h for h in r['findings'] if h['signal'] == sig]
    assert f and f[0].get('paths'), f'{sig} sin paths'
r = audit_html('<html lang="en"><head><title>t</title><meta name="viewport" '
               'content="width=device-width, user-scalable=no"></head><body><h1>k</h1>'
               '<main><p>x</p></main></body></html>')
f = [h for h in r['findings'] if h['signal'] == 'zoom_no']
assert f and f[0].get('paths') and 'meta' in f[0]['paths'][0], 'zoom_no sin path al meta'

# tabla de MAQUETACIÓN (attrs presentacionales, sin marcadores de datos): sin
# 1.3.1 — el FP clásico de los sitios años-90; con marcadores SÍ se exige th
lay = audit_html(BASE.format('<h1>k</h1><main><table width="100%" cellpadding="0" border="0">'
                             '<tr><td>Name</td><td>Age</td></tr></table>'
                             '<table><tr><td>a</td></tr></table></main>'))
tno = [h for h in lay['findings'] if h['signal'] == 'table_no_th']
assert len(tno) == 1 and 'table:nth-of-type(2)' in tno[0]['paths'][0], \
    'la tabla de maquetación no debe acusarse; la de datos sin th sí'
datos = audit_html(BASE.format('<h1>k</h1><main><table width="100%"><caption>Datos</caption>'
                               '<tr><td>a</td></tr></table></main>'))
assert any(h['signal'] == 'table_no_th' for h in datos['findings']), \
    'con marcador de datos (caption/summary/scope) la tabla SÍ exige th'
print('ronda 2: paths de atributo + maquetación-vs-datos pineados ✓')

# ── ronda 4: el aria-label de un <svg> HIJO nombra al botón (accname 2F.ii) ──
# hallado auditando w3.org/WAI en vivo: su botón-buscador lleva el aria-label
# en el svg interno — Chrome/Firefox lo computan como nombre del botón
r = audit_html(BASE.format('<h1>k</h1><main><button class="s">'
                           '<span><svg aria-label="Submit Search" class="icon"></svg></span>'
                           '</button></main>'))
assert not any(h['signal'] == 'ctrl_name' for h in r['findings']), \
    'svg[aria-label] hijo debe nombrar al botón (FP en la web del propio W3C)'
# ...y un svg aria-hidden junto al texto sigue siendo decorativo (no miente):
r = audit_html(BASE.format('<h1>k</h1><main><button><svg aria-hidden="true"></svg> Menu</button></main>'))
assert not any(h['signal'] == 'ctrl_name' for h in r['findings'])
# el aria-hidden interior JAMÁS salva un botón sin otro nombre
r = audit_html(BASE.format('<h1>k</h1><main><button><svg aria-hidden="true"></svg></button></main>'))
assert any(h['signal'] == 'ctrl_name' for h in r['findings'])
print('ronda 4: svg-child aria-label nombra el control (W3C WAI live) ✓')

# ── alt_quality (1.1.1): alt presente pero basura — robo honrado del plugin
#    alt-text de GitHub: filenames/genéricos/placeholder/duplicados en masa ──
def _altq(html):
    r = audit_html(html)
    return [h for h in r['findings'] if h['signal'] == 'alt_quality']

junk = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>t</title></head>
<body><main>
<img src="a.png" alt="imagen">
<img src="b.png" alt="IMG_2023.jpg">
<img src="c.png" alt="chart.webp">
<img src="d.png" alt="-">
<img src="ok.png" alt="Ventas mensuales por región en 2026">
<img src="e.png" alt="">
<img src="f.png" alt="icon"><img src="g.png" alt="icon">
<img src="h.png" alt="icon"><img src="i.png" alt="icon">
</main></body></html>'''
q = _altq(junk)
assert len(q) == 1, 'una sola señal agregada'
q = q[0]
assert q['severity'] == 'medium' and q['criterion'].startswith('1.1.1')
assert '5' in q['issue'], q['issue']   # imagen, IMG_2023.jpg, chart.webp, '-', icon(dedup)
assert q['examples'] == ['imagen', 'IMG_2023.jpg', 'chart.webp', '-', 'icon'], q['examples']
assert q['remediation'] and len(q['paths']) == 5, 'rutas annotate-compatibles'
print('alt_quality: filenames+genéricos+placeholder+repetidos agregados, dedupe ✓')

# el alt limpio y alt="" no acusan; sin alt sigue siendo img_no_alt
clean = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>t</title></head>
<body><main><img src="ok.png" alt="Retrato de la fundadora en su despacho">
<img src="deco.png" alt=""><img src="x.png"></main></body></html>'''
r = audit_html(clean)
assert not any(h['signal'] == 'alt_quality' for h in r['findings'])
assert any(h['signal'] == 'img_no_alt' for h in r['findings'])
print('alt_quality: limpio y alt="" no acusan; sin-alt sigue en img_no_alt ✓')

# decorativo declarado y oculto no acusan aunque su alt sea basura
skip = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>t</title></head>
<body><main>
<img src="a.png" alt="image" role="presentation">
<img src="b.png" alt="image" aria-hidden="true">
</main></body></html>'''
assert not _altq(skip), 'presentation/hidden excluidos'
print('alt_quality: presentation/hidden excluidos ✓')

# bilingüe: mismo n, texto distinto
q_es = _altq(junk.replace('lang="es"', 'lang="xx"').replace(
    '<html lang="xx">', '<html>'))  # audit igualmente en en por defecto
q2 = audit_html(junk, lang='es')
qq = [h for h in q2['findings'] if h['signal'] == 'alt_quality'][0]
assert 'imágenes' in qq['issue'] and qq['remediation'] != q['remediation']
print('alt_quality: es/en con mismo n y remediation propia ✓')

# ── 3.3.4: el detector reconoce el patrón español de casilla confirmación ──
def _fin(html):
    r = audit_html(html)
    return any(h['signal'] == 'financial_no_confirm' for h in r['findings'])

base = ('<html lang="es"><head><title>t</title></head><body><main>'
        '<form action="/billing_checkout">{}</form></main></body></html>')
assert _fin(base.format('<input type="checkbox" name="loquesea"> marca'))
for nombre in ('confirmo', 'confirmar_datos', 'revisado'):
    assert not _fin(base.format(
        f'<input type="checkbox" name="{nombre}" required> ok')), nombre
assert _fin(base.format('<button>Enviar</button>')), 'sin casilla sigue acusando'
print('financial_no_confirm: casillas confirmo/confirmar/revisado satisfacen; irrelevante no ✓')

# ── onfocus_blur (2.1.1): foco robado — el patrón exacto de su issue 288 ──
def _oblur(html):
    r = audit_html(html)
    return [h for h in r['findings'] if h['signal'] == 'onfocus_blur']

junk = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<title>t</title></head><body><main>'
        '<input type="text" onfocus="blur()" name="a">'
        '<button onfocus="this.blur()">B</button>'
        '<div onfocus="highlight()">ok</div>'
        '</main></body></html>')
q = _oblur(junk)
assert len(q) == 1 and q[0]['severity'] == 'high'
assert q[0]['criterion'].startswith('2.1.1')
assert q[0]['examples'] == ['<input onfocus="blur()">',
                            '<button onfocus="this.blur()">'], q[0]['examples']
assert len(q[0]['paths']) == 2 and q[0]['remediation']
q_es = [h for h in audit_html(junk, lang='es')['findings']
        if h['signal'] == 'onfocus_blur'][0]
assert 'no se puede llegar' in q_es['issue'], q_es['issue']
clean = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
         '<title>t</title></head><body><main>'
         '<input onfocus="highlight()" name="b"></main></body></html>')
assert not _oblur(clean), 'onfocus inofensivo no acusa'
print('onfocus_blur: blur() acusa (2 ejemplos + rutas), inofensivo no, es/en ✓')
