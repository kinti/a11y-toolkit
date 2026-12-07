#!/usr/bin/env python3
"""Segunda ola dic-2026: la cola de mejoras identificadas, convertida en señales.

- dialog_unnamed (4.1.2, alta): un diálogo sin nombre accesible es fallo
  REAL — al contrario que las regiones vivas, los diálogos EXIGEN nombre
  (aria-label, aria-labelledby o title; no se nombran por su contenido).
  Estático y renderizado.
- caret_contrast_fail (1.4.11): caret con color opaco de bajo contraste
  contra el fondo efectivo del campo.
- css_content_no_alt (1.1.1): contenido CSS generado con url() sin la
  sintaxis / "alt", o símbolo sin / "" en un elemento sin texto propio.
- letter_split_text (1.3.1): palabra troceada en spans de una letra.
- carousel_autoplay_no_pause / carousel_pause_ineffective (2.2.2):
  auto-avance medido por mutaciones; el control de pausa se clica y se
  verifica que el carrusel PARA de verdad.
- duplicate_announcements: DATO del trace (ariaNotify + región viva con el
  mismo texto en el mismo paso)."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_html  # noqa: E402


def _sig(html, **kw):
    r = audit_html(html, **kw)
    assert not r.get('error'), r.get('error')
    return r['findings']


BASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<title>O2</title></head><body><main><h1>O2</h1>%s'
        '</main></body></html>')

# ── dialog_unnamed (estático) ──────────────────────────────────────────────
f = _sig(BASE % '<div role="dialog" aria-modal="true"><p>¿Seguro?</p></div>')
hits = [h for h in f if h['signal'] == 'dialog_unnamed']
assert hits, [h['signal'] for h in f]
assert hits[0]['criterion'].startswith('4.1.2'), hits[0]['criterion']
assert hits[0]['severity'] == 'high', hits[0]['severity']

# aria-label, aria-labelledby resuelto o title salvan; oculto y cerrado no
f = _sig(BASE % ('<div role="dialog" aria-label="Confirmar">x</div>'
                 '<div role="alertdialog" aria-labelledby="tt">y</div>'
                 '<p id="tt">Salir sin guardar</p>'
                 '<div role="dialog" title="Aviso" aria-hidden="true">z</div>'
                 '<dialog><p>Cerrado nativo</p></dialog>'
                 '<dialog open aria-label="Enviar formulario"><p>x</p></dialog>'))
assert not [h for h in f if h['signal'] == 'dialog_unnamed'], 'FP dialog nombrado'

# el diálogo abierto nativo SIN nombre acusa; el cerrado no
f = _sig(BASE % '<dialog open><p>¿Seguro?</p></dialog>')
assert [h for h in f if h['signal'] == 'dialog_unnamed'], 'dialog open sin nombre'

print('1. dialog_unnamed estático ✓')

try:
    import playwright  # noqa: F401
    from a11y_toolkit.a11ydom import audit_dom_url  # noqa: E402
    from a11y_toolkit.a11ytrace import trace  # noqa: E402
    from a11y_toolkit.a11ypatterns import audit_patterns  # noqa: E402
except ImportError:
    print('sin Playwright: la parte renderizada se omite')
    sys.exit(0)


def _fx(html):
    d = tempfile.mkdtemp(prefix='a11y-w2-')
    p = os.path.join(d, 'p.html')
    with open(p, 'w', encoding='utf-8') as f2:
        f2.write(html)
    return 'file://' + p


RBASE = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
         '<title>W2</title><style>%s</style></head><body><main><h1>W2</h1>%s'
         '</main></body></html>')

# ── dialog_unnamed (renderizado) ───────────────────────────────────────────
r = audit_dom_url(_fx(RBASE % ('',
        '<div role="dialog" id="dlg" aria-modal="true"><p>¿Seguro?</p></div>')),
        timeout=30)
hits = [h for h in r['findings'] if h['signal'] == 'dialog_unnamed']
assert hits, [h['signal'] for h in r['findings']]
r = audit_dom_url(_fx(RBASE % ('',
        '<div role="dialog" id="dlg2" aria-label="Confirmar"><p>x</p></div>')),
        timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'dialog_unnamed'], 'FP render'
print('2. dialog_unnamed renderizado ✓')

# ── caret_contrast_fail ────────────────────────────────────────────────────
r = audit_dom_url(_fx(RBASE % ('.bajo { caret-color: #999; }',
        '<label>Nombre <input class="bajo" name="n" '
        'style="background:#fff"></label>')), timeout=30)
hits = [h for h in r['findings'] if h['signal'] == 'caret_contrast_fail']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['criterion'].startswith('1.4.11'), hits[0]['criterion']

# contraste suficiente y transparente (ya lo coge caret_hidden) no acusan aquí
r = audit_dom_url(_fx(RBASE % ('',
        '<label>A <input name="a" style="caret-color:#767676;background:#fff">'
        '</label><label>B <input name="b" style="background:#fff"></label>')),
        timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'caret_contrast_fail'], 'FP caret ok'
print('3. caret_contrast_fail ✓')

# ── css_content_no_alt ─────────────────────────────────────────────────────
r = audit_dom_url(_fx(RBASE % (
        '.ic, .flecha { display: inline-block; width: 16px; height: 16px; }\n'
        '.ic::before { content: url(x.png); }\n'
        '.flecha::after { content: "\\2192"; }',
        '<span class="ic" role="img" aria-label="Descargar"></span>'
        '<span class="flecha" role="img" aria-label="Subir"></span>')), timeout=30)
# url() sin / "alt": acusa aunque haya aria-label (la IMAGEN sigue sin alt)
hits = [h for h in r['findings'] if h['signal'] == 'css_content_no_alt']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['severity'] == 'low', hits[0]['severity']
assert len(hits[0]['examples']) >= 2, hits[0]['examples']

# con la sintaxis / "alt" pasa; con url en un elemento con texto pasa
r = audit_dom_url(_fx(RBASE % (
        '.ok, .li { display: inline-block; width: 16px; height: 16px; }\n'
        '.ok::before { content: url(x.png) / "Buscar"; }\n'
        '.li::before { content: url(bullet.png); }',
        '<span class="ok"></span><span class="li">Elemento con texto</span>')),
        timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'css_content_no_alt'], 'FP css alt'
print('4. css_content_no_alt ✓')

# ── letter_split_text (renderizado) ────────────────────────────────────────
r = audit_dom_url(_fx(RBASE % ('',
        '<h2><span>H</span><span>o</span><span>l</span><span>a</span></h2>'
        '<p>Texto normal sin trocear</p>')), timeout=30)
hits = [h for h in r['findings'] if h['signal'] == 'letter_split_text']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['criterion'].startswith('1.3.1'), hits[0]['criterion']

# letras aria-hidden con texto real al lado: sin hallazgo
r = audit_dom_url(_fx(RBASE % ('',
        '<h2><span aria-hidden="true">H</span><span aria-hidden="true">o</span>'
        '<span aria-hidden="true">l</span><span aria-hidden="true">a</span>'
        ' Hola</h2>')), timeout=30)
assert not [h for h in r['findings'] if h['signal'] == 'letter_split_text'], 'FP letters'
print('5. letter_split_text ✓')

# ── carrusel: auto-avance sin pausa / pausa que no para ────────────────────
r = audit_patterns(_fx(RBASE % ('', '''
<section aria-roledescription="carrusel" aria-label="Destacados" class="carousel">
  <div class="slide" id="s1">Uno</div>
</section>
<script>
setInterval(() => {
  const s = document.getElementById('s1');
  s.textContent = s.textContent === 'Uno' ? 'Dos' : 'Uno';
}, 400);
</script>''')), timeout=45)
hits = [h for h in r['findings'] if h['signal'] == 'carousel_autoplay_no_pause']
assert hits, [h['signal'] for h in r['findings']]
assert hits[0]['criterion'].startswith('2.2.2'), hits[0]['criterion']

r = audit_patterns(_fx(RBASE % ('', '''
<section aria-roledescription="carrusel" aria-label="Destacados" class="carousel">
  <div class="slide" id="s2">Uno</div>
  <button id="pause" aria-label="Pausar">Pausar</button>
</section>
<script>
const iv = setInterval(() => {
  const s = document.getElementById('s2');
  s.textContent = s.textContent === 'Uno' ? 'Dos' : 'Uno';
}, 400);
document.getElementById('pause').addEventListener('click', () => clearInterval(iv));
</script>''')), timeout=45)
assert not [h for h in r['findings'] if h['signal'].startswith('carousel_')], \
    [h['signal'] for h in r['findings']]

# pausa que NO para: control presente pero las mutaciones siguen
r = audit_patterns(_fx(RBASE % ('', '''
<section aria-roledescription="carrusel" aria-label="Destacados" class="carousel">
  <div class="slide" id="s3">Uno</div>
  <button id="pause3" aria-label="Pausar">Pausar</button>
</section>
<script>
const iv3 = setInterval(() => {
  const s = document.getElementById('s3');
  s.textContent = s.textContent === 'Uno' ? 'Dos' : 'Uno';
}, 400);
document.getElementById('pause3').addEventListener('click', () => { /* no hace nada */ });
</script>''')), timeout=45)
hits = [h for h in r['findings'] if h['signal'] == 'carousel_pause_ineffective']
assert hits, [h['signal'] for h in r['findings']]

# carrusel estático (sin auto-avance): sin hallazgo
r = audit_patterns(_fx(RBASE % ('',
        '<section aria-roledescription="carrusel" aria-label="Galería">'
        '<div class="slide">Una foto</div></section>')), timeout=45)
assert not [h for h in r['findings'] if h['signal'].startswith('carousel_')], 'FP estático'
print('6. carrusel auto-avance y pausa ✓')

# ── duplicate_announcements (dato del trace) ───────────────────────────────
t = trace(_fx(RBASE % ('', '''
<button id="save" onclick="
  document.getElementById('host').ariaNotify('Guardado');
  document.getElementById('sr').textContent = 'Guardado';
">Guardar</button>
<div id="host"></div><div role="status" aria-live="polite" id="sr"></div>''')),
    script=[{'kind': 'click', 'selector': '#save'}])
assert 'error' not in t, t.get('error')
assert t.get('duplicate_announcements'), 'esperaba el dato de duplicados'
assert t['duplicate_announcements'][0]['step'] == 1

t2 = trace(_fx(RBASE % ('', '''
<button id="save2" onclick="
  document.getElementById('host2').ariaNotify('Guardado');
  document.getElementById('sr2').textContent = 'Otra cosa distinta';
">Guardar</button>
<div id="host2"></div><div role="status" aria-live="polite" id="sr2"></div>''')),
    script=[{'kind': 'click', 'selector': '#save2'}])
assert not t2.get('duplicate_announcements'), 'FP duplicados'
print('7. duplicate_announcements ✓')

print('TEST OLA 2 PASA ✓ (diálogos, caret, css content, letras, carrusel, duplicados)')
