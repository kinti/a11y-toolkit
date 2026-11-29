---
description: Audit the current page/project for WCAG 2.2 issues and read the sealed findings
---

Audit what we're working on with a11y-toolkit and report honestly.

## Steps

1. If auditing the open file: run `a11ytoolkit audit --file <file>` (CLI)
   or the `a11y_audit` MCP tool over the file's HTML.
2. If auditing a URL: `a11y_audit_url` / `a11ytoolkit audit --url <url>`.
3. If auditing only what changed in this branch:
   `a11ytoolkit audit --changed --base main`.
4. Read the report: for each finding show criterion, severity, examples and
   the remediation. Group by severity. Do NOT restate findings we can't see.
5. If the report carries `questions` (what the engine cannot judge: a
   descriptive alt, a descriptive title, text inside an image), look at the
   content yourself and record each answer with `a11y_oracle` (yes/no per
   `question_id` plus an observation of what you saw; pass
   `answered_by: "agent"`). Questions left unanswered stay cantTell: say so.
6. For contrast failures, propose the fix with `a11y_suggest_color`.
7. Optional seal: `a11y_evidence` over the report(s) → give the user the
   pack sha256 so anyone can re-verify later.
8. End with the honest line: what automation covered, what still needs a
   human (the report's `manual_pending` list).
