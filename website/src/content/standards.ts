import { source, type Language } from './routes';
import type { Article } from './types';

const standardsMap = `${source}/docs/standards-coverage.md` as const;
const tools = `${source}/docs/tools.md` as const;
const evidence = `${source}/docs/evidence-pack-schema.md` as const;
const en301549 = 'https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf';
const rgaa = 'https://accessibilite.numerique.gouv.fr/';
const section508 = 'https://www.access-board.gov/508/';
const eaa = 'https://www.boe.es/buscar/act.php?id=BOE-A-2023-11022';
const rd1112 = 'https://www.boe.es/buscar/act.php?id=BOE-A-2018-12699';
const act = 'https://www.w3.org/WAI/standards-guidelines/act/rules/about/';

const commands = {
  es: {
    wcag: 'achander audit --file pagina.html --lang es > auditoria.json',
    en: 'achander audit --url https://example.com --standard en301549 --lang es > auditoria-en.json\nachander scope auditoria-en.json --standard en301549 --target web --lang es -o alcance-en.json',
    rgaa: 'achander audit --url https://example.com --standard rgaa --lang es > auditoria-rgaa.json\nachander scope auditoria-rgaa.json --standard rgaa --lang es -o alcance-rgaa.json',
    eaa: 'achander declaration --entity "Entidad de ejemplo" --url https://example.com --framework eaa --status partial --lang es --output borrador.html',
    draft: 'achander evidence auditoria.json -o evidencias.json\nachander openacr evidencias.json --product "Producto de ejemplo" --lang es -o borrador-openacr.yaml',
  },
  en: {
    wcag: 'achander audit --file page.html > audit.json',
    en: 'achander audit --url https://example.com --standard en301549 > audit-en.json\nachander scope audit-en.json --standard en301549 --target web -o scope-en.json',
    rgaa: 'achander audit --url https://example.com --standard rgaa > audit-rgaa.json\nachander scope audit-rgaa.json --standard rgaa -o scope-rgaa.json',
    eaa: 'achander declaration --entity "Example organization" --url https://example.com --framework eaa --status partial --output draft.html',
    draft: 'achander evidence audit.json -o evidence.json\nachander openacr evidence.json --product "Example product" -o draft-openacr.yaml',
  },
};

export const frameworkIds = ['wcag', 'en-301-549', 'rgaa', 'eaa', 'section-508'] as const;
export type Framework = (typeof frameworkIds)[number];

export const frameworkNames: Record<Framework, string> = {
  wcag: 'WCAG 2.2',
  'en-301-549': 'EN 301 549',
  rgaa: 'RGAA',
  eaa: 'EAA',
  'section-508': 'Section 508',
};

export const standards: Record<Language, Article> = {
  es: {
    title: 'Estándares y normativa.',
    intro: 'Escoge el marco de tu auditoría. Achander comprueba señales WCAG, relaciona hallazgos con cláusulas EN o criterios RGAA y conserva la evidencia para revisar la aplicabilidad y la conformidad.',
    sections: [
      { id: 'wcag', title: 'WCAG 2.2 A y AA', body: 'Es la base de la auditoría. La salida identifica el criterio, el hallazgo, la corrección y qué queda por medir. Hay al menos una señal automatizada para 50 de los 55 criterios A y AA. El paquete de evidencias recoge los 55 y el estado de cada uno.', code: commands.es.wcag, links: [{ label: 'Cobertura, método y resultados', to: 'coverage' }, { label: 'WCAG 2.2 en el W3C (inglés)', to: 'https://www.w3.org/TR/WCAG22/' }] },
      { id: 'en-301-549', title: 'EN 301 549', body: 'El perfil del motor referencia EN 301 549 V4.1.1. Añade a cada hallazgo la referencia de la cláusula 9 para web, 10 para documentos no web u 11 para software no web. El alcance identifica cláusulas y familias pendientes de revisión. Elegir un destino de alcance permite organizar la revisión de ese tipo de activo.', code: commands.es.en, links: [{ label: 'Texto de EN 301 549 en ETSI (inglés)', to: en301549 }, { label: 'Correspondencias del motor (inglés)', to: standardsMap }] },
      { id: 'rgaa', title: 'RGAA 4.1 · Francia', body: 'El perfil relaciona los hallazgos WCAG con los números de criterio del referencial francés. El alcance incorpora los 106 criterios de los 13 temas del RGAA, con sus referencias al catálogo oficial, para preparar la revisión criterio a criterio.', code: commands.es.rgaa, links: [{ label: 'Referencial oficial RGAA (francés)', to: rgaa }] },
      { id: 'eaa', title: 'Acta Europea de Accesibilidad · EAA', body: 'La Directiva (UE) 2019/882 trata la accesibilidad de determinados productos y servicios. Para preparar la evaluación técnica, usa el perfil EN y el alcance aplicable al activo. El motor genera borradores con los marcos eaa y rd1112. El estado lo aporta quien evalúa. En España, la Ley 11/2023 y el Real Decreto 1112/2018 corresponden a ámbitos distintos.', code: commands.es.eaa, links: [{ label: 'Ley 11/2023 en el BOE', to: eaa }, { label: 'Real Decreto 1112/2018 en el BOE', to: rd1112 }, { label: 'Generador de declaraciones (inglés)', to: `${tools}#a11y_generate_declaration` }] },
      { id: 'section-508', title: 'Section 508 · Estados Unidos', body: 'Para la revisión federal, el núcleo abierto aporta evidencia sobre condiciones WCAG y genera borradores VPAT en edición WCAG y OpenACR. El evaluador incorpora su juicio y el alcance federal que corresponda. El procedimiento específico de evaluación GSA de Section 508 se ofrece en la capa profesional.', code: commands.es.draft, links: [{ label: 'Section 508 en el U.S. Access Board (inglés)', to: section508 }, { label: 'Formato y verificación de evidencias (inglés)', to: evidence }, { label: 'Achander Enterprise', to: 'enterprise' }] },
      { id: 'act', title: 'Reglas ACT del W3C', body: 'Las reglas ACT describen pruebas concretas de accesibilidad. Publicamos resultados automáticos y asistidos sobre casos del W3C, con la versión del corpus y el navegador de cada prueba.', links: [{ label: 'Resultados ACT y comparativas', to: 'coverage' }, { label: 'Qué son las reglas ACT (inglés)', to: act }] },
    ],
  },
  en: {
    title: 'Standards and regulations.',
    intro: 'Choose the framework for your audit. Achander tests WCAG conditions, maps findings to EN clauses or RGAA criteria, and preserves evidence for applicability and conformance review.',
    sections: [
      { id: 'wcag', title: 'WCAG 2.2 A and AA', body: 'WCAG is the basis of the audit. The report identifies the criterion, finding, fix and checks still to run. At least one automated signal covers 50 of the 55 A and AA criteria. The evidence pack records all 55 and their individual status.', code: commands.en.wcag, links: [{ label: 'Coverage, method and results', to: 'coverage' }, { label: 'WCAG 2.2 at W3C', to: 'https://www.w3.org/TR/WCAG22/' }] },
      { id: 'en-301-549', title: 'EN 301 549', body: 'The engine references EN 301 549 V4.1.1. Findings carry the relevant reference under clause 9 for web, 10 for non-web documents or 11 for non-web software. The scope report identifies clauses and families that need further review. The target option organizes the scope by asset type.', code: commands.en.en, links: [{ label: 'EN 301 549 at ETSI', to: en301549 }, { label: 'Engine standards mappings', to: standardsMap }] },
      { id: 'rgaa', title: 'RGAA 4.1 · France', body: 'This profile maps WCAG findings to criteria in the French framework. The scope includes all 106 criteria across 13 topics, with references to the official catalogue for criterion-by-criterion review.', code: commands.en.rgaa, links: [{ label: 'Official RGAA framework (French)', to: rgaa }] },
      { id: 'eaa', title: 'European Accessibility Act · EAA', body: 'Directive (EU) 2019/882 concerns the accessibility of certain products and services. Use the EN profile and relevant scope for the technical evaluation. The engine produces drafts using the eaa and rd1112 frameworks. The evaluator supplies the status. Spanish Law 11/2023 and Royal Decree 1112/2018 cover different areas.', code: commands.en.eaa, links: [{ label: 'Spanish Law 11/2023 (Spanish)', to: eaa }, { label: 'Royal Decree 1112/2018 (Spanish)', to: rd1112 }, { label: 'Statement generator', to: `${tools}#a11y_generate_declaration` }] },
      { id: 'section-508', title: 'Section 508 · United States', body: 'The open core supplies evidence for WCAG conditions and produces draft WCAG-edition VPAT and OpenACR reports. An evaluator applies their judgement and the relevant federal scope. The dedicated GSA Section 508 evaluation workflow is available through professional services.', code: commands.en.draft, links: [{ label: 'Section 508 at the U.S. Access Board', to: section508 }, { label: 'Evidence format and verification', to: evidence }, { label: 'Achander Enterprise', to: 'enterprise' }] },
      { id: 'act', title: 'W3C ACT Rules', body: 'ACT Rules describe specific accessibility tests. We publish automated and assisted results on W3C cases, with the corpus version and browser used for each test.', links: [{ label: 'ACT results and benchmarks', to: 'coverage' }, { label: 'About W3C ACT Rules', to: act }] },
    ],
  },
  gl: {
    title: 'Estándares e normativa.',
    intro: 'Escolle o marco da auditoría. Achander comproba condicións das WCAG, relaciona os achados con cláusulas EN ou criterios RGAA e conserva as evidencias para revisar a aplicabilidade e a conformidade.',
    sections: [
      { id: 'wcag', title: 'WCAG 2.2 A e AA', body: 'É a base da auditoría. O informe indica o criterio, o achado, como corrixilo e que queda por medir. Hai polo menos un sinal automatizado para 50 dos 55 criterios A e AA. O paquete de evidencias recolle os 55 e o estado de cada un.', code: commands.es.wcag, links: [{ label: 'Cobertura, método e resultados', to: 'coverage' }, { label: 'WCAG 2.2 no W3C (inglés)', to: 'https://www.w3.org/TR/WCAG22/' }] },
      { id: 'en-301-549', title: 'EN 301 549', body: 'O perfil do motor referencia EN 301 549 V4.1.1. Engade a cada achado a referencia da cláusula 9 para web, 10 para documentos non web ou 11 para software non web. O alcance identifica as cláusulas e familias pendentes de revisión. Podes organizalo segundo o tipo de activo.', code: commands.es.en, links: [{ label: 'Texto de EN 301 549 en ETSI (inglés)', to: en301549 }, { label: 'Correspondencias do motor (inglés)', to: standardsMap }] },
      { id: 'rgaa', title: 'RGAA 4.1 · Francia', body: 'O perfil relaciona os achados WCAG cos números de criterio do referencial francés. O alcance recolle os 106 criterios dos 13 temas do RGAA, con referencias ao catálogo oficial para preparar a revisión criterio a criterio.', code: commands.es.rgaa, links: [{ label: 'Referencial oficial RGAA (francés)', to: rgaa }] },
      { id: 'eaa', title: 'Acta Europea de Accesibilidade · EAA', body: 'A Directiva (UE) 2019/882 trata a accesibilidade de determinados produtos e servizos. Para preparar a avaliación técnica, usa o perfil EN e o alcance aplicable ao activo. O motor xera borradores cos marcos eaa e rd1112. Quen avalía achega o estado. En España, a Lei 11/2023 e o Real decreto 1112/2018 teñen ámbitos distintos.', code: commands.es.eaa, links: [{ label: 'Lei 11/2023 no BOE (castelán)', to: eaa }, { label: 'Real decreto 1112/2018 no BOE (castelán)', to: rd1112 }, { label: 'Xerador de declaracións (inglés)', to: `${tools}#a11y_generate_declaration` }] },
      { id: 'section-508', title: 'Section 508 · Estados Unidos', body: 'Para a revisión federal, o núcleo aberto achega evidencias sobre condicións WCAG e xera borradores VPAT na edición WCAG e OpenACR. Quen avalía aplica o seu criterio e o alcance federal que corresponda. O procedemento de avaliación GSA específico da Section 508 ofrécese na capa profesional.', code: commands.es.draft, links: [{ label: 'Section 508 no U.S. Access Board (inglés)', to: section508 }, { label: 'Formato e verificación de evidencias (inglés)', to: evidence }, { label: 'Achander Enterprise', to: 'enterprise' }] },
      { id: 'act', title: 'Regras ACT do W3C', body: 'As regras ACT describen probas concretas de accesibilidade. Publicamos os resultados automáticos e asistidos nos casos do W3C, coa versión do corpus e o navegador de cada proba.', links: [{ label: 'Resultados ACT e comparativas', to: 'coverage' }, { label: 'Que son as regras ACT (inglés)', to: act }] },
    ],
  },
};
