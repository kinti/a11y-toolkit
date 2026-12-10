import { defineConfig } from 'astro/config';
import astroA11y from '@astro-a11y/astro-integration';

const auditing = process.env.ACHANDER_WEBSITE_AUDIT === '1';

export default defineConfig({
  output: 'static',
  trailingSlash: 'ignore',
  i18n: {
    locales: ['es', 'en', 'gl'],
    defaultLocale: 'es',
    routing: { prefixDefaultLocale: false },
  },
  ...(process.env.ACHANDER_SITE_URL ? { site: process.env.ACHANDER_SITE_URL } : {}),
  ...(auditing ? {
    outDir: './test-results/site-audit',
    integrations: [astroA11y({ mode: 'strict', failOnBuild: true })],
  } : {}),
});
