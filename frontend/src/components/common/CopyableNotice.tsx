import React, { useEffect, useRef, useState } from 'react';

function copyWithSelection(text: string): Promise<void> {
  const area = document.createElement('textarea');
  area.value = text;
  area.setAttribute('readonly', '');
  area.style.position = 'fixed';
  area.style.top = '0';
  area.style.left = '0';
  area.style.width = '2em';
  area.style.height = '2em';
  area.style.padding = '0';
  area.style.border = 'none';
  area.style.outline = 'none';
  area.style.boxShadow = 'none';
  area.style.background = 'transparent';
  area.style.fontSize = '16px';
  document.body.appendChild(area);
  area.focus();
  area.select();
  area.setSelectionRange(0, text.length);
  let ok = false;
  try {
    ok = document.execCommand('copy');
  } catch {
    ok = false;
  }
  area.remove();
  return ok ? Promise.resolve() : Promise.reject(new Error('Copy failed'));
}

export function copyPlainText(text: string): Promise<void> {
  const value = String(text ?? '');
  if (navigator.clipboard?.writeText) {
    return navigator.clipboard.writeText(value).catch(() => copyWithSelection(value));
  }
  return copyWithSelection(value);
}

let notify: ((text: string) => void) | null = null;

export function reportError(text: string) {
  const message = String(text || '').trim() || 'Something went wrong.';
  if (notify) notify(message);
}

export function CopyableNotice({ text, className = '' }: { text: string; className?: string }) {
  const [copied, setCopied] = useState(false);
  const [hint, setHint] = useState('');
  const textRef = useRef<HTMLParagraphElement>(null);
  if (!text) return null;
  return (
    <div role="alert" className={`flex items-start gap-2 select-text cursor-text ${className}`}>
      <div className="min-w-0 flex-1">
        <p ref={textRef} className="whitespace-pre-wrap select-text">{text}</p>
        {hint && <p className="mt-1 text-[11px] text-neutral-500">{hint}</p>}
      </div>
      <button
        type="button"
        onClick={() => {
          void copyPlainText(text).then(() => {
            setHint('');
            setCopied(true);
            window.setTimeout(() => setCopied(false), 1500);
          }).catch(() => {
            const node = textRef.current;
            if (node) {
              const range = document.createRange();
              range.selectNodeContents(node);
              const selection = window.getSelection();
              selection?.removeAllRanges();
              selection?.addRange(range);
            }
            setCopied(false);
            setHint('Selected. Press Ctrl+C.');
          });
        }}
        className="shrink-0 rounded-md border border-amber-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-amber-950 hover:bg-amber-100"
      >
        {copied ? 'Copied' : 'Copy'}
      </button>
    </div>
  );
}

export function ErrorNoticeHost() {
  const [text, setText] = useState('');
  useEffect(() => {
    notify = setText;
    return () => {
      if (notify === setText) notify = null;
    };
  }, []);
  if (!text) return null;
  return (
    <div className="fixed top-3 left-1/2 z-[80] w-[min(40rem,calc(100%-2rem))] -translate-x-1/2">
      <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 shadow-lg text-xs text-amber-950">
        <CopyableNotice text={text} />
        <div className="mt-2 flex justify-end">
          <button type="button" onClick={() => setText('')} className="text-[11px] font-semibold text-neutral-600 hover:text-neutral-900">
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
