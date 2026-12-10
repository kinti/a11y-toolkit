export const languages = ['es', 'en', 'gl'] as const;
export type Language = (typeof languages)[number];

export const languageNames: Record<Language, string> = {
  es: 'Español',
  en: 'English',
  gl: 'Galego',
};

export const paths = {
  home: { es: '/', en: '/en', gl: '/gl' },
  start: { es: '/empezar', en: '/en/get-started', gl: '/gl/comezar' },
  capabilities: { es: '/capacidades', en: '/en/capabilities', gl: '/gl/capacidades' },
  web: { es: '/capacidades/web', en: '/en/capabilities/web', gl: '/gl/capacidades/web' },
  documents: { es: '/capacidades/documentos', en: '/en/capabilities/documents', gl: '/gl/capacidades/documentos' },
  apps: { es: '/capacidades/apps', en: '/en/capabilities/apps', gl: '/gl/capacidades/apps' },
  docs: { es: '/documentacion', en: '/en/docs', gl: '/gl/documentacion' },
  tools: { es: '/herramientas', en: '/en/tools', gl: '/gl/ferramentas' },
  standards: { es: '/estandares', en: '/en/standards', gl: '/gl/estandares' },
  coverage: { es: '/cobertura', en: '/en/coverage', gl: '/gl/cobertura' },
  line: { es: '/libre-y-de-pago', en: '/en/free-and-paid', gl: '/gl/libre-e-de-pago' },
  project: { es: '/proyecto', en: '/en/about', gl: '/gl/proxecto' },
  enterprise: { es: '/enterprise', en: '/en/enterprise', gl: '/gl/enterprise' },
  accessibility: { es: '/accesibilidad', en: '/en/accessibility', gl: '/gl/accesibilidade' },
  sitemap: { es: '/mapa-del-sitio', en: '/en/sitemap', gl: '/gl/mapaweb' },
} as const;

export type Page = keyof typeof paths;
export type DetailPage = Exclude<Page, 'home' | 'tools'>;

export const repository = 'https://github.com/kinti/achander';
export const source = `${repository}/blob/main`;
export const contrastCommand = 'uvx --from a11y-toolkit achander pair "#aaa" "#fff"';
