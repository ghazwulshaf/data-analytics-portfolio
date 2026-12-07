import { useState } from 'react';
import { ArrowUpRight, Link, Mail, MapPin } from 'lucide-react';
import { useSite, usePage } from '../context/SiteContext.jsx';
import { request } from '../lib/api.js';
import { useTranslation } from 'react-i18next';

export default function Contact() {
  const { profile, language, settings = {} } = useSite();
  const { t } = useTranslation();
  const page = usePage('contact');
  const visible = key => settings[`public.contact.show_${key}`] !== 'false';
  const additionalContacts = (() => {
    try {
      const value = JSON.parse(settings['public.contact.additional'] || '[]');
      return Array.isArray(value) ? value : [];
    } catch {
      return [];
    }
  })();
  const [form, setForm] = useState({ name: '', email: '', subject: '', message: '' });
  const [notice, setNotice] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const update = event => setForm({ ...form, [event.target.name]: event.target.value });
  const submit = async event => {
    event.preventDefault();
    setSubmitting(true);
    setNotice(t('common.sending'));
    try {
      const result = await request('/api/public/contact', {
        method: 'POST',
        body: { ...form, language_code: language },
      });
      setNotice(result.message);
      setForm({ name: '', email: '', subject: '', message: '' });
    } catch (error) {
      setNotice(`${error.message} ${t('contact.errorContact', { email: profile.email })}`);
    } finally {
      setSubmitting(false);
    }
  };

  return <main id="main-content" className="inner-page">
    <section className="page-hero">
      <p className="eyebrow">CONTACT / 04</p>
      <h1>{page?.title || (language === 'id' ? <>Mari bicara<br/><em>tentang data.</em></> : <>Let's talk<br/><em>about data.</em></>)}</h1>
      <p className="page-intro">{page?.subtitle || t('contact.intro')}</p>
    </section>
    <section className="contact-layout">
      <div className="contact-details">
        <p className="eyebrow">{t('contact.getInTouch').toUpperCase()}</p>
        <h2>{t('contact.heading')}</h2>
        {visible('email')&&profile.email&&<a className="contact-email" href={`mailto:${profile.email}`}><Mail size={18}/>{profile.email}<ArrowUpRight size={17}/></a>}
        {visible('location')&&<div className="contact-detail-row"><MapPin size={16}/><span>{profile.location}</span></div>}
        {visible('social')&&<div className="social-links">
          <a href={profile.linkedin_url || 'https://www.linkedin.com/'} target="_blank" rel="noreferrer"><Link size={16}/> {t('common.linkedin')} <ArrowUpRight size={13}/></a>
          <a href={profile.github_url || 'https://github.com/'} target="_blank" rel="noreferrer"><Link size={16}/> {t('common.github')} <ArrowUpRight size={13}/></a>
        </div>}
        {additionalContacts.map(item=>{
          const href=item.type==='phone'?`tel:${item.value.replace(/[^+\d]/g,'')}`:item.type==='address'?'':item.value;
          return <div className="contact-detail-row additional-contact" key={item.id}><Link size={16}/>{href?<a href={href} target={item.type==='url'||item.type==='social'?'_blank':undefined} rel={item.type==='url'||item.type==='social'?'noreferrer':undefined}>{item.label}: {item.value}</a>:<span>{item.label}: {item.value}</span>}</div>;
        })}
      </div>
      {visible('form')&&<form className="contact-form" onSubmit={submit}>
        <p className="eyebrow">{t('contact.sendMessage').toUpperCase()}</p>
        <label>{t('common.name').toUpperCase()}<input required name="name" value={form.name} onChange={update} placeholder={t('contact.namePlaceholder')}/></label>
        <label>{t('common.email').toUpperCase()}<input required type="email" name="email" value={form.email} onChange={update} placeholder={t('contact.emailPlaceholder')}/></label>
        <label>{t('common.subject').toUpperCase()}<input name="subject" value={form.subject} onChange={update} placeholder={t('contact.subjectPlaceholder')}/></label>
        <label>{t('common.message').toUpperCase()}<textarea required minLength="5" maxLength="5000" rows="5" name="message" value={form.message} onChange={update} placeholder={t('contact.messagePlaceholder')}/></label>
        <button className="button button-dark" type="submit" disabled={submitting}>{submitting ? t('common.sending').toUpperCase() : t('common.sendMessage').toUpperCase()} <ArrowUpRight size={16}/></button>
        {notice && <p className="form-notice" role="status" aria-live="polite">{notice}</p>}
      </form>}
    </section>
    {visible('footer')&&<div className="contact-bottom"><span>{t('contact.closing')}</span><span>{t('contact.tagline')}</span></div>}
  </main>;
}
