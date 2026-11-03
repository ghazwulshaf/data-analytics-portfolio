import { useMemo, useState } from 'react';
import { ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import SectionHeading from '../components/SectionHeading.jsx';
import ProjectCard from '../components/ProjectCard.jsx';
import { useSite, usePage } from '../context/SiteContext.jsx';
import { useTranslation } from 'react-i18next';
import { localizedPath } from '../lib/localization.js';
export default function Portfolio() {
  const { portfolios, language } = useSite();
  const { t } = useTranslation();
  const page = usePage('portfolio');
  const local = path => localizedPath(path, language);
  const [filter,setFilter]=useState('All');
  const [query, setQuery] = useState('');
  const [sort, setSort] = useState('newest');
  const categories = useMemo(() => ['All', ...new Set(portfolios.map(item => item.category).filter(Boolean))], [portfolios]);
  const visible=useMemo(()=>{
    const normalizedQuery = query.trim().toLocaleLowerCase();
    return portfolios
      .filter(project => filter === 'All' || project.category === filter)
      .filter(project => !normalizedQuery || [project.title, project.summary, project.category, ...project.tools]
        .some(value => value.toLocaleLowerCase().includes(normalizedQuery)))
      .sort((a, b) => {
        if (sort === 'title') return a.title.localeCompare(b.title);
        const byYear = String(a.year).localeCompare(String(b.year));
        return sort === 'oldest' ? byYear : -byYear;
      });
  },[filter,portfolios,query,sort]);
  return <main id="main-content" className="inner-page">
    <section className="page-hero"><p className="eyebrow">PORTFOLIO / 02</p><h1>{page?.title || <>{t('portfolio.heroHeading')}<br/><em>{t('portfolio.heroHighlight')}</em></>}</h1><p className="page-intro">{page?.subtitle || t('portfolio.heroIntro')}</p></section>
    <section className="portfolio-section">
      <div className="filter-bar"><span className="eyebrow">{t('portfolio.explore').toUpperCase()}</span><div className="filters" role="group" aria-label={t('portfolio.explore')}>{categories.map(c=><button key={c} onClick={()=>setFilter(c)} aria-pressed={filter===c} className={filter===c?'filter active':'filter'}>{c==='All'?t('common.all'):c}</button>)}</div></div>
      <div className="project-explorer">
        <label className="project-search">{t('common.search')}<input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder={t('portfolio.searchPlaceholder')}/></label>
        <label>{t('common.sortBy')}<select value={sort} onChange={event => setSort(event.target.value)}><option value="newest">{t('common.newest')}</option><option value="oldest">{t('common.oldest')}</option><option value="title">{t('common.title')}</option></select></label>
      </div>
      <div className="portfolio-grid">{visible.map(p=><ProjectCard key={p.id} project={p}/>)}</div>
      {visible.length===0&&<p className="empty-state" role="status">{t('common.noResults')}</p>}
    </section>
    <section className="portfolio-note"><p className="eyebrow">{t('portfolio.contentNote').toUpperCase()}</p><p>{t('common.contentNote')}</p><Link to={local('/projects')} className="text-link">{t('portfolio.details').toUpperCase()} <ArrowUpRight size={15}/></Link></section>
  </main>;
}
