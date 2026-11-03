import { ArrowUpRight, Brain, Compass, Target, Workflow } from 'lucide-react';
import { Link } from 'react-router-dom';
import SectionHeading from '../components/SectionHeading.jsx';
import SkillPill from '../components/SkillPill.jsx';
import { useSite, usePage } from '../context/SiteContext.jsx';
import { useTranslation } from 'react-i18next';
import { localizedPath } from '../lib/localization.js';

const principles = [
  { icon: Brain, key: 'principleThinking' },
  { icon: Target, key: 'principleClarity' },
  { icon: Workflow, key: 'principleProcess' },
  { icon: Compass, key: 'principleLearning' },
];

export default function About() {
  const { profile, skills, experiences = [], language } = useSite();
  const capabilities = skills.filter(item => (item.kind || 'capability') === 'capability');
  const tools = skills.filter(item => item.kind === 'tool');
  const cvLabels = language === 'id'
    ? { work: 'Pengalaman kerja', organization: 'Pengalaman organisasi', tools: 'Tools yang saya gunakan', skills: 'Kemampuan', current: 'Sekarang', emptyWork: 'Pengalaman kerja belum ditambahkan.', emptyOrg: 'Pengalaman organisasi belum ditambahkan.', emptyTools: 'Tools belum ditambahkan.' }
    : { work: 'Work experience', organization: 'Organization experience', tools: 'Tools I use', skills: 'Capabilities', current: 'Present', emptyWork: 'No work experience has been added yet.', emptyOrg: 'No organization experience has been added yet.', emptyTools: 'No tools have been added yet.' };
  const { t } = useTranslation();
  const page = usePage('about');
  const local = path => localizedPath(path, language);
  return <main id="main-content" className="inner-page">
    <section className="page-hero"><p className="eyebrow">ABOUT ME / 01</p><h1>{page?.title || <>{t('about.heroFirst')}<br/><em>{t('about.heroSecond')}</em></>}</h1><p className="page-intro">{page?.subtitle || t('about.description')}</p></section>
    <section className="about-layout">
      <div className="about-art"><div className="about-art-circle">DATA<br/>THINKING</div><div className="about-art-grid"><span>01</span><span>10</span><span>11</span><span>01</span><span>00</span><span>10</span><span>01</span><span>11</span><span>00</span></div><div className="about-art-caption">{t('about.artCaption')}</div></div>
      <div className="about-copy"><p className="eyebrow">{t('about.introduction').toUpperCase()}</p><h2>{t('about.greeting')}, {profile.name}.<br/>{t('about.statement')} <em>{t('about.statementEmphasis')}</em></h2><p>{profile.about}</p><p>{t('about.paragraph')}</p><div className="about-facts"><div><span>{t('about.focus').toUpperCase()}</span><b>{t('about.focusValue')}</b></div><div><span>{t('about.location').toUpperCase()}</span><b>{profile.location}</b></div><div><span>{t('about.tools').toUpperCase()}</span><b>{t('about.toolNames')}</b></div></div><Link to={local('/contact')} className="text-link">{t('common.connect').toUpperCase()} <ArrowUpRight size={15}/></Link></div>
    </section>
    <section className="principles-section"><SectionHeading eyebrow={t('about.principles').toUpperCase()} title={<>{t('about.principlesTitle')}</>}/><div className="principle-grid">{principles.map(({icon:Icon,key},i)=><article key={key}><span className="principle-number">0{i+1}</span><Icon size={23} strokeWidth={1.5}/><h3>{t(`about.${key}`)}</h3><p>{t(`about.${key}Text`)}</p></article>)}</div></section>
    <section className="cv-experience-section"><SectionHeading eyebrow="CV / EXPERIENCE" title={cvLabels.work}/>{experiences.filter(item=>item.kind==='work').length?<div className="cv-entry-list">{experiences.filter(item=>item.kind==='work').map(item=><article className="cv-entry" key={item.id}><div className="cv-entry-date">{item.start_date}{item.end_date?` — ${item.end_date}`:` — ${cvLabels.current}`}</div><div><h3>{item.title}</h3><p className="cv-entry-org">{item.organization}{item.location?` · ${item.location}`:''}</p>{item.description&&<p className="cv-entry-description">{item.description}</p>}</div></article>)}</div>:<p className="cv-empty">{cvLabels.emptyWork}</p>}</section>
    <section className="cv-experience-section"><SectionHeading eyebrow="CV / EXPERIENCE" title={cvLabels.organization}/>{experiences.filter(item=>item.kind==='organization').length?<div className="cv-entry-list">{experiences.filter(item=>item.kind==='organization').map(item=><article className="cv-entry" key={item.id}><div className="cv-entry-date">{item.start_date}{item.end_date?` — ${item.end_date}`:` — ${cvLabels.current}`}</div><div><h3>{item.title}</h3><p className="cv-entry-org">{item.organization}{item.location?` · ${item.location}`:''}</p>{item.description&&<p className="cv-entry-description">{item.description}</p>}</div></article>)}</div>:<p className="cv-empty">{cvLabels.emptyOrg}</p>}</section>
    <section className="tools-section"><SectionHeading eyebrow="TOOLS" title={cvLabels.tools}/>{tools.length?<div className="cv-tool-list">{tools.map(tool=><span className="cv-tool-chip" key={tool.id}>{tool.name}</span>)}</div>:<p className="cv-empty">{cvLabels.emptyTools}</p>}</section>
    <section className="tools-section"><SectionHeading eyebrow="CAPABILITIES" title={cvLabels.skills}/><div className="skill-grid">{capabilities.map(skill=><SkillPill key={skill.name} {...skill}/>)}</div></section>
  </main>;
}
