import es from './es';
import en from './en';
import gl from './gl';
import { paths, type Language } from './routes';
import type { Copy, Link } from './types';

export const content: Record<Language, Copy> = { es, en, gl };

export function linkUrl(link: Link, language: Language): string {
  const url = link.to in paths ? paths[link.to as keyof typeof paths][language] : link.to;
  return link.hash ? `${url}#${link.hash}` : url;
}
