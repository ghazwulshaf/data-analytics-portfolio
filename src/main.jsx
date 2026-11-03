import React from 'react';
import { createRoot } from 'react-dom/client';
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
