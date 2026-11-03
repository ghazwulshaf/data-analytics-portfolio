import { ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { apiUrl } from '../lib/api.js';
import { useSite } from '../context/SiteContext.jsx';
import { localizedPath } from '../lib/localization.js';

export default function ProjectCard({ project, compact = false }) {
  const { language } = useSite();
  const detailPath = localizedPath(`/portfolio/${project.slug || project.id}`, language);
  return <article className={`project-card ${compact ? 'compact' : ''}`}>
    <Link to={detailPath} className={`project-visual visual-${project.tone || 'green'}`} aria-label={`${language === 'id' ? 'Lihat proyek' : 'View project'}: ${project.title}`}>
      <div className="visual-top"><span>{(project.category || '').toUpperCase()}</span><span>{project.year || ''}</span></div>{project.cover_image && <img loading="lazy" decoding="async" className="project-cover-image" src={apiUrl(project.cover_image)} alt={project.title || ''} />}
      <div className="mock-dashboard">
        <div className="mock-kpis"><i /><i /><i /></div>
        <div className="mock-chart"><span /><span /><span /><span /><span /><span /><span /></div>
        <div className="mock-side"><i /><i /><i /></div>
      </div>
      <span className="visual-open"><ArrowUpRight size={18} /></span>
      <span className="visual-caption">DATA / STORY / IMPACT</span>
    </Link>
    <div className="project-card-info"><div><p className="eyebrow">{project.type}</p><h3>{project.title}</h3><p>{project.summary}</p></div><Link to={detailPath} className="round-arrow" aria-label={`Read ${project.title}`}><ArrowUpRight size={18} /></Link></div>
    {(project.tools || []).length > 0 && <div className="tag-row">{project.tools.map(tool => <span key={tool}>{tool}</span>)}</div>}
  </article>;
}
