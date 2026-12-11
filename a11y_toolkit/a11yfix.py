#!/usr/bin/env python3
"""Deterministic autofix — ONLY provably safe corrections.

The industry lesson (overlay vendors, the accessiBe FTC fine): fixing
accessibility by injecting guesses ends in fines. This module does the
opposite: a short closed list of transformations where the correct fix is
UNIQUE and verifiable, and for everything else an honest "not touched —
here is what it would take".

Transformations (closed, auditable list):
  1. viewport        — removes user-scalable=no/0 and maximum-scale<2 (1.4.4).
  2. autocomplete    — adds the deterministic token to inputs that require it
                       (1.3.5): type=email→email, tel→tel, url→url, and name/id
                       matching the personal-data pattern (name, postal-code…).
  3. <html> lang     — ONLY if missing and the caller provides --lang.
  4. empty <title>   — ONLY if the caller provides --title.

Everything else (alt, contrast, accessible names…) requires human or agent
judgment: listed under "no_aplicados" with the remediation.

CLI:
  a11yfix.py --file page.html [--lang es] [--title "T"] [-o fixed.html]
"""

import argparse
import html as _html
import json
import re
import sys

from .a11yaudit import audit_html

from . import a11yi18n
# token autocomplete por type de input (determinista por especificación)
_TOKEN_BY_TYPE = {'email': 'email', 'tel': 'tel', 'url': 'url'}
# token por pista de name/id (mismas pistas que usa el auditor 1.3.5)
_TOKEN_BY_HINT = [
    (re.compile(r'postal|zip|cp\b', re.I), 'postal-code'),
    (re.compile(r'street|direccion|address|calle', re.I), 'street-address'),
    (re.compile(r'ciudad|city', re.I), 'address-level2'),
    (re.compile(r'country|pais', re.I), 'country-name'),
    (re.compile(r'organi[sz]ation|company|empresa', re.I), 'organization'),
    (re.compile(r'phone|telefono|\btel\b', re.I), 'tel'),
    (re.compile(r'email|correo', re.I), 'email'),
    (re.compile(r'(?:^|[\W_])(?:full)?name|nombre', re.I), 'name'),
]

_RE_TAG_Q = r'(?:[^>\"\']|\"[^\"]*\"|\'[^\']*\')*'
_RE_FIELD = re.compile(r'<input' + _RE_TAG_Q + r'>|<(select|textarea)' + _RE_TAG_Q + r'>.*?</\1\s*>', re.I | re.S)
_RE_FORM_BLOCK = re.compile(r'<form\b.*?</form>', re.S | re.I)

_PHRASES = a11yi18n.pair('fix')  # locales/<lang>.json — community-editable
# etiquetas de `applied[].fix` en el idioma del informe. No caben en `fix`: sus
# claves son las frases que consume el JS (test_naming §7 las pinea contra
# _JS_PHRASES). `lang` aquí también es el idioma que se escribe en <html>: un
# código sin etiquetas propias (None, "gl"…) cae a inglés, igual que hoy.
_LABELS = a11yi18n.pair('fix_labels')


def _label(lang, key, **fmt):
    return _LABELS.get(lang, _LABELS['en'])[key].format(**fmt)

_JS_PHRASES = """<script>
(function(){
  var F = {req:%(req)s,email:%(email)s,url:%(url)s,num:%(num)s,between:%(between)s,short:%(short)s,pattern:%(pattern)s};
  function sug(el){var v=el.validity;if(!v)return '';
    if(v.valueMissing)return F.req;
    if(v.typeMismatch){if(el.type==='email')return F.email;if(el.type==='url')return F.url;if(el.type==='number')return F.num;}
    if(v.rangeUnderflow||v.rangeOverflow)return F.between.replace('%%a',el.min).replace('%%b',el.max);
    if(v.tooShort)return F.short.replace('%%n',el.minLength);
    if(v.patternMismatch)return el.pattern?F.pattern.replace('%%p',el.pattern):F.req;
    return '';}
  document.querySelectorAll('form[data-a11yfx]').forEach(function(f){
    // la BURBUJA nativa no se anuncia a lectores: la capa la sustituye
    // replicando su SEMÁNTICA exacta (revisión externa, 3ª pasada: la capa
    // anterior cambiaba QUÉ envíos eran posibles). OJO: noValidate=true se
    // REFLEJA al atributo novalidate — el estado nativo se captura ANTES
    var nativo=f.hasAttribute('novalidate');
    f.noValidate=true;
    f.addEventListener('submit',function(ev){
      // 1) novalidate ORIGINAL en el form: el envío pasa sin validar (nativo)
      if(nativo)return;
      // 2) formnovalidate en el SUBMITTER (el botón «Guardar borrador»):
      // ese envío NO valida (como nativo) — la capa lo bloqueaba
      var sub=ev.submitter;
      if(sub&&sub.formNoValidate)return;
      var first=null;
      // 3) f.elements: TODOS los controles del form, incluidos los
      // asociados con form= FUERA del árbol (querySelectorAll descendiente
      // los saltaba y validaba envíos con campos vacíos)
      Array.prototype.forEach.call(f.elements,function(el){
        var id=el.getAttribute('data-a11yfx-err'),msg=id?document.getElementById(id):null;
        if(!el.checkValidity()){var t=sug(el)||el.validationMessage||'';
          el.setAttribute('aria-invalid','true');
          if(msg){msg.hidden=false;msg.textContent=t;}
          if(!first)first=el;
        }else{el.removeAttribute('aria-invalid');if(msg){msg.hidden=true;msg.textContent='';}}
      });
      if(first){ev.preventDefault();first.focus();}
    });
    f.addEventListener('input',function(ev){var el=ev.target;if(!el.getAttribute)return;
      var id=el.getAttribute('data-a11yfx-err');if(!id)return;
      if(el.checkValidity()){el.removeAttribute('aria-invalid');var m=document.getElementById(id);
        if(m){m.hidden=true;m.textContent='';}}
    });
  });
})();
</script>"""

_RE_INPUT = re.compile(r'<input' + _RE_TAG_Q + r'>', re.I)
_RE_VIEWPORT = re.compile(r'(<meta\s[^>]*name=["\']viewport["\'][^>]*content=["\'])([^"\']*)(["\'])', re.I)
_RE_HTML_TAG = re.compile(r'<html\b(' + _RE_TAG_Q + r')>', re.I)
_RE_TITLE = re.compile(r'<title>\s*</title>', re.I)


def _attrs(tag_html):
    out = {}
    for m in re.finditer(
            r'([\w-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))', tag_html):
        dbl, sgl, bare = m.group(2), m.group(3), m.group(4)
        out[m.group(1)] = dbl if dbl is not None else (sgl if sgl is not None else bare)
    return out


def _clean_viewport(content):
    parts = [p.strip() for p in content.split(',') if p.strip()]
    removed = []
    clean = []
    for p in parts:
        if re.match(r'user-scalable\s*=\s*(no|0)', p, re.I):
            removed.append(p)
            continue
        m = re.match(r'maximum-scale\s*=\s*([\d.]+)', p, re.I)
        if m and float(m.group(1)) < 2:
            removed.append(p)
            continue
        clean.append(p)
    return ', '.join(clean), removed


def _drop_selfclose(base):
    """Drop a trailing self-closing slash — only OUTSIDE quotes: a value like
    "x/" is data, not markup (an unquoted rstrip('/') would eat it)."""
    q = None
    last = -1          # índice del último carácter significativo fuera de comillas
    for i, ch in enumerate(base):
        if q:
            if ch == q:
                q = None
        elif ch in ('"', "'"):
            q = ch
            last = i
        elif not ch.isspace():
            last = i
    if last >= 0 and base[last] == '/':
        return base[:last].rstrip()
    return base


def autofix(html_text, lang=None, title=None, url='(html)', form_errors=True):
    """Aplica los arreglos seguros. Devuelve fixed_html + aplicados + no_aplicados."""
    applied = []
    fixed = html_text

    # 0. máscara REAL: el contenido de script/style/textarea y los comentarios
    #    no son marcado — ninguna regex de transformación debe verlo. Sin este
    #    paso, el "no toco scripts" era falso (revisión externa, ronda 2).
    _masks = []
    # bloques <script> ORIGINALES, capturados ANTES de enmascarar: el guard
    # de 4b decide sobre el código real — en el texto vivo ya no son buscables
    _scripts_raw = []

    def _mask(text):
        def _cap_script(m):
            _scripts_raw.append(m.group(0))
            return _pon(m)

        def _pon(m):
            tok = '\x00A11YFXMASK%d\x00' % len(_masks)
            _masks.append((tok, m.group(0)))
            return tok
        # codeql[py/bad-html-filtering-regexp]: this does not FILTER html for
        # output safety — it MASKS script/style/comment segments to keep them
        # verbatim and restore them later; the document is data, not a
        # sanitizer boundary
        text = re.sub(r'<script\b[^>]*>.*?</script\s*>', _cap_script, text, flags=re.I | re.S)
        text = re.sub(r'<style\b[^>]*>.*?</style\s*>', _pon, text, flags=re.I | re.S)
        # textarea NO se enmascara: la capa de error se inserta tras su cierre
        # (5.2.1) y el contenido queda intacto; ocultarlo quitaría el 3.3.1
        text = re.sub(r'<!--.*?-->', _pon, text, flags=re.S)
        return text

    def _unmask(text):
        # orden INVERSO de creación: un mask puede vivir dentro del ORIGINAL
        # de otro (un <script> dentro de un comentario) — restaurar primero el
        # contenedor devuelve los tokens internos al texto vivo; en orden de
        # creación el interno se restauraba dentro del original almacenado
        # (no en el texto) y el token quedaba filtrado en la salida
        for tok, original in reversed(_masks):
            text = text.replace(tok, original)
        return text

    fixed = _mask(fixed)

    # 1. viewport: zoom sin bloqueos (1.4.4) — solo si algo se quita de verdad:
    # un maximum-scale=5 no bloquea el zoom y reescribirlo sin cambios sería
    # un fix fantasma en `applied`
    m = _RE_VIEWPORT.search(fixed)
    if m:
        clean, removed = _clean_viewport(m.group(2))
        if removed:
            if clean:
                fixed = fixed[:m.start()] + m.group(1) + clean + m.group(3) + fixed[m.end():]
            else:
                # eliminar el meta COMPLETO: escanear el final de etiqueta
                # respetando comillas (un `>` dentro de value= no cierra el tag)
                end = m.end()
                q = None
                while end < len(fixed):
                    ch = fixed[end]
                    if q:
                        if ch == q:
                            q = None
                    elif ch in ('"', "'"):
                        q = ch
                    elif ch == '>':
                        break
                    end += 1
                fixed = fixed[:m.start()] + (fixed[end + 1:] if end < len(fixed) else '')
            applied.append({'signal': 'zoom_no',
                              'fix': _label(lang, 'viewport', removed=', '.join(removed))})

    # 2. autocomplete determinista (1.3.5)
    n_ac = 0

    def _input_fix(mtag):
        nonlocal n_ac
        tag = mtag.group(0)
        if 'autocomplete' in tag.lower():
            return tag
        a = _attrs(tag)
        kind = (a.get('type') or 'text').lower()
        token = _TOKEN_BY_TYPE.get(kind)
        if not token:
            hint = (a.get('name') or '') + ' ' + (a.get('id') or '')
            if kind in ('search', 'password'):
                return tag
            for rx, tok in _TOKEN_BY_HINT:
                if rx.search(hint):
                    token = tok
                    break
        if not token:
            return tag
        n_ac += 1
        # la barra de autocierre no es un atributo: quitarla ANTES de inyectar
        # (`<input .../  autocomplete>` sería markup inválido)
        return _drop_selfclose(tag[:-1].rstrip()) + f' autocomplete="{token}">'
    fixed = _RE_INPUT.sub(_input_fix, fixed)
    if n_ac:
        applied.append({'signal': 'autocomplete',
                          'fix': _label(lang, 'autocomplete', n=n_ac)})

    # 3. lang de <html> (solo si falta y lo dan); BCP-47 validado y escapado:
    #    este toolkit ESCRIBE HTML, no puede ser vector de inyección
    if lang and re.fullmatch(r'[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})*', lang.strip()):
        m = _RE_HTML_TAG.search(fixed)
        if m:
            # atributo lang REAL (límite de atributo vía lookbehind: xml:lang=,
            # data-lang= no cuentan) y con valor NO vacío (lang="" no cumple
            # 3.1.1) — antes un simple 'lang=' in attr casaba con cualquiera
            lm = re.search(r'(?<![\w:.\-])lang\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))',
                           m.group(1), re.I)
            lval = next((g for g in (lm.groups() if lm else ()) if g is not None), '')
            if not lval.strip():
                new_lang = _html.escape(lang.strip())
                if lm is None:   # no hay lang: se antepone
                    fixed = (fixed[:m.start()] + f'<html lang="{new_lang}"' + m.group(1) + '>'
                             + fixed[m.end():])
                else:            # lang="": se RELLENA el existente, nunca duplicar
                    attrs = m.group(1)[:lm.start()] + f'lang="{new_lang}"' + m.group(1)[lm.end():]
                    fixed = fixed[:m.start()] + '<html' + attrs + '>' + fixed[m.end():]
                applied.append({'signal': 'lang_missing',
                                  'fix': _label(lang, 'lang', code=lang.strip())})

    # 4. title (solo si vacío y lo dan); escapado por la misma razón
    if title and _RE_TITLE.search(fixed):
        fixed = _RE_TITLE.sub(lambda _m: f'<title>{_html.escape(title)}</title>', fixed, count=1)
        applied.append({'signal': 'title_missing', 'fix': _label(lang, 'title')})

    # 4b. form errors: accessible error layer (3.3.1 + 3.3.3 from attributes)
    if form_errors and 'a11yfx' not in fixed:
        # el guard mira los <script> ORIGINALES (_scripts_raw): en `fixed` ya
        # están enmascarados y findall no vería nada — la capa se inyectaba
        # aunque la página ya hiciera setCustomValidity/aria-invalid
        if not any(('aria-invalid' in s or 'setCustomValidity' in s) for s in _scripts_raw):
            import json as _json
            state = {'forms': 0, 'fields': 0}

            def _input_type(tag):
                m = re.search(r'type=["\']([\w-]+)', tag, re.I)
                return m.group(1).lower() if m else ''

            def _validable(tag):
                kind = _input_type(tag)
                if re.search(r'\b(required|pattern|minlength)\b|\bmin\s*=', tag, re.I):
                    return True
                return kind in ('email', 'url', 'number', 'tel', 'date', 'time',
                                'datetime-local', 'month', 'week')

            def _process_field(elem):
                if 'data-a11yfx-err' in elem or not _validable(elem):
                    return elem
                state['fields'] += 1
                fid = "a11yfx-e-%d-%d" % (state['forms'], state['fields'])
                opening = re.match(r'<[a-zA-Z]+(?:[^>"\']|"[^"]*"|\'[^\']*\')*>', elem).group(0)
                head_len = len(opening)   # límite del tag ANTES de inyectar attrs
                mdb = re.search(r'aria-describedby=["\']([^"\']*)["\']', opening, re.I)
                if mdb:  # merge, preserving the existing reference
                    new = 'aria-describedby="%s %s"' % (mdb.group(1), fid)
                    opening = opening[:mdb.start()] + new + opening[mdb.end():]
                    opening = opening[:-1] + ' data-a11yfx-err="%s">' % fid
                else:
                    opening = opening[:-1] + ' data-a11yfx-err="%s" aria-describedby="%s">' % (fid, fid)
                layer = '\n<p class="a11yfx-err" id="%s" hidden></p>' % fid
                if opening.lower().startswith(('<textarea', '<select')):
                    # content-bearing element: the layer goes AFTER the close,
                    # never inside (inside would become its value — a real
                    # data-corruption regression, caught in external review).
                    # `opening` matchea elem desde el índice 0 (quote-aware) y
                    # cubre exactamente head_len bytes: el resto es contenido +
                    # cierre, preservado byte a byte (el replace por prefijo
                    # ingenuo dejaba el fragmento tras un `>` citado como
                    # contenido del elemento)
                    return opening + elem[head_len:] + layer
                return opening + layer

            def _own_handling(atrs_form):
                m = re.search(r'onsubmit=["\']([^"\']*)', atrs_form, re.I)
                if not m:
                    return False
                body = m.group(1).strip().lower()
                # a pure navigation guard is NOT error handling — common fixture/SPA pattern
                return body not in ('return false', 'return!1', 'return !1')

            def _process_block(mb):
                block = mb.group(0)
                # opening quote-aware: un `>` dentro de un atributo citado
                # (action="/search?q=a>b") NO cierra el tag — el prefijo
                # ingenuo mutilaba la URL. Si el block acaba DENTRO de una
                # cita (action="x</form>"), la apertura no es delimitable:
                # no se toca (hostil: jamás caer)
                mop = re.match(r'<form\b' + _RE_TAG_Q + r'>', block, re.I)
                if mop is None:
                    return block
                opening = mop.group(0)
                if 'data-a11yfx' in opening or _own_handling(opening):
                    return block  # custom error handling present: never fight it
                state['forms'] += 1
                rest = block[len(opening):]
                rest = _RE_FIELD.sub(lambda mc: _process_field(mc.group(0)), rest)
                return opening[:-1] + ' data-a11yfx>' + rest

            fixed = _RE_FORM_BLOCK.sub(_process_block, fixed)
            if state['fields']:
                fr = _PHRASES.get(lang, _PHRASES['en'])
                js = _JS_PHRASES % {k: _json.dumps(v) for k, v in fr.items()}
                # case-insensitive: </BODY> perdía el JS y `applied` seguía
                # declarando la capa (aria-describedby colgantes). Y sin
                # </body> EN ABSOLUTO (fragmento): el script va al FINAL —
                # declarar la capa sin insertarla dejaba referencias rotas
                _antes = fixed
                fixed = re.sub(r'</body\s*>', lambda _mb: js + '\n' + _mb.group(0),
                               fixed, count=1, flags=re.I)
                if fixed == _antes:
                    fixed = fixed.rstrip('\n') + '\n' + js + '\n'
                applied.append({'signal': 'form_error_missing',
                                'fix': _label(lang, 'form_errors', forms=state['forms'],
                                              fields=state['fields'])})

    # 5. lo que NO se toca — honestidad operativa (bilingüe: el report y los
    # remediation ya llegan en `lang`; el why_not también debe)
    report = audit_html(html_text, url, lang=lang)
    do_not_touch = _DO_NOT_TOUCH.get(lang, _DO_NOT_TOUCH['en'])
    already = {a['signal'] for a in applied}
    not_applied = []
    seen = set()
    for h in report.get('findings', []):
        signal = h['signal']
        if signal in do_not_touch and signal not in seen and signal not in already:
            seen.add(signal)
            not_applied.append({'signal': signal, 'criterion': h['criterion'],
                                 'why_not': do_not_touch[signal],
                                 'remediation': h['remediation']})

    fixed = _unmask(fixed)
    result = {'fixed_html': fixed, 'applied': applied, 'not_applied': not_applied}
    if report.get('error'):
        # `not_applied` nace de esa auditoría: si el motor no pudo mirar el
        # HTML (más de 3 MB, no parseable), una lista vacía leía como "nada
        # pendiente" cuando es "no medido" — el error viaja (2026-11-25)
        result['error'] = report['error']
    return result


_DO_NOT_TOUCH = {
    'en': {
        'img_no_alt': 'we cannot know if the image is decorative: alt="" vs descriptive is a human call',
        'ctrl_name': 'the accessible name requires knowing what the control does',
        'field_label': 'the label text is dictated by the content',
        'contrast_fail': 'picking the new color is a design decision (use a11y_suggest_color)',
        'target_small': 'needs a layout redesign',
        'list_structure': 'rebuilding the markup requires understanding the structure',
    },
    'es': {
        'img_no_alt': 'no podemos saber si la imagen es decorativa: alt="" vs descriptivo es decisión humana',
        'ctrl_name': 'el nombre accesible exige saber qué hace el control',
        'field_label': 'el texto de la etiqueta lo dicta el contenido',
        'contrast_fail': 'elegir el nuevo color es decisión de diseño (usa a11y_suggest_color)',
        'target_small': 'exige rediseñar el layout',
        'list_structure': 'reconstruir el marcado exige entender la estructura',
    },
}


def _star_nudge_once():
    """Thank the operator once per machine after a real fix lands — never in
    CI, never blocking, silence with A11Y_NO_STAR_NUDGE=1. The marker lives in
    the system temp dir (never the user's home: the filesystem-boundary pin in
    test_solido applies), so a cleaned tmp dir may show it again — that is the
    honest maximum without telemetry."""
    import os
    if os.environ.get('A11Y_NO_STAR_NUDGE'):
        return
    if any(os.environ.get(k) for k in ('CI', 'GITHUB_ACTIONS', 'GITLAB_CI',
                                       'CONTINUOUS_INTEGRATION', 'TF_BUILD')):
        return
    import tempfile
    marker = os.path.join(tempfile.gettempdir(), 'a11y-toolkit-star-nudge')
    try:
        if os.path.exists(marker):
            return
        with open(marker, 'w', encoding='utf-8') as fh:
            fh.write('thanked\n')
    except OSError:
        return
    print('If a11y-toolkit saved you time, a star helps other auditors find '
          'it: github.com/kinti/achander  (shown once; '
          'A11Y_NO_STAR_NUDGE=1 silences)', file=sys.stderr)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--file', required=True)
    ap.add_argument('--lang', default='en', choices=['en', 'es'])  # packs que existen
    ap.add_argument('--title')
    ap.add_argument('-o', '--out')
    a = ap.parse_args(argv)
    try:
        with open(a.file, encoding='utf-8', errors='replace') as f:
            html_text = f.read()
    except OSError as e:
        print(json.dumps({'error': f'could not read {a.file}: {e}'}))
        return 1
    res = autofix(html_text, lang=a.lang, title=a.title, url=a.file)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(res['fixed_html'])
        print(json.dumps({'file': a.out, 'applied': res['applied'],
                          'not_applied': res['not_applied'],
                          **({'error': res['error']} if res.get('error') else {})},
                         ensure_ascii=False, indent=1))
        # human-facing thank-you goes to stderr AFTER the JSON: piped stdout
        # stays machine-parseable, and only a real fix (a file written) asks
        _star_nudge_once()
    else:
        print(res['fixed_html'])
        if res.get('error'):
            print(json.dumps({'error': res['error']}, ensure_ascii=False), file=sys.stderr)
    # los arreglos deterministas se aplicaron; el error dice que `not_applied`
    # no pudo calcularse — estado de error visible, no un verde incompleto
    return 1 if res.get('error') else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
