const allowedTags = new Set(['A', 'B', 'BLOCKQUOTE', 'BR', 'DIV', 'EM', 'H2', 'H3', 'H4', 'HR', 'I', 'LI', 'OL', 'P', 'STRONG', 'U', 'UL']);

export function sanitizeRichText(html = '') {
  const template = document.createElement('template');
  template.innerHTML = html;

  const cleanNode = node => {
    [...node.childNodes].forEach(child => {
      if (child.nodeType !== Node.ELEMENT_NODE) return;
      if (!allowedTags.has(child.tagName)) {
        if (['SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'SVG', 'MATH'].includes(child.tagName)) child.remove();
        else {
          child.replaceWith(...child.childNodes);
          cleanNode(node);
        }
        return;
      }

      [...child.attributes].forEach(attribute => {
        if (child.tagName !== 'A' || !['href', 'title'].includes(attribute.name.toLowerCase())) child.removeAttribute(attribute.name);
      });
      if (child.tagName === 'A') {
        const href = child.getAttribute('href') || '';
        try {
          const parsed = new URL(href, window.location.origin);
          if (!['http:', 'https:', 'mailto:'].includes(parsed.protocol)) child.removeAttribute('href');
        } catch {
          child.removeAttribute('href');
        }
      }
      cleanNode(child);
    });
  };

  cleanNode(template.content);
  return template.innerHTML;
}
