import { ArrowDown, ArrowUpRight, ChartNoAxesCombined, MoveRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import SectionHeading from '../components/SectionHeading.jsx';
import ProjectCard from '../components/ProjectCard.jsx';
import SkillPill from '../components/SkillPill.jsx';
import { useSite, usePage } from '../context/SiteContext.jsx';
import { useTranslation } from 'react-i18next';
import { localizedPath } from '../lib/localization.js';

export default function Home() {
  const { profile, portfolios, projects, skills, experiences = [], language } = useSite();
  const { t } = useTranslation();
  const page = usePage('home');
  const local = path => localizedPath(path, language);
  const featured = portfolios.filter(item => item.featured).slice(0, 2);
  const capabilities = skills.filter(item => (item.kind || 'capability') === 'capability');
  const tools = skills.filter(item => item.kind === 'tool');
  return <main id="main-content">
    <section className="home-hero">
      <div className="hero-copy">
        <p className="eyebrow"><span className="tiny-star">✳</span> {t('home.hello', { name: (profile.name || '').toUpperCase() }).toUpperCase()}</p>
        <h1>{page?.title || <>Turning data<br />into <em>decisions.</em></>}</h1>
        <p className="hero-lead">{page?.subtitle || profile.intro}</p>
        <div className="hero-actions"><Link to={local('/portfolio')} className="button button-dark">{t('home.explore')} <ArrowUpRight size={16} /></Link><Link to={local('/about')} className="underlined-link">{t('home.aboutMe')} <MoveRight size={15} /></Link></div>
        <div className="hero-footnote"><span className="status-dot" /> {t('home.available')} <span className="hero-location">{t('home.basedIn').toUpperCase()} {(profile.location || '').toUpperCase()}</span></div>
      </div>
      <div className="hero-visual hero-bento">
        <div className="bento-label"><ChartNoAxesCombined size={16}/> {t('home.snapshot').toUpperCase()}</div>
        <div className="hero-bento-grid">
          <article className="bento-card bento-primary">
            <span className="eyebrow">{t('home.publishedProjects').toUpperCase()}</span>
            <strong>{projects.length.toString().padStart(2, '0')}</strong>
            <span>{t('home.projects')}</span>
          </article>
          <article className="bento-card bento-secondary">
            <span className="eyebrow">{t('home.toolkit').toUpperCase()}</span>
            <strong>{capabilities.length.toString().padStart(2, '0')}</strong>
            <span>{t('home.skillAreas')}</span>
          </article>
          <article className="bento-card bento-wide">
            <span className="eyebrow">{t('home.basedIn').toUpperCase()}</span>
            <strong>{profile.location}</strong>
            <span>{profile.role}</span>
          </article>
          <article className="bento-card bento-tools">
            <span className="eyebrow">{t('home.toolsMethods').toUpperCase()}</span>
            <div className="tag-row">{(tools.length ? tools : skills).slice(0, 4).map(skill => <span key={skill.name}>{skill.name}</span>)}</div>
          </article>
        </div>
        <p className="bento-footnote">{t('home.countNote')}</p>
      </div>
      <a className="scroll-cue" href="#overview"><ArrowDown size={14}/> {t('common.scrollToExplore')}</a>
    </section>

    <section className="intro-strip" id="overview"><p className="eyebrow">{t('common.bigPicture')}</p><p>{page?.body || t('home.introFallback')}</p><span className="strip-index">01 / 05</span></section>

    <section className="home-section">
      <SectionHeading eyebrow={`01 / ${t('home.whatIDo').toUpperCase()}`} title={<>{t('home.approach')}</>} description={profile.intro}/>
      <div className="skill-grid">{capabilities.map(skill => <SkillPill key={skill.name} {...skill}/>)}</div>
      <Link to={local('/about')} className="text-link">{t('home.aboutMe')} <ArrowUpRight size={15}/></Link>
    </section>

    <section className="featured-section">
      <SectionHeading eyebrow={`02 / ${t('home.selectedWork').toUpperCase()}`} title={<>{t('home.process')}</>} description={t('home.projectDescription')}/>
      <div className="featured-grid">{(featured.length ? featured : portfolios.slice(0,2)).map(project => <ProjectCard key={project.id} project={project}/>)}</div>
      <Link to={local('/portfolio')} className="button button-outline">{t('home.allPortfolio')} <ArrowUpRight size={15}/></Link>
    </section>

    {[
      {kind:'work',label:language==='id'?'Pengalaman kerja':'Work experience',number:'03',description:language==='id'?'Peran profesional dan kontribusi di lingkungan kerja.':'Professional roles and contributions at work.'},
      {kind:'organization',label:language==='id'?'Pengalaman organisasi':'Organization experience',number:'04',description:language==='id'?'Peran dan kontribusi dalam kegiatan organisasi.':'Roles and contributions in organizations.'},
    ].map(({kind,label,number,description})=>{
      const items=experiences.filter(item=>item.kind===kind);
      return <section className="home-section home-experience-section" key={kind}>
        <SectionHeading eyebrow={`${number} / ${language==='id'?'PENGALAMAN':'EXPERIENCE'}`} title={label} description={description}/>
        {items.length?<div className="cv-entry-list">{items.slice(0,2).map(item=><article className="cv-entry" key={item.id}><div className="cv-entry-date">{item.start_date}{item.end_date?` — ${item.end_date}`:` — ${language==='id'?'Sekarang':'Present'}`}</div><div><h3>{item.title}</h3><p className="cv-entry-org">{item.organization}{item.location?` · ${item.location}`:''}</p>{item.description&&<p className="cv-entry-description">{item.description}</p>}</div></article>)}</div>:<p className="cv-empty">{language==='id'?'Belum ada pengalaman yang ditampilkan.':'No experience to display yet.'}</p>}
        <Link to={local('/about')} className="text-link">{t('home.aboutMe')} <ArrowUpRight size={15}/></Link>
      </section>;
    })}

    <section className="home-cta"><div><p className="eyebrow">{t('home.challenge').toUpperCase()}</p><h2>{t('home.cta')}</h2></div><Link to={local('/contact')} className="cta-circle">{t('home.conversation')} <ArrowUpRight size={20}/></Link><span className="cta-decoration">{t('home.ctaDecoration')}</span></section>
  </main>;
}
