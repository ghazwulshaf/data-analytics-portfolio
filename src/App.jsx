import { useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router-dom';
import { SiteLayout } from './components/SiteLayout.jsx';
import Home from './pages/Home.jsx';
import About from './pages/About.jsx';
import Portfolio from './pages/Portfolio.jsx';
import Projects from './pages/Projects.jsx';
import Contact from './pages/Contact.jsx';
import NotFound from './pages/NotFound.jsx';
import ProjectDetail from './pages/ProjectDetail.jsx';
import { AdminProvider } from './admin/AdminContext.jsx';
import AdminApp from './admin/AdminApp.jsx';
import { useSite } from './context/SiteContext.jsx';

function PublicPage({ slug, children }) {
  const { pages, loading, error } = useSite();
  if (!loading && !error && !pages.some(page => page.slug === slug)) return <NotFound/>;
  return children;
}

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => { if (!pathname.startsWith('/admin')) window.scrollTo({ top: 0, behavior: 'auto' }); }, [pathname]);
  return null;
}
export default function App() {
  return <AdminProvider><ScrollToTop/><Routes>
    <Route path="/admin/*" element={<AdminApp/>}/>
    <Route element={<SiteLayout/>}>
      <Route path="/" element={<PublicPage slug="home"><Home/></PublicPage>}/><Route path="/about" element={<PublicPage slug="about"><About/></PublicPage>}/><Route path="/portfolio" element={<PublicPage slug="portfolio"><Portfolio/></PublicPage>}/><Route path="/projects" element={<PublicPage slug="projects"><Projects/></PublicPage>}/><Route path="/contact" element={<PublicPage slug="contact"><Contact/></PublicPage>}/><Route path="*" element={<NotFound/>}/>
      <Route path="/portfolio/:slug" element={<ProjectDetail/>}/>
      <Route path="/projects/:slug" element={<ProjectDetail/>}/>
    </Route>
  </Routes></AdminProvider>;
}
