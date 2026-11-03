import { useEffect } from 'react';
import { ArrowLeft, ArrowUpRight } from 'lucide-react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext.jsx';
import { apiUrl } from '../lib/api.js';
import { sanitizeRichText } from '../lib/richText.js';
import NotFound from './NotFound.jsx';
import { useTranslation } from 'react-i18next';
import { localizedPath } from '../lib/localization.js';

function StructuredCaseStudy({ project, t }) {
  const sections = [
    ['business_background', t('common.businessContext')],
    ['problem_statement', t('common.projectProblem')],
    ['objectives', t('common.objectives')],
    ['research_questions', t('projects.researchQuestions')],
    ['expected_outcomes', t('common.expectedOutcomes')],
    ['dataset_info', t('common.dataset')],
    ['data_preparation', t('common.preparation')],
    ['exploratory_analysis', t('common.exploration')],
    ['methodology', t('common.methodology')],
    ['findings', t('common.findings')],
    ['recommendations', t('common.recommendations')],
    ['outcomes', t('common.outcome')],
  ];
  const hasContent = value => Array.isArray(value) ? value.length > 0 : value && typeof value === 'object' ? Object.values(value).some(Boolean) : Boolean(value);
  return <div className="case-study-sections">
    {sections.filter(([key]) => hasContent(project[key])).map(([key, title]) => (
      <section key={key} className="case-study-section">
        <p className="eyebrow">{title.toUpperCase()}</p>
        {Array.isArray(project[key]) ? <ul>{project[key].map((item, index) => (
          <li key={item.id || item.title || index}>
            <strong>{item.title || item}</strong>
            {item.description && <p>{item.description}</p>}
            {item.evidence && <p>{item.evidence}</p>}
            {item.business_implications && <p>{item.business_implications}</p>}
            {item.expected_impact && <p>{item.expected_impact}</p>}
          </li>
        ))}</ul> : typeof project[key] === 'object' ? <dl>{Object.entries(project[key]).filter(([, value]) => value !== null && value !== '' && value !== undefined).map(([field, value]) => (
          <div key={field}><dt>{field.replaceAll('_', ' ')}</dt><dd>{Array.isArray(value) ? value.join(', ') : String(value)}</dd></div>
        ))}</dl> : <p>{project[key]}</p>}
      </section>
    ))}
    {project.visualizations?.length > 0 && <section className="case-study-section"><p className="eyebrow">{t('common.visualizations').toUpperCase()}</p><div className="detail-gallery-grid">{project.visualizations.map((item, index) => <figure key={`${item.media_reference}-${index}`}><h3>{item.title}</h3>{item.media_reference && <img loading="lazy" src={apiUrl(item.media_reference)} alt={item.alt_text || item.title}/>}<figcaption>{item.description}{item.source_notes && ` — ${item.source_notes}`}</figcaption></figure>)}</div></section>}
    {project.references?.length > 0 && <section className="case-study-section"><p className="eyebrow">{t('common.references').toUpperCase()}</p><ul>{project.references.map((item, index) => <li key={`${item.url}-${index}`}>{item.url ? <a href={item.url} target="_blank" rel="noreferrer">{item.title}</a> : item.title}{item.description && <p>{item.description}</p>}</li>)}</ul></section>}
  </div>;
}

function DynamicContentSection({ section }) {
  const layout = ['wide', 'two-column'].includes(section.layout) ? section.layout : 'default';
  return <section className={`case-study-section case-study-section--${layout}`}>
    {section.title && <p className="eyebrow">{section.title.toUpperCase()}</p>}
    {section.description && <p>{section.description}</p>}
    <div className="dynamic-content-blocks">
      {section.blocks?.map(block => {
        if (block.block_type === 'rich_text') {
          return <div className="dynamic-content-block rich-content" key={block.id}>
            {block.title && <h3>{block.title}</h3>}
            <div dangerouslySetInnerHTML={{ __html: sanitizeRichText(block.content || '') }}/>
          </div>;
        }
        if (!block.title && !block.content) return null;
        return <div className={`dynamic-content-block${block.block_type === 'callout' ? ' dynamic-content-callout' : ''}`} key={block.id}>
          {block.title && <h3>{block.title}</h3>}
          {block.content && <p>{block.content}</p>}
        </div>;
      })}
    </div>
  </section>;
}

export default function ProjectDetail() {
  const { slug } = useParams();
  const { portfolios, projects, loading, error, refresh, language } = useSite();
  const { t } = useTranslation();
  const location = useLocation();
  const isPortfolio = location.pathname.startsWith('/portfolio/');
  const items = isPortfolio ? portfolios : projects;
  const project = items.find(item => item.slug === slug || String(item.id) === slug);
  useEffect(() => {
    if (!project) return;
    document.title = `${project.seo_title || project.title} — ${language === 'id' ? 'Portfolio Analis Data' : 'Data Analyst Portfolio'}`;
    const description = project.seo_description || project.summary;
    const metaDescription = document.querySelector('meta[name="description"]');
    if (metaDescription) metaDescription.content = description;
  }, [language, project]);
  if (!project && loading) return <main id="main-content" className="inner-page"><p className="detail-loading" role="status">{t('common.loading')}</p></main>;
  if (!project && error) return <main id="main-content" className="inner-page"><section className="api-error" role="alert"><p className="eyebrow">{t('common.unavailable').toUpperCase()}</p><h1>{t('common.failedLoad')}</h1><p>{error}</p><button className="button button-dark" onClick={refresh}>{t('common.retry').toUpperCase()}</button></section></main>;
  if (!project) return <NotFound/>;

  const gallery = project.gallery_images || [];
  const portfolio = project.portfolio_id ? portfolios.find(item => item.id === project.portfolio_id) : null;
  const local = path => localizedPath(path, language);
  const categories = project.categories || [];
  const specializations = project.specializations || [];
  const technologies = project.technologies || [];
  const methodologies = project.methodologies || [];
  const sections = project.sections || [];
  const resources = project.resources || [];
  return <main id="main-content" className="inner-page project-detail-page">
    <Link to={local(isPortfolio ? '/portfolio' : '/projects')} className="detail-back"><ArrowLeft size={15}/> {t('common.backHome').toUpperCase()} / {isPortfolio ? t('common.portfolio').toUpperCase() : t('common.projects').toUpperCase()}</Link>
    <header className="detail-hero">
      <p className="eyebrow">{isPortfolio ? t('common.projectDetail').toUpperCase() : t('common.caseStudy').toUpperCase()} / {project.year}</p>
      <h1>{project.title}</h1>
      <p className="page-intro">{project.summary}</p>
      {project.translation_status?.is_fallback && <p className="translation-fallback" role="status">{t('common.translationFallback')}</p>}
      <div className="detail-meta"><span>{project.category}</span><span>{project.type || project.project_type}</span><span>{project.year}</span></div>
    </header>
    {project.cover_image && <img className="detail-cover" src={apiUrl(project.cover_image)} alt={project.title}/>}
    <section className="detail-body">
      {project.detail_html
        ? <div className="rich-content" dangerouslySetInnerHTML={{ __html: sanitizeRichText(project.detail_html) }}/>
        : <div className="detail-summary"><p className="eyebrow">{t('common.projectOverview').toUpperCase()}</p><p>{project.problem || project.summary}</p>{project.approach?.length > 0 && <><h2>{t('common.approach')}</h2><ol>{project.approach.map(step => <li key={step}>{step}</li>)}</ol></>}{project.outcome && <><h2>{t('common.outcome')}</h2><p>{project.outcome}</p></>}</div>}
      <StructuredCaseStudy project={project} t={t}/>
      {sections.length > 0 && <div className="case-study-sections">{sections.map(section => <DynamicContentSection key={section.id} section={section}/>)}</div>}
      <aside className="detail-sidebar">
        {categories.length > 0 && <div><p className="eyebrow">{t('common.portfolio').toUpperCase()}</p><div className="tag-row">{categories.map(item => <span key={item.id}>{item.name}</span>)}</div></div>}
        {specializations.length > 0 && <div><p className="eyebrow">{t('common.specializations').toUpperCase()}</p><div className="tag-row">{specializations.map(item => <span key={item.id}>{item.name}</span>)}</div></div>}
        {technologies.length > 0 && <div><p className="eyebrow">{t('common.toolsUsed').toUpperCase()}</p><div className="tag-row">{technologies.map(item => <span key={item.id}>{item.name}</span>)}</div></div>}
        {methodologies.length > 0 && <div><p className="eyebrow">{t('common.methodologies').toUpperCase()}</p><div className="tag-row">{methodologies.map(item => <span key={item.id}>{item.name}</span>)}</div></div>}
        {project.tools?.length > 0 && <div><p className="eyebrow">{t('common.toolsUsed').toUpperCase()}</p><div className="tag-row">{project.tools.map(tool => <span key={tool}>{tool}</span>)}</div></div>}
        {project.metric && <div><p className="eyebrow">{t('common.keyThemes').toUpperCase()}</p><b>{project.metric}</b></div>}
        {resources.length > 0 && <div><p className="eyebrow">{t('common.resources').toUpperCase()}</p><ul>{resources.map(resource => <li key={resource.id}>{resource.url ? <a href={resource.url} target="_blank" rel="noreferrer">{resource.label || resource.url}</a> : resource.label}{resource.description && <p>{resource.description}</p>}</li>)}</ul></div>}
        <Link to={local('/contact')} className="text-link">{t('common.discuss').toUpperCase()} <ArrowUpRight size={15}/></Link>
      </aside>
    </section>
    {isPortfolio && project.projects?.length > 0 && <section className="detail-gallery"><p className="eyebrow">{t('common.relatedProjects').toUpperCase()}</p><h2>{t('common.projects')}</h2><div className="detail-gallery-grid">{project.projects.map(item => <article key={item.id}><h3>{item.title}</h3><p>{item.summary}</p><Link className="text-link" to={local(`/projects/${item.slug}`)}>{t('common.projectDetail').toUpperCase()} <ArrowUpRight size={15}/></Link></article>)}</div></section>}
    {!isPortfolio && portfolio && <section className="detail-gallery"><p className="eyebrow">{t('common.portfolio').toUpperCase()}</p><h2>{portfolio.title}</h2><Link className="text-link" to={local(`/portfolio/${portfolio.slug}`)}>{t('common.projectDetail').toUpperCase()} <ArrowUpRight size={15}/></Link></section>}
    {gallery.length > 0 && <section className="detail-gallery"><p className="eyebrow">{t('common.imageGallery').toUpperCase()}</p><h2>{t('common.moreFromProject')}</h2><div className="detail-gallery-grid">{gallery.map((image, index) => <figure key={`${image.image_url}-${index}`}><img src={apiUrl(image.image_url)} alt={image.alt_text || `${project.title} image ${index + 1}`}/>{image.alt_text && <figcaption>{image.alt_text}</figcaption>}</figure>)}</div></section>}
  </main>;
}
