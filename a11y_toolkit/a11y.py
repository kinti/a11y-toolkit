#!/usr/bin/env python3
"""Achander — web accessibility engine.

  achander pair "#text" "#background" [--lang es|en]
  achander image path.jpg --text "#ffffff" [--region x,y,w,h] [--sample 4]
  achander audit --url https://client.web | --file page.html
  achander declaration --entity "Name" --url https://… --status partial [options]
  achander engines https://web                        # same page in 3 engines: behavioral divergences
  achander trace https://web -o t.json && achander trace diff t1.json t2.json   # journey gate
  achander patterns https://web                       # APG keyboard contracts: dialog, tablist, disclosure
  achander snapshot https://mysite --out before.json      # needs Playwright
  achander diff before.json after.json
  achander audit --url https://web --pages 5            # light same-domain crawl
  achander sarif --url https://web -o a11y.sarif        # GitHub code scanning
  achander badge --score 92 --lang en --out badge.svg   # honest SVG badge
  achander budget --budget budget.json --audit today.json # only NEW findings block
  achander fix --file page.html --lang es --title "T" -o fixed.html  # safe autofix
  achander reflow https://web                          # 320px reflow (1.4.10)
  achander kbd https://web                             # keyboard traps? (2.1.2)
  achander scroll https://medium/section               # infinite-scroll audit
  achander evidence audit.json -o pack.json           # verifiable evidence pack
  achander forms https://web/contact                 # form errors (3.3.1/3.3.3)
  achander validate --url https://web                # W3C Nu parser view
  achander disprove --url https://web                # re-verify findings
  achander ledger record --url https://web --audit r.json  # track coverage
  achander contrast-dom https://web --selector ".hero h1"   # auto-region pixel sampling
  achander vpat pack.json --product "App" -o vpat.html    # VPAT 2.5 (WCAG) draft
  achander openacr pack.json --product "App" -o openacr.yaml  # OpenACR YAML (GSA) draft
  achander earl --from-audit audit.json -o earl.json       # ACT Rules / EARL export
  achander init [path]                                  # agent hook: AGENTS.md + MCP config
  achander wcag3 --from-audit audit.json                # WCAG 3 draft preview (no score)
  achander route --goal "gate my PR"                     # which tools for the task
  achander route --file page.html                        # diagnosis: read the page, order the exams
  achander dom https://web                               # rendered audit (needs Playwright)
  achander hover https://mysite                          # tooltip dismissibility (1.4.13)
  achander criteria --list --level AA --new-in 2.2       # criterion's alias: the Quick Ref
  achander wizard --url https://client.web --lang es     # guided: standard, audit, scope, annex
  achander mutants --seed 7 --n 12                       # the engine's sealed self-exam
  achander corpus build && achander corpus verify     # versioned audit corpus (dataset + baselines)
  achander fingerprints page1.html page2.html --dir p/  # suggest a structural sample
  achander audit --url https://web --standard en301549   # EN 301 549 clause on every finding
  achander scope audit.json -o scope.json --standard en301549  # applicability: machine proposes, human confirms
  achander annotate page.html --report r.json -o copy.html  # per-element marks on a copy
  achander locate --file page.html --query "Submit"     # element by accessible name → route
  achander patches --file page.html -o patches.json     # sealed fix record (verify with --verify)
  achander guard --file page.html                       # write-time gate: NEW high/medium refuse the save
"""

import os
import shutil
import sys

from . import a11yaudit
from . import a11ybadge
from . import a11yfix
from . import a11ydom
from . import a11yevidence
from . import a11yvalidate
from . import a11ydisprove
from . import a11yledger
from . import a11yscroll
from . import a11ybudget
from . import a11ycrit
from . import a11ydiff
from . import a11ysarif
from . import a11ycorpus
from . import contrast
from . import a11ystatement
from . import a11yjourney
from . import a11yvtt
from . import a11ypdf
from . import a11yvpat
from . import a11yopenacr
from . import a11yact
from . import a11yinit
from . import a11ywcag3
from . import a11yroute
from . import a11ymutants
from . import a11yfingerprints
from . import a11yscope
from . import a11yannotate
from . import a11ylocate
from . import a11ypatches
from . import a11ygate
from . import a11yengines
from . import a11ytrace
from . import a11ypatterns
from . import a11ywiz

_TERMINAL_SIGNATURE = 'Achander by a11y.es'
_TERMINAL_ART = """ ###   #### #   #  ###  #   # ####  ##### ####
#   # #     #   # #   # ##  # #   # #     #   #
#   # #     #   # #   # # # # #   # #     #   #
##### #     ##### ##### #  ## #   # ####  ####
#   # #     #   # #   # #   # #   # #     # #
#   #  #### #   # #   # #   # ####  ##### #  ##"""
_TERMINAL_ART_WIDTH = max(map(len, _TERMINAL_ART.splitlines()))
_TERMINAL_BANNER = (
    f'{_TERMINAL_ART}\n\n{_TERMINAL_SIGNATURE.center(_TERMINAL_ART_WIDTH).rstrip()}'
)

SUBCOMMANDS = {
    'pair': (contrast, 'pair'),
    'image': (contrast, 'image'),
    'audit': (a11yaudit, None),
    'declaration': (a11ystatement, None),
    'snapshot': (a11ydiff, 'snapshot'),
    'diff': (a11ydiff, 'diff'),
    'criterion': (a11ycrit, None),
    'criteria': (a11ycrit, None),
    'sarif': (a11ysarif, None),
    'corpus': (a11ycorpus, None),
    'fix': (a11yfix, None),
    'kbd': (a11ydom, 'kbd_main'),
    'hover': (a11ydom, 'hover_main'),
    'dom': (a11ydom, None),
    'scroll': (a11yscroll, None),
    'forms': (a11ydom, 'forms_main'),
    'validate': (a11yvalidate, None),
    'disprove': (a11ydisprove, None),
    'ledger': (a11yledger, None),
    'evidence': (a11yevidence, None),
    'reflow': (a11ydom, 'reflow_main'),
    'badge': (a11ybadge, None),
    'budget': (a11ybudget, None),
    'journey': (a11yjourney, None),
    'journey-budget': (a11yjourney, '_budget_main'),
    'vtt': (a11yvtt, None),
    'pdf': (a11ypdf, None),
    'contrast-dom': (a11ydom, 'contrast_dom_main'),
    'vpat': (a11yvpat, None),
    'openacr': (a11yopenacr, None),
    'earl': (a11yact, None),
    'init': (a11yinit, 'init_main'),
    'wcag3': (a11ywcag3, None),
    'route': (a11yroute, None),
    'mutants': (a11ymutants, None),
    'fingerprints': (a11yfingerprints, None),
    'scope': (a11yscope, None),
    'annotate': (a11yannotate, None),
    'locate': (a11ylocate, None),
    'patches': (a11ypatches, None),
    'guard': (a11ygate, None),
    'guard-hook': (a11ygate, 'hook_main'),   # the command `init` installs
    'engines': (a11yengines, None),
    'trace': (a11ytrace, None),
    'patterns': (a11ypatterns, None),
    'wizard': (a11ywiz, None),
}


def _utf8_stdio():
    # El CLI imprime informes con ensure_ascii=False. En Windows una tubería o
    # un `> informe.json` heredan la página de códigos antigua del sistema
    # (cp949, cp1252) y el primer carácter que no pueda codificar mataba la
    # ejecución a mitad del informe (discusión #1: el signo menos de
    # score_note). El mismo guard que server.main(); la consola directa ya era
    # UTF-8. Un PYTHONIOENCODING explícito es decisión del usuario: se respeta
    # su codificación y solo se evita que el carácter sea fatal.
    kw = {} if 'PYTHONIOENCODING' in os.environ else {'encoding': 'utf-8'}
    for _stream, _extra in ((sys.stdin, {'errors': 'replace'}),
                            (sys.stdout, {'errors': 'backslashreplace'}),
                            (sys.stderr, {'errors': 'backslashreplace'})):
        if hasattr(_stream, 'reconfigure'):
            try:
                _stream.reconfigure(**kw, **_extra)
            except (ValueError, OSError, AttributeError):
                pass  # consolas exóticas o cerradas: conservan su codificación


def _print_terminal_banner():
    banner = _TERMINAL_SIGNATURE
    if shutil.get_terminal_size().columns >= _TERMINAL_ART_WIDTH:
        banner = _TERMINAL_BANNER
    if not os.environ.get('NO_COLOR') and os.environ.get('TERM') != 'dumb':
        banner = f'\x1b[1;32m{banner}\x1b[0m'
    print(banner, '', sep='\n', file=sys.stderr)


def main(argv=None):
    _utf8_stdio()
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] != ['guard-hook'] and all(
        stream is not None and stream.isatty() for stream in (sys.stdin, sys.stdout, sys.stderr)
    ):
        _print_terminal_banner()
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        print('Available subcommands:', ', '.join(sorted(SUBCOMMANDS)))
        return 0
    if argv[0] not in SUBCOMMANDS:
        print(__doc__)
        print(f'Unknown subcommand: {argv[0]}. Available:', ', '.join(sorted(SUBCOMMANDS)))
        return 2
    modulo, sub = SUBCOMMANDS[argv[0]]
    if sub and sub.endswith('_main'):
        return getattr(modulo, sub)(argv[1:])   # función propia (reflow_main, kbd_main)
    args = ([sub] + argv[1:]) if sub else argv[1:]
    return modulo.main(args)


if __name__ == '__main__':
    sys.exit(main())
