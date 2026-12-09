import React, { useEffect, useState } from 'react';
import { api } from '../../services/api';
import { CopyableNotice } from '../common/CopyableNotice';

/** Studio accounts. Not a story, a line, or a project. */
export const StudioKeys: React.FC<{ open: boolean; onClose: () => void }> = ({ open, onClose }) => {
  const [gemini, setGemini] = useState('');
  const [pexels, setPexels] = useState('');
  const [pixabay, setPixabay] = useState('');
  const [geminiSaved, setGeminiSaved] = useState(false);
  const [note, setNote] = useState('');
  const [working, setWorking] = useState(false);

  useEffect(() => {
    if (!open) return;
    setNote('');
    api.getProviderConfiguration().then((status) => setGeminiSaved(Boolean(status.gemini_saved))).catch(() => setGeminiSaved(false));
  }, [open]);

  if (!open) return null;

  async function save() {
    const lines = gemini.split('\n').map((line) => line.trim()).filter(Boolean);
    if (!lines.length && !pexels.trim() && !pixabay.trim()) {
      setNote('Paste one Gemini key on each line, or a Pexels or Pixabay key.');
      return;
    }
    setWorking(true);
    setNote('');
    try {
      const saved = await api.saveProviderKeys({
        gemini_api_key: lines.join('\n') || undefined,
        pexels_api_key: pexels.trim() || undefined,
        pixabay_api_key: pixabay.trim() || undefined,
      });
      if (!saved) throw new Error('The keys could not be saved.');
      setGemini('');
      setPexels('');
      setPixabay('');
      if (lines.length) setGeminiSaved(true);
      setNote(
        lines.length > 1
          ? `${lines.length} Gemini keys are saved for this studio. The next key is used when one is over its limit.`
          : lines.length === 1
            ? 'The Gemini key is saved for this studio. Add another line when you have a second key.'
            : 'Saved for this studio. Every project uses these keys.',
      );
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
        className="mt-14 w-full max-w-md rounded-xl border border-neutral-200 bg-white p-4 text-neutral-900 shadow-lg"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="studio-keys-title" className="text-sm font-semibold">Studio keys</h2>
            <p className="mt-1 text-xs text-neutral-600">These keys are for this studio. Every project uses them.</p>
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
        <p className="mt-1 text-[11px] text-neutral-500">The Cursor key already saved with the studio is tried after these keys. A saved key is not shown again.</p>
        {geminiSaved && <p className="mt-1 text-[11px] text-neutral-700">A Gemini key is already saved for this studio. Paste another line to add one.</p>}
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-pexels-key">Pexels API key</label>
        <input id="studio-pexels-key" type="password" value={pexels} onChange={(event) => setPexels(event.target.value)} autoComplete="off" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-pixabay-key">Pixabay API key</label>
        <input id="studio-pixabay-key" type="password" value={pixabay} onChange={(event) => setPixabay(event.target.value)} autoComplete="off" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        {note && <CopyableNotice text={note} className="mt-3 text-xs text-neutral-800" />}
        <button type="button" disabled={working} onClick={() => { void save(); }} className="mt-3 rounded-md bg-neutral-900 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50">
          {working ? 'Saving…' : 'Save keys'}
        </button>
      </div>
    </div>
  );
};
