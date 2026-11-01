import { ArrowLeft, ArrowUpRight } from 'lucide-react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext.jsx';
import { apiUrl } from '../lib/api.js';
import { sanitizeRichText } from '../lib/richText.js';
import NotFound from './NotFound.jsx';

export default function ProjectDetail() {
  const { slug } = useParams();
  const { portfolios, projects, loading } = useSite();
  const location = useLocation();
  const isPortfolio = location.pathname.startsWith('/portfolio/');
  const items = isPortfolio ? portfolios : projects;
  const project = items.find(item => item.slug === slug || String(item.id) === slug);
  if (!project && loading) return <main className="inner-page"><p className="detail-loading">Memuat detail karya...</p></main>;
  if (!project) return <NotFound/>;

  const gallery = project.gallery_images || [];
  const portfolio = project.portfolio_id ? portfolios.find(item => item.id === project.portfolio_id) : null;
  return <main className="inner-page project-detail-page">
    <Link to={isPortfolio ? '/portfolio' : '/projects'} className="detail-back"><ArrowLeft size={15}/> KEMBALI KE {isPortfolio ? 'PORTFOLIO' : 'PROJECTS'}</Link>
    <header className="detail-hero">
      <p className="eyebrow">{isPortfolio ? 'PORTFOLIO DETAIL' : 'PROJECT CASE STUDY'} / {project.year}</p>
      <h1>{project.title}</h1>
      <p className="page-intro">{project.summary}</p>
      <div className="detail-meta"><span>{project.category}</span><span>{project.type || project.project_type}</span><span>{project.year}</span></div>
    </header>
    {project.cover_image && <img className="detail-cover" src={apiUrl(project.cover_image)} alt={project.title}/>}
    <section className="detail-body">
      {project.detail_html
        ? <div className="rich-content" dangerouslySetInnerHTML={{ __html: sanitizeRichText(project.detail_html) }}/>
        : <div className="detail-summary"><p className="eyebrow">{isPortfolio ? 'PORTFOLIO OVERVIEW' : 'PROJECT OVERVIEW'}</p><p>{project.problem || project.summary}</p>{project.approach?.length > 0 && <><h2>Approach</h2><ol>{project.approach.map(step => <li key={step}>{step}</li>)}</ol></>}{project.outcome && <><h2>Outcome</h2><p>{project.outcome}</p></>}</div>}
      <aside className="detail-sidebar">
        {project.tools?.length > 0 && <div><p className="eyebrow">TOOLS USED</p><div className="tag-row">{project.tools.map(tool => <span key={tool}>{tool}</span>)}</div></div>}
        {project.metric && <div><p className="eyebrow">KEY THEMES</p><b>{project.metric}</b></div>}
        <Link to="/contact" className="text-link">DISCUSS A PROJECT <ArrowUpRight size={15}/></Link>
      </aside>
    </section>
    {isPortfolio && project.projects?.length > 0 && <section className="detail-gallery"><p className="eyebrow">RELATED PROJECTS</p><h2>Projects in this portfolio.</h2><div className="detail-gallery-grid">{project.projects.map(item => <article key={item.id}><h3>{item.title}</h3><p>{item.summary}</p><Link className="text-link" to={`/projects/${item.slug}`}>VIEW PROJECT <ArrowUpRight size={15}/></Link></article>)}</div></section>}
    {!isPortfolio && portfolio && <section className="detail-gallery"><p className="eyebrow">PART OF PORTFOLIO</p><h2>{portfolio.title}</h2><Link className="text-link" to={`/portfolio/${portfolio.slug}`}>VIEW PORTFOLIO ITEM <ArrowUpRight size={15}/></Link></section>}
    {gallery.length > 0 && <section className="detail-gallery"><p className="eyebrow">PROJECT IMAGE GALLERY</p><h2>More from this work.</h2><div className="detail-gallery-grid">{gallery.map((image, index) => <figure key={`${image.image_url}-${index}`}><img src={apiUrl(image.image_url)} alt={image.alt_text || `${project.title} image ${index + 1}`}/>{image.alt_text && <figcaption>{image.alt_text}</figcaption>}</figure>)}</div></section>}
  </main>;
}
