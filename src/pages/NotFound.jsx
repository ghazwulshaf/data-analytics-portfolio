import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useSite } from '../context/SiteContext.jsx';
import { localizedPath } from '../lib/localization.js';
export default function NotFound(){
  const { t } = useTranslation();
  const { language = 'id' } = useSite() || {};
  return <main id="main-content" className="not-found"><p className="eyebrow">404 / {t('common.error404').toUpperCase()}</p><h1>{t('common.lostIn')}<br/><em>{t('common.data')}</em></h1><p>{t('common.notFound')}</p><Link className="button button-dark" to={localizedPath('/',language)}>{t('common.backHome').toUpperCase()}</Link></main>
}
