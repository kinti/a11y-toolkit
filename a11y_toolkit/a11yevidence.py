#!/usr/bin/env python3
"""Evidence pack — the machine→human handoff object for WCAG conformance work.

The design lesson comes from outside: an agent can produce a thorough audit
and still not produce a conformance statement, because conformance needs a
named person behind it, reachable later by a supervising authority. This
module builds the vendor-neutral bridge: a tamper-evident bundle of what the
machines found, what remains for a human, and an empty signature block whose
statement references the pack's own hash.

No third parties, no network, no claim of conformance: the pack IS the thing
any qualified human (the maintainer, a marketplace auditor, a regulator-facing
consultant) reviews and signs.

  criterios: full matrix — every WCAG 2.2 A/AA criterion with a status:
             automated-fail / automated-review / not-flagged / manual-only
             (not-flagged ≠ pass: it means no signal fired on this sample)
  artefactos: the input reports with their SHA-256, timestamps, tool version
  firma: empty human block (nombre, credencial, fecha, alcance) — any
         signature must reference pack.sha256 to be verifiable
  pack.sha256: hash of the pack without the hash field itself

CLI:
  a11yevidence.py audit.json [otro.json …] [--snapshot snap.json] -o pack.json
"""

import argparse
import hashlib
import json
import re

from .a11yaudit import normalize_report  # noqa: E402  (compat 5.10)
import sys
from datetime import datetime, timezone

# Criterios A/AA de WCAG 2.2 SIN señal automatizada en este toolkit:
# lo que toda evaluación humana pendiente debe cubrir, digan lo que digan
# las herramientas.
MANUAL_AA = [
    '1.2.1 Audio-only and Video-only (Prerecorded)',
    '1.2.4 Captions (Live)',
    '2.3.1 Three Flashes or Below Threshold',
    '3.3.7 Redundant Entry',
]

_STATES = ('automated-fail', 'automated-review', 'not-flagged', 'manual-only',
            'agent-verified', 'not-run', 'not-applicable')

# modo interno → la herramienta que la persona ejecuta (para la nota not-run)
_MODE_TOOL = {
    'static': 'a11y_audit_url', 'site': 'a11ytoolkit audit --pages',
    'rendered': 'a11y_audit_dom', 'keyboard': 'a11y_keyboard',
    'forms': 'a11y_forms', 'reflow': 'a11y_reflow', 'hover': 'a11y_hover',
    'scroll': 'a11y_scroll', 'journey': 'a11y_journey_verdict',
    'reduced-motion': 'a11y_reduced_motion', 'forced-colors': 'a11y_forced_colors',
}


def _is_page_report(report):
    if not isinstance(report, dict) or report.get('error'):
        return False
    identity = report.get('url') or report.get('file')
    findings = report.get('findings')
    status = report.get('http_status')
    return (isinstance(identity, str) and bool(identity.strip())
            and isinstance(report.get('mode', 'static'), str)
            and isinstance(findings, list)
            and all(isinstance(f, dict) and isinstance(f.get('signal', ''), str) for f in findings)
            and (status is None or type(status) is int and 200 <= status < 400))


def _complete_page(report):
    return (_is_page_report(report) and not report.get('truncated')
            and not report.get('budget_exhausted') and not report.get('page_errors'))


def _canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def apply_scope(pack, scope, lang='en'):
    """Aplica un a11y-scope/1 a un pack YA construido (VPAT/OpenACR con
    pack + scope): las exclusiones CONFIRMADAS por humano pasan sus filas a
    not-applicable con su razón. Las propuestas jamás. Devuelve una copia —
    el sha256 del pack original queda intacto (el sello sella el pack; el
    scope viaja aparte con su propio sello)."""
    from . import a11yi18n
    tx = a11yi18n.pack(lang).get('evidence', {})
    note_base = tx.get('not_applicable_note') or a11yi18n.pack('en')['evidence']['not_applicable_note']
    excluded = {}
    rows = scope.get('criteria') if isinstance(scope.get('criteria'), list) else []
    for row in rows:
        if not isinstance(row, dict) or row.get('status') != 'excluded':
            continue
        crit = row.get('criterion')
        if not isinstance(crit, str) or not crit:
            continue
        reason = row.get('reason')
        excluded[crit.split(' ')[0]] = reason if isinstance(reason, str) else ''
    out = dict(pack)
    criteria = []
    for row in pack.get('criteria', []):
        code = (row.get('criterion') or '').split(' ')[0] if isinstance(row, dict) else ''
        if code in excluded:
            note = note_base + (f' {excluded[code]}' if excluded[code] else '')
            row = {**row, 'status': 'not-applicable', 'note': note,
                   'scope_reason': excluded[code] or None}
            row.pop('effort', None)   # fuera de alcance: cero trabajo humano
        criteria.append(row)
    out['criteria'] = criteria
    out['summary'] = {e: sum(1 for m in criteria if m.get('status') == e) for e in _STATES}
    out['effort_pending'] = _pending_effort(
        criteria, tx.get('manual_remaining')
        or a11yi18n.pack('en')['evidence']['manual_remaining'],
        legacy=pack.get('format') == 'a11y-evidence-pack/2')
    out['manual_pending'] = [m['criterion'] for m in criteria
                             if m.get('status') == 'manual-only']
    return out


def _sha256(obj):
    return hashlib.sha256(_canon(obj).encode('utf-8')).hexdigest()


def _pending_effort(matrix, note, legacy=False):
    """Count pending review by class. Preserve supplied durations for v2."""
    groups = {}
    for row in matrix:
        if row.get('status') in ('agent-verified', 'not-applicable') or not row.get('effort'):
            continue
        effort = row['effort']
        bucket = groups.setdefault(effort['class'], {'criteria': 0})
        bucket['criteria'] += 1
        minutes = effort.get('minutes')
        if legacy and isinstance(minutes, (list, tuple)) and len(minutes) == 2:
            if all(type(value) in (int, float) for value in minutes):
                totals = bucket.setdefault('minutes', [0, 0])
                for index, value in enumerate(minutes):
                    totals[index] += value
    result = {'by_class': dict(sorted(groups.items())), 'note': note}
    if legacy:
        result['total_minutes'] = [sum(group.get('minutes', [0, 0])[i] for group in groups.values())
                                   for i in range(2)]
    return result


def build_pack(reports, snapshot=None, reviewer=None, notes=None, verified=None,
               sr_transcript=None, lang='en', scope=None, build=None):
    """Informes (lista de dicts JSON) → paquete de evidencia verificable.

    verificados: lista de códigos de criterio ("1.4.1", "3.3.1"…) que un
    agente o una persona han verificado manualmente sobre esta muestra
    (protocolo del checklist del skill). El criterio pasa a estado
    'agent-verified' — salvo que una señal automática diera fail, que
    permanece como fail (el fallo no se borra verificando). La fuente
    (agente/humano, fecha) queda registrada en el bloque verificacion.

    alcance (a11y_scope): las exclusiones CONFIRMADAS por una persona pasan
    a 'not-applicable' con su razón; las propuestas de la máquina jamás
    excluyen (a11y-scope/1 las marca 'proposed-excluded' y aquí no entran)."""
    now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    from . import a11yi18n
    tx = a11yi18n.pack(lang).get('evidence', {})
    language = lang if tx else 'en'
    tx = tx or a11yi18n.pack('en')['evidence']
    pages, modes_included, report_artifacts = [], set(), []
    for inf in reports:
        state = 'invalid'
        if isinstance(inf, dict) and inf.get('error'):
            state = 'failed'
        elif isinstance(inf, dict) and isinstance(inf.get('reports'), list):
            usable = [normalize_report(p) for p in inf['reports'] if _complete_page(p)]
            if usable:
                state = ('partial' if len(usable) != len(inf['reports']) or inf.get('page_errors')
                         or inf.get('budget_exhausted') or inf.get('truncated') else 'complete')
                modes_included.update(p.get('mode', 'static') for p in usable)
                # The disprover puts its revised findings on the site wrapper.
                # Only actual page reports contribute executed modes.
                if state == 'complete' and _complete_page(inf) and inf['findings']:
                    inf = normalize_report(inf)
                    pages.append(inf)
                else:
                    pages.extend(usable)
            elif any(_is_page_report(p) for p in inf['reports']):
                state = 'partial'
            elif inf.get('page_errors') or any(isinstance(p, dict) and p.get('error')
                                               for p in inf['reports']):
                state = 'failed'
        elif _is_page_report(inf):
            inf = normalize_report(inf)
            state = 'partial'
            if _complete_page(inf):
                state = 'complete'
                pages.append(inf)
                modes_included.add(inf.get('mode', 'static'))
        metadata = inf if isinstance(inf, dict) else {}
        mode = metadata.get('mode')
        report_artifacts.append({'type': f"report:{mode if isinstance(mode, str) else 'static'}",
                                 'url': metadata.get('url'), 'sha256': _sha256(inf),
                                 'score': metadata.get('score'), 'report_status': state,
                                 'body': inf})

    # matriz de criterios: los que tocamos (estado según hallazgos) + manuales
    from .a11ycrit import _C as _CAT, effort
    codes_aa = sorted(k for k, v in _CAT.items() if v[0] in ('A', 'AA'))
    touched, values = {}, {}
    for inf in pages:
        for h in inf.get('findings', []):
            if (not isinstance(h, dict) or h.get('status') == 'rejected'
                    or h.get('disprover_status') == 'rejected'):
                continue
            crit = h.get('criterion')
            if not crit or not isinstance(crit, str):   # informe malformado: saltar
                continue
            code = crit.split(' ')[0]
            severity = h.get('severity')
            # severity ausente/None/abajo de high-medium: la máquina no puede
            # afirmar un FALLO — el hallazgo queda como review (evidencia, no
            # veredicto). Solo un fail del motor es un automated-fail.
            state = ('automated-fail' if severity in ('high', 'medium')
                     and h.get('disprover_status') != 'not-rechecked'
                     else 'automated-review')
            # el peor estado gana: fail > review
            previous = touched.get(code)
            if previous != 'automated-fail':
                touched[code] = state
                if previous != state:
                    values.pop(code, None)
            if touched[code] == state and code not in values:
                value = {}
                issue = str(h.get('issue') or '')
                if 'ratio' in issue.lower() or ':' in issue:
                    match = re.search(r'([\d.]+):1', issue)
                    if match:
                        value['measured'] = f'{match.group(1)}:1'
                examples = h.get('examples')
                if isinstance(examples, list) and examples:
                    value['example'] = str(examples[0])[:80]
                if value:
                    values[code] = value

    verified = {v.split(' ')[0] for v in (verified or [])}

    # exclusiones confirmadas por humano (a11y-scope/1): código → razón.
    # Solo status 'excluded' — una 'proposed-excluded' NO descuenta aquí.
    # Filas malformadas (scope editado a mano, JSON hostil) se saltan, como
    # los hallazgos malformados: la entrada sucia jamás tira el pack.
    excluded = {}
    if scope is not None and not isinstance(scope, dict):
        raise ValueError('scope must be an object (a11y-scope/1 JSON)')
    if isinstance(scope, dict) and scope.get('format') == 'a11y-scope/1':
        rows = scope.get('criteria')
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or row.get('status') != 'excluded':
                continue
            crit = row.get('criterion')
            if not isinstance(crit, str) or not crit:
                continue
            reason = row.get('reason')
            excluded[crit.split(' ')[0]] = reason if isinstance(reason, str) else ''
    # criterios que requieren modos que este pack no incluye → not-run con el
    # nombre de la herramienta que falta (canónico en a11ycrit, re-derivado)
    from .a11ycrit import MODES_BY_CRITERION as _MODES_BY

    matrix = []
    _manual_codes = {m.split(' ')[0] for m in MANUAL_AA}
    for code in codes_aa:
        if code in excluded:
            # aplicabilidad confirmada fuera de alcance por una persona: no
            # queda trabajo humano ni estado de máquina — solo la razón
            note = tx['not_applicable_note']
            if excluded[code]:
                note = f"{note} {excluded[code]}"
            matrix.append({'criterion': f"{code} {(_CAT[code][1].get(language) or _CAT[code][1]['en'])[0]}",
                           'status': 'not-applicable', 'note': note,
                           'scope_reason': excluded[code] or None})
            continue
        if code in _manual_codes:
            continue  # covered by the manual-only rows appended below
        state = touched.get(code)

        # cobertura derivada de lo EJECUTADO: not-flagged solo si la muestra
        # incluye un informe aceptado de un modo capaz de emitir la señal del
        # criterio (MODES_BY_CRITERION, re-derivada por el test de invariantes).
        # Sin hallazgo y sin modo → not-run: la máquina NO miró este criterio.
        if state is None:
            modes = _MODES_BY.get(code, ())
            if modes and modes_included & set(modes):
                state = 'not-flagged'
            else:
                state = 'not-run'

        # verificados: promueve not-flagged/not-run/manual-only → agent-verified
        # (pero automated-fail permanece: un fallo no se borra verificando)
        if code in verified and state != 'automated-fail':
            state = 'agent-verified'

        note = None
        if state == 'not-flagged':
            note = tx['not_flagged']
        elif state == 'not-run':
            # nombra la HERRAMIENTA que falta, no el modo interno
            missing = sorted({_MODE_TOOL.get(m, m) for m in _MODES_BY.get(code, ())})
            note = tx['not_run'].format(modes=', '.join(missing) or '—')
        elif state == 'agent-verified':
            note = tx['verified']

        entry = {'criterion': f"{code} {(_CAT[code][1].get(language) or _CAT[code][1]['en'])[0]}",
                 'status': state, 'note': note}
        ef = effort(code, lang=language)
        if ef:
            entry['effort'] = ef
        if code in values:
            entry['value'] = values[code]
        matrix.append(entry)
    manual_remaining = [m for m in MANUAL_AA
                        if m.split(' ')[0] not in verified
                        and m.split(' ')[0] not in excluded]
    # los not-run son adicionalmente "pendientes" (la máquina no miró)
    for name in manual_remaining:
        code = name.split(' ')[0]
        # el nombre viaja en el idioma del pack como el resto de la matriz:
        # manual_pending también es un entregable que va al cliente
        row = {'criterion': f"{code} {(_CAT[code][1].get(language) or _CAT[code][1]['en'])[0]}",
               'status': 'manual-only',
                'note': tx['no_signal']}
        ef = effort(code, lang=language)
        if ef:
            row['effort'] = ef
        matrix.append(row)
    for code in sorted(verified):
        # una exclusión confirmada gana a una verificación previa: el
        # criterio fuera de alcance no puede reaparecer como verificado
        # (fila doble, niveles contradictorios en VPAT/OpenACR)
        if code in excluded:
            continue
        if any(code in m for m in MANUAL_AA) and not any(m.startswith(code) for m in manual_remaining):
            row = {'criterion': f"{code} {(_CAT[code][1].get(language) or _CAT[code][1]['en'])[0]}",
                   'status': 'agent-verified',
                    'note': 'verified against this sample per the manual checklist protocol'}
            ef = effort(code, lang=language)
            if ef:
                row['effort'] = ef
            matrix.append(row)

    summary = {e: sum(1 for m in matrix if m['status'] == e) for e in _STATES}

    pending_effort = _pending_effort(matrix, tx['manual_remaining'])

    artifacts = report_artifacts
    if snapshot:
        artifacts.append({'type': 'snapshot:a11y', 'url': snapshot.get('url'),
                           'sha256': _sha256(snapshot), 'elements': len(snapshot.get('elements', []))})
    if sr_transcript:
        artifacts.append({'type': 'sr_transcript', 'url': sr_transcript.get('url'),
                           'sha256': _sha256(sr_transcript), 'announcements': sr_transcript.get('total', 0),
                           'linearized': sr_transcript.get('announcements', [])[:50]})
    scope_block = None
    if isinstance(scope, dict) and scope.get('format') == 'a11y-scope/1':
        artifacts.append({'type': 'scope:a11y', 'sha256': _sha256(scope),
                           'standard': scope.get('standard'), 'target': scope.get('target'),
                           'body': scope})  # embedded: pack self-verifying
        cnt = scope.get('counters', {})
        scope_block = {
            'format': 'a11y-scope/1',
            'standard': scope.get('standard'),
            'target': scope.get('target'),
            'in_scope': cnt.get('in_scope'),
            'proposed_excluded': cnt.get('proposed_excluded'),
            'excluded': cnt.get('excluded'),
            # lo que aguas abajo (VPAT/OpenACR) puede tratar como N/A:
            # SOLO exclusiones humanas, con su razón
            'not_applicable': {r['criterion'].split(' ')[0]: r.get('reason')
                               for r in (scope.get('criteria') if isinstance(scope.get('criteria'), list) else [])
                               if isinstance(r, dict) and r.get('status') == 'excluded'
                               and isinstance(r.get('criterion'), str) and r.get('criterion')},
            'sha256': scope.get('sha256'),
        }

    pack = {
        'format': 'a11y-evidence-pack/3',
        'lang': language,
        'generated': now,
        'tool': 'a11y-toolkit (github.com/kinti/a11y-toolkit)',
        'summary': summary,
        'effort_pending': pending_effort,
        'scope': scope_block,
        'criteria': matrix,
        'manual_pending': [m['criterion'] for m in matrix if m['status'] == 'manual-only'],
        'verification': ({'source': 'agent', 'protocol': 'skill manual checklist'}
                         if verified else None),
        'artifacts': artifacts,
        'reviewer': {  # bloque a completar por la persona que firma
            'name': (reviewer or {}).get('name'),
            'credential': (reviewer or {}).get('credential'),
            'review_date': (reviewer or {}).get('review_date'),
            'statement': None,
            'note': tx['reviewer_note'],
        },
        'notes': notes,
        'build': build,   # claim→artifact chain: the build reference is SEALED into the sha
        'notice': tx['notice'],
    }
    # the seal excludes sha256 AND the clock ('generated'): re-emitting the
    # same evidence later MUST produce the same sha (re-emission, not a new row)
    pack['sha256'] = _sha256({k: v for k, v in pack.items()
                              if k not in ('sha256', 'generated')})
    return pack


def main(argv):
    ap = argparse.ArgumentParser(description='Evidence pack (verifiable handoff)')
    ap.add_argument('reports', nargs='+', help='audit report JSON files (any mode)')
    ap.add_argument('--snapshot', help='a11y snapshot JSON (optional)')
    ap.add_argument('--scope', help='a11y_scope output JSON: confirmed exclusions '
                    'become not-applicable rows (proposals never exclude)')
    ap.add_argument('--reviewer', help='JSON: {"name":…, "credential":…, "review_date":…}')
    ap.add_argument('--build', help='build reference, e.g. "git:716d870" or JSON '
                    '{"commit":…, "ci_url":…} — sealed into the pack sha (claim→artifact chain)')
    ap.add_argument('-o', '--out', default='evidence-pack.json')
    a = ap.parse_args(argv)
    def _read_json(path, label):
        try:
            with open(path, encoding='utf-8') as f:
                return json.load(f)
        except OSError as e:
            print(json.dumps({'error': f'could not read {label}: {e}'}))
            return None
        except json.JSONDecodeError as e:
            print(json.dumps({'error': f'invalid JSON in {label}: {e}'}))
            return None

    reports = []
    for f in a.reports:
        r = _read_json(f, f)
        if r is None:
            return 1
        reports.append(r)
    snapshot = _read_json(a.snapshot, a.snapshot) if a.snapshot else None
    if a.snapshot and snapshot is None:
        return 1
    scope = _read_json(a.scope, a.scope) if a.scope else None
    if a.scope and scope is None:
        return 1
    reviewer = json.loads(a.reviewer) if a.reviewer else None
    try:
        build = json.loads(a.build) if a.build else None
    except json.JSONDecodeError:
        build = {'ref': a.build} if a.build else None
    pack = build_pack(reports, snapshot=snapshot, reviewer=reviewer, scope=scope,
                      build=build)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(pack, f, ensure_ascii=False, indent=1)
    print(json.dumps({'pack': a.out, 'sha256': pack['sha256'],
                      'summary': pack['summary']}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
