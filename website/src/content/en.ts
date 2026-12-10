import { contrastCommand, repository, source } from './routes';
import { standards } from './standards';
import type { Copy } from './types';

export default {
  ui: {
    skip: 'Skip to content', nav: 'Main navigation', languages: 'Languages', start: 'Get started',
    capabilities: 'Capabilities', docs: 'Documentation', standards: 'Standards', coverage: 'Coverage', line: 'Free and paid', project: 'About',
    accessibility: 'Website accessibility', sitemap: 'Site map', changes: 'Changelog', license: 'License',
    report: 'Report an issue', copy: 'Copy', copied: 'Command copied.',
    copyError: 'Select the command to copy it.', codeLabel: 'Terminal command',
    contents: 'On this page',
  },
  home: {
    location: 'Built in Galicia, Spain',
    title: ['Web accessibility', 'evaluation.'],
    intro: 'Achander is an open engine for finding accessibility barriers, explaining how to fix them and running the check again. Spanish is our working language, and the engine reports in Spanish and English.',
    start: 'Run your first check',
    proofs: ['Over 23 years of experience', 'MIT license', 'Zero telemetry'],
    projectTitle: 'Who builds Achander',
    projectIntro: 'We are a group of digital accessibility specialists from Galicia. We got tired of relying on other people’s tools to check our own work. We wrote Achander so we could read the rule behind a finding, repeat the test and fix the engine when we needed to.',
    projectLanguages: 'Spanish is how we work. We want people who audit in Galician, Portuguese, Catalan and other Romance languages to be able to review and explain findings in their own language too.',
    projectAction: 'About the project',
    demoTitle: 'A finding you can reproduce.',
    demoIntro: 'Light gray #aaa on white measures 2.32:1. Achander suggests #767676. Run the check again and you get 4.54:1, enough for normal text under WCAG AA.',
    before: 'Before', after: 'After', beforeRatio: '2.32:1', afterRatio: '4.54:1',
    fail: 'Below AA', pass: 'Meets AA',
    capabilitiesTitle: 'From the web to other screens',
    capabilitiesIntro: 'Today we evaluate websites, screen PDF and DOCX files and check WebVTT captions. We are working toward tests that can be repeated after changes to native apps and other interfaces.',
    capabilities: [
      { to: 'web', title: 'Web audits', status: 'Available', text: 'Audit HTML and rendered pages. Work through a form with the keyboard or check whether focus disappeared after a change.' },
      { to: 'documents', title: 'Documents', status: 'Screening available', text: 'Start with the structure of a PDF or DOCX. The next step is finding which problems recur across a collection.' },
      { to: 'apps', title: 'Apps', status: 'Roadmap', text: 'We want to make it possible to repeat a task on iOS and Android and record what happens on each screen.' },
    ],
    audienceTitle: 'What do you need to do?',
    audiences: [
      { title: 'Ship without new barriers', body: 'Run a check in CI and see what the latest change introduced.', link: { label: 'Get started with CI', to: 'start', hash: 'ci' } },
      { title: 'Review an audit', body: 'See what was measured, inspect the evidence, and check what still needs review.', link: { label: 'Explore coverage', to: 'coverage' } },
      { title: 'Look after a document collection', body: 'Start with a sample and look for problems that recur in files from the same source.', link: { label: 'See document checks', to: 'documents' } },
      { title: 'Build Achander into your product', body: 'Run the engine against your own assets and keep the results in your system.', link: { label: 'See the free and paid line', to: 'line' } },
    ],
    enterpriseTitle: 'From the free engine to the service that answers',
    enterpriseBody: 'Achander is free and will stay free. Document portfolio operation, maintenance with an SLA and signed attestation are sold by Achander, the company that develops the engine and runs it in production.',
    enterpriseAction: 'Achander in your organization',
  },
  articles: {
    standards: standards.en,
    start: {
      title: 'Run your first check.',
      intro: 'Start in a terminal with uv. If Achander is already installed, you can invoke the command directly.',
      sections: [
        { id: 'terminal', title: 'Measure contrast', body: 'Try light gray on white. Achander returns the ratio and suggests a color that reaches AA for normal text.', code: contrastCommand },
        { id: 'audit', title: 'Audit a page', body: 'Install the package and audit a URL. To audit local HTML, pass --file instead.', code: 'uv tool install a11y-toolkit\nachander audit --url https://example.com' },
        { id: 'standards', title: 'Choose an evaluation framework', body: 'Include EN 301 549 clauses or RGAA references in the report. The guide also covers the work for the EAA, Spanish Royal Decree 1112/2018 and Section 508.', code: 'achander audit --url https://example.com --standard en301549\nachander audit --url https://example.com --standard rgaa', links: [{ label: 'Standards and regulations guide', to: 'standards' }] },
        { id: 'mcp', title: 'Connect your coding agent', body: 'Register the MCP server over stdio. Once connected, ask the agent to measure a pair of colors or audit a test page.', code: 'uvx --from a11y-toolkit a11y-toolkit-mcp', links: [{ label: 'Setup by client', to: `${source}/docs/clients.md` }] },
        { id: 'ci', title: 'Catch regressions in CI', body: 'Keep a baseline and check which findings each change introduces. There is a GitHub Actions example in the repository.', links: [{ label: 'CI example', to: `${source}/examples/action-a11y-watch` }] },
      ],
      action: { label: 'Read the documentation', to: 'docs' },
    },
    capabilities: {
      title: 'What Achander can check.',
      intro: 'Web is the foundation of the engine. Document screening is available now. Native app tests are on the roadmap.',
      sections: [
        { title: 'Web audits', body: 'Inspect HTML and rendered pages, test keyboard behavior and focus, and keep enough evidence to repeat a check.', links: [{ label: 'See web checks', to: 'web' }] },
        { title: 'Documents', body: 'Structural screening for PDF and DOCX, and initial checks for WebVTT captions.', links: [{ label: 'See document checks', to: 'documents' }] },
        { title: 'Apps', body: 'Planned native testing for iOS and Android, with evidence from each step of a journey.', links: [{ label: 'See the app roadmap', to: 'apps' }] },
      ],
    },
    web: {
      title: 'Test what happens on the web.',
      intro: 'Start with HTML. Open a browser when you need to measure the rendered page or see what happens when someone interacts with it.',
      sections: [
        { id: 'html', title: 'HTML and rendered audits', body: 'Audit a file, URL or sample of pages. Use Playwright to examine contrast, target size, frames and focus after CSS and JavaScript have run.', code: 'achander audit --url https://example.com --pages 5\nachander dom https://example.com > rendered.json', links: [{ label: 'Browser setup and recipes', to: `${source}/docs/cookbook.md` }] },
        { id: 'interaction', title: 'Keyboard, focus and interactions', body: 'Look for keyboard traps, check reflow at 320 pixels and test patterns such as dialogs, tabs and comboboxes. The catalogue also covers forms, scrolling, reduced motion and forced colors. Run form tests in an environment that can receive submissions.', code: 'achander kbd https://example.com\nachander reflow https://example.com\nachander patterns https://example.com', links: [{ label: 'Interaction tools', to: 'tools' }] },
        { id: 'contrast', title: 'Contrast on text, photos and gradients', body: 'Measure a pair of colors or sample pixels behind rendered text. The report shows the area affected and the cases that need inspection.', code: 'achander contrast-dom https://example.com --selector "h1"' },
        { id: 'journeys', title: 'Journeys and the accessibility tree', body: 'Record focus and live-region announcements during a task. With blindfold-task, a coding agent attempts the journey using the accessibility tree and records friction for review. Complete the evaluation with people who use assistive technology.', code: 'achander trace https://example.com --script journey.json --capture-dialog-state -o after.json', links: [{ label: 'Worked example of a journey', to: `${source}/docs/journey-example.md` }] },
        { id: 'regressions', title: 'Regressions across releases and browsers', body: 'Repeat the same journey before and after a change with matching capture conditions. Comparing Chromium, Firefox and WebKit can reveal behavior specific to one browser.', code: 'achander engines https://example.com --engines chromium,firefox,webkit\nachander trace diff before.json after.json --gate-dialog-state', links: [{ label: 'Regression testing in CI', to: 'start', hash: 'ci' }, { label: 'Coverage and validation', to: 'coverage' }] },
      ],
      action: { label: 'Run your first check', to: 'start' },
    },
    documents: {
      title: 'Start with the structure.',
      intro: 'Achander screens PDF and DOCX files. Use the report to decide what to fix at the source and what to review by hand.',
      sections: [
        { title: 'PDF', body: 'Check for tags, title, language, and a text layer, among other signals. Screening accepts files up to 30 MB. PDF/UA validation calls for additional checks.', code: 'achander pdf report.pdf' },
        { title: 'Word documents', body: 'DOCX screening checks headings, language, tables, links and image alternatives. Use the findings to fix the source document before exporting it.', code: 'python -m a11y_toolkit.a11ydocx report.docx' },
        { title: 'WebVTT captions', body: 'Check empty cues, reading speed, overlaps and coverage when the duration is known. Review the track with the media to check that the text represents what you hear.', code: 'achander vtt https://example.com/captions.vtt --duration 90' },
        { title: 'Document scope in EN 301 549', body: 'Clause 10 covers non-web documents. Choose the documents target when preparing the EN scope. Structural checks on PDFs and DOCX files provide evidence specific to each format.', links: [{ label: 'EN 301 549 and evaluation targets', to: 'standards', hash: 'en-301-549' }] },
        { title: 'Document collections', body: 'The achander.com document pilot starts with a sample, groups recurring findings, and looks for the template or generator that produced them.', links: [{ label: 'See the free and paid line', to: 'line' }] },
      ],
    },
    apps: {
      title: 'A task from start to finish.',
      intro: 'Native iOS and Android checks are on the roadmap. You can already audit the web portion of an app.',
      sections: [
        { title: 'Record what happened', body: 'We want to record which control receives focus, what assistive technology announces, and which step stops someone from finishing.' },
        { title: 'Repeat after a change', body: 'A test should identify the app version, device, and settings so another team can run it again.' },
        { title: 'Start with a real task', body: 'A sign-in flow or a real form gives the work a clearer starting point than a list of screens.', links: [{ label: 'See available web checks', to: 'web' }] },
      ],
    },
    docs: {
      title: 'Achander documentation.',
      intro: 'Guides for installing the engine, auditing a website and checking a fix. Reports are available in English and Spanish.',
      sections: [
        { title: 'Install and run an audit', body: 'Try a command with uv, set up the MCP server, or add a check to CI.', links: [{ label: 'Getting started', to: 'start' }, { label: 'Command cookbook', to: `${source}/docs/cookbook.md` }] },
        { title: 'Read an audit report', body: 'Each finding identifies the WCAG criterion, severity and how to fix it. The not_measured field lists the criteria outside the scope of that run.', links: [{ label: 'Explore coverage', to: 'coverage' }] },
        { id: 'tools', title: 'Tools and clients', body: 'Browse the MCP catalogue, workflow prompts and parameters, and connect the server to your client.', links: [{ label: 'MCP catalogue and prompts', to: 'tools' }, { label: 'Setup by client', to: `${source}/docs/clients.md` }] },
        { id: 'standards', title: 'Standards and regulations', body: 'Find commands for WCAG 2.2, EN 301 549 and RGAA, evidence workflows for the EAA and Section 508, and W3C ACT test results.', links: [{ label: 'Open the standards guide', to: 'standards' }] },
        { id: 'evidence', title: 'Evidence and integration', body: 'The pack includes the original reports and status for all 55 WCAG A and AA criteria. Verify the SHA-256 seal before review. Use SARIF and EARL to pass results to other tools.', code: 'achander evidence audit.json -o evidence.json', links: [{ label: 'Evidence schema and verification', to: `${source}/docs/evidence-pack-schema.md` }, { label: 'Interchange formats', to: `${source}/docs/interop.md` }] },
      ],
    },
    coverage: {
      title: 'Coverage and validation.',
      intro: 'Coverage depends on which checks you run. The report shows what was measured and what is still open.',
      sections: [
        { title: 'WCAG 2.2', body: 'There is at least one automated signal for 50 of the 55 A and AA criteria. Each signal checks one condition within a criterion. A conformance evaluation also needs scope and review of the remaining checks.', links: [{ label: 'Standards and mappings', to: `${source}/docs/standards-coverage.md` }] },
        { title: 'W3C ACT tests', body: 'On the published set of 694 cases, the automatic run completed 34 of 37 approved rules and detected 213 of 224 expected failures. With 23 verified answers for cases requiring judgement, the assisted run completed all 37 and detected all 224 expected failures in that sample.', links: [{ label: 'Automatic report (Spanish)', to: `${source}/docs/act-report-summary.md` }, { label: 'Assisted report', to: `${source}/docs/act-oracle-review.md` }] },
        { title: 'Roles in Web Platform Tests', body: 'On the pinned corpus, the role diagnostic matched 219 of 219 HTML-AAM subtests in WebKit, 212 of 219 in Chromium, and all 8 Core-AAM subtests in both browsers.', links: [{ label: 'Pinned corpus and browser results', to: `${source}/docs/PRECISION.md#11-computed-roles-from-html-aam-and-core-aam` }] },
        { title: 'Compare results', body: 'Read how the axe-core comparison was run, inspect the results, and see which cases need a closer look.', links: [{ label: 'Reproducible benchmark', to: `${source}/bench` }] },
      ],
    },
    project: {
      title: 'The Achander project.',
      intro: 'We are digital accessibility specialists from Galicia, Spain. We built the engine we wanted beside us when we had to explain where a website was going wrong and check whether the fix worked.',
      sections: [
        { title: 'Over 23 years of accessibility work', body: 'Achander grew out of the work of Jesús Quintana Fernández, who has been auditing websites since 2003. That year he launched quinti.net, where he wrote in Spanish about web accessibility, standards and information architecture.', links: [{ label: 'Jesús Quintana’s background and archive (Spanish)', to: 'https://jquin.net/' }] },
        { title: 'Why we wrote our own engine', body: 'We got tired of depending on other people’s tools to check our work. We wanted to read the rule behind a finding, reproduce it and change the engine if the test showed we had it wrong. We publish the evaluation code under the MIT license. The core uses the Python standard library.', links: [{ label: 'Achander source code', to: repository }, { label: 'See coverage and comparisons', to: 'coverage' }] },
        { title: 'Spanish and other Romance languages', body: 'We write findings and fixes in Spanish so that the people doing the work can use the report. The engine currently reports in Spanish and English. This website is also available in Galician. We want to extend the engine’s language coverage to Galician, Portuguese, Catalan and other Romance languages.', links: [{ label: 'Contribute a translation to the engine', to: `${source}/docs/i18n.md` }] },
        { title: 'Beyond websites', body: 'The engine can already evaluate websites, screen PDF and DOCX files, and check WebVTT captions. Our first goal for native apps is to repeat a task on iOS and Android and record what happens on each screen. We plan to follow the same method for other formats and devices.', links: [{ label: 'See capabilities and roadmap', to: 'capabilities' }] },
      ],
    },
    line: {
      title: 'What is free and what is paid.',
      intro: 'Achander is an open engine under the MIT license. This page states exactly what you can use without paying and what we sell, so nobody has to guess.',
      sections: [
        { id: 'free', title: 'Free forever, with the fine print in the open', body: 'The complete engine ships under the MIT license: the 38 tools, the command line, the MCP server, reports in Spanish and English, PDF, DOCX and WebVTT caption screening, local evidence and the VPAT and accessibility statement drafts. No file limits, no telemetry, commercial use allowed. The MIT license cannot be revoked: what is free today will not stop being free.', links: [{ label: 'Read the license', to: `${source}/LICENSE` }, { label: 'Run your first test', to: 'start' }] },
        { id: 'paid', title: 'What we sell is not permission: it is accountability', body: 'Nobody pays for the right to use Achander. You pay for what an open repository cannot give you: running document portfolios (watching the document repository, tracing the failure to the template or generator that produces it, revalidating every new release), maintaining the engine with support and an SLA for those who embed it in a product, and signing attestations a third party can verify. All of that is sold by Achander, the company that develops the engine and runs it in production.', links: [{ label: 'Visit achander.com', to: 'https://achander.com' }] },
        { id: 'ladder', title: 'Six rungs, one border', body: 'The border between free and paid is never how much you can compute: it is who answers for what was computed. The complete engine is Achander Open, free forever. Pro, Agency and Studio are the web monitoring plans of Achander. Documents adds a fixed-price pilot and an annual license per portfolio or publishing channel. Enterprise adds embedding in your product, annual engine maintenance and signed audit. Prices live on achander.com, not here.', links: [{ label: 'achander.com plans and services', to: 'https://achander.com' }] },
        { id: 'fork', title: 'What if I take the engine and do it myself?', body: 'You can: it is MIT and we will not chase anyone. Keep in mind what is not in the box: operating portfolios that keep publishing, continuous recalibration (the engine is fixed and re-measured every week; a private copy stays frozen on the day you made it), support with an SLA and the signature of a company that answers. If you need none of that, the engine is yours. If a tender or a client asks for someone who answers, that part is for sale.', links: [{ label: 'See coverage and validation', to: 'coverage' }] },
        { id: 'auditors', title: 'Do you audit? We want to work with you', body: 'The Achander auditor network works on the free engine: every audit keeps its own brand and signs its own reports, and the evidence is publicly verifiable. No sales commissions and no exclusivity.', links: [{ label: 'Auditor network on achander.com', to: 'https://achander.com' }] },
      ],
      action: { label: 'See plans and services on achander.com', to: 'https://achander.com' },
    },
    enterprise: {
      title: 'Achander in your organization.',
      intro: 'The engine is free. What an organization contracts is the operation, the maintenance and the signature. All of it is sold by achander.com, the company that develops Achander and runs it in production.',
      sections: [
        { title: 'Document portfolios', body: 'A fixed-price pilot over a representative sample of your documents and an annual license per portfolio or publishing channel: monitoring of new releases, recurring failures traced to the template or generator, and ordinary revalidations included.', links: [{ label: 'See the documents service', to: 'https://achander.com' }] },
        { title: 'Web monitoring', body: 'Scheduled audits, history and verifiable evidence on this same engine. Already in production.', links: [{ label: 'Visit achander.com', to: 'https://achander.com' }] },
        { title: 'Maintenance and embedding', body: 'For products that embed the engine: support, SLA and annual maintenance on the pinned version. The code that runs in your systems is the same code published under MIT.', links: [{ label: 'Engine source code', to: repository }] },
        { title: 'Expert review and signature', body: 'Signed attestations a third party can verify, reviewed by auditors with more than two decades of practice.', links: [{ label: 'Jesús Quintana’s background', to: 'https://jquin.net/' }] },
      ],
      action: { label: 'Talk to Achander', to: 'https://achander.com' },
    },
    accessibility: {
      title: 'Website accessibility.',
      intro: 'This site uses structured HTML, keyboard-accessible links, and visible focus. Change the page language in the header.',
      sections: [
        { title: 'Get around the site', body: 'The first link skips to the main content. You can select and copy terminal examples. Changing languages keeps you on the same page.' },
        { title: 'Report a barrier', body: 'If something prevents you from using the site, tell us the page and what you were trying to do. Share the browser or assistive technology if you are comfortable doing so.', links: [{ label: 'Report a barrier on GitHub', to: `${repository}/issues/new/choose` }] },
      ],
    },
    sitemap: {
      title: 'Site map.',
      intro: 'Every Achander page in English.',
      sections: [
        { title: 'Homepage and guides', links: [{ label: 'Homepage', to: 'home' }, { label: 'Get started', to: 'start' }, { label: 'Documentation', to: 'docs' }, { label: 'MCP tools and prompts', to: 'tools' }] },
        { title: 'Engine capabilities', links: [{ label: 'All capabilities', to: 'capabilities' }, { label: 'Web audits', to: 'web' }, { label: 'Documents', to: 'documents' }, { label: 'Apps', to: 'apps' }, { label: 'Standards and regulations', to: 'standards' }, { label: 'Coverage', to: 'coverage' }] },
        { title: 'Project and services', links: [{ label: 'The Achander project', to: 'project' }, { label: 'What is free and what is paid', to: 'line' }, { label: 'Achander in your organization', to: 'enterprise' }, { label: 'Website accessibility', to: 'accessibility' }] },
      ],
    },
  },
} satisfies Copy;
