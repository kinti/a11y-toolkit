"""Fase 2 de la calibración WPT (interop): igualdad de TEXTO del nombre
(data-expectedlabel) y de ROL (data-expectedrole), elemento a elemento, sobre
los fixtures REALES de WPT cargados en Chromium. La verdad del navegador sale
del aria_snapshot() de Playwright (rol y nombre que Chromium calcula para ese
elemento), comparada con la expectativa de la especificación escrita en el
propio fixture. Sin --repo se omite.

Salida: JSON con, por fichero, los pares en desacuerdo (con testname) y el
resumen de acuerdo. Uso:
  python3 scripts/wpt_fase2.py --repo /ruta/wpt [--salida /tmp/fase2.json]"""
import argparse, json, os, re, sys

def norm(s):
    return ' '.join((s or '').replace('\xa0', ' ').split())

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', default=os.environ.get('A11Y_WPT_REPO', ''))
    ap.add_argument('--salida', default='/tmp/a11y-audit/wpt-fase2.json')
    a = ap.parse_args()
    if not a.repo or not os.path.isdir(a.repo):
        print('wpt_fase2: OMITIDO (sin --repo)')
        return 0
    from playwright.sync_api import sync_playwright
    raiz = os.path.abspath(a.repo)
    ficheros = []
    for dirpath, _d, fichs in os.walk(raiz):
        if any(x in dirpath for x in ('/manual', '/crashtests', '/resources')):
            continue
        for f in fichs:
            if f.endswith('.html'):
                ruta = os.path.join(dirpath, f)
                try:
                    t = open(ruta, encoding='utf-8', errors='replace').read()
                except OSError:
                    continue
                if 'data-expectedlabel' in t or 'data-expectedrole' in t:
                    ficheros.append(ruta)
    ficheros = sorted(set(ficheros))
    print('ficheros con expectativas: %d' % len(ficheros), flush=True)
    resumen = {'nombre': {'ok': 0, 'ko': 0}, 'rol': {'ok': 0, 'ko': 0}}
    desacuerdos = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for ruta in ficheros:
            rel = os.path.relpath(ruta, raiz)
            try:
                page.goto('file://' + ruta, wait_until="load", timeout=20000)
                page.wait_for_timeout(100)
            except Exception:
                print('  carga fallida: %s' % rel, flush=True)
                continue
            locs = page.locator('[data-expectedlabel], [data-expectedrole]')
            n = locs.count()
            for i in range(n):
                el = locs.nth(i)
                try:
                    exp_label = el.get_attribute('data-expectedlabel', timeout=2000)
                    exp_role = el.get_attribute('data-expectedrole', timeout=2000)
                    testname = el.get_attribute('data-testname', timeout=2000) or ''
                    snap = el.aria_snapshot()
                except Exception:
                    continue
                primera = (snap or '').split('\n')[0].strip()
                # formato real: - rol "nombre": texto | - rol "nombre" | - rol: texto
                m = re.match(r'^-\s+([\w-]+)\s+"((?:[^"\\]|\\.)*)"\s*(?::\s*(.*))?$', primera)
                if m:
                    rol_real = m.group(1)
                    nombre_real = m.group(2)
                else:
                    m2 = re.match(r'^-\s+([\w-]+)(?::\s*(.*))?$', primera)
                    if not m2:
                        continue
                    rol_real = m2.group(1)
                    nombre_real = m2.group(2)
                if nombre_real is not None:
                    nombre_real = norm(nombre_real.strip().strip('"').encode().decode('unicode_escape'))
                if nombre_real is not None:
                    nombre_real = norm(nombre_real.encode().decode('unicode_escape'))
                if exp_label is not None:
                    if exp_label == 'SPEC_AMBIGUOUS_LOG_VALUE':
                        resumen['nombre'].setdefault('ambiguo_por_diseño', 0)
                        resumen['nombre']['ambiguo_por_diseño'] += 1
                        continue
                    ok = nombre_real is not None and norm(nombre_real) == norm(exp_label)
                    resumen['nombre']['ok' if ok else 'ko'] += 1
                    if not ok:
                        desacuerdos.append({'tipo': 'label', 'fichero': rel, 'testname': testname,
                                            'esperado': exp_label, 'real': nombre_real,
                                            'rol_real': rol_real})
                if exp_role is not None:
                    ok = rol_real is not None and norm(rol_real) == norm(exp_role)
                    resumen['rol']['ok' if ok else 'ko'] += 1
                    if not ok:
                        desacuerdos.append({'tipo': 'role', 'fichero': rel, 'testname': testname,
                                            'esperado': exp_role, 'real': rol_real})
            print('  %s ✓ (%d elementos)' % (rel, n), flush=True)
        browser.close()
    json.dump({'resumen': resumen, 'desacuerdos': desacuerdos},
              open(a.salida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('NOMBRE: %d ok, %d en desacuerdo | ROL: %d ok, %d en desacuerdo' % (
        resumen['nombre']['ok'], resumen['nombre']['ko'],
        resumen['rol']['ok'], resumen['rol']['ko']))
    print('→ %s' % a.salida)
    return 0

if __name__ == '__main__':
    sys.exit(main())
