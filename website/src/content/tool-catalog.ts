import englishReadme from '../../../README.md?raw';
import spanishReadme from '../../../README.es.md?raw';
import type { Language } from './routes';

const galicianGroups: Record<string, string> = {
  'Auditoría': 'Auditoría',
  'Localizar': 'Localización',
  'Pruebas a ciegas': 'Probas a cegas',
  'Corrección y contraste': 'Corrección e contraste',
  'Documentar': 'Informes e declaracións',
  'Regresiones': 'Regresións',
  'Referencia y validación': 'Referencia e validación',
  'Interacciones': 'Interaccións',
  'Cobertura y evidencia': 'Cobertura e evidencias',
  'Diagnóstico': 'Diagnóstico',
};

const galicianDescriptions: Record<string, string> = {
  a11y_audit_url: 'Auditoría rápida dun HTML ou dun enderezo web.',
  a11y_audit_dom: 'Auditoría dunha páxina renderizada no navegador.',
  a11y_audit_pdf: 'Cribado estrutural de documentos PDF.',
  a11y_docx_screen: 'Cribado estrutural de documentos DOCX.',
  a11y_locate: 'Localiza un elemento polo seu nome accesible.',
  a11y_journey_verdict: 'Avalía as dificultades dun percorrido feito a cegas.',
  a11y_autofix: 'Aplica correccións deterministas que se poden verificar.',
  a11y_patches: 'Garda un conxunto de correccións selado con SHA-256.',
  a11y_contrast_pair: 'Mide a relación de contraste e os limiares por criterio.',
  a11y_contrast_image: 'Mide o contraste de texto sobre unha imaxe.',
  a11y_contrast_dom: 'Mide o contraste dun elemento no navegador.',
  a11y_suggest_color: 'Atopa a cor máis próxima que chega ao limiar.',
  a11y_generate_declaration: 'Prepara un borrador de declaración de accesibilidade.',
  a11y_generate_vpat: 'Prepara un borrador VPAT 2.5 na edición WCAG.',
  a11y_generate_openacr: 'Prepara un borrador OpenACR en YAML.',
  a11y_badge: 'Xera unha insignia SVG coa puntuación e o seu alcance.',
  a11y_snapshot: 'Garda unha captura de accesibilidade e a orde de tabulación.',
  a11y_diff: 'Compara dúas capturas de accesibilidade.',
  a11y_diff_urls: 'Compara a accesibilidade de dous enderezos web.',
  a11y_aria_live_snippet: 'Xera un script para seguir mensaxes de aria-live.',
  a11y_criterion: 'Explica un criterio WCAG.',
  a11y_html_validate: 'Valida o HTML co comprobador W3C Nu.',
  a11y_keyboard: 'Busca trampas de teclado e comproba as ligazóns de salto.',
  a11y_forms: 'Comproba os erros dun formulario.',
  a11y_hover: 'Comproba se se pode pechar o contido que aparece co punteiro.',
  a11y_reflow: 'Comproba a redistribución a 320 píxeles CSS.',
  a11y_scroll: 'Revisa o desprazamento infinito, en modo pasivo por defecto.',
  a11y_sr_transcript: 'Transcribe a árbore de accesibilidade do navegador.',
  a11y_reduced_motion: 'Comproba a preferencia prefers-reduced-motion.',
  a11y_forced_colors: 'Detecta posibles problemas coas cores forzadas.',
  a11y_vtt_check: 'Comproba os subtítulos WebVTT.',
  a11y_evidence: 'Prepara un paquete de evidencias verificable.',
  a11y_disprove: 'Volve comprobar os achados dunha auditoría.',
  a11y_ledger: 'Garda o historial da cobertura entre auditorías.',
  a11y_wcag3_preview: 'Relaciona os achados co borrador WCAG 3, sen puntuación.',
  a11y_scope: 'Propón o alcance e a aplicabilidade para revisar.',
  a11y_oracle: 'Rexistra as respostas ás preguntas do motor e as súas evidencias.',
  a11y_route: 'Propón as comprobacións segundo o obxectivo ou a páxina.',
  'audit-page': 'Audita unha páxina e prepara probas de teclado, lector de pantalla e zoom.',
  'fix-contrast': 'Busca e aplica unha cor que acade o contraste medido.',
  'pre-deploy-check': 'Audita unha páxina e compáraa cunha captura gardada.',
  'declaration-eaa': 'Prepara un borrador de declaración para revisión humana.',
  'blindfold-task': 'Intenta unha tarefa con nomes accesibles e teclado e rexistra as dificultades.',
};

export const catalogCopy = {
  es: { title: 'Herramientas MCP y prompts.', intro: 'El catálogo del servidor MCP de Achander. Cada herramienta enlaza a su referencia de parámetros y resultados.', setup: 'Configurar el servidor MCP', prompts: 'Prompts de trabajo', count: (tools: number, prompts: number) => `${tools} herramientas MCP y ${prompts} prompts` },
  en: { title: 'MCP tools and prompts.', intro: 'The Achander MCP server catalogue. Each tool links to its parameter and output reference.', setup: 'Set up the MCP server', prompts: 'Workflow prompts', count: (tools: number, prompts: number) => `${tools} MCP tools and ${prompts} prompts` },
  gl: { title: 'Ferramentas MCP e prompts.', intro: 'O catálogo do servidor MCP de Achander. Cada ferramenta enlaza á súa referencia de parámetros e resultados.', setup: 'Configurar o servidor MCP', prompts: 'Prompts de traballo', count: (tools: number, prompts: number) => `${tools} ferramentas MCP e ${prompts} prompts` },
};

export function toolCatalog(language: Language) {
  const readme = language === 'en' ? englishReadme : spanishReadme;
  const toolRows = [...readme.matchAll(/^\| \[\x60(a11y_[a-z0-9_]+)\x60\]\((docs\/tools\.md#[a-z0-9_]+)\) \| (.+?) \| (.+?) \|$/gm)];
  const promptTable = readme.split(/^### (?:The|Los) \d+ prompts$/m)[1]?.split(/^## /m)[0] ?? '';
  const prompts = [...promptTable.matchAll(/^\| \x60([a-z-]+)\x60 \| (.+?) \|$/gm)];
  if (toolRows.length === 0 || prompts.length === 0) throw new Error('Missing MCP catalogue in README');

  const describe = (name: string, text: string) => {
    if (language === 'gl' && !galicianDescriptions[name]) {
      throw new Error(`Missing Galician catalogue text for ${name}`);
    }
    return language === 'gl' ? galicianDescriptions[name] : text.replaceAll('\x60', '');
  };

  const groups = new Map<string, { name: string; path: string; description: string }[]>();
  for (const [, name, path, sourceGroup, description] of toolRows) {
    const group = language === 'gl' ? galicianGroups[sourceGroup] ?? sourceGroup : sourceGroup;
    const entries = groups.get(group) ?? [];
    entries.push({ name, path, description: describe(name, description) });
    groups.set(group, entries);
  }
  return {
    groups,
    toolCount: toolRows.length,
    prompts: prompts.map(([, name, description]) => ({ name, description: describe(name, description) })),
  };
}
