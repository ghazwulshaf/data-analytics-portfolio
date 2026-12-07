import React from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource/dm-sans/400.css';
import '@fontsource/dm-sans/500.css';
import '@fontsource/dm-sans/600.css';
import '@fontsource/dm-sans/700.css';
import '@fontsource/dm-mono/400.css';
import '@fontsource/dm-mono/500.css';
import '@fontsource/playfair-display/500.css';
import '@fontsource/playfair-display/600.css';
import '@fontsource/playfair-display/500-italic.css';
import '@fontsource/playfair-display/600-italic.css';
import { BrowserRouter } from 'react-router-dom';
import App from './App.jsx';
import { SiteProvider } from './context/SiteContext.jsx';
import './i18n.js';
import './styles.css';
import './responsive-overrides.css';
import './admin/admin.css';
import './admin-responsive.css';
import './detail-pages.css';

createRoot(document.getElementById('root')).render(
  <React.StrictMode><BrowserRouter><SiteProvider><App/></SiteProvider></BrowserRouter></React.StrictMode>
);
