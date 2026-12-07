import { describe, expect, it, beforeEach } from 'vitest';
import { getLanguageFromPath, localizedPath, getLanguageFromPreferences } from './localization.js';

describe('localization helpers', () => {
  beforeEach(() => localStorage.clear());

  it('reads only supported locale prefixes and defaults to Indonesian', () => {
    expect(getLanguageFromPath('/en/about')).toBe('en');
    expect(getLanguageFromPath('/id')).toBe('id');
    expect(getLanguageFromPath('/fr/about')).toBe('id');
  });

  it('localizes paths without duplicating an existing locale', () => {
    expect(localizedPath('/portfolio/example', 'en')).toBe('/en/portfolio/example');
    expect(localizedPath('/id/about', 'en')).toBe('/en/about');
    expect(localizedPath('/', 'id')).toBe('/id/');
  });

  it('uses a supported saved preference before the browser language', () => {
    Object.defineProperty(navigator, 'language', { configurable: true, value: 'en-US' });
    expect(getLanguageFromPreferences()).toBe('en');
    localStorage.setItem('portfolio_language', 'id');
    expect(getLanguageFromPreferences()).toBe('id');
    localStorage.setItem('portfolio_language', 'fr');
    expect(getLanguageFromPreferences()).toBe('en');
  });
});
