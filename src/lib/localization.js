export const supportedLanguages = ['id', 'en'];

export function getLanguageFromPath(pathname) {
  const firstSegment = pathname.split('/').filter(Boolean)[0];
  return supportedLanguages.includes(firstSegment) ? firstSegment : 'id';
}

export function localizedPath(path, language) {
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  const withoutLocale = cleanPath.replace(/^\/(id|en)(?=\/|$)/, '') || '/';
  return `/${language}${withoutLocale === '/' ? '/' : withoutLocale}`;
}

export function getLanguageFromPreferences() {
  const saved = window.localStorage.getItem('portfolio_language');
  if (supportedLanguages.includes(saved)) return saved;
  return navigator.language?.toLowerCase().startsWith('en') ? 'en' : 'id';
}
