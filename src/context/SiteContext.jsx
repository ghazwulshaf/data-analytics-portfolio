import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { request } from '../lib/api.js';
import i18n from '../i18n.js';
import { getLanguageFromPath } from '../lib/localization.js';

const SiteContext = createContext(null);
export function SiteProvider({ children }) {
  const { pathname } = useLocation();
  const isAdmin = pathname.startsWith('/admin');
  const language = isAdmin
    ? (window.localStorage.getItem('portfolio_admin_language') || 'id')
    : getLanguageFromPath(pathname);
  const [site, setSite] = useState({ profile: {}, portfolios: [], projects: [], skills: [], pages: [], settings: {} });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const refresh = useCallback(async () => {
    setLoading(true);
    try { const data = await request(`/api/public/site?lang=${language}`); setSite(data); setError(''); }
    catch (e) { setError(e.message); }
    finally { setLoading(false); }
  }, [language]);
  useEffect(() => {
    if (!isAdmin) window.localStorage.setItem('portfolio_language', language);
    document.documentElement.lang = language;
    i18n.changeLanguage(language);
    refresh();
  }, [isAdmin, language, refresh]);
  return <SiteContext.Provider value={{ ...site, language, loading, error, refresh }}>{children}</SiteContext.Provider>;
}
export function useSite() { return useContext(SiteContext); }
export function usePage(slug) { const site = useSite(); return site?.pages?.find(page => page.slug === slug) || null; }
