#!/usr/bin/env python3
"""`a11ytoolkit init` — installs the agent hook in the current project.

Writes (or updates, idempotently) an AGENTS.md block that tells coding agents
the one rule that matters: after any UI change, re-audit accessibility before
calling the work done — with the exact commands to do it. Also prints the MCP
config block and the optional skill install step.

Offline by design: no network, no filesystem assumptions beyond AGENTS.md.
"""

import argparse
import json
import os
import sys

MARKER_BEGIN = '<!-- BEGIN a11y-toolkit agent hook -->'
MARKER_END = '<!-- END a11y-toolkit agent hook -->'

GATE_MATCHER = 'Write|Edit|MultiEdit'
GATE_CMD = 'a11ytoolkit guard-hook'

BLOCK = f'''{MARKER_BEGIN}

## Accessibility guardrails — a11y-toolkit

After any UI change (HTML, CSS, templates, components, copy that becomes
visible text), run an accessibility audit BEFORE considering the work done.
The audit is part of the change, not an afterthought.

The write-time gate (installed by this command when the a11y-toolkit CLI is
on PATH): saves of user-facing files are audited against git HEAD — NEW
high/medium findings refuse the save with the fix right there. Disable with
the A11Y_GATE=off environment variable; the gate says so in every refusal.

Quick loop (no install needed — uvx runs it from PyPI):

```bash
uvx --from a11y-toolkit a11ytoolkit audit --file path/to/page.html   # static, 0-100 score
uvx --from a11y-toolkit a11ytoolkit audit --url https://localhost:3000
```

Acting on findings:

1. `high` and `medium` findings block the change: apply the remediation each
   finding carries, then re-audit until clear (or document why it stays).
2. Judgment findings (alt text wording, which color to pick) are HUMAN calls:
   propose an option, never invent final copy. The tool marks them as
   `not_applied` with the reason — that is by design.
3. Ask `uvx --from a11y-toolkit a11ytoolkit criterion --signal <id>` when a
   finding's signal needs explaining (it returns the criterion, the official
   W3C Understanding link and the published ACT rule, if any).

If the a11y-toolkit MCP server is connected, prefer the `a11y_*` tools — same
engine, richer output. Before deploys, snapshot + diff catches regressions:

```bash
uvx --from a11y-toolkit a11ytoolkit snapshot https://staging --out before.json
# ...deploy...
uvx --from a11y-toolkit a11ytoolkit diff before.json <(uvx --from a11y-toolkit a11ytoolkit snapshot https://staging)
```

{MARKER_END}
'''

MCP_CONFIG = {
    'mcpServers': {
        'a11y-toolkit': {
            'command': 'uvx',
            'args': ['--from', 'a11y-toolkit', 'a11y-toolkit-mcp'],
        }
    }
}


# BEGIN sin su END (fichero truncado a mano): mensaje claro, nunca un
# ValueError — el fragmento huérfano se respeta y se añade bloque nuevo
_MERGE_MSGS = {
    'es': 'Marcador a11y-toolkit incompleto en AGENTS.md (BEGIN sin END): se '
          'dejó el fragmento tal cual y se añadió un bloque nuevo y completo.',
    'en': 'Incomplete a11y-toolkit marker in AGENTS.md (BEGIN without END): '
          'the fragment was left as-is and a fresh complete block was appended.',
}


def merge_block(content):
    """Merge the hook block into existing AGENTS.md content (idempotent).

    A BEGIN marker without its END (hand-truncated file) is left untouched
    and a fresh complete block is appended — never a crash."""
    if MARKER_BEGIN in content and MARKER_END in content:
        # anchor the COMPLETE pair: the BEGIN closest before the first END —
        # an orphan BEGIN above it must not clobber the live block
        end = content.index(MARKER_END) + len(MARKER_END)
        start = content.rindex(MARKER_BEGIN, 0, end - len(MARKER_END))
        return content[:start] + BLOCK.strip('\n') + content[end:]
    if MARKER_BEGIN in content or MARKER_END in content:
        # malformed marker pair: keep hands off the fragment, append fresh
        return (content.rstrip('\n') + '\n\n') + BLOCK.strip('\n') + '\n'
    return (content.rstrip('\n') + '\n\n' if content.strip() else '') + BLOCK.strip('\n') + '\n'


def install_gate(path='.'):
    """Install the write-time gate hook in .claude/settings.json (idempotent:
    an existing a11ytoolkit guard-hook entry is left alone, as is every hook
    the user added). Returns {'gate': 'installed'|'already', 'file': path}.

    Un fichero existente ILEGIBLE (o sin forma de objeto) jamás se toca: la
    revisión externa (2026-11-22) cazó que un error de lectura partía de {}
    y REEMPLAZABA el fichero — permisos de Claude incluidos. Ahora error
    limpio con el original intacto. La escritura válida es atómica
    (tmp + rename): un corte a mitad no deja un settings.json medio."""
    sdir = os.path.join(path, '.claude')
    os.makedirs(sdir, exist_ok=True)
    spath = os.path.join(sdir, 'settings.json')
    data = {}
    if os.path.exists(spath):
        try:
            data = json.load(open(spath, encoding='utf-8'))
        except Exception as e:  # noqa: BLE001 — conservar, jamás machacar
            return {'error': f'cannot read existing {spath} ({e.__class__.__name__}): '
                             'fix or remove it by hand — this tool refuses to '
                             'overwrite an unreadable config',
                    'gate': 'skipped', 'file': spath}
        if not isinstance(data, dict):
            return {'error': f'{spath} is valid JSON but not an object — this '
                             'tool refuses to overwrite it',
                    'gate': 'skipped', 'file': spath}
    hooks = data.setdefault('hooks', {}).setdefault('PreToolUse', [])
    for entry in hooks:
        cmds = [h.get('command', '') for h in entry.get('hooks', [])]
        if any(GATE_CMD in c for c in cmds):
            return {'gate': 'already', 'file': spath}
    hooks.append({'matcher': GATE_MATCHER,
                  'hooks': [{'type': 'command', 'command': GATE_CMD}]})
    tmp = spath + '.a11y-tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')
    os.replace(tmp, spath)   # atómico: o el fichero nuevo entero, o el viejo
    return {'gate': 'installed', 'file': spath}


def init(path='.', gate=True):
    """Install the agent hook. Returns dict with what happened."""
    filepath = os.path.join(path, 'AGENTS.md')
    previous = open(filepath, encoding='utf-8').read() if os.path.exists(filepath) else ''
    malformed = (MARKER_BEGIN in previous) != (MARKER_END in previous)
    merged = merge_block(previous)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(merged)
    out = {'file': filepath, 'agent_file': filepath,
           'already_present': MARKER_BEGIN in previous,
           'created': not previous.strip()}
    if malformed:
        out['malformed_marker'] = True
        out['warning'] = _MERGE_MSGS['en']
    if gate:
        gate_res = install_gate(path)
        out['gate'] = gate_res.get('gate')
        out['gate_file'] = gate_res.get('file')
        if gate_res.get('error'):
            out['error'] = gate_res['error']
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('path', nargs='?', default='.', help='project directory (default: current)')
    ap.add_argument('--check', action='store_true', help='only report whether the hook is present')
    ap.add_argument('--no-gate', action='store_true',
                    help='do not install the write-time gate (prose hook only)')
    a = ap.parse_args(argv)
    if not os.path.isdir(a.path):
        print(json.dumps({'error': f'path does not exist: {a.path}'}))
        return 1
    if a.check:
        target = os.path.join(a.path, 'AGENTS.md')
        present = os.path.exists(target) and MARKER_BEGIN in open(target, encoding='utf-8').read()
        print(json.dumps({'hook_present': present, 'file': target}))
        return 0 if present else 1
    res = init(a.path, gate=not a.no_gate)
    if res.get('malformed_marker'):
        print('! ' + res['warning'])
    if res.get('error'):
        # el gate se negó a tocar un settings.json ilegible: el AGENTS.md ya
        # se actualizó (eso es seguro), pero el estado del gate es un ERROR
        print('! ' + res['error'])
    if res.get('gate') and res['gate'] != 'skipped':
        print(f"✓ write-time gate {res['gate']}: {res.get('gate_file', res['file'])}"
              f"  (block: NEW high/medium · disable: A11Y_GATE=off)")
    verb = 'updated' if res['already_present'] else ('created' if res['created'] else 'installed into')
    print(f"✓ agent hook {verb}: {res['agent_file']}")
    print('\nMCP config (any MCP client that accepts stdio servers):')
    print(json.dumps(MCP_CONFIG, indent=2))
    print('\nOptional — the agent skill (audit→fix→document→watch loop):')
    print('  git clone --depth 1 https://github.com/kinti/achander.git')
    print('  bash achander/skills/install-skill.sh')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

# alias para el dispatcher del hub CLI (convención *_main)
def init_main(argv):
    return main(argv)
