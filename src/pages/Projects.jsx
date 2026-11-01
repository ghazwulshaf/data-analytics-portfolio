import { useEffect } from 'react';
import { ArrowUpRight, CheckCircle2 } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';
import SectionHeading from '../components/SectionHeading.jsx';
import { useSite, usePage } from '../context/SiteContext.jsx';

function CaseStudy({ project, index }) {
  return <article className="case-study" id={project.slug || project.id}>
    <div className="case-index"><span>CASE STUDY / 0{index+1}</span><span>{project.year}</span></div>
    <div className="case-heading"><div><p className="eyebrow">{project.category} · {project.type}</p><h2>{project.title}</h2></div><p>{project.summary}</p></div>
    <div className={`case-visual visual-${project.tone}`}><div className="case-visual-label">ANALYSIS SNAPSHOT <span>DEMO VISUAL</span></div><div className="case-dashboard"><div className="case-kpi-row"><div><small>KEY METRIC 01</small><b>+18.6%</b><i>▲ 4.2% vs prior</i></div><div><small>KEY METRIC 02</small><b>2.48M</b><i>Updated monthly</i></div><div><small>KEY METRIC 03</small><b>76.4%</b><i>▲ 2.1% vs prior</i></div></div><div className="case-graph"><div className="graph-lines"><i/><i/><i/><i/></div><svg viewBox="0 0 800 190" preserveAspectRatio="none" aria-label="Decorative chart"><path d="M0 150 C70 120 95 145 150 95 S240 120 300 80 S400 100 460 65 S560 90 620 45 S730 65 800 12" fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round"/></svg></div></div></div>
    <div className="case-content"><div><p className="eyebrow">THE CHALLENGE</p><p>{project.problem}</p><p className="eyebrow approach-label">THE APPROACH</p><ul>{project.approach.map(step=><li key={step}><CheckCircle2 size={15}/>{step}</li>)}</ul></div><div className="case-outcome"><p className="eyebrow">OUTCOME &amp; LEARNING</p><p>{project.outcome}</p><p className="eyebrow">TOOLS USED</p><div className="tag-row">{project.tools.map(t=><span key={t}>{t}</span>)}</div><p className="eyebrow metric-label">KEY THEMES</p><b>{project.metric}</b></div></div>
    <Link to={`/projects/${project.slug || project.id}`} className="text-link case-detail-link">READ FULL CASE STUDY <ArrowUpRight size={15}/></Link>
  </article>;
}

export default function Projects() {
  const { projects } = useSite();
  const page = usePage('projects');
  const location=useLocation();
  useEffect(()=>{if(location.hash){const el=document.getElementById(location.hash.slice(1));if(el)setTimeout(()=>el.scrollIntoView({behavior:'smooth',block:'start'}),80)}},[location.hash]);
  return <main className="inner-page">
    <section className="page-hero"><p className="eyebrow">PROJECTS / 03</p><h1>{page?.title || <>Behind every chart,<br/>a <em>question.</em></>}</h1><p className="page-intro">{page?.subtitle || "Studi kasus yang menjelaskan konteks masalah, proses analisis, tools yang digunakan, dan hasil yang diperoleh."}</p></section>
    <section className="case-studies"><SectionHeading eyebrow="PROJECT BREAKDOWN" title={<>The process behind<br/><em>the outcome.</em></>}/>{projects.map((p,i)=><CaseStudy key={p.id} project={p} index={i}/>)}</section>
    <section className="project-end-cta"><p className="eyebrow">HAVE A QUESTION TO SOLVE?</p><h2>Let's turn it into<br/><em>an insight.</em></h2><Link to="/contact" className="button button-dark">WORK WITH ME <ArrowUpRight size={16}/></Link></section>
  </main>;
}
