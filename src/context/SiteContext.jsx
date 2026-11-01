import { createContext, useContext, useEffect, useState } from 'react';
import { request } from '../lib/api.js';
import { profile as fallbackProfile, portfolios as fallbackPortfolios, projects as fallbackProjects, skills as fallbackSkills } from '../data/siteData.js';

const SiteContext = createContext(null);
export function SiteProvider({ children }) {
  const [site, setSite] = useState({ profile: fallbackProfile, portfolios: fallbackPortfolios, projects: fallbackProjects, skills: fallbackSkills, pages: [], settings: {} });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const refresh = async () => {
    try { const data = await request('/api/public/site'); setSite(data); setError(''); }
    catch (e) { setError(e.message); }
    finally { setLoading(false); }
  };
  useEffect(() => { refresh(); }, []);
  return <SiteContext.Provider value={{ ...site, loading, error, refresh }}>{children}</SiteContext.Provider>;
}
export function useSite() { return useContext(SiteContext); }
export function usePage(slug) { const site = useSite(); return site?.pages?.find(page => page.slug === slug) || null; }
