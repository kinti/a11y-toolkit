import re
#!/usr/bin/env python3
"""Tests de la auditoría renderizada (a11ydom) contra un fixture local file://.

Se auto-omiten si Playwright no está instalado (CI no lo instala: la auditoría
estática already cubre el núcleo; esto valida el camino renderizado donde exista).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

# ── 5.26.1: nameOf (accname) precedence pinned as a STRING — no browser ──────
# orden accname: labelledby (lista MULTI-id, textos unidos en orden) >
# aria-label > <label> implícito > contenido > title. El join multi-id se
# comprueba renderizado abajo si hay Playwright; esto clava el orden fuente.
from a11y_toolkit.a11ydom import _JS_NAMEOF, _JS as _JS_FULL  # noqa: E402
assert _JS_FULL.count('const nameOf') == 1 and '/*__NAMEOF__*/' not in _JS_FULL, \
    'el splice del nameOf dejó restos o copias'
_author_name, _name_of = _JS_NAMEOF.split('const authorNameOf =', 1)[1].split('const nameOf =', 1)
_o_lb = _author_name.index("getAttribute('aria-labelledby')")
_o_al = _author_name.index("return n || (el.getAttribute('aria-label')")
_o_author = _name_of.index('authorNameOf(el, seen)')
_o_il = _name_of.index('el.labels')
_o_ct = _name_of.index('el.value')
_o_ti = _name_of.index("getAttribute('title')")
assert _o_lb < _o_al and _o_author < _o_il < _o_ct < _o_ti, 'precedencia accname rota en nameOf'
# multi-id: split por espacios + join en orden (antes se pasaba el string
# ENTERO como un solo id a getElementById)
# zona = pasos 1-2 (labelledby completo, incluidas las refs que son control,
# hasta el <label> implícito): split por espacios + join en orden
_lb_zone = _author_name[_o_lb:_o_al]
assert '.split(/\\s+/)' in _lb_zone and ".join(' ')" in _lb_zone, \
    'aria-labelledby no separa la lista de ids ni une en orden'
print('NAMEOF STRING OK ✓ (labelledby multi-id > aria-label > label > contenido > title)')

try:
    import playwright  # noqa: F401
except ImportError:
    print('SKIP test_dom: Playwright no instalado')
    sys.exit(0)

FIXTURE = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Fixture DOM</title>
<style>.malo{color:#999;background:#fff}.mini{font-size:10px;padding:0;width:14px;height:14px}
a:focus{outline:none}.chico{padding:1px 2px}</style></head>
<body><main>
<h1>Fixture</h1>
<p class="malo">Texto con contraste insuficiente 2.85</p>
<p style="color:#777;background:#bbb">Otro malo</p>
<p style="color:#333;background:#fff">Este está bien 12.6</p>
<button class="mini">X</button>
<a href="#s" class="chico" style="display:inline-block">ir</a>
<img src="x.png"><input type="text" name="sinlabel">
<button aria-hidden="true" tabindex="-1">honeypot-btn</button>
<div aria-hidden="true" class="robots"><label>robots only <input type="text" tabindex="-1"></label></div>
<a href="#s" style="position:absolute;width:1px;height:1px;overflow:hidden">skip oculto</a>
<a href="/b"><img src="badge.png" alt="Score badge 100/100" width="28" height="28"></a>
<mi-tarjeta></mi-tarjeta>
<iframe src="dom_fixture_hijo.html" title="hijo"></iframe>
</main></body></html>'''

HIJO = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Hijo</title></head>
<body><img src="y.png"></body></html>'''
with open(os.path.join('/tmp', 'dom_fixture_hijo.html'), 'w', encoding='utf-8') as f:
    f.write(HIJO)
SHADOW_JS = '''<script>
customElements.define('mi-tarjeta', class extends HTMLElement {
  connectedCallback() {
    const r = this.attachShadow({mode: 'open'});
    r.innerHTML = '<img src="dentro.png"><button></button>' +
      '<p style="color:#999;background:#fff">Contraste del shadow DOM</p>';
  }
});
</script>'''
path = os.path.join('/tmp', 'a11ydom_fixture.html')
with open(path, 'w', encoding='utf-8') as f:
    f.write(FIXTURE.replace('</head>', SHADOW_JS + '</head>'))
# v3.9 2.4.11: header sticky SIN scroll-padding debe disparar; con él, no
FIX_MAL = '<!doctype html><html lang="es"><head><title>s</title><style>header{position:sticky;top:0;height:60px;background:#eee}</style></head><body><header>h</header><main><h1>Documento de how_to_check</h1><button>ok</button></main></body></html>'
FIX_BIEN = FIX_MAL.replace('</style>', 'html{scroll-padding-top:64px}</style>')
with open(os.path.join('/tmp', 'sticky_mal.html'), 'w', encoding='utf-8') as f:
    f.write(FIX_MAL)
with open(os.path.join('/tmp', 'sticky_bien.html'), 'w', encoding='utf-8') as f:
    f.write(FIX_BIEN)

r = subprocess.run([sys.executable, '-m', 'a11y_toolkit.a11ydom',
                    'file://' + path, '--lang', 'en'],
                   cwd=ROOT, capture_output=True, text=True, timeout=120)
d = json.loads(r.stdout)
assert 'error' not in d, d

crit = {h['criterion'] for h in d['findings']}
assert any(c.startswith('1.4.3') for c in crit), sorted(crit)          # contraste real
assert any(c.startswith('2.5.8') for c in crit), sorted(crit)          # target size (new WCAG 2.2)
assert any(h['signal'] == 'field_name_missing' and h['criterion'].startswith('4.1.2')
           for h in d['findings']), d['findings']
assert any(c.startswith('1.1.1') for c in crit), sorted(crit)          # img sin alt
assert d['mode'] == 'rendered'
assert d.get('shadow_roots', 0) >= 1, d.get('shadow_roots')
assert any('mi-tarjeta' in str(e) for h in d['findings'] for e in h.get('examples', [])), \
    'los failures del shadow root no aparecen'
assert d.get('nested_iframes', 0) == 1, d.get('nested_iframes')   # iframe same-origin
assert any('iframe: y.png' in str(e) for h in d['findings'] for e in h.get('examples', []))
# FPs corregidos tras el bench: honeypot aria-hidden, tabindex=-1 y skip oculto no se reportan
signals = {h['signal']: h for h in d['findings']}
# 5.11: la señal renombrada llega al camino rendered con TEXTO real, no la entry_key como literal
assert 'img_no_alt' in signals and signals['img_no_alt']['issue'] != 'img_no_alt', \
    'el modo rendered emite imgs_alt/basura (bug revisión 5.11)'
# v3.16.1: a link wrapping an image WITH alt has a name (accname) — never flagged
if 'ctrl_name' in signals:
    assert not any('badge.png' in str(e) or "src=\"b.png\"" in str(e)
                   for e in signals['ctrl_name'].get('examples', []))
assert 'aria_hidden_focusable' not in signals, signals.get('aria_hidden_focusable')
f258 = signals.get('target_small')
assert f258 is None or not any(re.search(r'\(([0-2])×([0-2])px\)', str(e)) for e in f258.get('examples', []))

# 2.4.7 indicador de foco reposo-vs-foco (revisión externa 2026-11-22): un
# borde PERMANENTE no es un indicador demostrado — antes puntuaba limpio.
# Tres botones: borde estático (reseña), outline real en :focus (limpio),
# nada en absoluto (fallo focus_invisible).
FIX_FOCUS = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>focus</title><style>
.borde{border:2px solid #333;outline:none}
.real:focus{outline:3px solid #04f}
.nada{outline:none;border:0;background:#ddd}
</style></head><body><main>
<button class="borde">estatico</button>
<button class="real">real</button>
<button class="nada">nada</button>
</main></body></html>'''
with open(os.path.join('/tmp', 'focus_ind.html'), 'w', encoding='utf-8') as f:
    f.write(FIX_FOCUS)
from a11y_toolkit.a11ydom import audit_dom_url as _adu
df = _adu('file:///tmp/focus_ind.html', lang='en')
sigs_f = {h['signal']: h for h in df['findings'] if h['criterion'].startswith('2.4.7')}
# exactamente UNO de cada: el borde estático → reseña (n=1), el desnudo →
# fallo (n=1), y el de outline real en :focus NO aparece en ninguna (si el
# outline no contara, focus_invisible tendría n=2)
assert 'focus_static_indicator' in sigs_f and \
    len(sigs_f['focus_static_indicator'].get('examples', [])) == 1, \
    [h for h in df['findings'] if h['criterion'].startswith('2.4.7')]
assert 'focus_invisible' in sigs_f and \
    len(sigs_f['focus_invisible'].get('examples', [])) == 1, \
    sigs_f.get('focus_invisible')
print('FOCUS REPOSO-VS-FOCO OK ✓ (borde estático reseñado; outline real limpio; desnudo falla)')

# 2.4.11: geometría de cabecera = RIESGO (revisión low), no fallo. El fallo
# medium exige oclusión comprobada con un control realmente enfocado.
from a11y_toolkit.a11ydom import audit_dom_url
mal = audit_dom_url('file:///tmp/sticky_mal.html', lang='en')
bien = audit_dom_url('file:///tmp/sticky_bien.html', lang='en')
assert any(h['signal'] == 'focus_obscured_review' for h in mal['findings']), mal['summary']
assert not any(h['signal'] == 'focus_obscured' for h in mal['findings'])
assert not any(h['signal'] in ('focus_obscured', 'focus_obscured_review')
               for h in bien['findings'])
FIX_OBS = '''<!doctype html><html lang="en"><head><title>obs</title><style>
header{position:fixed;top:0;left:0;right:0;height:80px;background:#eee;z-index:9}
a{position:absolute;top:10px;left:10px;width:100px;height:30px;background:#fff}
a:focus{outline:3px solid #00f}
main{margin-top:200px}
</style></head><body><header>head</header><a href="#x">covered link</a>
<main><p>text</p></main></body></html>'''
with open('/tmp/focus_covered.html', 'w', encoding='utf-8') as f:
    f.write(FIX_OBS)
obs = audit_dom_url('file:///tmp/focus_covered.html', lang='en')
obs_hit = [h for h in obs['findings'] if h['signal'] == 'focus_obscured']
assert obs_hit and obs_hit[0]['severity'] == 'medium', obs['summary']
assert 'covered by' in str(obs_hit[0].get('examples')), obs_hit[0]
# el párrafo con buen contraste NO provoca finding: solo 2 zonas malas agrupadas
f14 = next(h for h in d['findings'] if h['criterion'].startswith('1.4.3'))
assert '2.85:1' in f14['issue'] and 'remediation' in f14
# el botón mini aparece en los ejemplos de 2.5.8
f25 = next(h for h in d['findings'] if h['criterion'].startswith('2.5.8'))
assert any('14×14' in e for e in f25.get('examples', [])), f25

# 1.4.3 del placeholder (::placeholder): gris claro falla, estilo correcto
# pasa, disabled y con valor quedan exentos (regresión 17-nov, estado del sector)
FIX_PH = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>ph</title>
<style>
.falla::placeholder{color:#c0c0c0}
.pasa::placeholder{color:#767676}
.sinestilo::placeholder{opacity:1}
</style></head><body><main>
<input class="falla" placeholder="Search the catalog">
<input class="pasa" placeholder="Search the catalog">
<input class="falla" placeholder="I have a value" value="typed">
<input class="falla" disabled placeholder="Disabled field">
</main></body></html>"""
with open('/tmp/fixture_ph.html', 'w', encoding='utf-8') as f:
    f.write(FIX_PH)
ph = audit_dom_url('file:///tmp/fixture_ph.html', lang='en')
phf = [h for h in ph['findings'] if h['signal'] == 'placeholder_contrast']
assert len(phf) == 1, [(h['signal'], h.get('n')) for h in ph['findings']]
assert phf[0]['severity'] == 'medium' and phf[0]['criterion'].startswith('1.4.3')
assert '::placeholder' in str(phf[0].get('examples') or phf[0]['issue'])
assert len(phf[0].get('examples') or []) == 1, phf[0]  # valor y disabled, fuera


# label→foco (a11y_forms, DATO 18-nov): nativo pasa, JS que sabotea se registra
FIX_LF = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>lf</title></head>
<body><main>
<form>
<label for="a">Name</label><input id="a" name="a" required>
<label for="b">Email</label><input id="b" name="b" type="email" required>
</form>
<script>document.querySelector('label[for="b"]').addEventListener('click', e => e.preventDefault());</script>
</main></body></html>"""
with open('/tmp/fixture_lf.html', 'w', encoding='utf-8') as f:
    f.write(FIX_LF)
from a11y_toolkit.a11ydom import audit_forms as _af
lf = _af('file:///tmp/fixture_lf.html', lang='en')
assert 'label_focus' in lf, sorted(lf)
assert lf['label_focus']['checked'] == 2, lf['label_focus']
assert lf['label_focus']['failures'] == ['label[for="b"] → input[type=email]'], lf['label_focus']
assert 'label' in lf['limits'].lower(), 'los límites documentan el chequeo'


# 1.4.3 sobre degradados: el muestreo real de píxeles (regresión del fixture)
FIX_GRAD = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>grad</title>
<style>.claro{width:640px;height:180px;box-sizing:border-box;
background:linear-gradient(90deg,#ffffff,#ffd700);color:#fff;font-size:32px;padding:24px}
.oscuro{width:640px;height:180px;box-sizing:border-box;
background:linear-gradient(90deg,#000000,#222222);color:#fff;font-size:32px;padding:24px}</style>
</head><body><main>
<h1 class="claro">White text on a light gradient fails</h1>
<h2 class="oscuro">White text on a dark gradient passes</h2>
</main></body></html>'''
with open('/tmp/fixture_grad.html', 'w', encoding='utf-8') as f:
    f.write(FIX_GRAD)
g = audit_dom_url('file:///tmp/fixture_grad.html', lang='en')
imgf = [h for h in g['findings'] if h['signal'] == 'contrast_image_fail']
assert len(imgf) == 1, [h['signal'] for h in g['findings']]  # solo el claro falla
assert imgf[0]['severity'] == 'high' and 'worst 1.1' in imgf[0]['issue'], imgf[0]
assert 'h1' in imgf[0]['examples'][0]  # la zona medida es la clara, no la oscura
assert not any(h['signal'] == 'contrast_review' for h in g['findings']), 'ambas zonas medidas'
from a11y_toolkit.a11ydom import contrast_dom as _cd
ok = _cd('file:///tmp/fixture_grad.html', '.oscuro', lang='en')
assert ok['worst_ratio'] >= 4.5 and ok['area_passes_aa_normal_text_4_5'] >= 99, ok
mal2 = _cd('file:///tmp/fixture_grad.html', '.claro', lang='en')
assert mal2['worst_ratio'] < 4.5
print('TESTS DOM RENDERIZADO PASAN ✓ (1.4.3 computado + degradados por píxeles, 2.5.8, 4.1.2, 1.1.1, modo rendered)')

# ── 5.26.1: aria-labelledby MULTI-id resuelto y unido en orden (renderizado) ──
# antes el string entero ("l1 l2") se pasaba como UN id a getElementById →
# null → el control caía en unnamed aunque estuviera perfectamente nombrado.
# ids en los BOTONES para que path() los distinga en los ejemplos.
FIX_LBY = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>lby</title></head>
<body><main>
<span id="l1">First</span><span id="l2">Second</span>
<button id="multi" aria-labelledby="l1 l2"></button>
<button id="fb" aria-labelledby="gone" aria-label="fallback-name"></button>
<button id="noname" aria-labelledby="gone"></button>
</main></body></html>'''
with open('/tmp/fixture_lby.html', 'w', encoding='utf-8') as f:
    f.write(FIX_LBY)
lb = audit_dom_url('file:///tmp/fixture_lby.html', lang='en')
_ctrl = next((h for h in lb['findings'] if h['signal'] == 'ctrl_name'), None)
_ejemplos = ' '.join(str(e) for e in (_ctrl.get('examples', []) if _ctrl else []))
assert '#multi' not in _ejemplos, \
    'multi-id labelledby resuelto como un solo id: el botón nombrado aparece en unnamed'
assert '#fb' not in _ejemplos, 'aria-label debe seguir nombrando cuando falta labelledby'
assert _ctrl is not None and '#noname' in _ejemplos, \
    'el botón SIN nombre resoluble debe seguir reportado'
print('LABELLEDBY MULTI-ID OK ✓ (ids separados y unidos en orden; sin nombre → sigue en unnamed)')

# ══ revisión externa, 3ª pasada (2026-11-22): forms · kbd>12 · color(srgb) ══

# FORMS 1: una alerta AJENA preexistente no limpia un formulario que falla
# en silencio — solo cuentan alertas NUEVAS tras el envío
FIX_FORMS = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>forms</title></head><body>
<div role="alert">Session error required fields notice</div>
<form action="#" id="q" novalidate onsubmit="return false">
<input type="email" name="mail" required>
<button type="submit">go</button></form>
</body></html>'''
with open('/tmp/fixture_forms_r3.html', 'w', encoding='utf-8') as f:
    f.write(FIX_FORMS)
fr = _af('file:///tmp/fixture_forms_r3.html', lang='en')
assert any(h['signal'] == 'form_error_missing' for h in fr['findings']), \
    [h['signal'] for h in fr['findings']]
print('FORMS: alerta preexistente ajena NO cuenta como identificación ✓')

# FORMS 2: aria-invalid SOLO (sin texto) no identifica el error
FIX_AI = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>ai</title></head><body>
<form action="#" novalidate onsubmit="return false">
<input type="text" name="t" required aria-invalid="true">
<button type="submit">go</button></form>
</body></html>'''
with open('/tmp/fixture_ai_r3.html', 'w', encoding='utf-8') as f:
    f.write(FIX_AI)
ar = _af('file:///tmp/fixture_ai_r3.html', lang='en')
assert any(h['signal'] == 'form_error_missing' for h in ar['findings']), \
    [h['signal'] for h in ar['findings']]
print('FORMS: aria-invalid sin texto NO identifica (3.3.1 exige texto) ✓')

# FORMS 3: formulario sin NINGÚN campo rellenable → alcance declarado, no 100
FIX_CHK = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>chk</title></head><body>
<form action="#" onsubmit="return false"><input type="checkbox" name="acepto" required>
<button type="submit">go</button></form>
</body></html>'''
with open('/tmp/fixture_chk_r3.html', 'w', encoding='utf-8') as f:
    f.write(FIX_CHK)
cr = _af('file:///tmp/fixture_chk_r3.html', lang='en')
assert any(h['signal'] == 'form_untestable' for h in cr['findings']), \
    [h['signal'] for h in cr['findings']]
print('FORMS: sin campos testeables → form_untestable declarado (no 100 mudo) ✓')

# KBD: trampa de 13 paradas (el tope fijo de 12 la dejaba pasar) y presupuesto
# agotado declarado en una página con más enfocables que pasos
_trampa = ' '.join(f'<button>t{i}</button>' for i in range(13))
FIX_TRAP = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>trap</title></head><body><div id="jaula">{_trampa}</div>
<script>document.querySelectorAll('#jaula button').forEach((b, i, todos) => {{
b.addEventListener('keydown', e => {{
  if (e.key === 'Tab') {{ e.preventDefault();
    todos[(i + (e.shiftKey ? -1 : 1) + todos.length) % todos.length].focus(); }}
  if (e.key === 'Escape') {{ /* no suelta: la trampa */ }}
}});}});
document.querySelector('#jaula button').focus();</script>
</body></html>'''
with open('/tmp/fixture_trap13.html', 'w', encoding='utf-8') as f:
    f.write(FIX_TRAP)
from a11y_toolkit.a11ydom import audit_keyboard as _ak
trap = _ak('file:///tmp/fixture_trap13.html', max_steps=40, lang='en')
assert trap['cycle']['detected'], trap['cycle']
assert any(h['signal'] == 'kbd_trap' for h in trap['findings']), \
    [h['signal'] for h in trap['findings']]
print('KBD: trampa de 13 paradas detectada (tope derivado de la secuencia) ✓')

_larga = ' '.join(f'<a href="#x{i}">l{i}</a>' for i in range(70))
FIX_LARGA = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>larga</title></head><body><main><p>{_larga}</p></main></body></html>'''
with open('/tmp/fixture_larga.html', 'w', encoding='utf-8') as f:
    f.write(FIX_LARGA)
larga = _ak('file:///tmp/fixture_larga.html', max_steps=40, lang='en')
assert not larga['cycle']['detected'] and larga['cycle']['budget_exhausted'], \
    larga['cycle']
print('KBD: presupuesto agotado sin círculo → budget_exhausted declarado ✓')

# color(srgb .6 .6 .6) ≡ #999: se MIDE (antes se omitía en silencio) y el
# walk también lo cubre con el umbral sobre el valor EXACTO
FIX_SRGB = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>srgb</title><style>.mod{color:color(srgb .6 .6 .6);background:#fff}
.frontera{color:#557e7d;background:#fff}</style></head><body><main>
<p class="mod">texto moderno gris</p>
<p class="frontera">texto frontera 4.4999</p>
</main></body></html>'''
with open('/tmp/fixture_srgb.html', 'w', encoding='utf-8') as f:
    f.write(FIX_SRGB)
sr = audit_dom_url('file:///tmp/fixture_srgb.html', lang='en')
cf = [h for h in sr['findings'] if h['signal'] == 'contrast_fail']
assert cf and any('153,153,153' in str(e) for e in cf[0].get('examples', [])), \
    [h['signal'] for h in sr['findings']]
from a11y_toolkit.a11ydom import contrast_walk as _cw
wk = _cw('file:///tmp/fixture_srgb.html', max_walk=30)
frontera = [e for e in wk['elements'] if isinstance(e, dict) and e.get('verdict')]
assert any(e['verdict'] == 'fail' and e.get('ratio') == 4.5
           and e.get('ratio_exact') == 4.499935 for e in frontera), frontera
assert wk['summary']['unparsed_colors'] == 0
print('SRGB: color(srgb) medido ≡ #999; walk reprueba 4,4999 con ratio_exact ✓')

# ══ 5ª pasada: reduced motion por elemento + spacing antes/después ════════
FIX_RM = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>rm</title>
<style>@keyframes a{to{opacity:1}} @keyframes b{to{opacity:1}}
.total{animation:a 2s infinite} @media (prefers-reduced-motion: reduce){.total{animation:none}}
.parcial{animation:b 2s infinite}
.mixta{animation:a 2s infinite, a 1s 1}</style></head>
<body><main><h1>rm</h1><span class="total">uno</span><span class="parcial">dos</span>
<span class="mixta">tres</span></main></body></html>'''
with open('/tmp/fixture_rm.html', 'w', encoding='utf-8') as f:
    f.write(FIX_RM)
from a11y_toolkit.a11ydom import audit_reduced_motion as _arm
rm = _arm('file:///tmp/fixture_rm.html', lang='en')
# una para y la otra sigue: JAMÁS «respeta» (antes lo daba por conteo global)
assert rm['respects'] is False and rm['motion']['partial'] is True, (rm['respects'], rm['motion'])
assert rm['motion']['still_running'] and 'parcial' not in str(rm['motion']['still_running'])
assert rm['motion']['normal'] == 3, rm['motion']   # la mixta (infinita+finita) CUENTA
print('5ª RM: parcial declarado, mixta infinita+finita cuenta, still_running nombra ✓')

_FRASE = 'texto justo que desborda espaciado'
FIX_SP = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>sp</title>
<style>.caja{{height:2.6em;overflow:hidden;width:260px}}
.cclip{{height:2.6em;overflow:clip;width:260px}}
.ya{{height:0.7em;overflow:hidden;width:260px}}</style></head><body><main><h1>sp</h1>
<div class="caja"><p id="nuevo">{_FRASE}</p></div>
<div class="ya"><p id="viejo">{_FRASE}</p></div>
<div class="cclip"><p id="clip">{_FRASE}</p></div>
</main></body></html>'''
with open('/tmp/fixture_sp.html', 'w', encoding='utf-8') as f:
    f.write(FIX_SP)
sp = audit_dom_url('file:///tmp/fixture_sp.html', lang='en')
tsc = [f for f in sp['findings'] if f['signal'] == 'text_spacing_clip']
_ej = str(tsc[0].get('examples', '')) if tsc else ''
assert tsc and 'nuevo' in _ej and 'clip' in _ej and 'viejo' not in _ej, _ej or 'sin hallazgo'
print('5ª SPACING: recién-recortado sí (hidden y clip), pre-recortado no ✓')

