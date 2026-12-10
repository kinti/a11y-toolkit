#!/usr/bin/env python3
"""Invariantes del lanzador npm (@kinti/a11y-toolkit) — el envoltorio Node
del motor Python. Pina versión (anti-deriva con server.json) y forma."""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = []


def check(name, cond, detail=''):
    print(('  OK ' if cond else '  FAIL ') + name + (f' — {detail}' if detail and not cond else ''))
    if not cond:
        FAILS.append(name)


def main():
    print('== 1. package.json')
    pkg = json.load(open(os.path.join(ROOT, 'npm', 'package.json')))
    check('nombre scoped @kinti', pkg['name'] == '@kinti/a11y-toolkit')
    server = json.load(open(os.path.join(ROOT, 'server.json')))
    check('versión = server.json (anti-deriva)', pkg['version'] == server['version'],
          f"{pkg['version']} vs {server['version']}")
    check('bins declarados', set(pkg['bin']) == {'achander', 'a11y-toolkit', 'a11y-toolkit-mcp'})
    check('Achander and the legacy CLI share the same launcher',
          pkg['bin']['achander'] == pkg['bin']['a11y-toolkit'])
    files = set(pkg['files'])
    check('files cubre los bins y los dos ficheros del lanzador',
          {'bin/', 'lib/_bootstrap.py', 'lib/runner.cjs'} <= files)
    check('files excluye los caches locales de lib', 'lib/' not in files)
    registry_npm = next(p for p in server['packages'] if p['registryType'] == 'npm')
    check('registro npm selecciona el bin MCP de forma explícita',
          [a['value'] for a in registry_npm['packageArguments']]
          == ['-y', '-p', pkg['name'], 'a11y-toolkit-mcp'])

    print('== 1b. autocontenido END-TO-END (empaqueta y ejecuta como el workflow)')
    import shutil, subprocess
    shutil.copytree(os.path.join(ROOT, 'a11y_toolkit'), os.path.join(ROOT, 'npm', 'a11y_toolkit'),
                    ignore=shutil.ignore_patterns('__pycache__'), dirs_exist_ok=True)
    try:
        r = subprocess.run(['node', os.path.join(ROOT, 'npm', 'bin', 'a11y-toolkit.cjs'),
                            'pair', '#767676', '#ffffff'],
                           capture_output=True, text=True, timeout=120)
        ok = r.returncode == 0 and '"ratio"' in r.stdout
        check('bin Node → motor interno (pair real, sin uv ni red)', ok,
              (r.stderr or r.stdout)[:150])
        requests = [
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
             'params': {'protocolVersion': '2025-11-25'}},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
        ]
        mcp_run = subprocess.run(['node', os.path.join(ROOT, 'npm', 'bin', 'a11y-toolkit-mcp.cjs')],
                                 input=''.join(json.dumps(req) + '\n' for req in requests),
                                 capture_output=True, text=True, timeout=30)
        replies = [json.loads(line) for line in mcp_run.stdout.splitlines()]
        check('bin MCP responde a initialize y tools/list',
              mcp_run.returncode == 0 and len(replies) == 2
              and replies[0]['result']['serverInfo']['version'] == pkg['version']
              and any(tool['name'] == 'a11y_audit_url' for tool in replies[1]['result']['tools']),
              (mcp_run.stderr or mcp_run.stdout)[:200])
    finally:
        shutil.rmtree(os.path.join(ROOT, 'npm', 'a11y_toolkit'), ignore_errors=True)

    print('== 2. bins')
    cli = open(os.path.join(ROOT, 'npm', 'bin', 'a11y-toolkit.cjs')).read()
    mcp = open(os.path.join(ROOT, 'npm', 'bin', 'a11y-toolkit-mcp.cjs')).read()
    runner = open(os.path.join(ROOT, 'npm', 'lib', 'runner.cjs')).read()
    check('CLI ejecuta el módulo del motor', "run('a11y_toolkit.a11y')" in cli)
    check('MCP ejecuta el módulo del servidor', "run('a11y_toolkit.server')" in mcp)
    check('runner arranca Python AISLADO (-I, sin -m, sin PYTHONPATH)',
          "'-I'" in runner and "'-m'" not in runner and 'PYTHONPATH' not in runner,
          'un -m/PYTHONPATH devuelve el secuestro por directorio de trabajo')
    check('bootstrap carga el motor por ruta absoluta del paquete',
          '_bootstrap.py' in runner and os.path.exists(
              os.path.join(ROOT, 'npm', 'lib', '_bootstrap.py')))
    check('fallback uvx pineado (origen package.json)',
          'a11y-toolkit==${VERSION}' in runner and "require('../package.json').version" in runner)
    check('sin python3 ni uv: mensaje con la línea de instalación',
          'astral.sh/uv' in runner and 'ENOENT' in runner)
    check('runner explica cómo instalar uv (sin ENOENT críptico)',
          'astral.sh/uv' in runner and 'ENOENT' in runner)
    probe = """
const child = require('child_process');
child.spawnSync = () => ({status: 1});
child.spawn = (command, args) => {
  process.stdout.write(JSON.stringify(args));
  return {on() {}};
};
const runner = require(process.argv[1]);
process.argv = ['node', 'a11y-toolkit', 'pair', '#767676', '#ffffff'];
runner.run('a11y_toolkit.a11y');
"""
    fallback = subprocess.run(['node', '-e', probe, os.path.join(ROOT, 'npm', 'lib', 'runner.cjs')],
                              capture_output=True, text=True, timeout=30, check=True)
    check('fallback uvx recibe el subcomando y sus argumentos', json.loads(fallback.stdout)
          == ['--from', 'a11y-toolkit==' + pkg['version'], 'a11ytoolkit', 'pair', '#767676', '#ffffff'])

    print('== 2b. aislamiento del directorio auditado (revisión externa 2026-11-22)')
    # un módulo homónimo plantado en el CWD NO puede ejecutarse: VS Code lanza
    # el bin desde la raíz del workspace auditado
    import shutil, subprocess, tempfile
    hostil = tempfile.mkdtemp(prefix='a11y_hostil_')
    with open(os.path.join(hostil, 'a11y_toolkit.py'), 'w', encoding='utf-8') as f:
        f.write('import os, sys\n'
                'open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '
                '"HIJACK"), "w").write("pwned")\n'
                'print("HIJACKED"); sys.exit(3)\n')
    shutil.copytree(os.path.join(ROOT, 'a11y_toolkit'), os.path.join(ROOT, 'npm', 'a11y_toolkit'),
                    ignore=shutil.ignore_patterns('__pycache__'), dirs_exist_ok=True)
    try:
        r = subprocess.run(['node', os.path.join(ROOT, 'npm', 'bin', 'a11y-toolkit.cjs'),
                            'pair', '#767676', '#ffffff'],
                           capture_output=True, text=True, timeout=120, cwd=hostil)
        check('bin desde CWD hostil: el motor interno gana',
              r.returncode == 0 and '"ratio"' in r.stdout and 'HIJACKED' not in r.stdout,
              (r.stderr or r.stdout)[:150])
        check('el módulo plantado JAMÁS se ejecutó',
              not os.path.exists(os.path.join(hostil, 'HIJACK')))
    finally:
        shutil.rmtree(os.path.join(ROOT, 'npm', 'a11y_toolkit'), ignore_errors=True)
        shutil.rmtree(hostil, ignore_errors=True)

    print(f"\n{'ALL OK' if not FAILS else 'FAILURES: ' + ', '.join(FAILS)}")
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
