import { describe, expect, it } from 'vitest';
import { sanitizeRichText } from './richText.js';

describe('sanitizeRichText', () => {
  it('removes executable markup and event handlers while retaining safe formatting', () => {
    const result = sanitizeRichText('<p onclick="x()">Safe <strong>text</strong><script>alert(1)</script><iframe src="https://bad.test"></iframe></p>');
    expect(result).toContain('<p>Safe <strong>text</strong></p>');
    expect(result).not.toMatch(/script|iframe|onclick/i);
  });

  it('removes unsafe URL schemes and preserves HTTPS links', () => {
    const result = sanitizeRichText('<a href="javascript:alert(1)" onclick="x()">bad</a><a href="https://example.com" target="_blank">good</a>');
    const template = document.createElement('template');
    template.innerHTML = result;
    const [bad, good] = template.content.querySelectorAll('a');
    expect(bad.hasAttribute('href')).toBe(false);
    expect(good.getAttribute('href')).toBe('https://example.com');
    expect(good.hasAttribute('target')).toBe(false);
  });
});
