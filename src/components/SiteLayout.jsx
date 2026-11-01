import { useState } from 'react';
import { NavLink, Outlet, Link } from 'react-router-dom';
import { ArrowUpRight, Menu, X, ChartNoAxesCombined } from 'lucide-react';
import { useSite } from '../context/SiteContext.jsx';

const navItems = [
  ['Home', '/'], ['About Me', '/about'], ['Portfolio', '/portfolio'],
  ['Projects', '/projects'], ['Contact', '/contact'],
];

export function SiteLayout() {
  const [open, setOpen] = useState(false);
  const { profile, pages } = useSite();
  const visibleNavItems = pages?.length ? navItems.filter(([, to]) => pages.some(page => page.slug === ({'/':'home','/about':'about','/portfolio':'portfolio','/projects':'projects','/contact':'contact'}[to]))) : navItems;
  return (
    <div className="site-shell">
      <div className="topline"><span>DATA ANALYST · VISUAL STORYTELLER</span><span>OPEN TO OPPORTUNITIES <i className="status-dot" /></span></div>
      <header className="site-header">
        <Link to="/" className="brand" onClick={() => setOpen(false)}>
          <span className="brand-mark"><ChartNoAxesCombined size={21} strokeWidth={1.7} /></span>
          <span><b>{profile.name}</b><small>DATA ANALYST PORTFOLIO</small></span>
        </Link>
        <button className="mobile-menu" onClick={() => setOpen(!open)} aria-label="Toggle navigation">{open ? <X /> : <Menu />}</button>
        <nav className={open ? 'main-nav is-open' : 'main-nav'}>
          {visibleNavItems.map(([label, to], index) => <NavLink key={to} to={to} end={to === '/'} onClick={() => setOpen(false)} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}><span>0{index + 1}</span>{label}</NavLink>)}
        </nav>
        <Link className="header-contact" to="/contact">LET'S CONNECT <ArrowUpRight size={14} /></Link>
      </header>
      <Outlet />
      <footer className="site-footer"><Link to="/admin" className="admin-entry">ADMIN</Link>
        <div className="footer-brand"><span className="brand-mark"><ChartNoAxesCombined size={19} /></span><span>DATA WITH PURPOSE.</span></div>
        <p>© {new Date().getFullYear()} {profile.name}. Built with curiosity &amp; coffee.</p>
        <Link to="/contact">GET IN TOUCH <ArrowUpRight size={13} /></Link>
      </footer>
    </div>
  );
}
