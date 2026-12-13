import { EN } from './translations/en.ts';
export type Language = 'ru' | 'en';
let language: Language = 'ru';
export const getLanguage = () => language;
export const getLocale = () => (language === 'ru' ? 'ru-RU' : 'en-US');
export const normalizeText = (s: string) => s.replace(/\s+/g, ' ').trim();
const rules = Object.entries(EN)
  .filter(([key]) => /\{\d+\}/.test(key))
  .map(([ru, en]) => {
    const parts = ru.split(/(\{\d+\})/);
    const ids: string[] = [];
    const pattern = parts
      .map((p) => {
        if (/^\{\d+\}$/.test(p)) {
          ids.push(p);
          return '(.+?)';
        }
        return p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      })
      .join('');
    return { regex: new RegExp('^' + pattern + '$'), en, ids };
  });
export function t(source: string): string {
  if (language === 'ru' || !source) return source;
  const key = normalizeText(source);
  let translated = EN[key];
  if (!translated)
    for (const rule of rules) {
      const match = key.match(rule.regex);
      if (match) {
        translated = rule.en.replace(/\{\d+\}/g, (id) =>
          t(match[rule.ids.indexOf(id) + 1]),
        );
        break;
      }
    }
  if (!translated) return source;
  return (
    (source.match(/^\s*/)?.[0] ?? '') +
    translated +
    (source.match(/\s*$/)?.[0] ?? '')
  );
}
export function setLanguage(value: Language) {
  language = value;
  if (typeof document !== 'undefined') {
    document.documentElement.lang = value;
    document.title =
      value === 'en' ? 'Immaculate Island' : 'Остров безупречной репутации';
    try {
      localStorage.setItem('immaculate-island-language', value);
    } catch {
      /* The current session still switches. */
    }
  }
}
export function storedLanguage(): Language {
  try {
    return localStorage.getItem('immaculate-island-language') === 'en'
      ? 'en'
      : 'ru';
  } catch {
    return 'ru';
  }
}
