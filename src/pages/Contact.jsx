import { useState } from 'react';
import { ArrowUpRight, Mail, MapPin } from 'lucide-react';
import { useSite, usePage } from '../context/SiteContext.jsx';
import { request } from '../lib/api.js';

export default function Contact() {
  const { profile } = useSite();
  const page = usePage('contact');
  const [form,setForm]=useState({name:'',email:'',subject:'',message:''});
  const [notice,setNotice]=useState('');
  const update=e=>setForm({...form,[e.target.name]:e.target.value});
  const submit=async e=>{e.preventDefault();setNotice('Mengirim pesan...');try{const result=await request('/api/public/contact',{method:'POST',body:form});setNotice(result.message);setForm({name:'',email:'',subject:'',message:''});}catch(err){setNotice(err.message+' Silakan hubungi melalui '+profile.email);}};
  return <main className="inner-page">
    <section className="page-hero"><p className="eyebrow">CONTACT / 04</p><h1>{page?.title || <>Let's talk<br/><em>about data.</em></>}</h1><p className="page-intro">{page?.subtitle || "Punya pertanyaan, ide kolaborasi, atau tantangan analisis yang ingin diselesaikan? Saya terbuka untuk berdiskusi."}</p></section>
    <section className="contact-layout">
      <div className="contact-details"><p className="eyebrow">GET IN TOUCH</p><h2>Every good project<br/>starts with a <em>hello.</em></h2><a className="contact-email" href={`mailto:${profile.email}`}><Mail size={18}/>{profile.email}<ArrowUpRight size={17}/></a><div className="contact-detail-row"><MapPin size={16}/><span>{profile.location}</span></div><div className="social-links"><a href={profile.linkedin_url || "https://www.linkedin.com/"} target="_blank" rel="noreferrer"><svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.78C.8 0 0 .77 0 1.73v20.54C0 23.23.8 24 1.78 24h20.44c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg> LINKEDIN <ArrowUpRight size={13}/></a><a href={profile.github_url || "https://github.com/"} target="_blank" rel="noreferrer"><svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M12 .9a11.1 11.1 0 0 0-3.51 21.63c.55.1.76-.24.76-.54v-2.1c-3.1.67-3.75-1.32-3.75-1.32-.5-1.28-1.23-1.62-1.23-1.62-1.01-.69.08-.68.08-.68 1.12.08 1.71 1.15 1.71 1.15 1 .1.76 2.3 3.62 1.63.1-.72.39-1.21.7-1.49-2.48-.28-5.09-1.24-5.09-5.53 0-1.22.44-2.22 1.15-3-.12-.28-.5-1.42.11-2.95 0 0 .94-.3 3.05 1.14a10.6 10.6 0 0 1 5.55 0c2.12-1.44 3.05-1.14 3.05-1.14.61 1.53.23 2.67.11 2.95.72.78 1.15 1.78 1.15 3 0 4.3-2.61 5.25-5.1 5.52.4.35.75 1.03.75 2.08v3.08c0 .3.2.65.77.54A11.1 11.1 0 0 0 12 .9z"/></svg> GITHUB <ArrowUpRight size={13}/></a></div></div>
      <form className="contact-form" onSubmit={submit}><p className="eyebrow">SEND A MESSAGE</p><label>YOUR NAME<input required name="name" value={form.name} onChange={update} placeholder="Your name"/></label><label>EMAIL ADDRESS<input required type="email" name="email" value={form.email} onChange={update} placeholder="name@email.com"/></label><label>SUBJECT<input name="subject" value={form.subject} onChange={update} placeholder="What would you like to discuss?"/></label><label>MESSAGE<textarea required rows="5" name="message" value={form.message} onChange={update} placeholder="Tell me a little about your idea..."/></label><button className="button button-dark" type="submit">SEND MESSAGE <ArrowUpRight size={16}/></button>{notice&&<p className="form-notice">{notice}</p>}</form>
    </section>
    <div className="contact-bottom"><span>THANK YOU FOR STOPPING BY.</span><span>DATA · CLARITY · IMPACT</span></div>
  </main>;
}
