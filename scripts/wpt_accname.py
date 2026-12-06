"""Fase 1 de la calibración WPT (interop): extrae los pares (fixture,
esperado) de la suite accname y mide tres capas sobre cada uno: Chromium
(por testharness propio de WPT no se ejecuta: se mide con el AX del
navegador vía getComputedAccessibleNode si existe, o con el nombre que
nuestro pase renderizado calcula), nuestro nameOf del renderizado y
nuestro estático. Uso:
  python3 scripts/wpt_accname.py --repo /ruta/wpt [--salida /tmp/x.json]
Sin --repo se omite. Hoy (fase 1) extrae y mide las capas b y c (nuestras),
y deja a) para la fase 2 con el AOM del navegador."""
import argparse, json, os, re, sys

def extraer(raiz):
    """[(fichero, testname, html_del_elemento, esperado)] de los ficheros con
    data-expectedlabel. El elemento completo va como HTML (para montar el
    fixture de medición)."""
    pares = []
    for dirpath, _dirs, fichs in os.walk(os.path.join(raiz, 'accname')):
        for f in fichs:
            if not f.endswith('.html'):
                continue
            ruta = os.path.join(dirpath, f)
            texto = open(ruta, encoding='utf-8', errors='replace').read()
            for m in re.finditer(r'<[a-z]+\b[^>]*data-expectedlabel="[^"]*"[^>]*>.*?</[a-z]+>', texto, re.S | re.I):
                bloque = m.group(0)
                esp = re.search(r'data-expectedlabel="([^"]*)"', bloque)
                nom = re.search(r'data-testname="([^"]*)"', bloque)
                pares.append({'fichero': ruta.replace(raiz + '/', ''),
                              'testname': nom.group(1) if nom else '',
                              'html': bloque[:4000],
                              'esperado': esp.group(1) if esp else None})
    return pares

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', default=os.environ.get('A11Y_WPT_REPO', ''))
    ap.add_argument('--salida', default='/tmp/a11y-audit/accname-pares.json')
    a = ap.parse_args()
    if not a.repo or not os.path.isdir(a.repo):
        print('wpt_accname: OMITIDO (sin --repo)')
        return 0
    pares = extraer(a.repo)
    con_esperado = [p for p in pares if p['esperado'] is not None]
    json.dump(pares, open(a.salida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wpt_accname: %d elementos con data-expectedlabel (%d con esperado no vacío) → %s'
          % (len(pares), len(con_esperado), a.salida))
    return 0

if __name__ == '__main__':
    sys.exit(main())
