import { useState } from 'react';
import { NavLink, Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { ArrowUpRight, Menu, X, ChartNoAxesCombined, Globe } from 'lucide-react';
import { useSite } from '../context/SiteContext.jsx';
import { useTranslation } from 'react-i18next';
import { localizedPath } from '../lib/localization.js';

const navItems = [
  ['common.home', '/'], ['common.about', '/about'], ['common.portfolio', '/portfolio'],
  ['common.projects', '/projects'], ['common.contact', '/contact'],
];

export function SiteLayout() {
  const [open, setOpen] = useState(false);
  const { profile, pages, language } = useSite();
  const { t } = useTranslation();
  const location = useLocation();
  const navigate = useNavigate();
  const profileName = profile.name || 'Data Analyst';
  const visibleNavItems = pages?.length ? navItems.filter(([, to]) => pages.some(page => page.slug === ({'/':'home','/about':'about','/portfolio':'portfolio','/projects':'projects','/contact':'contact'}[to]))) : navItems;
  const localized = path => localizedPath(path, language);
  const switchLanguage = nextLanguage => {
    window.localStorage.setItem('portfolio_language', nextLanguage);
    navigate(localizedPath(location.pathname, nextLanguage) + location.search + location.hash);
  };
  return (
    <div className="site-shell">
      <a className="skip-link" href="#main-content">{language === 'id' ? 'Lewati ke konten utama' : 'Skip to main content'}</a>
      <div className="topline">
        <span>{t('common.tagline')}</span>
        <span className="topline-actions">
          <span className="availability-label">{t('common.openToOpportunities')}</span>
          <i className="status-dot" />
          <span className="language-switcher" role="group" aria-label="Language">
            <Globe size={14} aria-hidden="true" />
            {['id', 'en'].map(code => <button
              key={code}
              type="button"
              lang={code}
              aria-pressed={language === code}
              className={language === code ? 'language-option active' : 'language-option'}
              onClick={() => switchLanguage(code)}
            >{code.toUpperCase()}</button>)}
          </span>
        </span>
      </div>
      <header className="site-header">
        <Link to={localized('/')} className="brand" onClick={() => setOpen(false)}>
          <span className="brand-mark"><ChartNoAxesCombined size={21} strokeWidth={1.7} /></span>
          <span><b>{profileName}</b><small>DATA ANALYST PORTFOLIO</small></span>
        </Link>
        <button className="mobile-menu" type="button" onClick={() => setOpen(!open)} aria-label={open ? 'Close navigation' : 'Open navigation'} aria-expanded={open} aria-controls="primary-navigation">{open ? <X /> : <Menu />}</button>
        <nav id="primary-navigation" aria-label={language === 'id' ? 'Navigasi utama' : 'Primary navigation'} className={open ? 'main-nav is-open' : 'main-nav'}>
          {visibleNavItems.map(([label, to], index) => <NavLink key={to} to={localized(to)} end={to === '/'} onClick={() => setOpen(false)} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}><span>0{index + 1}</span>{t(label)}</NavLink>)}
        </nav>
        <Link className="header-contact" to={localized('/contact')}>{t('common.connect')} <ArrowUpRight size={14} /></Link>
      </header>
      <Outlet />
      <footer className="site-footer"><Link to="/admin" className="admin-entry">{t('common.admin')}</Link>
        <div className="footer-brand"><span className="brand-mark"><ChartNoAxesCombined size={19} /></span><span>DATA WITH PURPOSE.</span></div>
        <p>© {new Date().getFullYear()} {profileName}. {t('common.footerText')}</p>
        <Link to={localized('/contact')}>{t('contact.getInTouch')} <ArrowUpRight size={13} /></Link>
      </footer>
    </div>
  );
}
