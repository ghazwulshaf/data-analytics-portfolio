import { ArrowDown, ArrowUpRight, Database, FileSpreadsheet, ChartNoAxesCombined, ChartPie, MoveRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import SectionHeading from '../components/SectionHeading.jsx';
import ProjectCard from '../components/ProjectCard.jsx';
import SkillPill from '../components/SkillPill.jsx';
import { useSite, usePage } from '../context/SiteContext.jsx';

export default function Home() {
  const { profile, portfolios, skills } = useSite();
  const page = usePage('home');
  const featured = portfolios.filter(item => item.featured).slice(0, 2);
  return <main>
    <section className="home-hero">
      <div className="hero-copy">
        <p className="eyebrow"><span className="tiny-star">✳</span> HELLO, I'M {profile.name.toUpperCase()}</p>
        <h1>{page?.title || <>Turning data<br />into <em>decisions.</em></>}</h1>
        <p className="hero-lead">{page?.subtitle || profile.intro}</p>
        <div className="hero-actions"><Link to="/portfolio" className="button button-dark">EXPLORE MY WORK <ArrowUpRight size={16} /></Link><Link to="/about" className="underlined-link">MORE ABOUT ME <MoveRight size={15} /></Link></div>
        <div className="hero-footnote"><span className="status-dot" /> AVAILABLE FOR COLLABORATION <span className="hero-location">BASED IN {profile.location.toUpperCase()}</span></div>
      </div>
      <div className="hero-visual">
        <div className="visual-stamp">DATA<br/>×<br/>INSIGHT</div>
        <div className="hero-chart-card">
          <div className="chart-card-head"><span>PERFORMANCE OVERVIEW</span><span>DEMO DATA ↗</span></div>
          <div className="hero-metric"><div><small>TOTAL REVENUE</small><strong>Rp 2,48 <i>M</i></strong><span className="positive">↗ 18.6% <small>vs last period</small></span></div><div className="metric-bars"><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/><i/></div></div>
          <div className="line-chart"><svg viewBox="0 0 420 145" role="img" aria-label="Decorative upward trend chart"><defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#8b9470" stopOpacity=".28"/><stop offset="100%" stopColor="#8b9470" stopOpacity="0"/></linearGradient></defs><path d="M0 112 C35 100 42 120 76 86 S126 100 160 70 S208 90 240 55 S285 73 320 42 S370 52 420 12 L420 145 L0 145Z" fill="url(#area)"/><path d="M0 112 C35 100 42 120 76 86 S126 100 160 70 S208 90 240 55 S285 73 320 42 S370 52 420 12" fill="none" stroke="#6e7958" strokeWidth="3" strokeLinecap="round"/></svg><div className="chart-months"><span>JAN</span><span>FEB</span><span>MAR</span><span>APR</span><span>MAY</span><span>JUN</span></div></div>
          <div className="chart-card-bottom"><span><i className="legend-dot"/> REVENUE TREND</span><span>LAST 6 MONTHS</span></div>
        </div>
        <div className="floating-note"><Database size={15}/><span>RAW DATA</span><b>→</b><ChartNoAxesCombined size={16}/><span>INSIGHT</span></div>
        <div className="hero-visual-index">FIG. 01 — ANALYTICAL THINKING</div>
      </div>
      <a className="scroll-cue" href="#overview"><ArrowDown size={14}/> SCROLL TO EXPLORE</a>
    </section>

    <section className="intro-strip" id="overview"><p className="eyebrow">THE BIG PICTURE</p><p>{page?.body || <>I work at the intersection of <em>data, design, and decision-making</em> — turning spreadsheets and datasets into a clearer picture of what matters.</>}</p><span className="strip-index">01 / 05</span></section>

    <section className="home-section">
      <SectionHeading eyebrow="01 / WHAT I DO" title={<>From raw data<br/>to <em>real insight.</em></>} description="A practical toolkit for exploring data, building reliable reports, and communicating findings in a way people can act on."/>
      <div className="skill-grid">{skills.map(skill => <SkillPill key={skill.name} {...skill}/>)}</div>
      <Link to="/about" className="text-link">DISCOVER MY APPROACH <ArrowUpRight size={15}/></Link>
    </section>

    <section className="featured-section">
      <SectionHeading eyebrow="02 / SELECTED WORK" title={<>A closer look at<br/><em>the numbers.</em></>} description="A selection of analytical work and dashboard concepts. Sample datasets and project details can be replaced with your own published case studies."/>
      <div className="featured-grid">{(featured.length ? featured : portfolios.slice(0,2)).map(project => <ProjectCard key={project.id} project={project}/>)}</div>
      <Link to="/portfolio" className="button button-outline">VIEW ALL PORTFOLIO <ArrowUpRight size={15}/></Link>
    </section>

    <section className="home-cta"><div><p className="eyebrow">HAVE A DATA CHALLENGE?</p><h2>Let's find the<br/><em>story in it.</em></h2></div><Link to="/contact" className="cta-circle">START A<br/>CONVERSATION <ArrowUpRight size={20}/></Link><span className="cta-decoration">INSIGHT IS<br/>EVERYWHERE.</span></section>
  </main>;
}
