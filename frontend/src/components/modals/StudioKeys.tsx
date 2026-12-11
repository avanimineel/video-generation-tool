import React, { useEffect, useState } from 'react';
import { api } from '../../services/api';
import { CopyableNotice } from '../common/CopyableNotice';

/** Studio accounts. Not a story, a line, or a project. */
export const StudioKeys: React.FC<{ open: boolean; onClose: () => void }> = ({ open, onClose }) => {
  const [gemini, setGemini] = useState('');
  const [pexels, setPexels] = useState('');
  const [pixabay, setPixabay] = useState('');
  const [cloudflareAccount, setCloudflareAccount] = useState('');
  const [cloudflareToken, setCloudflareToken] = useState('');
  const [krea, setKrea] = useState('');
  const [anthropic, setAnthropic] = useState('');
  const [geminiSaved, setGeminiSaved] = useState(false);
  const [kreaSaved, setKreaSaved] = useState(false);
  const [anthropicSaved, setAnthropicSaved] = useState(false);
  const [cloudflareAccountSaved, setCloudflareAccountSaved] = useState(false);
  const [cloudflareTokenSaved, setCloudflareTokenSaved] = useState(false);
  const [note, setNote] = useState('');
  const [working, setWorking] = useState(false);

  useEffect(() => {
    if (!open) return;
    setNote('');
    api.getProviderConfiguration().then((status) => {
      setGemini(status.gemini_api_key || '');
      setPexels(status.pexels_api_key || '');
      setPixabay(status.pixabay_api_key || '');
      setCloudflareAccount(status.cloudflare_account_id || '');
      setCloudflareToken(status.cloudflare_api_token || '');
      setKrea(status.krea_api_key || '');
      setAnthropic(status.anthropic_api_key || '');
      setGeminiSaved(Boolean(status.gemini_saved));
      setCloudflareAccountSaved(Boolean(status.cloudflare_account_saved));
      setCloudflareTokenSaved(Boolean(status.cloudflare_token_saved));
      setKreaSaved(Boolean(status.krea_saved));
      setAnthropicSaved(Boolean(status.anthropic_saved));
    }).catch(() => {
      setGeminiSaved(false);
      setCloudflareAccountSaved(false);
      setCloudflareTokenSaved(false);
      setKreaSaved(false);
      setAnthropicSaved(false);
    });
  }, [open]);

  if (!open) return null;

  async function save() {
    const lines = gemini.split('\n').map((line) => line.trim()).filter(Boolean);
    const account = cloudflareAccount.trim();
    const token = cloudflareToken.trim();
    if ((account && !token) || (!account && token)) {
      setNote('Paste the Cloudflare account id and the API token together.');
      return;
    }
    if (!lines.length && !pexels.trim() && !pixabay.trim() && !account && !krea.trim() && !anthropic.trim()) {
      setNote('Paste one Gemini key on each line, a Pexels or Pixabay key, the Cloudflare account, a Krea key, or an Anthropic key.');
      return;
    }
    setWorking(true);
    setNote('');
    try {
      const saved = await api.saveProviderKeys({
        gemini_api_key: lines.join('\n') || undefined,
        pexels_api_key: pexels.trim() || undefined,
        pixabay_api_key: pixabay.trim() || undefined,
        cloudflare_account_id: account || undefined,
        cloudflare_api_token: token || undefined,
        krea_api_key: krea.trim() || undefined,
        anthropic_api_key: anthropic.trim() || undefined,
      });
      if (!saved) throw new Error('The keys could not be saved.');
      if (lines.length) setGeminiSaved(true);
      if (krea.trim()) setKreaSaved(true);
      if (anthropic.trim()) setAnthropicSaved(true);
      if (account) {
        setCloudflareAccountSaved(true);
        setCloudflareTokenSaved(true);
      }
      const parts: string[] = [];
      if (lines.length > 1) parts.push(`${lines.length} Gemini keys are saved for this studio. The next key is used when one is over its limit.`);
      else if (lines.length === 1) parts.push('The Gemini key is saved for this studio. Add another line when you have a second key.');
      if (account) parts.push('The Cloudflare account is saved for this studio. Every project uses it.');
      if (krea.trim()) parts.push('The Krea key is saved for this studio. Every project uses it.');
      if (anthropic.trim()) parts.push('The Anthropic key is saved for this studio. Sonnet writes the motion for every look.');
      setNote(parts.length ? parts.join(' ') : 'Saved for this studio. Every project uses these keys.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The keys could not be saved.');
    } finally {
      setWorking(false);
    }
  }

  return (
    <div className="fixed inset-0 z-[70] flex items-start justify-center bg-neutral-900/40 p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-labelledby="studio-keys-title"
        className="mt-14 max-h-[calc(100vh-5rem)] w-full max-w-md overflow-y-auto rounded-xl border border-neutral-200 bg-white p-4 text-neutral-900 shadow-lg"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="studio-keys-title" className="text-sm font-semibold">Studio keys</h2>
            <p className="mt-1 text-xs text-neutral-600">These keys are for this studio. Every project uses them. Opening Keys shows the saved keys again.</p>
          </div>
          <button type="button" onClick={onClose} className="rounded-md border border-neutral-200 px-2 py-1 text-xs font-semibold hover:bg-neutral-50">Close</button>
        </div>
        <label className="mt-4 block text-xs font-semibold" htmlFor="studio-gemini-keys">Google Gemini API keys</label>
        <textarea
          id="studio-gemini-keys"
          value={gemini}
          onChange={(event) => setGemini(event.target.value)}
          rows={4}
          placeholder="One key per line. The next key is used when one is over its limit."
          className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono"
        />
        <p className="mt-1 text-[11px] text-neutral-500">One key on each line. The next key is used when one is over its limit. The Cursor key already saved with the studio is tried after these keys.</p>
        {geminiSaved && !gemini.trim() && <p className="mt-1 text-[11px] text-neutral-700">A Gemini key is already saved for this studio.</p>}
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-pexels-key">Pexels API key</label>
        <input id="studio-pexels-key" value={pexels} onChange={(event) => setPexels(event.target.value)} autoComplete="off" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-pixabay-key">Pixabay API key</label>
        <input id="studio-pixabay-key" value={pixabay} onChange={(event) => setPixabay(event.target.value)} autoComplete="off" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-cloudflare-account">Cloudflare account id</label>
        <input id="studio-cloudflare-account" value={cloudflareAccount} onChange={(event) => setCloudflareAccount(event.target.value)} autoComplete="off" placeholder="From Workers AI, Use REST API" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-cloudflare-token">Cloudflare API token</label>
        <input id="studio-cloudflare-token" value={cloudflareToken} onChange={(event) => setCloudflareToken(event.target.value)} autoComplete="off" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <p className="mt-1 text-[11px] text-neutral-500">Used for pictures from Cloudflare.</p>
        {cloudflareAccountSaved && cloudflareTokenSaved && !cloudflareAccount.trim() && !cloudflareToken.trim() && <p className="mt-1 text-[11px] text-neutral-700">A Cloudflare account is already saved for this studio.</p>}
        {cloudflareAccountSaved && !cloudflareTokenSaved && <p className="mt-1 text-[11px] text-neutral-700">The Cloudflare account id is saved. Paste the API token as well.</p>}
        {!cloudflareAccountSaved && cloudflareTokenSaved && <p className="mt-1 text-[11px] text-neutral-700">The Cloudflare API token is saved. Paste the account id as well.</p>}
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-krea-key">Krea API key</label>
        <input id="studio-krea-key" value={krea} onChange={(event) => setKrea(event.target.value)} autoComplete="off" placeholder="From krea.ai/app/api/tokens" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <p className="mt-1 text-[11px] text-neutral-500">Used for pictures and video from Krea.</p>
        {kreaSaved && !krea.trim() && <p className="mt-1 text-[11px] text-neutral-700">A Krea key is already saved for this studio.</p>}
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-anthropic-key">Anthropic API key</label>
        <input id="studio-anthropic-key" value={anthropic} onChange={(event) => setAnthropic(event.target.value)} autoComplete="off" placeholder="Used by Sonnet to write the motion" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <p className="mt-1 text-[11px] text-neutral-500">Sonnet writes the motion card. Remotion draws that card for every look.</p>
        {anthropicSaved && !anthropic.trim() && <p className="mt-1 text-[11px] text-neutral-700">An Anthropic key is already saved for this studio.</p>}
        {note && <CopyableNotice text={note} className="mt-3 text-xs text-neutral-800" />}
        <button type="button" disabled={working} onClick={() => { void save(); }} className="mt-3 rounded-md bg-neutral-900 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50">
          {working ? 'Saving…' : 'Save keys'}
        </button>
      </div>
    </div>
  );
};
