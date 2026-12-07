import { lazy, Suspense, useEffect } from 'react';
import { Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom';
import { SiteLayout } from './components/SiteLayout.jsx';
import { AdminProvider } from './admin/AdminContext.jsx';
import { useSite } from './context/SiteContext.jsx';
import { useTranslation } from 'react-i18next';
import { getLanguageFromPreferences, supportedLanguages } from './lib/localization.js';
import i18n from './i18n.js';

const Home = lazy(() => import('./pages/Home.jsx'));
const About = lazy(() => import('./pages/About.jsx'));
const Portfolio = lazy(() => import('./pages/Portfolio.jsx'));
const Projects = lazy(() => import('./pages/Projects.jsx'));
const Contact = lazy(() => import('./pages/Contact.jsx'));
const NotFound = lazy(() => import('./pages/NotFound.jsx'));
const ProjectDetail = lazy(() => import('./pages/ProjectDetail.jsx'));
const AdminApp = lazy(() => import('./admin/AdminApp.jsx'));
const currentHostname = typeof window !== 'undefined' ? window.location.hostname : 'localhost';
const isLocalHost = currentHostname === 'localhost'
  || currentHostname.endsWith('.localhost')
  || currentHostname === '::1'
  || /^127\./.test(currentHostname)
  || /^10\./.test(currentHostname)
  || /^192\.168\./.test(currentHostname)
  || /^172\.(1[6-9]|2\d|3[01])\./.test(currentHostname)
  || currentHostname.endsWith('.local');
const isAdminHost = !isLocalHost && currentHostname.startsWith('admin.');
const isAdminSubdomainRequired = !isLocalHost;

function PublicPage({ slug, children }) {
  const { pages, loading, error, refresh } = useSite();
  const { t } = useTranslation();
  const page = pages.find(item => item.slug === slug);
  useEffect(() => {
    if (!page) return;
    document.title = `${page.title} — Data Analyst Portfolio`;
    const metaDescription = document.querySelector('meta[name="description"]');
    if (metaDescription && page.body) metaDescription.content = page.body;
  }, [page]);
  if (loading) return <main id="main-content" className="inner-page"><p className="detail-loading" role="status">{t('common.loading')}</p></main>;
  if (error) return <main id="main-content" className="inner-page"><section className="api-error" role="alert"><p className="eyebrow">{t('common.unavailable').toUpperCase()}</p><h1>{t('common.failedLoad')}</h1><p>{error}</p><button className="button button-dark" onClick={refresh}>{t('common.retry').toUpperCase()}</button></section></main>;
  if (!loading && !error && !pages.some(page => page.slug === slug)) return <NotFound/>;
  return <>{page?.translation_status?.is_fallback&&<p className="translation-fallback" role="status">{t('common.translationFallback')}</p>}{children}</>;
}

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => { if (!pathname.startsWith('/admin')) window.scrollTo({ top: 0, behavior: 'auto' }); }, [pathname]);
  return null;
}

function PageLoading() {
  const { t } = useTranslation();
  return <main className="inner-page"><p className="detail-loading" role="status">{t('common.loading')}</p></main>;
}

function GlobalSkipLink() {
  const { language } = useSite();
  return <a className="skip-link" href="#main-content">{language === 'id' ? 'Lewati ke konten utama' : 'Skip to main content'}</a>;
}

function LocalizedLayout({ lang }) {
  const { pathname } = useLocation();
  useEffect(() => {
    if (supportedLanguages.includes(lang)) {
      document.documentElement.lang = lang;
      i18n.changeLanguage(lang);
      window.localStorage.setItem('portfolio_language', lang);
    }
  }, [lang]);
  if (!supportedLanguages.includes(lang)) {
    const rest = pathname.replace(/^\/[^/]+/, '');
    return <Navigate to={`/id${rest || '/'}`} replace/>;
  }
  return <Outlet/>;
}

export default function App() {
  return <AdminProvider><ScrollToTop/><GlobalSkipLink/><Suspense fallback={<PageLoading/>}><Routes>
    <Route path="/" element={<Navigate to={isAdminHost ? '/admin' : `/${getLanguageFromPreferences()}/`} replace/>}/>
    <Route path="/admin" element={isAdminHost || !isAdminSubdomainRequired ? <AdminApp/> : <Navigate to={`https://admin.${window.location.host}/admin`} replace/>}/>
    <Route path="/admin/*" element={isAdminHost || !isAdminSubdomainRequired ? <AdminApp/> : <Navigate to={`https://admin.${window.location.host}${window.location.pathname}`} replace/>}/>
    <Route path="/id" element={isAdminHost ? <Navigate to="/admin" replace/> : <LocalizedLayout lang="id"/>}>
      <Route element={<SiteLayout/>}>
        <Route index element={<PublicPage slug="home"><Home/></PublicPage>}/>
        <Route path="about" element={<PublicPage slug="about"><About/></PublicPage>}/>
        <Route path="portfolio" element={<PublicPage slug="portfolio"><Portfolio/></PublicPage>}/>
        <Route path="portfolio/:slug" element={<ProjectDetail/>}/>
        <Route path="projects" element={<PublicPage slug="projects"><Projects/></PublicPage>}/>
        <Route path="projects/:slug" element={<ProjectDetail/>}/>
        <Route path="contact" element={<PublicPage slug="contact"><Contact/></PublicPage>}/>
        <Route path="*" element={<NotFound/>}/>
      </Route>
    </Route>
    <Route path="/en" element={isAdminHost ? <Navigate to="/admin" replace/> : <LocalizedLayout lang="en"/>}>
      <Route element={<SiteLayout/>}>
        <Route index element={<PublicPage slug="home"><Home/></PublicPage>}/>
        <Route path="about" element={<PublicPage slug="about"><About/></PublicPage>}/>
        <Route path="portfolio" element={<PublicPage slug="portfolio"><Portfolio/></PublicPage>}/>
        <Route path="portfolio/:slug" element={<ProjectDetail/>}/>
        <Route path="projects" element={<PublicPage slug="projects"><Projects/></PublicPage>}/>
        <Route path="projects/:slug" element={<ProjectDetail/>}/>
        <Route path="contact" element={<PublicPage slug="contact"><Contact/></PublicPage>}/>
        <Route path="*" element={<NotFound/>}/>
      </Route>
    </Route>
    <Route path="*" element={<Navigate to={isAdminHost ? '/admin' : '/id/'} replace/>}/>
  </Routes></Suspense></AdminProvider>;
}
