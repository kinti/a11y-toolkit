#!/usr/bin/env python3
"""Criterio 1.1.1 Contenido no textual — detección (remapeo del motor, c111a).

Cada cambio lleva su caso positivo y su negativo, citando la señal por su nombre:

  img_no_alt      el svg[role=img] sin nombre se cuenta UNA vez (se sumaba dos
                  veces: rama del svg + rama genérica de roles) y el pase
                  renderizado también lo acusa (ACT 23a2a8)
  object_no_name  <object> que incrusta imagen/audio/vídeo sin nombre
                  (ACT 8fc3b6) — nuevo, estático, media
  docx_no_alt     la imagen DOCX marcada como decorativa (ext C183D7F6… con
                  <adec:decorative val="1"/>) deja de acusarse
  control         img con alt, img desnuda, role=presentation, input image,
                  enlace con imagen decorativa, area sin alt, alt_quality

El <svg> SIN role y sin nombre NO es fallo a propósito (23a2a8, inaplicable 1:
rol implícito graphics-document; acusarlo dispararía falsos positivos en
iconos decorativos) — también se fija aquí.

La sección renderizada se auto-omite si no hay Playwright ni navegador
(igual que test_dom). Las demás corren sin navegador.
"""
import os
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import audit_html  # noqa: E402
from a11y_toolkit.a11yact import ACT_MAP, act_ids, act_rules_for  # noqa: E402
from a11y_toolkit.a11ycrit import _SIGNAL_CRIT  # noqa: E402
from a11y_toolkit.a11ydocx import docx_screen  # noqa: E402
from a11y_toolkit import a11ydom  # noqa: E402

TMP = tempfile.mkdtemp(prefix='a11y-c111-')
# 1×1 real: la imagen se renderiza
PIXEL = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'
URL = 'https://example.org/pagina'


def page(body, lang='en'):
    """Página limpia + cuerpo: la base sola no produce hallazgos."""
    return audit_html('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                      '<title>t</title></head><body><main><h1>Informe anual de ventas</h1>' + body
                      + '</main></body></html>', url=URL, lang=lang)


def finding(report, signal):
    return next((h for h in report['findings'] if h['signal'] == signal), None)


def total(report, signal):
    """Instancias (count), nunca las muestras, que van recortadas."""
    h = finding(report, signal)
    return h['count'] if h and 'count' in h else (1 if h else 0)


def signals(report):
    return {h['signal'] for h in report['findings']}


assert page('<p>x</p>')['findings'] == [], 'la página base debe salir limpia'


def svg(attrs='', inner='<rect width="80" height="40"/>'):
    return f'<svg {attrs} width="80" height="40">{inner}</svg>'


# ── 1. img_no_alt: el svg[role=img] se cuenta UNA vez ────────────────────────
# ANTES: count 2, el mismo camino dos veces en paths y en stable_paths
r = page('<p id="c">' + svg('id="s3" role="img"') + '</p>')
assert total(r, 'img_no_alt') == 1, finding(r, 'img_no_alt')
_h = finding(r, 'img_no_alt')
assert len(_h['paths']) == 1 and _h['paths'][0].endswith('>svg:nth-of-type(1)'), _h['paths']
assert _h.get('stable_paths') == ['#s3'], _h.get('stable_paths')
assert _h['severity'] == 'high' and _h['criterion'].startswith('1.1.1'), _h
assert _h['examples'] == ['(role=img)'], _h['examples']

# dos svg + una img desnuda = 3 instancias (antes 4) y tres caminos distintos
r = page(svg('role="img"') + svg('role="img"') + '<p><img src="a.png"></p>')
assert total(r, 'img_no_alt') == 3, total(r, 'img_no_alt')
assert len(set(finding(r, 'img_no_alt')['paths'])) == 3, finding(r, 'img_no_alt')['paths']

# el rol no distingue mayúsculas, como en el resto del motor
assert total(page(svg('role="IMG"')), 'img_no_alt') == 1

# negativo: svg[role=img] CON nombre por cada vía (alt no existe en svg)
for _con in (svg('role="img" aria-label="Ventas por trimestre"'),
             svg('role="img" title="Ventas por trimestre"'),
             svg('role="img"', '<title>Ventas por trimestre</title><rect width="80" height="40"/>'),
             '<span id="rot">Ventas por trimestre</span>' + svg('role="img" aria-labelledby="rot"'),
             svg('role="img" aria-hidden="true"'),
             svg('role="img" style="display:none"')):
    assert total(page(_con), 'img_no_alt') == 0, _con
print('1. img_no_alt: svg[role=img] sin nombre se cuenta una vez (alto, 1.1.1); con nombre u oculto no acusa ✓')

# ── 2. el <svg> sin role NO es fallo (decisión: iconos decorativos) ──────────
r = page(svg() + svg('aria-hidden="true"') + svg('', '<title>Título</title><rect width="80" height="40"/>'))
assert 'img_no_alt' not in signals(r) and 'object_no_name' not in signals(r), r['findings']
print('2. svg sin role y sin nombre: no se acusa (23a2a8 inaplicable 1) ✓')

# ── 3. object_no_name (media, 1.1.1, ACT 8fc3b6) ─────────────────────────────
assert _SIGNAL_CRIT['object_no_name'] == '1.1.1'
assert act_ids('object_no_name') == ['8fc3b6'], act_ids('object_no_name')
_regla = act_rules_for('object_no_name')[0]
assert _regla['status'] == 'published' and 'Object element' in _regla['name'], _regla
assert '8fc3b6' not in act_ids('img_no_alt') and '23a2a8' not in act_ids('object_no_name')

r = page('<p><object id="o1" data="grafica.svg" type="image/svg+xml" width="80" height="40"></object></p>')
assert 'object_no_name' not in signals(page('<p>x</p>'))
_h = finding(r, 'object_no_name')
assert _h is not None and _h['severity'] == 'medium' and _h['criterion'].startswith('1.1.1'), _h
assert _h['count'] == 1 and _h['paths'] == [_h['paths'][0]], _h
assert _h['paths'][0].endswith('>object:nth-of-type(1)'), _h['paths']
assert _h['examples'] == ['object[data="grafica.svg"]'], _h['examples']
assert _h['remediation'] and 'aria-label' in _h['remediation'], _h['remediation']
assert total(r, 'img_no_alt') == 0, 'sin rol no es una imagen semántica para img_no_alt'

# positivos: cada vía de aplicabilidad y cada «nombre» que NO vale
for _i, _caso in enumerate((
        'data="dibujo.JPG?v=2#ancla"',                 # extensión, sin query ni fragmento
        'type="image/png" data="/informe/123"',        # sin extensión: manda el type
        'data="data:image/png;base64,iVBORw0KGgo="',   # URI data: con mediatipo
        'data="logo.webp" alt="Logotipo"',             # el alt del object NO nombra
        'data="logo.webp" title="  "',                 # title solo espacios
        'data="discurso.mp3"',                         # audio
        'data="clip.webm"',                            # vídeo
        'aria-labelledby="rotulo" data="logo.webp"',   # labelledby a un id inexistente
)):
    assert total(page('<span id="sin"></span><object ' + _caso + '></object>'), 'object_no_name') == 1, _caso
# labelledby a un elemento VACÍO no nombra; una <img> interna con alt tampoco
assert total(page('<span id="vacio"></span><object aria-labelledby="vacio" data="logo.webp"></object>'),
             'object_no_name') == 1
assert total(page('<object data="logo.webp"><img src="logo.webp" alt="Logotipo"></object>'),
             'object_no_name') == 1

# negativos: nombre de verdad
for _caso in (
        'aria-label="Ventas 2026" data="grafica.svg" type="image/svg+xml"',
        'title="Ventas 2026" data="grafica.svg"',
        'aria-labelledby="rotulo" data="grafica.svg"',
        'title="Discurso" data="discurso.mp3"',
):
    assert total(page('<span id="rotulo">Ventas 2026</span><object ' + _caso + '></object>'),
                 'object_no_name') == 0, _caso
# texto de reserva: directo, en un bloque anidado y visible; el oculto no vale
assert total(page('<object data="grafica.svg">Gráfico de ventas por trimestre</object>'), 'object_no_name') == 0
assert total(page('<object data="grafica.svg"><p>Tu navegador no muestra el gráfico</p></object>'),
             'object_no_name') == 0
assert total(page('<object data="grafica.svg"><p style="display:none">oculto</p></object>'),
             'object_no_name') == 1

# negativos: inaplicable (ACT 8fc3b6)
for _caso in (
        'data="grafica.svg" aria-hidden="true"',
        'data="grafica.svg" style="display: none"',
        'data="grafica.svg" style="visibility: hidden"',
        'data="grafica.svg" hidden',
        'type="image/png" role="presentation" data="ejemplo.png"',
        'data="ejemplo.png" role="none"',
        'role="img" title="Logotipo" data="ejemplo.png"',      # rol explícito: otra regla
        'title="Portada" data="indice.html"',                  # recurso HTML
        'data="/informe/123"',                                 # sin type ni extensión conocida
        'type="text/html" data="imagen.png"',                  # el type manda sobre la extensión
        'type="image/png"',                                    # sin data no incrusta nada
):
    assert total(page('<object ' + _caso + '></object>'), 'object_no_name') == 0, _caso
assert total(page('<div style="display:none"><object data="grafica.svg"></object></div>'),
             'object_no_name') == 0
assert total(page('<template><object data="grafica.svg"></object></template>'), 'object_no_name') == 0
# role=img sin nombre lo juzga img_no_alt (23a2a8), nunca las dos señales
_r = page('<object role="img" data="ejemplo.png"></object>')
assert total(_r, 'img_no_alt') == 1 and total(_r, 'object_no_name') == 0, _r['findings']

# recuento: dos sin nombre + uno con nombre + uno decorativo = 2, caminos únicos
_r = page('<object data="a.svg"></object><object data="b.png"></object>'
          '<object data="c.jpg" title="Con nombre"></object>'
          '<object data="d.gif" role="presentation"></object>')
_h = finding(_r, 'object_no_name')
assert _h['count'] == 2 and len(set(_h['paths'])) == 2, _h
assert _h['examples'] == ['object[data="a.svg"]', 'object[data="b.png"]'], _h['examples']

# catálogo parejo y en el idioma del informe
for _lang, _trozo in (('en', '<object>'), ('es', '<object>')):
    _h = finding(page('<object data="grafica.svg"></object>', lang=_lang), 'object_no_name')
    assert _trozo in _h['issue'] and _h['remediation'], _h
    assert ('audio or video' in _h['issue']) if _lang == 'en' else ('audio o vídeo' in _h['issue']), _h
_h = finding(page('<object data="a.svg"></object><object data="b.svg"></object>', lang='es'), 'object_no_name')
assert _h['issue'].startswith('2 <object>'), _h['issue']
print('3. object_no_name: imagen/audio/vídeo sin nombre acusa (media, 1.1.1, 8fc3b6); '
      'nombre, reserva, oculto, rol explícito y recurso HTML no ✓')

# ── 4. control: lo que ya funcionaba sigue igual ─────────────────────────────
assert total(page('<p><img alt="Texto alternativo"></p>'), 'img_no_alt') == 0
assert total(page('<p><img alt="Texto alternativo"></p>'), 'alt_quality') == 0
_h = finding(page('<p><img id="i2"></p>'), 'img_no_alt')
assert _h['severity'] == 'high' and _h['count'] == 1, _h
assert total(page('<p><img src="x.png" role="presentation"></p>'), 'img_no_alt') == 0
assert total(page('<p><img src="x.png" role="none"></p>'), 'img_no_alt') == 0
assert 'object_no_name' not in signals(page('<p><img></p><p><canvas></canvas></p>'))
_h = finding(page('<p><input type="image" src="buscar.png"></p>'), 'input_img_alt')
assert _h is not None and _h['severity'] == 'high' and _h['criterion'].startswith('1.1.1'), _h
assert total(page('<p><input type="image" alt="Buscar" src="buscar.png"></p>'), 'input_img_alt') == 0

_enlace = ('<p><a id="e1" href="/detalle"><img id="i3" alt="" src="' + PIXEL
           + '" width="40" height="20"></a></p>')
for _rep in (page(_enlace),):
    _h = finding(_rep, 'ctrl_name')
    assert _h is not None and _h['count'] == 1 and '<a>' in _h['issue'], _h
    assert total(_rep, 'img_no_alt') == 0, 'alt="" es decorativa: no es img_no_alt'
_mapa = ('<p><img src="mapa.png" alt="Mapa de oficinas" usemap="#m" width="120" height="60">'
         '<map name="m"><area shape="rect" coords="0,0,40,30" href="/madrid"></map></p>')
_h = finding(page(_mapa), 'ctrl_name')
assert _h is not None and _h['count'] == 1 and '<area>' in _h['issue'], _h
assert total(page(_mapa.replace('<area ', '<area alt="Oficina de Madrid" ')), 'ctrl_name') == 0
_r = page('<p><img src="foto.jpg" alt="foto.jpg"></p><p><img src="x.png" alt="imagen"></p>'
          '<p><img src="y.png" alt="Gráfico de barras con las ventas de 2025"></p>')
_h = finding(_r, 'alt_quality')
assert _h is not None and _h['severity'] == 'medium' and _h['count'] == 2, _h
assert [p.rsplit('>', 1)[-1] for p in _h['paths']] == ['img:nth-of-type(1)'] * 2 \
    and len(_h['paths']) == 2, _h['paths']
assert _h['examples'] == ['foto.jpg', 'imagen'], _h['examples']
assert 'alt_quality' not in signals(page('<p><img src="y.png" alt="Gráfico de barras con las ventas de 2025"></p>'))
print('4. control: img con alt, img desnuda (alto), presentation/none, input_img_alt, '
      'ctrl_name (<a> decorativa, <area>), alt_quality (foto.jpg, imagen) siguen igual ✓')

# ── 5. docx_no_alt: la imagen decorativa no se acusa ─────────────────────────
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
WP_NS = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
A_NS = 'http://schemas.openxmlformats.org/drawingml/2006/main'
DEC_NS = 'http://schemas.microsoft.com/office/drawing/2017/decorative'
DEC_EXT = '{C183D7F6-B498-43B3-948B-1728B52AA6E4}'


def _marca(prefix='adec', val='1'):
    """La extensión tal como la escribe Word dentro del wp:docPr."""
    return (f'<a:extLst xmlns:a="{A_NS}"><a:ext uri="{DEC_EXT}">'
            f'<{prefix}:decorative xmlns:{prefix}="{DEC_NS}" val="{val}"/></a:ext></a:extLst>')


def _docpr(pid, inner='', descr=None):
    _d = '' if descr is None else f' descr="{descr}"'
    return (f'<w:drawing><wp:inline xmlns:wp="{WP_NS}">'
            f'<wp:docPr id="{pid}" name="Picture {pid}"{_d}>{inner}</wp:docPr></wp:inline></w:drawing>')


def screen(docprs, lang='en', name='t.docx'):
    path = os.path.join(TMP, name)
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0"?><Types/>')
        z.writestr('word/document.xml', '<?xml version="1.0"?><w:document xmlns:w="' + W_NS
                   + '"><w:body>' + ''.join('<w:p><w:r>' + d + '</w:r></w:p>' for d in docprs)
                   + '</w:body></w:document>')
        z.writestr('word/styles.xml', '<?xml version="1.0"?><w:styles xmlns:w="' + W_NS
                   + '"><w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="es-ES"/></w:rPr>'
                   '</w:rPrDefault></w:docDefaults></w:styles>')
    return docx_screen(path, lang=lang)


# ANTES: la decorativa sin descr salía como docx_no_alt (alto)
_r = screen([_docpr(1, _marca())])
assert 'docx_no_alt' not in signals(_r) and _r['images'] == 1, _r['findings']
assert screen([_docpr(1, _marca(), descr='')])['findings'] == []   # decorativa y descr vacío
assert screen([_docpr(1, _marca(prefix='d', val='true'))])['findings'] == []   # el prefijo no es la identidad
assert screen([_docpr(1, _marca(val='1'), descr='Marcada dos veces')])['findings'] == []

# val="0" (Word escribe la extensión también en imágenes NO decorativas):
# sigue acusando; sin marca y sin descr también
for _docprs in ([_docpr(1, _marca(val='0'))], [_docpr(1, _marca(val='false'))], [_docpr(1)], [_docpr(1, descr='')]):
    _r = screen(_docprs, name='mal.docx')
    _h = finding(_r, 'docx_no_alt')
    assert _h is not None and _h['severity'] == 'high' and _h['criterion'].startswith('1.1.1'), _r['findings']
    assert _h['issue'].startswith('1 images'), _h['issue']
assert screen([_docpr(1, descr='Gráfico de ventas')])['findings'] == []

# recuento honesto: decorativa + sin alt = 1 de 2 imágenes; images cuenta las dos
_r = screen([_docpr(1, _marca()), _docpr(2)], name='mixto.docx')
assert _r['images'] == 2 and finding(_r, 'docx_no_alt')['issue'].startswith('1 images'), _r
_r = screen([_docpr(1), _docpr(2, _marca()), _docpr(3, descr='')], lang='es', name='mixto-es.docx')
_h = finding(_r, 'docx_no_alt')
assert _h['issue'].startswith('2 imágenes') and 'decorativa' in _h['remediation'], _h
print('5. docx_no_alt: la imagen decorativa (adec:decorative val=1) no se acusa; val=0 y sin alt siguen (alto) ✓')

# ── 6. pines de catálogo ─────────────────────────────────────────────────────
import json  # noqa: E402
for _lang in ('en', 'es'):
    _cat = json.load(open(os.path.join(ROOT, 'a11y_toolkit', 'locales', _lang + '.json'), encoding='utf-8'))['audit']
    assert set(_cat['object_no_name']) == {'one', 'other'} and '{n}' in _cat['object_no_name']['other']
    assert _cat['object_no_name']['one'].startswith('1 <object>')
    assert _cat['object_no_name_rem'].strip()
assert ACT_MAP['object_no_name'][0][0] == '8fc3b6' and ACT_MAP['img_no_alt'][0][0] == '23a2a8'
print('6. catálogo en/es parejo y ACT_MAP (23a2a8, 8fc3b6) ✓')

# ── 7. pase renderizado: svg[role=img] coincide con el estático ──────────────
try:
    import playwright  # noqa: F401 — sonda de la dependencia real, como test_dom
    a11ydom._get_browser()   # arranque real: sin Chromium (ni otro navegador) no hay pase
except Exception as _e:  # noqa: BLE001 — sin Playwright, sin driver o sin navegador
    print(f'SKIP test_c111 (renderizado): {type(_e).__name__}: {str(_e)[:80]}')
    sys.exit(0)


def both(name, body):
    """Los DOS pases sobre la misma página file://: (estático, renderizado)."""
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<title>{name}</title></head><body><main><h1>Informe anual de ventas</h1>{body}</main></body></html>')
    path = os.path.join(TMP, name + '.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    url = 'file://' + path
    rd = a11ydom.audit_dom_url(url, lang='en')
    assert 'error' not in rd, rd.get('error')
    return audit_html(html, url=url, lang='en'), rd


# ANTES el renderizado no acusaba nada y el estático contaba 2
st, rd = both('c111-svg-sin-nombre', '<p>' + svg('id="s3" role="img"') + '</p>')
assert total(st, 'img_no_alt') == 1 and total(rd, 'img_no_alt') == 1, (st['findings'], rd['findings'])
_h = finding(rd, 'img_no_alt')
assert _h['severity'] == 'high' and _h['criterion'].startswith('1.1.1'), _h
assert _h['examples'] == ['(role=img)'], _h['examples']

# negativo: con nombre por cada vía, u oculto → ninguno de los dos pases
_cuerpo = (svg('role="img" aria-label="Ventas por trimestre"')
           + svg('role="img" title="Ventas por trimestre"')
           + svg('role="img"', '<title>Ventas por trimestre</title><rect width="80" height="40"/>')
           + '<span id="rot">Ventas por trimestre</span>' + svg('role="img" aria-labelledby="rot"')
           + svg('role="img" aria-hidden="true"')
           + svg('role="img" style="display:none"')
           + svg() * 2)   # sin role: no se exige nombre en ningún pase
st, rd = both('c111-svg-con-nombre', _cuerpo)
for _rep in (st, rd):
    assert 'img_no_alt' not in signals(_rep), _rep['findings']

# el rol sin distinguir mayúsculas, también en el navegador
st, rd = both('c111-svg-mayuscula', svg('role="IMG"'))
assert total(st, 'img_no_alt') == 1 and total(rd, 'img_no_alt') == 1, (st['findings'], rd['findings'])

# control: el enlace con imagen decorativa y sin texto sigue acusando ctrl_name
st, rd = both('c111-enlace', _enlace)
assert total(st, 'ctrl_name') == 1 and total(rd, 'ctrl_name') == 1, (st['findings'], rd['findings'])
assert finding(rd, 'ctrl_name')['examples'] == ['#e1'], finding(rd, 'ctrl_name')

a11ydom._close_pool()
print('7. renderizado: svg[role=img] sin nombre acusa img_no_alt como el estático; con nombre no ✓')
print('OK test_c111: 1.1.1 — img_no_alt (svg role=img, sin doble conteo, dos pases), '
      'object_no_name (8fc3b6), docx decorativa y controles ✓')
