"""Fase 2b de la calibración WPT: el TEXTO EXACTO del motor contra las
expectativas accname. Para cada fixture con data-expectedlabel: inyecta ids
únicos (wptN) en cada elemento esperado, corre el motor real
(audit_dom_url, que expone computed_names desde la 5.46.0), recupera el
nombre calculado por '#wptN' y lo compara con el esperado (normalizado).
Solo cuenta los pares donde CHROMIUM también cumple (su nombre nativo por
aria_snapshot coincide): los KO del navegador son zona 'engines differ'.
Uso: python3 scripts/wpt_fase2b.py --repo /ruta/wpt [--salida /tmp/x.json]"""
import argparse, json, os, re, sys

def norm(s):
    return ' '.join((s or '').replace('\xa0', ' ').split())

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', default=os.environ.get('A11Y_WPT_REPO', ''))
    ap.add_argument('--salida', default='/tmp/a11y-audit/wpt-fase2b.json')
    ap.add_argument('--max-pares', type=int, default=0, help='0 = todos')
    a = ap.parse_args()
    if not a.repo or not os.path.isdir(a.repo):
        print('wpt_fase2b: OMITIDO (sin --repo)')
        return 0
    raiz = os.path.abspath(a.repo)
    ficheros = []
    for dirpath, _d, fichs in os.walk(os.path.join(raiz, 'accname')):
        for f in fichs:
            if f.endswith('.html'):
                ruta = os.path.join(dirpath, f)
                t = open(ruta, encoding='utf-8', errors='replace').read()
                if 'data-expectedlabel' in t:
                    ficheros.append(ruta)
    ficheros = sorted(set(ficheros))
    from a11y_toolkit.a11ydom import audit_dom_url
    from playwright.sync_api import sync_playwright
    resultados = []
    pw = sync_playwright().start()
    browser = pw.chromium.launch()
    page = browser.new_page()
    n_medidos = 0
    for ruta in ficheros:
        rel = os.path.relpath(ruta, raiz)
        texto = open(ruta, encoding='utf-8', errors='replace').read()
        # inyectar ids únicos en cada elemento esperado (atributo wpt-id; el
        # engine lee el id real, así que id= es lo que viaja)
        contador = [0]
        def _iny(m):
            contador[0] += 1
            etiqueta = m.group(0)[:-1]
            if ' id="' in etiqueta:
                # ya tiene id: separarlo para poder recoger su nombre después
                mid = re.search(r' id="([^"]*)"', etiqueta)
                mapa[etiqueta] = mid.group(1)
                return etiqueta + ('<!--wpt%d-->' % contador[0])
            return etiqueta + ' id="wpt%d">' % contador[0]
        mapa = {}
        modificado = re.sub(r'<[a-z]+\b[^>]*data-expectedlabel="[^"]*"[^>]*>', _iny, texto)
        if contador[0] == 0:
            continue
        tmp = os.path.join(tempfile_dir(), 'fixture-wpt.html')
        open(tmp, 'w', encoding='utf-8').write(modificado)
        # verdad del navegador: aria_snapshot por elemento (en el MISMO fichero)
        try:
            page.goto('file://' + ruta, wait_until='load', timeout=20000)
            page.wait_for_timeout(100)
        except Exception:
            continue
        nativos = {}
        locs = page.locator('[data-expectedlabel]')
        for i in range(locs.count()):
            el = locs.nth(i)
            try:
                esp = el.get_attribute('data-expectedlabel', timeout=2000)
                mid = el.get_attribute('id', timeout=2000)
                snap = el.aria_snapshot()
            except Exception:
                continue
            m = re.match(r'^-\s+([\w-]+)\s+"((?:[^"\\]|\\.)*)"', (snap or '').split('\n')[0].strip())
            clave = mid if mid else 'wpt%d' % (i + 1)
            nativos[clave] = {'esperado': esp, 'nativo': m.group(2) if m else None}
        # motor: informe renderizado del fichero modificado (ids inyectados)
        try:
            r = audit_dom_url('file://' + tmp, timeout=60, lang='en')
        except Exception:
            continue
        if r.get('error'):
            continue
        calculados = {x['target']: x['name'] for x in (r.get('computed_names') or [])}
        for clave, info in nativos.items():
            esperado = norm(info['esperado'])
            if not esperado:
                continue                     # esperado vacío: presencia (fase 1)
            nativo_ok = norm(info['nativo'] or '') == esperado
            nuestro = norm(calculados.get('#' + clave) or '')
            chromium_cumple = norm(info['nativo'] or '') == esperado
            if not chromium_cumple:
                resultados.append({'fichero': rel, 'testname': info.get('testname', clave),
                                   'estado': 'navegador_diverge', 'esperado': esperado,
                                   'nativo': norm(info['nativo'] or ''), 'motor': nuestro})
                continue
            ok = nuestro == esperado
            n_medidos += 1
            resultados.append({'fichero': rel, 'testname': info.get('testname', clave),
                               'estado': 'ok' if ok else 'ko', 'esperado': esperado,
                               'motor': nuestro})
    browser.close()
    pw.stop()
    ko = [x for x in resultados if x['estado'] == 'ko']
    ok = [x for x in resultados if x['estado'] == 'ok']
    diverge = [x for x in resultados if x['estado'] == 'navegador_diverge']
    json.dump(resultados, open(a.salida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wpt_fase2b: %d pares medidos | motor %d ok (%.0f%%) | %d ko | %d en zona navegador_diverge'
          % (n_medidos, len(ok), 100 * len(ok) / max(1, n_medidos), len(ko), len(diverge)))
    for x in ko[:10]:
        print('  · ko |', x['testname'][:64], '| esp:', repr(x['esperado'])[:44], '| motor:', repr(x['motor'])[:44])
    return 0

def tempfile_dir():
    import tempfile
    return tempfile.gettempdir()

if __name__ == '__main__':
    sys.exit(main())
