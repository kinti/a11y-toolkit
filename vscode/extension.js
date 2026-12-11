// Achander for VS Code.
// Runs the self-contained engine via npx (the npm package ships the Python
// inside; only python3 must exist on the machine) and surfaces findings in
// the Problems panel. No settings, no telemetry.
const vscode = require('vscode');
const { spawn } = require('child_process');
const path = require('path');

const NPM_PKG = '@kinti/a11y-toolkit';

function runEngine(args, cwd = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath) {
  return new Promise((resolve) => {
    const lang = /^es(?:-|$)/i.test(vscode.env.language) ? 'es' : 'en';
    const p = spawn(process.platform === 'win32' ? 'npx.cmd' : 'npx',
      ['-y', NPM_PKG, ...args, '--lang', lang], { cwd });
    let out = '', err = '';
    p.stdout.setEncoding('utf8').on('data', (d) => (out += d));
    p.stderr.setEncoding('utf8').on('data', (d) => (err += d));
    p.on('close', (code) => resolve({ code, out, err }));
    p.on('error', (e) => resolve({ code: 1, out: '', err: String(e) }));
  });
}

function diagnosticsFor(report) {
  return (report.findings || []).map((f) => {
    const line = Math.max(0, (f.line || 1) - 1);
    const sev = f.severity === 'high' ? vscode.DiagnosticSeverity.Error
              : f.severity === 'medium' ? vscode.DiagnosticSeverity.Warning
              : vscode.DiagnosticSeverity.Information;
    const d = new vscode.Diagnostic(new vscode.Range(line, 0, line, 200),
      vscode.l10n.t('{0} — {1} ({2}) · fix: {3}', f.criterion, f.issue, f.signal, f.remediation), sev);
    d.source = 'a11y-toolkit';
    return d;
  });
}

function readReport({ code, out, err }, successCodes) {
  let report;
  try { report = JSON.parse(out); } catch { /* Include stderr if the launcher failed. */ }
  if (!successCodes.includes(code) || report?.error) {
    const detail = report?.error || err.trim() || vscode.l10n.t('The audit process failed.');
    vscode.window.showErrorMessage(vscode.l10n.t('Achander: {0}', detail.slice(0, 400)));
    return null;
  }
  if (!report || typeof report !== 'object' || Array.isArray(report)) {
    vscode.window.showErrorMessage(vscode.l10n.t('Achander could not read the audit report.'));
    return null;
  }
  return report;
}

function activate(context) {
  const collection = vscode.languages.createDiagnosticCollection('a11y-toolkit');
  let changedUris = new Map();
  let latestChangedAudit = 0;
  const auditFile = vscode.commands.registerCommand('a11y.auditFile', async () => {
    const doc = vscode.window.activeTextEditor?.document;
    if (!doc || !/\.(html?|vue|astro)$/i.test(doc.fileName)) {
      vscode.window.showWarningMessage(vscode.l10n.t('Open an HTML file to audit with Achander.'));
      return;
    }
    await doc.save();
    const report = readReport(await runEngine(['audit', '--file', doc.fileName]), [0]);
    if (!report) return;
    const diagnostics = diagnosticsFor(report);
    changedUris.delete(doc.uri.toString());
    collection.set(doc.uri, diagnostics);
    const score = report.score == null ? '' : vscode.l10n.t(' · score {0}/100', report.score);
    vscode.window.setStatusBarMessage(vscode.l10n.t(
      'Achander: {0} findings{1} · automated screening', diagnostics.length, score), 8000);
  });
  const auditChanged = vscode.commands.registerCommand('a11y.auditChanged', async () => {
    const cwd = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
    if (!cwd) {
      vscode.window.showWarningMessage(vscode.l10n.t('Open a Git workspace to audit changed files.'));
      return;
    }
    const run = ++latestChangedAudit;
    const result = await runEngine(['audit', '--changed'], cwd);
    if (run !== latestChangedAudit) return;
    const report = readReport(result, [0, 2]);
    if (!report) return;
    if (!Array.isArray(report.reports)) {
      vscode.window.showErrorMessage(vscode.l10n.t('Achander could not read the audit report.'));
      return;
    }
    const entries = report.reports.map((page) => [
      vscode.Uri.file(path.resolve(cwd, page.url)), diagnosticsFor(page),
    ]);
    for (const uri of changedUris.values()) collection.delete(uri);
    collection.set(entries);
    changedUris = new Map(entries.map(([uri]) => [uri.toString(), uri]));

    const findings = entries.reduce((total, [, diagnostics]) => total + diagnostics.length, 0);
    if (result.code === 2) {
      vscode.window.showWarningMessage(vscode.l10n.t(
        'The Achander audit gate failed. See Problems for the findings ({0} blocking).', report.blocking));
    } else {
      vscode.window.showInformationMessage(vscode.l10n.t(
        'Achander: {0} findings in changed files. The audit gate passed.', findings));
    }
  });
  context.subscriptions.push(collection, auditFile, auditChanged);
}

module.exports = { activate };
