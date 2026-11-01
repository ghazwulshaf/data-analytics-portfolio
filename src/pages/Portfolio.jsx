import { useMemo, useState } from 'react';
import { ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import SectionHeading from '../components/SectionHeading.jsx';
import ProjectCard from '../components/ProjectCard.jsx';
import { useSite, usePage } from '../context/SiteContext.jsx';
const categories = ['All', 'Excel', 'Power BI', 'Tableau', 'Data Analysis'];

export default function Portfolio() {
  const { portfolios } = useSite();
  const page = usePage('portfolio');
  const [filter,setFilter]=useState('All');
  const visible=useMemo(()=>filter==='All'?portfolios:portfolios.filter(p=>p.category===filter),[filter,portfolios]);
  return <main className="inner-page">
    <section className="page-hero"><p className="eyebrow">PORTFOLIO / 02</p><h1>{page?.title || <>Selected work.<br/><em>Measured impact.</em></>}</h1><p className="page-intro">{page?.subtitle || "Kumpulan studi kasus analisis data, dashboard, dan otomasi reporting — dari pertanyaan awal hingga insight akhir."}</p></section>
    <section className="portfolio-section"><div className="filter-bar"><span className="eyebrow">EXPLORE BY TOOL</span><div className="filters">{categories.map(c=><button key={c} onClick={()=>setFilter(c)} className={filter===c?'filter active':'filter'}>{c}</button>)}</div></div><div className="portfolio-grid">{visible.map(p=><ProjectCard key={p.id} project={p}/>)}</div>{visible.length===0&&<p className="empty-state">Belum ada item portfolio untuk kategori ini.</p>}</section>
    <section className="portfolio-note"><p className="eyebrow">NOTE ON THE WORK</p><p>Project yang ditampilkan merupakan contoh struktur studi kasus. Ganti dataset, screenshot dashboard, metrik, dan hasil dengan pekerjaan Anda sendiri sebelum dipublikasikan.</p><Link to="/projects" className="text-link">READ PROJECT DETAILS <ArrowUpRight size={15}/></Link></section>
  </main>;
}
