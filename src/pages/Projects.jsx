import { useEffect, useMemo, useState } from 'react';
import { ArrowUpRight, CheckCircle2 } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';
import SectionHeading from '../components/SectionHeading.jsx';
import { useSite, usePage } from '../context/SiteContext.jsx';
import { useTranslation } from 'react-i18next';
import { localizedPath } from '../lib/localization.js';

function CaseStudy({ project, index, language, t }) {
  const local = path => localizedPath(path, language);
  const approach = Array.isArray(project.approach) ? project.approach : [];
  const tools = Array.isArray(project.tools) ? project.tools : [];
  return <article className="case-study" id={project.slug || project.id}>
    <div className="case-index"><span>{t('common.caseStudy').toUpperCase()} / 0{index+1}</span><span>{project.year}</span></div>
    <div className="case-heading"><div><p className="eyebrow">{project.category} · {project.type}</p><h2>{project.title}</h2>{[...(project.categories||[]), ...(project.specializations||[]), ...(project.technologies||[]), ...(project.methodologies||[])].length > 0 && <div className="tag-row case-taxonomy">{(project.categories||[]).map(item=><span key={`category-${item.id}`}>{item.name}</span>)}{(project.specializations||[]).map(item=><span key={`specialization-${item.id}`}>{item.name}</span>)}{(project.technologies||[]).map(item=><span key={`technology-${item.id}`}>{item.name}</span>)}{(project.methodologies||[]).map(item=><span key={`methodology-${item.id}`}>{item.name}</span>)}</div>}</div><p>{project.summary}</p></div>
    <div className={`case-visual visual-${project.tone}`}>
      <div className="case-visual-label">{t('projects.visualLabel')} <span>{project.category.toUpperCase()}</span></div>
      <div className="case-method-panel">
        <p className="eyebrow">{t('projects.visualIntro')}</p>
        <ol>{approach.slice(0, 3).map((step, stepIndex) => <li key={`${stepIndex}-${step}`}><span>0{stepIndex + 1}</span>{step}</li>)}</ol>
      </div>
    </div>
    <div className="case-content"><div><p className="eyebrow">{t('projects.challenge').toUpperCase()}</p><p>{project.problem}</p>{approach.length>0&&<><p className="eyebrow approach-label">{t('projects.approach').toUpperCase()}</p><ul>{approach.map(step=><li key={step}><CheckCircle2 size={15}/>{step}</li>)}</ul></>}</div><div className="case-outcome"><p className="eyebrow">{t('projects.outcomes').toUpperCase()}</p><p>{project.outcome}</p>{tools.length>0&&<><p className="eyebrow">{t('common.toolsUsed').toUpperCase()}</p><div className="tag-row">{tools.map(tool=><span key={tool}>{tool}</span>)}</div></>}<p className="eyebrow metric-label">{t('common.keyThemes').toUpperCase()}</p><b>{project.metric}</b></div></div>
    <Link to={local(`/projects/${project.slug || project.id}`)} className="text-link case-detail-link">{t('projects.readCase').toUpperCase()} <ArrowUpRight size={15}/></Link>
  </article>;
}

export default function Projects() {
  const { projects, language } = useSite();
  const { t } = useTranslation();
  const page = usePage('projects');
  const location=useLocation();
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('All');
  const [catalogCategory, setCatalogCategory] = useState('All');
  const [specialization, setSpecialization] = useState('All');
  const [technology, setTechnology] = useState('All');
  const [methodology, setMethodology] = useState('All');
  const [sort, setSort] = useState('newest');
  const categories = useMemo(() => ['All', ...new Set(projects.map(project => project.category).filter(Boolean))], [projects]);
  const projectCatalog = useMemo(() => {
    const collect = key => [...new Map(projects.flatMap(project => project[key] || []).map(item => [item.id, item])).values()].sort((a, b) => a.name.localeCompare(b.name));
    return {
      categories: collect('categories'),
      specializations: collect('specializations'),
      technologies: collect('technologies'),
      methodologies: collect('methodologies'),
    };
  }, [projects]);
  const visibleProjects = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase();
    return projects
      .filter(project => category === 'All' || project.category === category)
      .filter(project => catalogCategory === 'All' || (project.categories || []).some(item => String(item.id) === catalogCategory))
      .filter(project => specialization === 'All' || (project.specializations || []).some(item => String(item.id) === specialization))
      .filter(project => technology === 'All' || (project.technologies || []).some(item => String(item.id) === technology))
      .filter(project => methodology === 'All' || (project.methodologies || []).some(item => String(item.id) === methodology))
      .filter(project => !normalizedQuery || [project.title, project.summary, project.category, ...(project.tools || []), ...['categories', 'specializations', 'technologies', 'methodologies'].flatMap(key => (project[key] || []).map(item => item.name))]
        .some(value => value.toLocaleLowerCase().includes(normalizedQuery)))
      .sort((a, b) => {
        if (sort === 'title') return a.title.localeCompare(b.title);
        const byYear = String(a.year).localeCompare(String(b.year));
        return sort === 'oldest' ? byYear : -byYear;
      });
  }, [category, catalogCategory, methodology, projects, query, sort, specialization, technology]);
  useEffect(()=>{if(location.hash){const el=document.getElementById(location.hash.slice(1));if(el)setTimeout(()=>el.scrollIntoView({behavior:'smooth',block:'start'}),80)}},[location.hash]);
  return <main id="main-content" className="inner-page">
    <section className="page-hero"><p className="eyebrow">PROJECTS / 03</p><h1>{page?.title || <>{t('projects.heroFirst')}<br/><em>{t('projects.heroSecond')}</em></>}</h1><p className="page-intro">{page?.subtitle || t('projects.heroIntro')}</p></section>
    <section className="case-studies">
      <SectionHeading eyebrow={t('projects.breakdown').toUpperCase()} title={t('projects.process')}/>
      <div className="project-explorer" aria-label="Filter projects">
        <label className="project-search">{t('common.search')}<input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder={t('projects.searchPlaceholder')}/></label>
        <label>{t('common.category')}<select value={category} onChange={event => setCategory(event.target.value)}>{categories.map(item => <option key={item} value={item}>{item==='All'?t('common.all'):item}</option>)}</select></label>
        {projectCatalog.categories.length > 0 && <label>{t('projects.catalogCategory')}<select value={catalogCategory} onChange={event => setCatalogCategory(event.target.value)}><option value="All">{t('common.all')}</option>{projectCatalog.categories.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}
        {projectCatalog.specializations.length > 0 && <label>{t('projects.specialization')}<select value={specialization} onChange={event => setSpecialization(event.target.value)}><option value="All">{t('common.all')}</option>{projectCatalog.specializations.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}
        {projectCatalog.technologies.length > 0 && <label>{t('projects.technology')}<select value={technology} onChange={event => setTechnology(event.target.value)}><option value="All">{t('common.all')}</option>{projectCatalog.technologies.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}
        {projectCatalog.methodologies.length > 0 && <label>{t('projects.methodology')}<select value={methodology} onChange={event => setMethodology(event.target.value)}><option value="All">{t('common.all')}</option>{projectCatalog.methodologies.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}
        <label>{t('common.sortBy')}<select value={sort} onChange={event => setSort(event.target.value)}><option value="newest">{t('common.newest')}</option><option value="oldest">{t('common.oldest')}</option><option value="title">{t('common.title')}</option></select></label>
      </div>
      {visibleProjects.map((p,i)=><CaseStudy key={p.id} project={p} index={i} language={language} t={t}/>)}
      {visibleProjects.length === 0 && <p className="empty-state" role="status">{t('common.noResults')}</p>}
    </section>
    <section className="project-end-cta"><p className="eyebrow">{t('projects.question').toUpperCase()}</p><h2>{t('home.approach')}</h2><Link to={localizedPath('/contact',language)} className="button button-dark">{t('projects.work').toUpperCase()} <ArrowUpRight size={16}/></Link></section>
  </main>;
}
