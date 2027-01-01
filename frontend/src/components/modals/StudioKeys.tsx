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
  const [notionToken, setNotionToken] = useState('');
  const [notionDatabaseId, setNotionDatabaseId] = useState('');
  const [notionParentPageId, setNotionParentPageId] = useState('');
  const [geminiSaved, setGeminiSaved] = useState(false);
  const [cloudflareAccountSaved, setCloudflareAccountSaved] = useState(false);
  const [cloudflareTokenSaved, setCloudflareTokenSaved] = useState(false);
  const [notionSaved, setNotionSaved] = useState(false);
  const [note, setNote] = useState('');
  const [notionNote, setNotionNote] = useState('');
  const [working, setWorking] = useState(false);
  const [syncingNotion, setSyncingNotion] = useState<'' | 'both' | 'push' | 'pull'>('');

  useEffect(() => {
    if (!open) return;
    setNote('');
    setNotionNote('');
    api.getProviderConfiguration().then((status) => {
      setGemini(status.gemini_api_key || '');
      setPexels(status.pexels_api_key || '');
      setPixabay(status.pixabay_api_key || '');
      setCloudflareAccount(status.cloudflare_account_id || '');
      setCloudflareToken(status.cloudflare_api_token || '');
      setNotionToken(status.notion_api_key || '');
      setNotionDatabaseId(status.notion_looks_database_id || '');
      setNotionParentPageId(status.notion_parent_page_id || '');
      setGeminiSaved(Boolean(status.gemini_saved));
      setCloudflareAccountSaved(Boolean(status.cloudflare_account_saved));
      setCloudflareTokenSaved(Boolean(status.cloudflare_token_saved));
      setNotionSaved(Boolean(status.notion_saved));
    }).catch(() => {
      setGeminiSaved(false);
      setCloudflareAccountSaved(false);
      setCloudflareTokenSaved(false);
      setNotionSaved(false);
    });
    api.getLookKnowledge().then((info) => {
      if (info.database_id) {
        setNotionDatabaseId((prev) => prev || info.database_id);
      }
      if (info.notion_configured) {
        setNotionSaved(true);
      }
    }).catch(() => {
      /* optional status check */
    });
  }, [open]);

  if (!open) return null;

  async function save() {
    const lines = gemini.split('\n').map((line) => line.trim()).filter(Boolean);
    const account = cloudflareAccount.trim();
    const token = cloudflareToken.trim();
    const nToken = notionToken.trim();
    const nDb = notionDatabaseId.trim();
    const nParent = notionParentPageId.trim();

    if ((account && !token) || (!account && token)) {
      setNote('Paste the Cloudflare account id and the API token together.');
      return;
    }
    if (nToken && !nDb && !nParent) {
      setNote('Paste either a Notion Database ID or a Notion Parent Page ID alongside the Notion token.');
      return;
    }
    if (!lines.length && !pexels.trim() && !pixabay.trim() && !account && !nToken && !nDb && !nParent) {
      setNote('Paste one Gemini key on each line, a Pexels or Pixabay key, the Cloudflare account, or your Notion Look Cards credentials.');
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
        notion_api_key: nToken || undefined,
        notion_looks_database_id: nDb || undefined,
        notion_parent_page_id: nParent || undefined,
      });
      if (!saved) throw new Error('The keys could not be saved.');
      if (lines.length) setGeminiSaved(true);
      if (account) {
        setCloudflareAccountSaved(true);
        setCloudflareTokenSaved(true);
      }
      if (nToken && (nDb || nParent)) {
        setNotionSaved(true);
      }
      const parts: string[] = [];
      if (lines.length > 1) parts.push(`${lines.length} Gemini keys are saved for this studio. The next key is used when one is over its limit.`);
      else if (lines.length === 1) parts.push('The Gemini key is saved for this studio. Add another line when you have a second key.');
      if (account) parts.push('The Cloudflare account is saved for this studio. Every project uses it.');
      if (nToken && (nDb || nParent)) parts.push('Notion Look Cards credentials are saved. Use the sync buttons below to publish or pull the 13 Look Bibles.');
      setNote(parts.length ? parts.join(' ') : 'Saved for this studio. Every project uses these keys.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The keys could not be saved.');
    } finally {
      setWorking(false);
    }
  }

  async function syncNotion(direction: 'both' | 'push' | 'pull', force = false) {
    const nToken = notionToken.trim();
    const nDb = notionDatabaseId.trim();
    const nParent = notionParentPageId.trim();
    if (!notionSaved && !(nToken && (nDb || nParent))) {
      setNotionNote('Paste your Notion integration token and either a Database ID or Parent Page ID first.');
      return;
    }
    setSyncingNotion(direction);
    setNotionNote('');
    try {
      if (nToken || nDb || nParent) {
        await api.saveProviderKeys({
          notion_api_key: nToken || undefined,
          notion_looks_database_id: nDb || undefined,
          notion_parent_page_id: nParent || undefined,
        });
        setNotionSaved(true);
      }
      const res = await api.syncNotionLooks(direction, { force });
      if (res.database_id && !notionDatabaseId.trim()) {
        setNotionDatabaseId(res.database_id);
      }
      const pushedCount = res.pushed?.length || 0;
      const pulledCount = res.pulled?.length || 0;
      const skippedCount = res.skipped?.length || 0;
      const errCount = res.errors?.length || 0;
      const skPushed = res.skills_sync?.pushed?.length || 0;
      const skPulled = res.skills_sync?.pulled?.length || 0;
      const summary = [
        `Notion ${direction} sync complete`,
        pushedCount ? `${pushedCount} look(s) pushed` : '',
        pulledCount ? `${pulledCount} look(s) pulled` : '',
        skippedCount ? `${skippedCount} look(s) unchanged` : '',
        skPushed ? `${skPushed} skill(s) pushed` : '',
        skPulled ? `${skPulled} skill(s) pulled` : '',
        errCount ? `${errCount} error(s): ${res.errors?.[0]?.look_id} — ${res.errors?.[0]?.error}` : '',
        res.database_id ? `Database ID: ${res.database_id}` : '',
      ].filter(Boolean).join(' · ');
      setNotionNote(summary);
    } catch (error) {
      setNotionNote(error instanceof Error ? error.message : 'Notion sync failed.');
    } finally {
      setSyncingNotion('');
    }
  }

  return (
    <div className="fixed inset-0 z-[70] flex items-start justify-center bg-neutral-900/40 p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-labelledby="studio-keys-title"
        className="mt-10 max-h-[calc(100vh-4rem)] w-full max-w-md overflow-y-auto rounded-xl border border-neutral-200 bg-white p-4 text-neutral-900 shadow-lg"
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
        <p className="mt-1 text-[11px] text-neutral-500">One key on each line. Used for story planning, visual prompts, pictures, motion cards, and as backup across services. The next key is tried when one is over its limit.</p>
        {geminiSaved && !gemini.trim() && <p className="mt-1 text-[11px] text-neutral-700">A Gemini key is already saved for this studio.</p>}
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-pexels-key">Pexels API key</label>
        <input id="studio-pexels-key" value={pexels} onChange={(event) => setPexels(event.target.value)} autoComplete="off" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-pixabay-key">Pixabay API key</label>
        <input id="studio-pixabay-key" value={pixabay} onChange={(event) => setPixabay(event.target.value)} autoComplete="off" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-cloudflare-account">Cloudflare account id</label>
        <input id="studio-cloudflare-account" value={cloudflareAccount} onChange={(event) => setCloudflareAccount(event.target.value)} autoComplete="off" placeholder="From Workers AI, Use REST API" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <label className="mt-3 block text-xs font-semibold" htmlFor="studio-cloudflare-token">Cloudflare API token</label>
        <input id="studio-cloudflare-token" value={cloudflareToken} onChange={(event) => setCloudflareToken(event.target.value)} autoComplete="off" className="mt-1 w-full rounded-md border border-neutral-300 px-2 py-1.5 text-xs font-mono" />
        <p className="mt-1 text-[11px] text-neutral-500">Used for pictures from Cloudflare (with Google Gemini as backup).</p>
        {cloudflareAccountSaved && cloudflareTokenSaved && !cloudflareAccount.trim() && !cloudflareToken.trim() && <p className="mt-1 text-[11px] text-neutral-700">A Cloudflare account is already saved for this studio.</p>}
        {cloudflareAccountSaved && !cloudflareTokenSaved && <p className="mt-1 text-[11px] text-neutral-700">The Cloudflare account id is saved. Paste the API token as well.</p>}
        {!cloudflareAccountSaved && cloudflareTokenSaved && <p className="mt-1 text-[11px] text-neutral-700">The Cloudflare API token is saved. Paste the account id as well.</p>}

        <div className="mt-4 rounded-lg border border-neutral-200 bg-neutral-50 p-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-xs font-semibold text-neutral-900">Notion Look Cards & Skills (Auto-Sync)</h3>
            <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${notionSaved ? 'bg-emerald-100 text-emerald-800' : 'bg-neutral-200 text-neutral-700'}`}>
              {notionSaved ? 'Auto-Pull Active' : 'Optional'}
            </span>
          </div>
          <p className="mt-1 text-[11px] text-neutral-600">
            Two-way sync for all 13 Look Bibles + 4 Core Skills. When connected, every new video or Try Again automatically pulls your latest Notion edits (Style DNA, Director Notes, QA Reject, FPS, Reveal, Fallback) before generating.
          </p>
          <label className="mt-2.5 block text-xs font-semibold" htmlFor="studio-notion-token">Notion integration token</label>
          <input
            id="studio-notion-token"
            value={notionToken}
            onChange={(event) => setNotionToken(event.target.value)}
            autoComplete="off"
            placeholder="ntn_... or secret_..."
            className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-mono"
          />
          <label className="mt-2.5 block text-xs font-semibold" htmlFor="studio-notion-db">Notion Database ID (optional if Parent Page ID is set)</label>
          <input
            id="studio-notion-db"
            value={notionDatabaseId}
            onChange={(event) => setNotionDatabaseId(event.target.value)}
            autoComplete="off"
            placeholder="Existing database ID, or leave blank to auto-create"
            className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-mono"
          />
          <label className="mt-2.5 block text-xs font-semibold" htmlFor="studio-notion-parent">Notion Parent Page ID (auto-creates database)</label>
          <input
            id="studio-notion-parent"
            value={notionParentPageId}
            onChange={(event) => setNotionParentPageId(event.target.value)}
            autoComplete="off"
            placeholder="Share a Notion page with your integration and paste its page ID"
            className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-mono"
          />
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              disabled={Boolean(syncingNotion) || working}
              onClick={() => { void syncNotion('both', false); }}
              className="rounded-md bg-neutral-900 px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50"
            >
              {syncingNotion === 'both' ? 'Syncing…' : 'Sync Look Cards (Two-Way)'}
            </button>
            <button
              type="button"
              disabled={Boolean(syncingNotion) || working}
              onClick={() => { void syncNotion('push', true); }}
              className="rounded-md border border-neutral-300 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-neutral-800 hover:bg-neutral-100 disabled:opacity-50"
            >
              {syncingNotion === 'push' ? 'Pushing…' : 'Push 13 Looks + 4 Skills'}
            </button>
            <button
              type="button"
              disabled={Boolean(syncingNotion) || working}
              onClick={() => { void syncNotion('pull', false); }}
              className="rounded-md border border-neutral-300 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-neutral-800 hover:bg-neutral-100 disabled:opacity-50"
            >
              {syncingNotion === 'pull' ? 'Pulling…' : 'Pull from Notion'}
            </button>
          </div>
          {notionNote && <CopyableNotice text={notionNote} className="mt-2.5 text-[11px] text-neutral-800" />}
        </div>

        {note && <CopyableNotice text={note} className="mt-3 text-xs text-neutral-800" />}
        <button type="button" disabled={working} onClick={() => { void save(); }} className="mt-3 rounded-md bg-neutral-900 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50">
          {working ? 'Saving…' : 'Save keys'}
        </button>
      </div>
    </div>
  );
};
