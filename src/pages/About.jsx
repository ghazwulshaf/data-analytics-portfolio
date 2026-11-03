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
  const { profile, skills, language } = useSite();
  const { t } = useTranslation();
  const page = usePage('about');
  const local = path => localizedPath(path, language);
  return <main className="inner-page">
    <section className="page-hero"><p className="eyebrow">ABOUT ME / 01</p><h1>{page?.title || <>{t('about.heroFirst')}<br/><em>{t('about.heroSecond')}</em></>}</h1><p className="page-intro">{page?.subtitle || t('about.description')}</p></section>
    <section className="about-layout">
      <div className="about-art"><div className="about-art-circle">DATA<br/>THINKING</div><div className="about-art-grid"><span>01</span><span>10</span><span>11</span><span>01</span><span>00</span><span>10</span><span>01</span><span>11</span><span>00</span></div><div className="about-art-caption">{t('about.artCaption')}</div></div>
      <div className="about-copy"><p className="eyebrow">{t('about.introduction').toUpperCase()}</p><h2>{t('about.greeting')}, {profile.name}.<br/>{t('about.statement')} <em>{t('about.statementEmphasis')}</em></h2><p>{profile.about}</p><p>{t('about.paragraph')}</p><div className="about-facts"><div><span>{t('about.focus').toUpperCase()}</span><b>{t('about.focusValue')}</b></div><div><span>{t('about.location').toUpperCase()}</span><b>{profile.location}</b></div><div><span>{t('about.tools').toUpperCase()}</span><b>{t('about.toolNames')}</b></div></div><Link to={local('/contact')} className="text-link">{t('common.connect').toUpperCase()} <ArrowUpRight size={15}/></Link></div>
    </section>
    <section className="principles-section"><SectionHeading eyebrow={t('about.principles').toUpperCase()} title={<>{t('about.principlesTitle')}</>}/><div className="principle-grid">{principles.map(({icon:Icon,key},i)=><article key={key}><span className="principle-number">0{i+1}</span><Icon size={23} strokeWidth={1.5}/><h3>{t(`about.${key}`)}</h3><p>{t(`about.${key}Text`)}</p></article>)}</div></section>
    <section className="tools-section"><SectionHeading eyebrow={t('about.toolkit').toUpperCase()} title={<>{t('about.toolkitTitle')}</>}/><div className="skill-grid">{skills.map(skill=><SkillPill key={skill.name} {...skill}/>)}</div></section>
  </main>;
}
