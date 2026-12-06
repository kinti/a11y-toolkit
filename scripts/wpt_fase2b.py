"""Fase 2b de la calibración WPT: el TEXTO EXACTO del motor contra las
expectativas accname (data-expectedlabel), elemento a elemento, sobre los
fixtures REALES de WPT (el shadow y el aria-owns viven en scripts inline de
cada página). En dos pasadas SEPARADAS para no anidar el motor dentro de la
sesión de Playwright externa (el motor lanza su propio Chromium):
  Pasada 1 (motor): por cada fixture se inyectan ids únicos (wptN) y corre
    audit_dom_url, que expone computed_names desde la 5.46.0.
  Pasada 2 (navegador): la verdad del navegador sale de aria_snapshot por
    elemento. Solo cuentan los pares donde CHROMIUM también cumple (su nombre
    nativo coincide con el esperado); los KO del navegador son zona
    'engines differ'. El motor solo calcula nombres de controles
    (a/button/summary + role button|link): los elementos con otros roles
    quedan fuera de su cobertura y se cuentan como 'fuera de cobertura'.
Uso: python3 scripts/wpt_fase2b.py --repo /ruta/wpt [--salida /tmp/x.json]
[--max N]"""
import argparse, json, os, re, sys, tempfile

os.environ.setdefault('A11Y_BROWSER_POOL', '0')   # el pool deja loop asyncio en el hilo y rompe la sesión externa

def norm(s):
    return ' '.join((s or '').replace('\xa0', ' ').split())

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', default=os.environ.get('A11Y_WPT_REPO', ''))
    ap.add_argument('--salida', default='/tmp/a11y-audit/wpt-fase2b.json')
    ap.add_argument('--max', type=int, default=0, help='0 = todos los pares')
    a = ap.parse_args()
    if not a.repo or not os.path.isdir(a.repo):
        print('wpt_fase2b: OMITIDO (sin --repo)')
        return 0
    from a11y_toolkit.a11ydom import audit_dom_url
    raiz = os.path.abspath(a.repo)
    ficheros = []
    for dirpath, _d, fichs in os.walk(os.path.join(raiz, 'accname')):
        for f in fichs:
            if f.endswith('.html'):
                t = open(os.path.join(dirpath, f), encoding='utf-8', errors='replace').read()
                if 'data-expectedlabel' in t:
                    ficheros.append(os.path.join(dirpath, f))
    ficheros = sorted(set(ficheros))
    print('ficheros accname con expectativas: %d' % len(ficheros), flush=True)
    tmp = os.path.join(tempfile.gettempdir(), 'fixture-wpt.html')
    calculados = {}
    esperados = {}
    # ── pasada 1: el motor, fixture a fixture ──
    for ruta in ficheros:
        rel = os.path.relpath(ruta, raiz)
        texto = open(ruta, encoding='utf-8', errors='replace').read()
        contador = [0]
        def _iny(m):
            contador[0] += 1
            return m.group(0)[:-1] + ' id="wpt%d">' % contador[0]
        mod = re.sub(r'<[a-z]+\b[^>]*data-expectedlabel="[^"]*"[^>]*>', _iny, texto)
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(mod)
        try:
            r = audit_dom_url('file://' + tmp, timeout=60, lang='en')
        except Exception as e:
            print('  motor falló: %s (%s)' % (rel.split('/')[-1], str(e)[:60]), flush=True)
            continue
        if r.get('error'):
            print('  motor error: %s' % rel.split('/')[-1], flush=True)
            continue
        for x in r.get('computed_names') or []:
            esperados.setdefault(x['target'], None) if False else None
            calculados[x['target']] = x['name']
        print('  motor ✓ %s (%d nombres)' % (rel.split('/')[-1], len(r.get('computed_names') or [])), flush=True)
    # expectativas: pares (id, esperado) por fichero, desde los ficheros MODIFICADOS (tmp)
    import collections
    exp_por_id = {}
    for ruta in ficheros:
        rel = os.path.relpath(ruta, raiz)
        t = open(tmp, encoding='utf-8', errors='replace').read() if False else None
    # leer del último tmp es wrong: leer las expectativas desde los ficheros ORIGINALES con el mismo orden de inyección
    # (la inyección es determinista: wpt1, wpt2… en orden de aparición)
    import collections
    for ruta in ficheros:
        rel = os.path.relpath(ruta, raiz)
        texto = open(ruta, encoding='utf-8', errors='replace').read()
        contador = [0]
        def _iny2(m):
            contador[0] += 1
            return m.group(0)[:-1] + ' id="wpt%d">' % contador[0]
        mod = re.sub(r'<[a-z]+\b[^>]*data-expectedlabel="[^"]*"[^>]*>', _iny2, texto)
        for m in re.finditer(r'<[a-z]+\b[^>]*?id="wpt(\d+)"[^>]*data-testname="([^"]*)"[^>]*data-expectedlabel="([^"]*)"[^>]*>|<([a-z]+)\b[^>]*data-testname="([^"]*)"[^>]*data-expectedlabel="([^"]*)"[^>]*id="wpt(\d+)"[^>]*>|<([a-z]+)\b[^>]*id="wpt(\d+)"[^>]*data-expectedlabel="([^"]*)"[^>]*>', mod):
            gid = m.group(1) or m.group(7) or m.group(9)
            test = m.group(2) or m.group(5) or ''
            esp = m.group(3) or m.group(6) or m.group(10)
            exp_por_id[(rel, 'wpt' + gid)] = {'testname': test, 'esperado': esp}
    # ── pasada 2: la verdad del navegador ──
    from playwright.sync_api import sync_playwright
    nativos = {}
    pw = sync_playwright().start()
    browser = pw.chromium.launch()
    page = browser.new_page()
    resultados = []
    for ruta in ficheros:
        rel = os.path.relpath(ruta, raiz)
        try:
            page.goto('file://' + tmp, wait_until='load', timeout=20000)
        except Exception:
            continue
        break
    # la verdad del navegador va fixture a fixture (cada tmp se regenera)
    for ruta in ficheros:
        rel = os.path.relpath(ruta, raiz)
        texto = open(ruta, encoding='utf-8', errors='replace').read()
        contador = [0]
        def _iny3(m):
            contador[0] += 1
            return m.group(0)[:-1] + ' id="wpt%d">' % contador[0]
        mod = re.sub(r'<[a-z]+\b[^>]*data-expectedlabel="[^"]*"[^>]*>', _iny3, texto)
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(mod)
        try:
            page.goto('file://' + tmp, wait_until='load', timeout=20000)
            page.wait_for_timeout(100)
        except Exception:
            print('  navegador falló: %s' % rel.split('/')[-1], flush=True)
            continue
        locs = page.locator('[data-expectedlabel]')
        for i in range(locs.count()):
            el = locs.nth(i)
            try:
                esp = el.get_attribute('data-expectedlabel', timeout=2000)
                mid = el.get_attribute('id', timeout=2000)
                snap = el.aria_snapshot()
            except Exception:
                continue
            if not mid or not mid.startswith('wpt'):
                continue
            exp_por_id[(rel, mid)] = {'testname': el.get_attribute('data-testname', timeout=2000) or '',
                                      'esperado': esp}
            m = re.match(r'^-\s+([\w-]+)\s+"((?:[^"\\]|\\.)*)"', (snap or '').split('\n')[0].strip())
            nativos[(rel, mid)] = {'nativo': m.group(2) if m else None, 'path': '#' + mid}
        page.goto('about:blank')
    browser.close()
    pw.stop()
    # ── clasificación ──
    resultados = []
    for (rel, mid), exp_info in sorted(exp_por_id.items()):
        esperado = norm(exp_info['esperado'])
        if not esperado:
            continue
        nativo = nativos.get((rel, mid), {}).get('nativo', '')
        nuestro = norm(calculados.get('#' + mid) or '')
        chromium_cumple = nativo == esperado
        fuera = nuestro == ''
        if not chromium_cumple:
            estado = 'navegador_diverge'
        elif fuera:
            estado = 'fuera_de_cobertura'
        elif nuestro == esperado:
            estado = 'ok'
        else:
            estado = 'ko'
        resultados.append({'fichero': rel, 'mid': mid, 'testname': exp_info['testname'],
                           'esperado': esperado, 'nativo': nativo, 'motor': nuestro,
                           'estado': estado})
    conteo = collections.Counter(x['estado'] for x in resultados)
    decidibles = conteo.get('ok', 0) + conteo.get('ko', 0)
    json.dump(resultados, open(a.salida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wpt_fase2b: %d pares decidibles (Chromium cumple) | motor ok %d (%.0f%%) | ko %d | navegador_diverge %d | fuera_de_cobertura %d'
          % (decidibles, conteo.get('ok', 0), 100 * conteo.get('ok', 0) / max(1, decidibles),
             conteo.get('ko', 0), conteo.get('navegador_diverge', 0), conteo.get('fuera_de_cobertura', 0)))
    for x in resultados:
        if x['estado'] == 'ko':
            print('  ko |', x['fichero'].split('/')[-1][:36], '|', x['testname'][:44],
                  '| esp:', repr(x['esperado'])[:40], '| motor:', repr(x['motor'])[:40])
    print('→ %s' % a.salida)
    return 0

if __name__ == '__main__':
    sys.exit(main())
