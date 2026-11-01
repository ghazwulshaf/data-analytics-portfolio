import { ArrowUpRight, Brain, Compass, Target, Workflow } from 'lucide-react';
import { Link } from 'react-router-dom';
import SectionHeading from '../components/SectionHeading.jsx';
import SkillPill from '../components/SkillPill.jsx';
import { useSite, usePage } from '../context/SiteContext.jsx';

const principles = [
  { icon: Brain, title: 'Analytical thinking', text: 'Memulai dari pertanyaan bisnis, menguji asumsi, lalu mencari pola yang benar-benar relevan.' },
  { icon: Target, title: 'Clarity over complexity', text: 'Memilih metrik dan visual yang tepat agar insight mudah dipahami oleh audiens.' },
  { icon: Workflow, title: 'Reliable process', text: 'Menjaga proses cleaning, transformasi, dan dokumentasi agar hasil analisis dapat dipercaya.' },
  { icon: Compass, title: 'Continuous learning', text: 'Terus mengeksplorasi tools, teknik, dan pendekatan baru untuk menyelesaikan masalah.' },
];

export default function About() {
  const { profile, skills } = useSite();
  const page = usePage('about');
  return <main className="inner-page">
    <section className="page-hero"><p className="eyebrow">ABOUT ME / 01</p><h1>{page?.title || <>Curious mind.<br/><em>Analytical eye.</em></>}</h1><p className="page-intro">{page?.subtitle || "Mengenal cara saya berpikir, bekerja, dan mengubah data menjadi cerita yang bermakna."}</p></section>
    <section className="about-layout">
      <div className="about-art"><div className="about-art-circle">DATA<br/>THINKING</div><div className="about-art-grid"><span>01</span><span>10</span><span>11</span><span>01</span><span>00</span><span>10</span><span>01</span><span>11</span><span>00</span></div><div className="about-art-caption">A MINDSET BUILT ON QUESTIONS</div></div>
      <div className="about-copy"><p className="eyebrow">A LITTLE INTRODUCTION</p><h2>Hi, I'm {profile.name}.<br/>I make data <em>make sense.</em></h2><p>{profile.about}</p><p>Saya menikmati proses dari awal hingga akhir: memahami kebutuhan, menyiapkan data, melakukan analisis, membangun visualisasi, lalu menyampaikan rekomendasi secara terstruktur.</p><div className="about-facts"><div><span>FOCUS</span><b>Data Analytics &amp; BI</b></div><div><span>LOCATION</span><b>{profile.location}</b></div><div><span>TOOLS</span><b>Excel · Tableau · Power BI</b></div></div><Link to="/contact" className="text-link">LET'S CONNECT <ArrowUpRight size={15}/></Link></div>
    </section>
    <section className="principles-section"><SectionHeading eyebrow="MY WORKING PRINCIPLES" title={<>Good analysis starts<br/>with <em>good questions.</em></>}/><div className="principle-grid">{principles.map(({icon:Icon,title,text},i)=><article key={title}><span className="principle-number">0{i+1}</span><Icon size={23} strokeWidth={1.5}/><h3>{title}</h3><p>{text}</p></article>)}</div></section>
    <section className="tools-section"><SectionHeading eyebrow="TOOLS & CAPABILITIES" title={<>My analytical<br/><em>toolkit.</em></>}/><div className="skill-grid">{skills.map(skill=><SkillPill key={skill.name} {...skill}/>)}</div></section>
  </main>;
}
