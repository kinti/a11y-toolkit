const assert = require('node:assert/strict');
const { EventEmitter } = require('node:events');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const { PassThrough } = require('node:stream');
const { test } = require('node:test');
const { pathToFileURL } = require('node:url');
const { runInNewContext } = require('node:vm');

const translations = require('./l10n/bundle.l10n.es.json');
const source = readFileSync(path.join(__dirname, 'extension.js'), 'utf8');
const workspace = path.resolve('test-workspace');
const uri = (name) => pathToFileURL(path.resolve(workspace, name));

const finding = {
  criterion: '1.1.1 Non-text Content', issue: 'Missing alt', signal: 'img_no_alt',
  severity: 'high', remediation: 'Give the image a text alternative.', line: 12,
};

function activate(language = 'en') {
  const commands = new Map(), diagnostics = new Map(), responses = [];
  const warnings = [], errors = [], infos = [], calls = [];
  const collection = {
    set(target, rows) {
      if (Array.isArray(target)) {
        for (const [file, entries] of target) this.set(file, entries);
      } else {
        diagnostics.set(target.href, rows);
      }
    },
    delete: (file) => diagnostics.delete(file.href),
  };
  const vscode = {
    DiagnosticSeverity: { Error: 0, Warning: 1, Information: 2 },
    Diagnostic: class {
      constructor(range, message, severity) { Object.assign(this, { range, message, severity }); }
    },
    Range: class { constructor(line) { this.line = line; } },
    Uri: { file: pathToFileURL },
    env: { language },
    l10n: { t(key, ...args) {
      if (language === 'es') assert.ok(Object.hasOwn(translations, key), key);
      const message = language === 'es' ? translations[key] : key;
      return message.replace(/\{(\d+)\}/g, (_, i) => args[i]);
    } },
    workspace: { workspaceFolders: [{ uri: { fsPath: workspace } }] },
    window: {
      showWarningMessage: (message) => warnings.push(message),
      showErrorMessage: (message) => errors.push(message),
      showInformationMessage: (message) => infos.push(message),
      setStatusBarMessage() {},
      activeTextEditor: { document: {
        fileName: path.resolve(workspace, 'manual.html'), uri: uri('manual.html'),
        save: async () => true,
      } },
    },
    languages: { createDiagnosticCollection: () => collection },
    commands: { registerCommand: (id, command) => commands.set(id, command) },
  };
  const childProcess = { spawn(_program, args, { cwd }) {
    calls.push({ args, cwd });
    const process = Object.assign(new EventEmitter(), { stdout: new PassThrough(), stderr: new PassThrough() });
    const respond = responses.shift();
    queueMicrotask(() => respond(process));
    return process;
  } };
  const extension = { exports: {} };
  runInNewContext(source, { module: extension, process, require(id) {
    if (id === 'vscode') return vscode;
    if (id === 'child_process') return childProcess;
    return require(id);
  } });
  extension.exports.activate({ subscriptions: [] });

  function reply(code, report, stderr = '') {
    responses.push((child) => {
      if (report) child.stdout.write(JSON.stringify(report));
      if (stderr) child.stderr.write(stderr);
      child.emit('close', code);
    });
  }
  return { run: (command) => commands.get(command)(), reply, responses, diagnostics, warnings, errors, infos, calls };
}

test('exit 2 shows per-file Problems and exit 0 removes stale branch findings', async () => {
  const editor = activate();
  editor.reply(0, { findings: [finding] });
  await editor.run('a11y.auditFile');

  editor.reply(2, { blocking: 2, reports: ['pages/inicio.html', 'pages/catálogo.html'].map((url) => ({
    url, findings: [finding],
  })) });
  await editor.run('a11y.auditChanged');
  assert.equal(editor.calls.at(-1).cwd, workspace);
  assert.match(editor.warnings[0], /2 blocking/);
  assert.equal(editor.errors.length, 0);
  const [diagnostic] = editor.diagnostics.get(uri('pages/catálogo.html').href);
  assert.equal(diagnostic.range.line, 11);
  assert.match(diagnostic.message, /img_no_alt/);
  assert.equal(editor.diagnostics.get(uri('pages/inicio.html').href).length, 1);

  editor.reply(0, { blocking: 0, reports: [] });
  await editor.run('a11y.auditChanged');
  assert.match(editor.infos[0], /gate passed/);
  assert.deepEqual([...editor.diagnostics.keys()], [uri('manual.html').href]);
});

test('exit 1 surfaces a JSON error even when stderr is empty', async () => {
  const editor = activate();
  editor.reply(1, { error: 'git diff failed: missing HEAD' });
  await editor.run('a11y.auditChanged');
  assert.deepEqual(editor.errors, ['Achander: git diff failed: missing HEAD']);
  assert.equal(editor.warnings.length, 0);
});

test('Spanish editor uses the Spanish audit and translated failure message', async () => {
  const editor = activate('es');
  editor.reply(2, { blocking: 1, reports: [{ url: 'página.html', findings: [finding] }] });
  await editor.run('a11y.auditChanged');
  assert.equal(editor.calls[0].args.at(-1), 'es');
  assert.match(editor.warnings[0], /panel Problemas/);
  assert.match(editor.diagnostics.get(uri('página.html').href)[0].message, /corrección/);
});
