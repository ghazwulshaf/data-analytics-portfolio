import { useState } from 'react';
import { ArrowUpRight, Link, Mail, MapPin } from 'lucide-react';
import { useSite, usePage } from '../context/SiteContext.jsx';
import { request } from '../lib/api.js';
import { useTranslation } from 'react-i18next';

export default function Contact() {
  const { profile, language } = useSite();
  const { t } = useTranslation();
  const page = usePage('contact');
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
        <a className="contact-email" href={`mailto:${profile.email}`}><Mail size={18}/>{profile.email}<ArrowUpRight size={17}/></a>
        <div className="contact-detail-row"><MapPin size={16}/><span>{profile.location}</span></div>
        <div className="social-links">
          <a href={profile.linkedin_url || 'https://www.linkedin.com/'} target="_blank" rel="noreferrer"><Link size={16}/> {t('common.linkedin')} <ArrowUpRight size={13}/></a>
          <a href={profile.github_url || 'https://github.com/'} target="_blank" rel="noreferrer"><Link size={16}/> {t('common.github')} <ArrowUpRight size={13}/></a>
        </div>
      </div>
      <form className="contact-form" onSubmit={submit}>
        <p className="eyebrow">{t('contact.sendMessage').toUpperCase()}</p>
        <label>{t('common.name').toUpperCase()}<input required name="name" value={form.name} onChange={update} placeholder={t('contact.namePlaceholder')}/></label>
        <label>{t('common.email').toUpperCase()}<input required type="email" name="email" value={form.email} onChange={update} placeholder={t('contact.emailPlaceholder')}/></label>
        <label>{t('common.subject').toUpperCase()}<input name="subject" value={form.subject} onChange={update} placeholder={t('contact.subjectPlaceholder')}/></label>
        <label>{t('common.message').toUpperCase()}<textarea required minLength="5" maxLength="5000" rows="5" name="message" value={form.message} onChange={update} placeholder={t('contact.messagePlaceholder')}/></label>
        <button className="button button-dark" type="submit" disabled={submitting}>{submitting ? t('common.sending').toUpperCase() : t('common.sendMessage').toUpperCase()} <ArrowUpRight size={16}/></button>
        {notice && <p className="form-notice" role="status" aria-live="polite">{notice}</p>}
      </form>
    </section>
    <div className="contact-bottom"><span>{t('contact.closing')}</span><span>{t('contact.tagline')}</span></div>
  </main>;
}
