import type { DetailPage, Page } from './routes';

export interface Link {
  label: string;
  to: Page | `https://${string}`;
  hash?: string;
}

export interface Section {
  id?: string;
  title: string;
  body?: string;
  code?: string;
  links?: Link[];
}

export interface Article {
  title: string;
  intro: string;
  sections: Section[];
  action?: Link;
}

export interface Copy {
  ui: {
    skip: string;
    nav: string;
    languages: string;
    start: string;
    capabilities: string;
    docs: string;
    standards: string;
    coverage: string;
    line: string;
    project: string;
    accessibility: string;
    sitemap: string;
    changes: string;
    license: string;
    report: string;
    copy: string;
    copied: string;
    copyError: string;
    codeLabel: string;
    contents: string;
  };
  home: {
    location: string;
    title: [string, string];
    intro: string;
    start: string;
    proofs: string[];
    projectTitle: string;
    projectIntro: string;
    projectLanguages: string;
    projectAction: string;
    demoTitle: string;
    demoIntro: string;
    before: string;
    after: string;
    beforeRatio: string;
    afterRatio: string;
    fail: string;
    pass: string;
    capabilitiesTitle: string;
    capabilitiesIntro: string;
    capabilities: { to: 'web' | 'documents' | 'apps'; title: string; status: string; text: string }[];
    audienceTitle: string;
    audiences: { title: string; body: string; link: Link }[];
    enterpriseTitle: string;
    enterpriseBody: string;
    enterpriseAction: string;
  };
  articles: Record<DetailPage, Article>;
}
