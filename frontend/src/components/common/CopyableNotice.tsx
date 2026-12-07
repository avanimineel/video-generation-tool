import React, { useEffect, useState } from 'react';

export function copyPlainText(text: string): Promise<void> {
  if (navigator.clipboard?.writeText && window.isSecureContext) {
    return navigator.clipboard.writeText(text);
  }
  const area = document.createElement('textarea');
  area.value = text;
  area.setAttribute('readonly', '');
  area.style.position = 'fixed';
  area.style.opacity = '0';
  document.body.appendChild(area);
  area.focus();
  area.select();
  document.execCommand('copy');
  area.remove();
  return Promise.resolve();
}

let notify: ((text: string) => void) | null = null;

export function reportError(text: string) {
  const message = String(text || '').trim() || 'Something went wrong.';
  if (notify) notify(message);
}

export function CopyableNotice({ text, className = '' }: { text: string; className?: string }) {
  const [copied, setCopied] = useState(false);
  if (!text) return null;
  return (
    <div role="alert" className={`flex items-start gap-2 select-text cursor-text ${className}`}>
      <p className="min-w-0 flex-1 whitespace-pre-wrap select-text">{text}</p>
      <button
        type="button"
        onClick={() => {
          void copyPlainText(text).then(() => {
            setCopied(true);
            window.setTimeout(() => setCopied(false), 1500);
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
