import React, { useEffect, useMemo, useRef, useState } from 'react';
import { ProjectState } from '../../types';
import { api } from '../../services/api';
import { CopyableNotice } from '../common/CopyableNotice';

interface StoryBeat {
  index: number;
  start: number;
  end: number;
  text: string;
  show?: boolean;
  kind: string;
  characters?: string;
  action?: string;
  motion?: string;
  left: string;
  right: string;
  label: string;
  reason: string;
}

interface StoryVersion {
  id: string;
  name: string;
  saved_at?: string;
  story: string;
  why: string;
  beats: StoryBeat[];
  applied?: boolean;
}

interface StoryReviewProps {
  open: boolean;
  project: ProjectState;
  busy?: boolean;
  onClose: () => void;
  onSeek: (time: number) => void;
  onSaved: (project: ProjectState) => void;
}

function onSpeaker(beat: StoryBeat) {
  return beat.show === false || beat.kind === 'speaker';
}

function pictureSummary(beat: StoryBeat) {
  if (onSpeaker(beat)) return 'On the speaker';
  const parts = [beat.characters, beat.action, beat.motion, beat.label].filter(Boolean);
  return parts.length ? parts.join(' · ') : 'Picture';
}

function beatsFromCaptions(project: ProjectState): StoryBeat[] {
  return project.captions
    .filter((caption) => (caption.translated_text || caption.text || '').trim())
    .map((caption, index) => ({
      index,
      start: caption.start,
      end: caption.end,
      text: (caption.translated_text || caption.text || '').trim(),
      show: false,
      kind: 'speaker',
      characters: '',
      action: '',
      motion: '',
      left: '',
      right: '',
      label: '',
      reason: '',
    }));
}

function versionsOf(saved: { versions?: StoryVersion[]; beats?: StoryBeat[]; active?: string; name?: string; story?: string; why?: string; saved_at?: string; applied?: string } | undefined): StoryVersion[] {
  if (Array.isArray(saved?.versions) && saved.versions.length > 0) return saved.versions;
  if (Array.isArray(saved?.beats) && saved.beats.length > 0) {
    return [{
      id: String(saved.active || 'story-1'),
      name: String(saved.name || 'Story 1'),
      saved_at: saved.saved_at,
      story: String(saved.story || ''),
      why: String(saved.why || ''),
      beats: saved.beats,
      applied: Boolean(saved.applied),
    }];
  }
  return [];
}

function samePlan(version: StoryVersion, nextName: string, nextStory: string, nextWhy: string, nextBeats: StoryBeat[]) {
  return version.name === nextName
    && version.story === nextStory
    && version.why === nextWhy
    && JSON.stringify(version.beats) === JSON.stringify(nextBeats);
}

function savedWhen(value?: string) {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
    timeZoneName: 'short',
  }).format(date);
}

export function StoryReview({ open, project, busy = false, onClose, onSeek, onSaved }: StoryReviewProps) {
  const saved = project.ai_ingestion?.storyline;
  const versions = versionsOf(saved);
  const planned = versions.length > 0;
  const activeId = String(saved?.active || versions[0]?.id || '');
  const appliedId = String(saved?.applied || versions.find((version) => version.applied)?.id || '');
  const plan = project.settings?.picture_plan === 'caption' ? 'caption' : 'story';
  const opening = versions.find((version) => version.id === activeId) || versions[0];
  const [name, setName] = useState(opening?.name || '');
  const [story, setStory] = useState(opening?.story || '');
  const [why, setWhy] = useState(opening?.why || '');
  const [beats, setBeats] = useState<StoryBeat[]>(opening?.beats || beatsFromCaptions(project));
  const [selectedId, setSelectedId] = useState(opening?.id || '');
  const [editing, setEditing] = useState<number | null>(null);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('');
  const [working, setWorking] = useState<'keep' | 'apply' | 'retry' | 'open' | ''>('');
  const [confirmRetry, setConfirmRetry] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);
  const [seen, setSeen] = useState(saved);
  const [seenId, setSeenId] = useState(project.id);
  const startedSave = useRef(false);

  if (seen !== saved || seenId !== project.id) {
    const nextVersions = versionsOf(saved);
    const nextActive = String(saved?.active || nextVersions[0]?.id || '');
    const next = nextVersions.find((version) => version.id === nextActive) || nextVersions[0];
    setSeen(saved);
    setSeenId(project.id);
    setName(next?.name || '');
    setStory(next?.story || '');
    setWhy(next?.why || '');
    setBeats(next?.beats || beatsFromCaptions(project));
    setSelectedId(next?.id || '');
    setEditing(null);
    setConfirmRetry(false);
    if (seenId !== project.id) {
      setStatus('');
      setSaveFailed(false);
      startedSave.current = false;
    }
  }

  const selected = versions.find((version) => version.id === selectedId);
  const dirty = selected
    ? !samePlan(selected, name.trim(), story, why, beats)
    : Boolean(story.trim() || why.trim() || name.trim());

  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return beats;
    return beats.filter((beat) =>
      beat.text.toLowerCase().includes(needle)
      || (beat.reason || '').toLowerCase().includes(needle)
      || pictureSummary(beat).toLowerCase().includes(needle)
    );
  }, [beats, query]);

  const pictures = beats.filter((beat) => !onSpeaker(beat)).length;

  function nameToStore() {
    const trimmed = name.trim();
    if (!selected) return trimmed;
    if (samePlan(selected, trimmed, story, why, beats)) return trimmed;
    if (trimmed === selected.name) return '';
    return trimmed;
  }

  async function save(nextBeats: StoryBeat[], nextStory = story, nextWhy = why, apply = false) {
    setWorking(apply ? 'apply' : 'keep');
    setStatus('');
    try {
      const updated = await api.saveStoryline(project.id, {
        action: apply ? 'apply' : 'save',
        story: nextStory,
        why: nextWhy,
        beats: nextBeats,
        name: nameToStore(),
      });
      onSaved({ ...updated, video_url: project.video_url });
      setSaveFailed(false);
      setStatus(apply
        ? 'Applied to this video. The other stories stay on the project.'
        : 'Saved on this project. Apply puts this story on the video.');
      setEditing(null);
    } catch (err) {
      setSaveFailed(true);
      setStatus(err instanceof Error ? err.message : String(err));
    } finally {
      setWorking('');
    }
  }

  useEffect(() => {
    if (!open || planned || startedSave.current || beats.length === 0) return;
    startedSave.current = true;
    void save(
      beats,
      story.trim() || 'The pictures follow the spoken lines.',
      why.trim() || 'Each line stays on the speaker until a picture is named.',
      false,
    );
  }, [open, planned, project.id, beats.length]);

  async function retry() {
    setConfirmRetry(false);
    setWorking('retry');
    setStatus(plan === 'story' ? 'Reading the whole talk again…' : 'Naming a picture for each caption…');
    try {
      const updated = await api.saveStoryline(project.id, { action: 'retry' });
      onSaved({ ...updated, video_url: project.video_url });
      setSaveFailed(false);
      setStatus('A new story is saved. The pictures stay until you apply it.');
    } catch (err) {
      setSaveFailed(true);
      setStatus(err instanceof Error ? err.message : String(err));
    } finally {
      setWorking('');
    }
  }

  async function openWithVideo() {
    if (!selected) return;
    if (dirty) {
      setSaveFailed(true);
      setStatus('Save story first. Open with this video uses a saved story.');
      return;
    }
    setWorking('open');
    setStatus('');
    try {
      const updated = await api.saveStoryline(project.id, { action: 'open', version_id: selected.id });
      onSaved({ ...updated, video_url: project.video_url });
      setSaveFailed(false);
      setStatus('This story opens with the video. Apply puts its pictures on the video.');
    } catch (err) {
      setSaveFailed(true);
      setStatus(err instanceof Error ? err.message : String(err));
    } finally {
      setWorking('');
    }
  }

  function choose(version: StoryVersion) {
    setSelectedId(version.id);
    setName(version.name || '');
    setStory(version.story || '');
    setWhy(version.why || '');
    setBeats(version.beats || []);
    setEditing(null);
    setConfirmRetry(false);
  }

  function patch(index: number, next: Partial<StoryBeat>) {
    setBeats((current) => current.map((beat) => (beat.index === index ? { ...beat, ...next } : beat)));
  }

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <section role="dialog" aria-label="Story" className="bg-white border border-neutral-200 rounded-xl shadow-2xl w-full max-w-5xl max-h-[90vh] overflow-hidden flex flex-col text-neutral-900">
        <header className="flex items-start justify-between gap-3 px-5 pt-5 pb-3 border-b border-neutral-200 shrink-0">
          <div>
            <h2 className="text-base font-semibold">{plan === 'story' ? 'Story' : 'Each caption'}</h2>
            <p className="text-xs text-neutral-500 mt-1 max-w-xl">
              {pictures} pictures · {beats.length - pictures} stay on the speaker. Save keeps a story. Apply puts one story on this video.
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              disabled={busy || working !== ''}
              onClick={() => (planned ? setConfirmRetry(true) : void retry())}
              className="rounded-md border border-neutral-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-neutral-900 hover:bg-neutral-100 disabled:opacity-50"
            >
              {working === 'retry' ? 'Trying again…' : 'Try again'}
            </button>
            <button type="button" onClick={onClose} className="rounded-md px-2 py-1 text-xs font-semibold text-neutral-500 hover:bg-neutral-100">
              Close
            </button>
          </div>
        </header>

        <div className="flex min-h-0 flex-1 flex-col md:flex-row">
          <aside className="md:w-56 shrink-0 border-b md:border-b-0 md:border-r border-neutral-200 overflow-y-auto px-3 py-3 space-y-1.5">
            <p className="px-1 text-[11px] font-semibold text-neutral-500">Saved stories</p>
            {versions.length === 0 && <p className="px-1 py-2 text-xs text-neutral-500">No story is saved yet.</p>}
            {versions.map((version) => {
              const current = version.id === selectedId;
              const onVideo = version.id === appliedId;
              const opens = version.id === activeId && !onVideo;
              return (
                <button
                  key={version.id}
                  type="button"
                  onClick={() => choose(version)}
                  className={`w-full rounded-lg border px-2.5 py-2 text-left ${current ? 'border-neutral-900 bg-neutral-50' : 'border-neutral-200 bg-white hover:bg-neutral-50'}`}
                >
                  <span className="block text-xs font-semibold text-neutral-900">{version.name || 'Story'}</span>
                  {version.saved_at && <span className="mt-0.5 block text-[10px] text-neutral-500">{savedWhen(version.saved_at)}</span>}
                  {onVideo && <span className="mt-1 inline-block rounded bg-neutral-900 px-1.5 py-0.5 text-[10px] font-semibold text-white">On the video</span>}
                  {opens && <span className="mt-1 inline-block rounded bg-neutral-100 px-1.5 py-0.5 text-[10px] font-semibold text-neutral-700">Opens with this video</span>}
                </button>
              );
            })}
          </aside>

          <div className="min-w-0 flex-1 overflow-y-auto px-5 py-4 space-y-3">
            {!planned && saveFailed && (
              <CopyableNotice
                className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-950"
                text={status || 'The story could not be saved on this project. Use Save story.'}
              />
            )}
            {confirmRetry && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 space-y-2">
                <p className="text-xs text-amber-950">Try again keeps this story and writes another. Pictures stay until you apply a story.</p>
                <div className="flex gap-2">
                  <button type="button" disabled={working !== ''} onClick={() => { void retry(); }} className="rounded-md bg-neutral-900 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50">
                    Write another story
                  </button>
                  <button type="button" onClick={() => setConfirmRetry(false)} className="rounded-md border border-neutral-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-neutral-800">
                    Cancel
                  </button>
                </div>
              </div>
            )}

            <div className="rounded-lg border border-neutral-200 bg-neutral-50 p-3 space-y-2">
              <label className="block text-[11px] font-semibold text-neutral-700">
                Name
                <input
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Story"
                  className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-normal text-neutral-900"
                />
              </label>
              <label className="block text-[11px] font-semibold text-neutral-700">
                The story
                <textarea
                  value={story}
                  onChange={(event) => setStory(event.target.value)}
                  rows={2}
                  placeholder="One sentence for the whole talk"
                  className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-normal text-neutral-900"
                />
              </label>
              <label className="block text-[11px] font-semibold text-neutral-700">
                Why this order
                <textarea
                  value={why}
                  onChange={(event) => setWhy(event.target.value)}
                  rows={2}
                  placeholder="Why the pictures fall in this order"
                  className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-normal text-neutral-900"
                />
              </label>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={busy || working !== ''}
                  onClick={() => { void save(beats, story, why, false); }}
                  className="rounded-md bg-neutral-900 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50"
                >
                  {working === 'keep' ? 'Saving…' : 'Save story'}
                </button>
                <button
                  type="button"
                  disabled={busy || working !== ''}
                  onClick={() => { void save(beats, story, why, true); }}
                  className="rounded-md border border-neutral-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-neutral-900 hover:bg-neutral-100 disabled:opacity-50"
                >
                  {working === 'apply' ? 'Applying…' : 'Apply to this video'}
                </button>
                <button
                  type="button"
                  disabled={busy || working !== '' || !selected || selected.id === activeId}
                  onClick={() => { void openWithVideo(); }}
                  className="rounded-md border border-neutral-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-neutral-900 hover:bg-neutral-100 disabled:opacity-50"
                >
                  {working === 'open' ? 'Opening…' : 'Open with this video'}
                </button>
                {status && <CopyableNotice text={status} className="text-[11px] text-neutral-700" />}
              </div>
              <p className="text-[11px] text-neutral-500">A picture lands only where that moment is free. The spoken line stays as it was said.</p>
            </div>

            <div className="flex justify-end">
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search the story"
                className="w-48 rounded-md border border-neutral-300 bg-white px-2 py-1 text-xs text-neutral-900"
              />
            </div>

            <div className="space-y-1.5">
              {rows.length === 0 && <p className="text-xs text-neutral-500 px-1 py-4">No lines match this search.</p>}
              {rows.map((beat) => {
                const openRow = editing === beat.index;
                return (
                  <article key={`${beat.index}-${beat.start}`} className="rounded-lg border border-neutral-200 bg-white p-2">
                    <div className="flex items-start gap-2">
                      <button
                        type="button"
                        className="shrink-0 rounded bg-neutral-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-neutral-800 hover:bg-neutral-200"
                        onClick={() => onSeek(beat.start)}
                      >
                        {Number(beat.start).toFixed(2)}–{Number(beat.end).toFixed(2)}s
                      </button>
                      <div className="min-w-0 flex-1">
                        <p className="text-xs text-neutral-900">{beat.text}</p>
                        <p className="mt-1 text-[11px] text-neutral-600">
                          <span className="font-semibold text-neutral-800">{pictureSummary(beat)}</span>
                        </p>
                        <p className="mt-0.5 text-[11px] text-neutral-500">{beat.reason || 'No reason was kept for this line.'}</p>
                      </div>
                      <button
                        type="button"
                        className="shrink-0 rounded border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-neutral-800 hover:bg-neutral-100"
                        onClick={() => setEditing(openRow ? null : beat.index)}
                      >
                        {openRow ? 'Close' : 'Edit'}
                      </button>
                    </div>
                    {openRow && (
                      <div className="mt-2 space-y-1.5">
                        <label className="flex items-center gap-2 text-[11px] text-neutral-700">
                          <input
                            type="checkbox"
                            checked={onSpeaker(beat)}
                            onChange={(event) => patch(beat.index, event.target.checked ? { show: false, kind: 'speaker' } : { show: true, kind: 'picture' })}
                          />
                          Keep the speaker, with no picture
                        </label>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                          <label className="text-[11px] text-neutral-600">
                            Characters
                            <input value={beat.characters || ''} onChange={(event) => patch(beat.index, { characters: event.target.value, show: true, kind: 'picture' })} className="mt-0.5 block w-full rounded border border-neutral-300 px-2 py-1 text-xs" />
                          </label>
                          <label className="text-[11px] text-neutral-600">
                            Action
                            <input value={beat.action || ''} onChange={(event) => patch(beat.index, { action: event.target.value, show: true, kind: 'picture' })} className="mt-0.5 block w-full rounded border border-neutral-300 px-2 py-1 text-xs" />
                          </label>
                          <label className="text-[11px] text-neutral-600">
                            Motion
                            <input value={beat.motion || ''} onChange={(event) => patch(beat.index, { motion: event.target.value, show: true, kind: 'picture' })} className="mt-0.5 block w-full rounded border border-neutral-300 px-2 py-1 text-xs" />
                          </label>
                          <label className="text-[11px] text-neutral-600">
                            Words
                            <input value={beat.label} onChange={(event) => patch(beat.index, { label: event.target.value, show: true, kind: 'picture' })} className="mt-0.5 block w-full rounded border border-neutral-300 px-2 py-1 text-xs" />
                          </label>
                        </div>
                        <label className="block text-[11px] text-neutral-600">
                          Reason
                          <textarea
                            value={beat.reason}
                            onChange={(event) => patch(beat.index, { reason: event.target.value })}
                            rows={2}
                            className="mt-0.5 w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900"
                          />
                        </label>
                        <button
                          type="button"
                          disabled={busy || working !== ''}
                          onClick={() => { void save(beats, story, why, false); }}
                          className="rounded-md bg-neutral-900 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50"
                        >
                          {working === 'keep' ? 'Saving…' : 'Save story'}
                        </button>
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
