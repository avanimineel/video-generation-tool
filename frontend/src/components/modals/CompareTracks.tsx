import React, { useState } from 'react';
import { ProjectState } from '../../types';
import { api } from '../../services/api';
import { CopyableNotice } from '../common/CopyableNotice';

interface Reading {
  show?: boolean;
  subject?: string;
  action?: string;
  reason?: string;
  story?: string;
  note?: string;
  media_path?: string;
  still_model?: string;
  move_model?: string;
}

interface CompareBeat {
  index: number;
  start: number;
  end: number;
  text: string;
  before?: string;
  after?: string;
  local: Reading;
  online: Reading;
  choice: { story?: string; picture?: string; move?: string };
}

interface CompareDocument {
  story_local?: string;
  story_online?: string;
  why_local?: string;
  why_online?: string;
  beats?: CompareBeat[];
}

const SECTIONS: { id: 'story' | 'picture' | 'move'; label: string }[] = [
  { id: 'story', label: 'Story' },
  { id: 'picture', label: 'Picture' },
  { id: 'move', label: 'Move' },
];

function readingText(section: string, reading: Reading) {
  if (reading.note) return reading.note;
  if (section === 'story') return reading.story || reading.reason || 'No story yet.';
  if (!reading.show) return 'On the speaker';
  const parts = [reading.subject, reading.action].filter(Boolean);
  if (section === 'move' && reading.move_model) parts.push(reading.move_model);
  if (section === 'picture' && reading.still_model) parts.push(reading.still_model);
  return parts.join(' · ') || 'No picture yet.';
}

export function CompareTracks({
  open,
  project,
  onClose,
  onSaved,
}: {
  open: boolean;
  project: ProjectState;
  onClose: () => void;
  onSaved: (project: ProjectState) => void;
}) {
  const [working, setWorking] = useState('');
  const [note, setNote] = useState('');
  const stored = (project.ai_ingestion?.compare || null) as CompareDocument | null;
  const beats = stored?.beats || [];
  const marked = beats.some((beat) => beat.choice?.story || beat.choice?.picture || beat.choice?.move);

  if (!open) return null;

  const run = async (body: { action: 'build' | 'choose' | 'picture' | 'apply' | 'teach'; index?: number; section?: string; track?: string }, label: string) => {
    setWorking(label);
    setNote('');
    try {
      const result = await api.compareTracks(project.id, body);
      onSaved(result.project);
      if (body.action === 'teach') setNote('The chosen rows were saved for the next video. The same words in another story can still take a different picture.');
      if (body.action === 'apply') setNote('The online pictures you marked are on this video. A row marked On this computer stays a brief.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The comparison could not be saved.');
    } finally {
      setWorking('');
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <div className="bg-white border border-neutral-200 rounded-xl shadow-2xl w-full max-w-3xl max-h-[90vh] overflow-hidden flex flex-col text-neutral-900">
        <div className="flex items-start justify-between gap-3 px-5 pt-5 pb-3 border-b border-neutral-200">
          <div>
            <h2 className="text-base font-semibold">Compare</h2>
            <p className="text-xs text-neutral-500 mt-1">On this computer and Online. Mark a row, then use it on this video or save it for the next one. Nothing is placed until you say so.</p>
          </div>
          <button type="button" onClick={onClose} className="px-2 py-1 text-xs font-semibold rounded-md border border-neutral-200 hover:bg-neutral-50">Close</button>
        </div>
        <div className="px-5 py-4 overflow-y-auto space-y-3">
          {!beats.length && <p className="text-xs text-neutral-600">Run both readings. Pictures are made one line at a time, after you ask for them.</p>}
          {stored?.story_online && <p className="text-xs text-neutral-800"><span className="font-semibold">Online. </span>{stored.story_online}</p>}
          {stored?.story_local && <p className="text-xs text-neutral-800"><span className="font-semibold">On this computer. </span>{stored.story_local}</p>}
          {beats.map((beat) => (
            <article key={beat.index} className="rounded-lg border border-neutral-200 p-3 space-y-2">
              <p className="text-xs text-neutral-900">{beat.text}</p>
              <p className="text-[11px] text-neutral-500">{beat.before ? `Before: ${beat.before}` : 'Start of the talk'}{beat.after ? ` · After: ${beat.after}` : ''}</p>
              {SECTIONS.map((section) => (
                <div key={section.id} className="grid grid-cols-[4.5rem_1fr_1fr] gap-2 items-stretch">
                  <span className="text-[11px] font-semibold text-neutral-500 self-center">{section.label}</span>
                  {(['local', 'online'] as const).map((track) => {
                    const selected = beat.choice?.[section.id] === track;
                    const reading = track === 'local' ? beat.local : beat.online;
                    return (
                      <button
                        key={track}
                        type="button"
                        disabled={working !== ''}
                        onClick={() => { void run({ action: 'choose', index: beat.index, section: section.id, track: selected ? '' : track }, 'choose'); }}
                        className={`text-left rounded-md border px-2 py-1.5 text-[11px] ${selected ? 'border-neutral-900 bg-neutral-50' : 'border-neutral-200 bg-white hover:bg-neutral-50'}`}
                      >
                        <span className="block font-semibold text-neutral-800">{track === 'local' ? 'On this computer' : 'Online'}</span>
                        <span className="block text-neutral-600 mt-0.5">{readingText(section.id, reading || {})}</span>
                      </button>
                    );
                  })}
                </div>
              ))}
              <button
                type="button"
                disabled={working !== '' || !beat.online?.show}
                onClick={() => { void run({ action: 'picture', index: beat.index }, `picture-${beat.index}`); }}
                className="text-[11px] font-semibold rounded-md border border-neutral-300 bg-white px-2 py-1 hover:bg-neutral-50 disabled:opacity-50"
              >
                {working === `picture-${beat.index}` ? 'Making the picture…' : 'Make the online picture'}
              </button>
            </article>
          ))}
          {note && <CopyableNotice text={note} className="text-xs text-neutral-700" />}
        </div>
        <div className="px-5 py-3 border-t border-neutral-200 flex justify-end gap-2">
          <button type="button" disabled={working !== ''} onClick={() => { void run({ action: 'build' }, 'build'); }} className="px-3 py-1.5 text-xs font-semibold rounded-md border border-neutral-200 bg-white hover:bg-neutral-50 disabled:opacity-50">
            {working === 'build' ? 'Reading both…' : 'Run both'}
          </button>
          <button type="button" disabled={working !== '' || !marked} onClick={() => { void run({ action: 'apply' }, 'apply'); }} className="px-3 py-1.5 text-xs font-semibold rounded-md border border-neutral-300 bg-white hover:bg-neutral-50 disabled:opacity-50">
            {working === 'apply' ? 'Placing…' : 'Use on this video'}
          </button>
          <button type="button" disabled={working !== '' || !marked} onClick={() => { void run({ action: 'teach' }, 'teach'); }} className="px-3 py-1.5 text-xs font-semibold rounded-md bg-neutral-900 text-white hover:bg-neutral-800 disabled:opacity-50">
            {working === 'teach' ? 'Saving…' : 'Use for the next video'}
          </button>
        </div>
      </div>
    </div>
  );
}
