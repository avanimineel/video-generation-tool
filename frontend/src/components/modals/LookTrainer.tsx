import React, { useEffect, useState } from 'react';
import { X } from 'lucide-react';
import { PROJECT_DOMAINS, ProjectDomain } from '../../types';
import { api } from '../../services/api';
import { CopyableNotice } from '../common/CopyableNotice';

interface LookOption {
  id: string;
  label: string;
  detail: string;
}

export const LookTrainer: React.FC<{ open: boolean; onClose: () => void }> = ({ open, onClose }) => {
  const [looks, setLooks] = useState<LookOption[]>([]);
  const [lookId, setLookId] = useState('');
  const [domain, setDomain] = useState<ProjectDomain>('general');
  const [file, setFile] = useState<File | null>(null);
  const [training, setTraining] = useState(false);
  const [note, setNote] = useState('');

  useEffect(() => {
    if (!open) return;
    let stop = false;
    api.getOverlayStyles(domain).then((payload) => {
      if (stop) return;
      const rows = payload.looks || [];
      setLooks(rows);
      setLookId((current) => rows.some((row) => row.id === current) ? current : (payload.default_look || rows[0]?.id || ''));
    }).catch(() => { if (!stop) setLooks([]); });
    return () => { stop = true; };
  }, [open, domain]);

  if (!open) return null;

  const start = () => {
    if (!file || !lookId) return;
    setTraining(true);
    setNote('Reading the speech in this video, then training the look.');
    const lookName = looks.find((row) => row.id === lookId)?.label || lookId;
    void api.trainLookFromUpload(lookId, file, domain).then((result) => {
      setNote(`${lookName}. ${result.reason}`);
    }).catch((error) => {
      setNote(error instanceof Error ? error.message : 'This look could not be trained.');
    }).finally(() => setTraining(false));
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <div className="bg-white border border-neutral-200 rounded-xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-hidden flex flex-col text-neutral-900">
        <div className="flex items-start justify-between gap-3 px-5 pt-5 pb-3 border-b border-neutral-200 shrink-0">
          <div>
            <h2 className="text-base font-semibold">Train a look</h2>
            <p className="text-xs text-neutral-500 mt-1">
              Upload a video and choose the look. Paper cut is taught with reference pictures of the look and briefs taken from the spoken lines. Model weights are not rewritten. This does not replace the video open in the editor.
            </p>
          </div>
          <button type="button" onClick={onClose} className="p-1 rounded-md text-neutral-500 hover:bg-neutral-100" aria-label="Close" disabled={training}>
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="px-5 py-4 space-y-4 overflow-y-auto">
          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">Video</span>
            <input
              type="file"
              accept="video/mp4,video/quicktime,video/webm,.mkv,.m4v,.avi"
              onChange={(event) => setFile(event.target.files?.[0] || null)}
              className="mt-1 block w-full text-xs text-neutral-900 file:mr-3 file:rounded-md file:border file:border-neutral-200 file:bg-white file:px-2 file:py-1.5 file:text-xs file:font-semibold file:text-neutral-900"
            />
          </label>
          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">Speech</span>
            <select
              value={domain}
              onChange={(event) => setDomain(event.target.value as ProjectDomain)}
              className="mt-1 w-full border border-neutral-200 rounded-md bg-white px-2 py-1.5 text-xs text-neutral-900"
            >
              {PROJECT_DOMAINS.map((row) => <option key={row.id} value={row.id}>{row.label}</option>)}
            </select>
          </label>
          <fieldset className="space-y-2">
            <legend className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500 mb-2">Look</legend>
            {looks.map((row) => (
              <label key={row.id} className={`flex gap-3 p-3 rounded-lg border cursor-pointer ${row.id === lookId ? 'border-neutral-900 bg-neutral-50' : 'border-neutral-200 bg-white hover:bg-neutral-50'}`}>
                <input type="radio" name="train-look" className="mt-1" checked={row.id === lookId} onChange={() => setLookId(row.id)} />
                <span>
                  <span className="text-sm font-semibold">{row.label}</span>
                  <span className="block text-xs text-neutral-600 mt-1">{row.detail}</span>
                </span>
              </label>
            ))}
          </fieldset>
        </div>
        <div className="px-5 py-3 border-t border-neutral-200 flex flex-col gap-2 shrink-0">
          {note && <CopyableNotice text={note} className="text-xs text-neutral-700" />}
          <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} disabled={training} className="px-3 py-1.5 text-xs font-semibold rounded-md border border-neutral-200 bg-white hover:bg-neutral-50 disabled:opacity-50">
            Cancel
          </button>
          <button
            type="button"
            disabled={training || !file || !lookId}
            onClick={start}
            className="px-3 py-1.5 text-xs font-semibold rounded-md bg-neutral-900 text-white hover:bg-neutral-800 disabled:opacity-50"
          >
            {training ? 'Training…' : 'Train this look'}
          </button>
          </div>
        </div>
      </div>
    </div>
  );
};
