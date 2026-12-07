import { useEffect, useRef } from 'react';
import { Bold, Heading2, Heading3, Italic, Link2, List, ListOrdered, Quote, Underline } from 'lucide-react';
import { sanitizeRichText } from '../lib/richText.js';

const controls = [
  { command: 'bold', label: 'Bold', icon: Bold },
  { command: 'italic', label: 'Italic', icon: Italic },
  { command: 'underline', label: 'Underline', icon: Underline },
  { command: 'formatBlock', value: 'h2', label: 'Heading 2', icon: Heading2 },
  { command: 'formatBlock', value: 'h3', label: 'Heading 3', icon: Heading3 },
  { command: 'insertUnorderedList', label: 'Bulleted list', icon: List },
  { command: 'insertOrderedList', label: 'Numbered list', icon: ListOrdered },
  { command: 'formatBlock', value: 'blockquote', label: 'Quote', icon: Quote },
];

export default function RichTextEditor({ value, onChange }) {
  const editor = useRef(null);
  useEffect(() => {
    if (editor.current) editor.current.innerHTML = sanitizeRichText(value || '');
  }, [value]);
  const run = (command, argument = null) => {
    editor.current?.focus();
    document.execCommand(command, false, argument);
    onChange(editor.current?.innerHTML || '');
  };

  return <div className="rich-editor">
    <div className="rich-editor-toolbar" role="toolbar" aria-label="Format konten">
      {controls.map(({ command, value: argument, label, icon: Icon }) => <button key={label} type="button" title={label} aria-label={label} onMouseDown={event => event.preventDefault()} onClick={() => run(command, argument)}><Icon size={15}/></button>)}
      <button type="button" title="Insert link" aria-label="Insert link" onMouseDown={event => event.preventDefault()} onClick={() => { const url = window.prompt('URL tautan'); if (url) run('createLink', url); }}><Link2 size={15}/></button>
    </div>
    <div ref={editor} className="rich-editor-content" contentEditable suppressContentEditableWarning role="textbox" aria-multiline="true" aria-label="Detail konten" data-placeholder="Tulis detail portfolio atau project di sini..." onInput={event => onChange(event.currentTarget.innerHTML)} onPaste={event => {
      event.preventDefault();
      const pasted = event.clipboardData.getData('text/html') || event.clipboardData.getData('text/plain');
      document.execCommand('insertHTML', false, sanitizeRichText(pasted));
      onChange(editor.current?.innerHTML || '');
    }}/>
  </div>;
}
