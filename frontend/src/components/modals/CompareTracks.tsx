import React, { useEffect, useRef, useState } from 'react';
import { ProjectState } from '../../types';
import { api } from '../../services/api';
import { CopyableNotice } from '../common/CopyableNotice';
import { SceneRow, animationBrief, assignInk, inkColor, joinDoes, joinMove, joinWho, sceneRows } from './sceneRows';

interface Reading {
  show?: boolean;
  subject?: string;
  action?: string;
  words?: string;
  motion?: string;
  reason?: string;
  story?: string;
  note?: string;
  media_path?: string;
  media_url?: string;
  move_path?: string;
  move_url?: string;
  rejected_media_path?: string;
  rejected_media_url?: string;
  rejected_model?: string;
  rejected_reason?: string;
  overlay_layout?: string;
  overlay_layout_resolved?: string;
  still_model?: string;
  move_model?: string;
  still_error?: string;
  move_error?: string;
  cloud_story?: string;
  motion_card?: { enter?: string; during?: string; scale?: number[]; model?: string };
  look?: string;
  prompt?: string;
  animation_prompt?: string;
  prompt_edited?: boolean;
  animation_prompt_edited?: boolean;
  rows?: SceneRow[];
  animation?: string;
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

interface StoryBeat {
  index: number;
  start: number;
  end: number;
  text: string;
  show?: boolean;
  kind?: string;
  characters?: string;
  action?: string;
  motion?: string;
  label?: string;
  reason?: string;
  rows?: SceneRow[];
}

interface StoryVersion {
  id: string;
  name: string;
  saved_at?: string;
  story: string;
  why: string;
  beats: StoryBeat[];
  look?: string;
  look_label?: string;
  status?: string;
  error?: string;
}

interface CompareDocument {
  story_local?: string;
  story_online?: string;
  why_local?: string;
  why_online?: string;
  built_at?: string;
  making?: number;
  lines_edited?: boolean;
  beats?: CompareBeat[];
}

function stamp(value?: string) {
  const time = Date.parse(value || '');
  return Number.isFinite(time) ? time : 0;
}

const SECTIONS: { id: 'story' | 'picture' | 'move'; label: string }[] = [
  { id: 'story', label: 'Story' },
  { id: 'picture', label: 'Picture' },
  { id: 'move', label: 'Animation' },
];

function versionsOf(saved: { versions?: StoryVersion[]; beats?: StoryBeat[]; active?: string; name?: string; story?: string; why?: string; saved_at?: string } | undefined): StoryVersion[] {
  if (Array.isArray(saved?.versions) && saved.versions.length > 0) return saved.versions;
  if (Array.isArray(saved?.beats) && saved.beats.length > 0) {
    return [{
      id: String(saved.active || 'story-1'),
      name: String(saved.name || 'Story 1'),
      saved_at: saved.saved_at,
      story: String(saved.story || ''),
      why: String(saved.why || ''),
      beats: saved.beats,
    }];
  }
  return [];
}

const LOOK_LABELS: Record<string, string> = {
  paper_cut: 'Paper cut',
  flat_vector: 'Flat vector',
  kinetic: 'Kinetic captions',
  whiteboard: 'Whiteboard',
  stock: 'Stock documentary',
  clay: '3D clay',
  anime: 'Anime',
  comic: 'Comic',
  collage: 'Collage',
  infographic: 'Infographic',
  cinematic: 'Cinematic',
  watercolor: 'Watercolor',
  y2k_scrapbook: 'Y2K scrapbook',
};

function lookName(version: StoryVersion | undefined, project: ProjectState, activeId: string) {
  if (version?.look_label) return version.look_label;
  if (version?.look && LOOK_LABELS[version.look]) return LOOK_LABELS[version.look];
  if (version?.id && version.id !== activeId) return '';
  const styles = project.settings?.overlay_styles || [];
  const primary: Record<string, string> = {
    paper_purple: 'paper_cut',
    flat_cartoon: 'flat_vector',
    kinetic_captions: 'kinetic',
    whiteboard_scene: 'whiteboard',
    stock_scene: 'stock',
    clay_scene: 'clay',
    anime_scene: 'anime',
    comic_scene: 'comic',
    collage_scene: 'collage',
    infographic_scene: 'infographic',
    cinematic_scene: 'cinematic',
    watercolor_scene: 'watercolor',
    y2k_scrapbook_scene: 'y2k_scrapbook',
  };
  for (const style of styles) {
    const id = primary[style];
    if (id) return LOOK_LABELS[id];
  }
  const beats = ((project.ai_ingestion?.compare || {}) as CompareDocument).beats || [];
  const fromBeat = beats.find((beat) => beat.online?.look)?.online?.look || '';
  return LOOK_LABELS[fromBeat] || '';
}

function runLabel(status?: string, making = 0, active = false) {
  if (active && making > 0) return 'Still running';
  if (status === 'running') return 'Still running';
  if (status === 'complete') return 'Finished';
  if (status === 'gaps') return 'Finished with gaps';
  if (status === 'needs_attention') return 'Needs attention';
  if (status === 'failed') return 'Did not finish';
  return '';
}

function storyRun(version: StoryVersion, project: ProjectState, activeId: string, making: number) {
  if (version.id === activeId && making > 0) return { status: 'running', error: '' };
  if (version.status) return { status: version.status, error: version.id === activeId && making > 0 ? '' : String(version.error || '') };
  if (version.id !== activeId) return { status: '', error: '' };
  const ai = project.ai_ingestion || {};
  const reasons = ((ai.summary || {}).scorecard || {}).reasons || [];
  const notes = (((ai.compare || {}) as CompareDocument).beats || [])
    .filter((beat) => beat.online?.show && !beat.online?.media_url && !beat.online?.move_url && beat.online?.note)
    .map((beat) => String(beat.online?.note || ''));
  const error = [...(ai.errors || []), ...reasons, ...notes].map((item) => String(item || '').trim()).filter(Boolean).join(' ');
  if (ai.status === 'needs_review' || ai.status === 'needs_attention' || error) return { status: 'needs_attention', error };
  if (ai.status === 'completed_with_gaps') return { status: 'gaps', error };
  if (ai.status === 'completed') return { status: 'complete', error: '' };
  return { status: '', error };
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

function shownMedia(local: Reading, online: Reading) {
  if (online.move_url) return { url: online.move_url, kind: 'move' as const, track: 'online' as const };
  if (local.move_url) return { url: local.move_url, kind: 'move' as const, track: 'local' as const };
  if (online.media_url) return { url: online.media_url, kind: 'picture' as const, track: 'online' as const };
  if (local.media_url) return { url: local.media_url, kind: 'picture' as const, track: 'local' as const };
  return null;
}

function readingText(section: string, reading: Reading) {
  if (section === 'story') return reading.story || reading.reason || 'No story yet.';
  if (section === 'picture') return reading.media_url ? 'One still frame' : 'No still yet';
  if (section === 'move') {
    if (reading.move_url) return 'Animation';
    const card = reading.motion_card;
    const motion = [reading.motion, card?.enter, card?.during].filter(Boolean);
    return motion.length ? motion.join(' · ') : 'No animation yet';
  }
  return 'On the speaker';
}

function onlineFromVersion(beat: StoryBeat | undefined, fallback: Reading): Reading {
  if (!beat) return fallback;
  const words = beat.label || fallback.words || '';
  const subject = beat.characters || words || fallback.subject || '';
  const action = beat.action || fallback.action || '';
  const motion = beat.motion || fallback.motion || '';
  const named = Boolean(subject || action || words || motion);
  const rows = Array.isArray(beat.rows)
    ? beat.rows
    : sceneRows(named ? subject : '', named ? action : '', motion, beat.text || '');
  return {
    ...fallback,
    show: named || rows.length > 0,
    subject: named ? subject : '',
    action: named ? action : '',
    words,
    motion,
    rows,
    reason: beat.reason || fallback.reason,
    story: fallback.story,
  };
}

function samePeople(left: SceneRow[] = [], right: SceneRow[] = []) {
  const mark = (rows: SceneRow[]) => JSON.stringify(rows.map((row) => [row.who, row.does, row.move, row.when]));
  return mark(left) === mark(right);
}

function animationLine(online: Reading, saved?: SceneRow[]) {
  const people = online.rows || [];
  if (!people.length) return null;
  const unchanged = samePeople(people, saved);
  const sent = Boolean(online.prompt || online.move_url);
  const card = unchanged && online.motion_card?.enter ? online.motion_card : undefined;
  const text = (unchanged && online.animation_prompt) || animationBrief(people, card);
  if (!text) return null;
  const label = unchanged && sent ? 'Sent for the animation. ' : 'Will send for the animation. ';
  return (
    <p className="text-[11px] text-neutral-600 select-text">
      <span className="font-semibold">{label}</span>
      {text}
    </p>
  );
}

export function CompareTracks({
  open,
  project,
  busy = false,
  onClose,
  onSeek,
  onSaved,
}: {
  open: boolean;
  project: ProjectState;
  busy?: boolean;
  onClose: () => void;
  onSeek: (time: number) => void;
  onSaved: (project: ProjectState) => void;
}) {
  const [working, setWorking] = useState('');
  const [note, setNote] = useState('');
  const [confirmRetry, setConfirmRetry] = useState(false);
  const [retryGuidance, setRetryGuidance] = useState('');
  const [retryKeepCuts, setRetryKeepCuts] = useState(true);
  const [dismissedCutBanner, setDismissedCutBanner] = useState(false);
  const [confirmStory, setConfirmStory] = useState('');
  const [confirmMerge, setConfirmMerge] = useState<number | null>(null);
  const [dividing, setDividing] = useState<number | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [dirtyScenes, setDirtyScenes] = useState<number[]>([]);
  const [savingScene, setSavingScene] = useState<number | null>(null);
  const [editingPrompt, setEditingPrompt] = useState<{ index: number; kind: 'look' | 'move' } | null>(null);
  const [promptDraft, setPromptDraft] = useState('');
  const [sceneSaved, setSceneSaved] = useState<number | null>(null);
  const beatsRef = useRef<StoryBeat[]>([]);
  const started = useRef(false);
  const watching = useRef(false);
  const saved = project.ai_ingestion?.storyline;
  const versions = versionsOf(saved);
  const activeId = String(saved?.active || versions[0]?.id || '');
  const appliedId = String(saved?.applied || '');
  const [selectedId, setSelectedId] = useState(activeId);
  const [seenId, setSeenId] = useState(project.id);
  const [seenActive, setSeenActive] = useState(activeId);
  const stored = (project.ai_ingestion?.compare || null) as CompareDocument | null;
  const beats = stored?.beats || [];
  const making = Number(stored?.making || 0);
  const captionCount = (project.captions || []).filter((item) => (item.translated_text || item.text || '').trim()).length;
  const hasCustomCuts = Boolean(stored?.lines_edited) || (beats.length > 0 && captionCount > 0 && beats.length !== captionCount);
  const linesEdited = Boolean(stored?.lines_edited);
  const pictured = beats.filter((beat) => beat.online?.show);
  const ready = pictured.filter((beat) => beat.online?.media_url || beat.online?.move_url || beat.online?.note);
  const unfinishedScenes = pictured.filter((beat) => {
    const online = beat.online || {};
    const hasBrief = Boolean((online.rows && online.rows.length) || online.subject || online.action || online.words);
    const done = Boolean(online.move_url && (online.media_url || online.look === 'kinetic'));
    return hasBrief && !done;
  }).length;
  const runningCopy = pictured.length
    ? `This new story is still running. ${ready.length} of ${pictured.length} pictures are ready.`
    : 'This new story is still running.';
  const selected = versions.find((version) => version.id === selectedId) || versions.find((version) => version.id === activeId) || versions[0];
  const compareIsNewer = stamp(stored?.built_at) > stamp(selected?.saved_at);
  const [story, setStory] = useState((compareIsNewer && stored?.story_online) || selected?.story || stored?.story_online || '');
  const [why, setWhy] = useState((compareIsNewer && stored?.why_online) || selected?.why || stored?.why_online || '');
  const [name, setName] = useState(selected?.name || '');
  const [storyBeats, setStoryBeats] = useState<StoryBeat[]>(selected?.beats || []);
  const [seenBuilt, setSeenBuilt] = useState(stored?.built_at || '');
  beatsRef.current = storyBeats;

  if (seenId !== project.id || seenActive !== activeId || seenBuilt !== (stored?.built_at || '')) {
    const next = versions.find((version) => version.id === activeId) || versions[0];
    const newer = stamp(stored?.built_at) > stamp(next?.saved_at);
    setSeenId(project.id);
    setSeenActive(activeId);
    setSeenBuilt(stored?.built_at || '');
    setSelectedId(next?.id || '');
    setStory((newer && stored?.story_online) || next?.story || stored?.story_online || '');
    setWhy((newer && stored?.why_online) || next?.why || stored?.why_online || '');
    setName(next?.name || '');
    setStoryBeats(next?.beats || []);
    setEditing(null);
    setDirtyScenes([]);
    setConfirmRetry(false);
    setConfirmMerge(null);
    setDividing(null);
    setEditingPrompt(null);
  }

  function commitProject(next: ProjectState) {
    onSaved({ ...next, video_url: next.video_url || project.video_url });
  }

  const marked = beats.some((beat) => beat.choice?.story || beat.choice?.picture || beat.choice?.move);

  useEffect(() => {
    if (!open) {
      started.current = false;
      watching.current = false;
      return;
    }
    if (making && !watching.current) {
      setNote(runningCopy);
      void watchScenes(project.id);
      return;
    }
    if (busy || beats.length || started.current) return;
    started.current = true;
    void run({ action: 'build' }, 'build');
  }, [open, busy, beats.length, project.id, stored?.making]);

  if (!open) return null;

  function pictureNote(compare: { beats?: CompareBeat[] } | undefined, index?: number) {
    const row = (compare?.beats || []).find((item) => item.index === index);
    return row?.online;
  }

  async function run(body: { action: 'build' | 'choose' | 'picture' | 'move' | 'delete' | 'apply' | 'teach'; index?: number; section?: string; track?: string; subject?: string; picture_action?: string; motion?: string; words?: string }, label: string) {
    setWorking(label);
    setNote('');
    try {
      const result = await api.compareTracks(project.id, body);
      commitProject(result.project);
      if (body.action === 'picture' || body.action === 'move') {
        const made = pictureNote(result.compare as { beats?: CompareBeat[] }, body.index);
        if (made?.note) setNote(made.note);
        else if (body.action === 'move' && made?.motion_card) setNote(made.note || 'The story from the cloud is on this line. Remotion will draw the move.');
        else if (body.action === 'move' && (made?.move_url || made?.media_url)) setNote(made?.move_url ? 'The graphic and the animation are on this video.' : (made?.note || 'The graphic is on this line. Remotion will draw the move.'));
        else if (made?.media_url) setNote('The graphic is on this line. Asking for the move.');
      }
      if (body.action === 'teach') setNote('The chosen rows were saved for the next video. The same words in another story can still take a different picture.');
      if (body.action === 'apply') setNote('Online pictures that already have a file are on this video. Make the picture on a marked line that does not have one yet.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The comparison could not be saved.');
    } finally {
      setWorking('');
    }
  }

  async function makePicture(index: number, online: Reading) {
    if (!online.subject && !online.action && !online.words) {
      setEditing(index);
      setNote('Type the characters or the action for this line, then make the picture.');
      return;
    }
    setWorking(`picture-${index}`);
    setNote('');
    try {
      const picture = await api.compareTracks(project.id, {
        action: 'picture',
        index,
        subject: online.subject || '',
        picture_action: online.action || '',
        motion: online.motion || '',
        words: online.words || '',
        rows: online.rows || [],
      });
      setDirtyScenes((prev) => prev.filter((item) => item !== index));
      commitProject(picture.project);
      const made = pictureNote(picture.compare as { beats?: CompareBeat[] }, index);
      if (!made?.media_url && made?.look !== 'kinetic') {
        setNote(made?.note || 'The graphic did not come back. This line stays on the speaker.');
        return;
      }
      setWorking(`move-${index}`);
      setNote('The graphic is on this line. Remotion is drawing the move from the cloud story.');
      const move = await api.compareTracks(project.id, { action: 'move', index });
      commitProject(move.project);
      const finished = pictureNote(move.compare as { beats?: CompareBeat[] }, index);
      if (finished?.motion_card) setNote(finished.note || 'The story from the cloud is on this line. Remotion will draw the move.');
      else if (finished?.move_url) setNote('The graphic and the animation are on this video.');
      else setNote(finished?.note || 'The graphic is on this line. Remotion will draw the move.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The graphic could not be made.');
    } finally {
      setWorking('');
    }
  }

  async function useRejectedPicture(index: number) {
    setWorking(`accept-${index}`);
    setNote('');
    try {
      const accepted = await api.compareTracks(project.id, { action: 'accept_rejected', index });
      commitProject(accepted.project);
      setWorking(`move-${index}`);
      setNote('Using the selected picture. Drawing the animation with Remotion…');
      const move = await api.compareTracks(project.id, { action: 'move', index });
      commitProject(move.project);
      const finished = pictureNote(move.compare as { beats?: CompareBeat[] }, index);
      if (finished?.move_url) setNote('The picture and Remotion animation are now on this video.');
      else setNote(finished?.note || 'The picture is on this line.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'Could not apply this picture.');
    } finally {
      setWorking('');
    }
  }

  async function discardRejectedPicture(index: number) {
    setWorking(`discard-${index}`);
    setNote('');
    try {
      const result = await api.compareTracks(project.id, { action: 'discard_rejected', index });
      commitProject(result.project);
      setNote('Rejected picture discarded.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'Could not discard this picture.');
    } finally {
      setWorking('');
    }
  }

  async function setSceneLayout(index: number, overlayLayout: string) {
    setWorking(`layout-${index}`);
    setNote('');
    try {
      const result = await api.compareTracks(project.id, { action: 'layout', index, overlay_layout: overlayLayout });
      commitProject(result.project);
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'Could not update overlay layout.');
    } finally {
      setWorking('');
    }
  }

  function chooseVersion(version: StoryVersion) {
    setSelectedId(version.id);
    setName(version.name || '');
    setStory(version.story || '');
    setWhy(version.why || '');
    setStoryBeats(version.beats || []);
    setEditing(null);
    setDirtyScenes([]);
  }

  function openSceneEditor(beat: CompareBeat) {
    if (editing === beat.index) {
      if (dirtyScenes.includes(beat.index)) {
        const current = beatsRef.current.find((row) => row.index === beat.index);
        if (current) void saveScene(current);
      }
      setEditing(null);
      return;
    }
    if (editing !== null && dirtyScenes.includes(editing)) {
      const prev = beatsRef.current.find((row) => row.index === editing);
      if (prev) void saveScene(prev);
    }
    // Seed local beat state from compare.online when compare is newer so inputs never open blank/stale.
    const online = beat.online || {};
    const rows = Array.isArray(online.rows)
      ? online.rows
      : sceneRows(online.subject || '', online.action || '', online.motion || '', beat.text || '');
    setStoryBeats((current) => {
      const exists = current.some((row) => row.index === beat.index);
      const seeded: StoryBeat = {
        index: beat.index,
        start: beat.start,
        end: beat.end,
        text: beat.text,
        show: Boolean(online.show),
        characters: online.subject || '',
        action: online.action || '',
        motion: online.motion || '',
        label: online.words || '',
        reason: online.reason || '',
        rows,
      };
      if (!exists) return [...current, seeded];
      if (!compareIsNewer || selected?.id !== activeId || dirtyScenes.includes(beat.index)) return current;
      return current.map((row) => (row.index === beat.index ? { ...row, ...seeded } : row));
    });
    setEditing(beat.index);
    setSceneSaved(null);
  }

  function shownRows(beat: StoryBeat) {
    return Array.isArray(beat.rows) ? beat.rows : sceneRows(beat.characters || '', beat.action || '', beat.motion || '', beat.text || '');
  }

  function patchSummary(beat: StoryBeat, next: Partial<StoryBeat>) {
    const merged = { ...beat, ...next };
    patch(beat.index, {
      ...next,
      rows: sceneRows(merged.characters || '', merged.action || '', merged.motion || '', merged.text || ''),
      show: true,
      kind: 'picture',
    });
  }

  function writePeople(beat: StoryBeat, rows: SceneRow[]) {
    const people = assignInk(rows);
    patch(beat.index, {
      rows: people,
      characters: joinWho(people),
      action: joinDoes(people),
      motion: joinMove(people),
      show: people.length > 0,
      kind: people.length > 0 ? 'picture' : 'speaker',
    });
  }

  function editPerson(beat: StoryBeat, rowIndex: number, next: Partial<SceneRow>) {
    writePeople(beat, shownRows(beat).map((row, index) => (index === rowIndex ? { ...row, ...next } : row)));
  }

  function addPerson(beat: StoryBeat) {
    const current = shownRows(beat);
    if (current.length >= 4) return;
    writePeople(beat, [...current, { who: 'Person', does: 'Hold', move: 'Hold', when: '', ink: '' }]);
  }

  function removePerson(beat: StoryBeat, rowIndex: number) {
    writePeople(beat, shownRows(beat).filter((_, index) => index !== rowIndex));
  }

  function patch(index: number, next: Partial<StoryBeat>) {
    setStoryBeats((current) => current.map((beat) => (beat.index === index ? { ...beat, ...next } : beat)));
    setDirtyScenes((prev) => (prev.includes(index) ? prev : [...prev, index]));
    setSceneSaved((prev) => (prev === index ? null : prev));
  }

  async function saveScene(beat: StoryBeat) {
    setSavingScene(beat.index);
    try {
      const rows = Array.isArray(beat.rows)
        ? beat.rows
        : sceneRows(beat.characters || '', beat.action || '', beat.motion || '', beat.text || '');
      const result = await api.compareTracks(project.id, {
        action: 'scene',
        index: beat.index,
        subject: beat.characters || '',
        picture_action: beat.action || '',
        motion: beat.motion || '',
        words: beat.label || '',
        rows,
      });
      const savedOnline = pictureNote(result.compare as { beats?: CompareBeat[] }, beat.index);
      if (savedOnline) {
        setStoryBeats((current) =>
          current.map((row) =>
            row.index === beat.index
              ? {
                  ...row,
                  show: Boolean(savedOnline.show),
                  kind: savedOnline.show ? 'picture' : 'speaker',
                  characters: savedOnline.subject || '',
                  action: savedOnline.action || '',
                  motion: savedOnline.motion || '',
                  label: savedOnline.words || '',
                  rows: Array.isArray(savedOnline.rows) ? savedOnline.rows : [],
                }
              : row,
          ),
        );
      }
      setDirtyScenes((prev) => prev.filter((item) => item !== beat.index));
      commitProject(result.project);
      setSceneSaved(beat.index);
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'This scene could not be saved.');
    } finally {
      setSavingScene((prev) => (prev === beat.index ? null : prev));
    }
  }

  async function saveStory(apply: boolean) {
    setWorking(apply ? 'apply-story' : 'save');
    setNote('');
    try {
      const updated = await api.saveStoryline(project.id, {
        action: apply ? 'apply' : 'save',
        story,
        why,
        beats: storyBeats,
        name: name.trim() && name.trim() !== selected?.name ? name.trim() : '',
      });
      onSaved({ ...updated, video_url: project.video_url });
      setNote(apply ? 'Applied to this video. The other stories stay on the project.' : 'Saved on this project.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The story could not be saved.');
    } finally {
      setWorking('');
    }
  }

  async function removeStory(id: string) {
    setWorking('delete-story');
    setNote('');
    try {
      const updated = await api.saveStoryline(project.id, { action: 'delete', version_id: id });
      onSaved({ ...updated, video_url: project.video_url });
      setConfirmStory('');
      const savedStory = updated.ai_ingestion?.storyline;
      const next = versionsOf(savedStory).find((version) => version.id === savedStory?.active) || versionsOf(savedStory)[0];
      if (next) chooseVersion(next);
      else {
        setSelectedId('');
        setStory('');
        setWhy('');
        setName('');
        setStoryBeats([]);
      }
      setNote('That story was deleted. Pictures already made stay until you delete them on the line.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The story could not be deleted.');
    } finally {
      setWorking('');
    }
  }

  async function watchScenes(id: string) {
    watching.current = true;
    try {
      for (let turn = 0; turn < 600 && watching.current; turn += 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 4000));
        if (!watching.current) return;
        const next = await api.getProject(id);
        onSaved({ ...next, video_url: project.video_url });
        const compare = (next.ai_ingestion?.compare || {}) as { making?: number; beats?: { online?: { show?: boolean; media_url?: string; move_url?: string; note?: string } }[] };
        const shown = (compare.beats || []).filter((beat) => beat.online?.show);
        const done = shown.filter((beat) => beat.online?.media_url || beat.online?.move_url || beat.online?.note);
        if (!compare.making) {
          const produced = shown.filter((beat) => beat.online?.media_url || beat.online?.move_url);
          if (shown.length && produced.length === 0) {
            setNote('The new story finished, but no scene pictures came back. Check the error note on the story.');
          } else if (shown.length && produced.length < shown.length) {
            setNote(`A new story is on this video (${produced.length} of ${shown.length} scenes overlaid).`);
          } else {
            setNote('A new story is on this video. Each scene that has a picture is overlaid.');
          }
          return;
        }
        setNote(shown.length ? `This new story is still running. ${done.length} of ${shown.length} pictures are ready.` : 'This new story is still running.');
      }
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The pictures are still being made.');
    } finally {
      watching.current = false;
    }
  }

  function animationText(online: Reading, saved?: SceneRow[]) {
    const people = online.rows || [];
    if (!people.length) return '';
    const unchanged = samePeople(people, saved);
    const card = unchanged && online.motion_card?.enter ? online.motion_card : undefined;
    return (unchanged && online.animation_prompt) || animationBrief(people, card) || '';
  }

  async function savePrompt(index: number, online: Reading, saved?: SceneRow[]) {
    if (!editingPrompt || editingPrompt.index !== index) return;
    setWorking(`prompt-${index}`);
    setNote('');
    try {
      const look = editingPrompt.kind === 'look' ? promptDraft : (online.prompt || '');
      const move = editingPrompt.kind === 'move' ? promptDraft : animationText(online, saved);
      const result = await api.compareTracks(project.id, { action: 'prompts', index, prompt: look, animation_prompt: move });
      commitProject(result.project);
      setEditingPrompt(null);
      setNote(editingPrompt.kind === 'look' ? 'The look prompt is saved on this scene. Make the picture and the animation to use it.' : 'The animation prompt is saved on this scene. Make the picture and the animation to use it.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'This prompt could not be saved.');
    } finally {
      setWorking('');
    }
  }

  async function mergeScene(index: number) {
    setWorking(`merge-${index}`);
    setNote('');
    try {
      const result = await api.compareTracks(project.id, { action: 'merge', index });
      commitProject(result.project);
      setConfirmMerge(null);
      setDismissedCutBanner(false);
      setRetryKeepCuts(true);
      setNote('These two scenes are now one. Click Rerun complete story above when you finish merging/dividing.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'These scenes could not be merged.');
    } finally {
      setWorking('');
    }
  }

  async function divideScene(index: number, atWord: number) {
    setWorking(`divide-${index}`);
    setNote('');
    try {
      const result = await api.compareTracks(project.id, { action: 'divide', index, at_word: atWord });
      commitProject(result.project);
      setDividing(null);
      setDismissedCutBanner(false);
      setRetryKeepCuts(true);
      setNote('This scene is now two. Click Rerun complete story above when you finish merging/dividing.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'This scene could not be divided.');
    } finally {
      setWorking('');
    }
  }

  function openRetryPanel(preferCuts: boolean) {
    setRetryKeepCuts(preferCuts);
    setConfirmRetry(true);
  }

  async function retry(overrideKeepCuts?: boolean) {
    const keepCuts = overrideKeepCuts !== undefined ? overrideKeepCuts : retryKeepCuts;
    const guidance = retryGuidance.trim();
    setConfirmRetry(false);
    setDismissedCutBanner(false);
    setRetryGuidance('');
    setWorking('retry');
    setNote(keepCuts ? `Planning a complete story on your ${beats.length} edited scenes…` : 'Reading the talk again…');
    try {
      const updated = await api.saveStoryline(project.id, {
        action: keepCuts ? 'rerun_cuts' : 'retry',
        keep_cuts: keepCuts,
        ...(guidance ? { guidance } : {}),
      });
      onSaved({ ...updated, video_url: project.video_url });
      const making = Number((updated.ai_ingestion?.compare as { making?: number } | undefined)?.making || 0);
      if (making) {
        setNote(keepCuts ? `Rerunning the story on your ${beats.length} scenes. Making each picture…` : 'This new story is still running. Making each picture…');
        setWorking('');
        void watchScenes(updated.id);
      } else {
        setNote('A new story is saved. Each line stays with the speaker.');
      }
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'The story could not be read again.');
    } finally {
      setWorking('');
    }
  }

  async function retryFailed() {
    setWorking('retry_failed');
    setNote('Retrying unfinished scenes…');
    try {
      const updated = await api.saveStoryline(project.id, { action: 'retry_failed' });
      onSaved({ ...updated, video_url: project.video_url });
      const nextMaking = Number((updated.ai_ingestion?.compare as { making?: number } | undefined)?.making || 0);
      if (nextMaking) {
        setNote(`Retrying ${nextMaking} unfinished scene${nextMaking === 1 ? '' : 's'}…`);
        setWorking('');
        void watchScenes(updated.id);
      } else {
        setNote('Every scene on this story is already finished.');
      }
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'Unfinished scenes could not be retried.');
    } finally {
      setWorking('');
    }
  }

  async function cancelRetry() {
    watching.current = false;
    setWorking('cancel');
    try {
      const updated = await api.saveStoryline(project.id, { action: 'cancel' });
      onSaved({ ...updated, video_url: project.video_url });
      setNote('Stopped making remaining scenes. Scenes already made stay on this story.');
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'Could not stop the running story.');
    } finally {
      setWorking('');
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <div className="bg-white border border-neutral-200 rounded-xl shadow-2xl w-full max-w-5xl max-h-[90vh] overflow-hidden flex flex-col text-neutral-900 select-text">
        <div className="flex items-start justify-between gap-3 px-5 pt-5 pb-3 border-b border-neutral-200">
          <div>
            <h2 className="text-base font-semibold">Story</h2>
            <p className="text-xs text-neutral-500 mt-1 max-w-xl">Each line shows the picture on this video. Edit changes who is in it and what they do.</p>
          </div>
          <div className="flex items-center gap-2">
            {making > 0 && (
              <button type="button" disabled={working === 'cancel'} onClick={() => { void cancelRetry(); }} className="px-2.5 py-1 text-[11px] font-semibold rounded-md border border-amber-300 bg-amber-50 text-amber-950 hover:bg-amber-100 disabled:opacity-50">
                {working === 'cancel' ? 'Stopping…' : 'Stop'}
              </button>
            )}
            {making === 0 && unfinishedScenes > 0 && selected?.id === activeId && (
              <button type="button" disabled={busy || working !== ''} onClick={() => { void retryFailed(); }} className="px-2.5 py-1 text-[11px] font-semibold rounded-md border border-neutral-300 bg-neutral-50 hover:bg-neutral-100 disabled:opacity-50">
                {working === 'retry_failed' ? 'Starting…' : `Retry failed scenes (${unfinishedScenes})`}
              </button>
            )}
            {making === 0 && linesEdited && selected?.id === activeId && (
              <button type="button" disabled={busy || working !== ''} onClick={() => openRetryPanel(true)} className="px-2.5 py-1 text-[11px] font-semibold rounded-md bg-neutral-900 text-white hover:bg-neutral-800 disabled:opacity-50">
                {working === 'retry' ? 'Rerunning…' : `Rerun story (${beats.length})`}
              </button>
            )}
            <button type="button" disabled={busy || working !== '' || making > 0} onClick={() => openRetryPanel(hasCustomCuts)} className="px-2.5 py-1 text-[11px] font-semibold rounded-md border border-neutral-300 bg-white hover:bg-neutral-50 disabled:opacity-50">
              {working === 'retry' ? 'Trying again…' : making > 0 ? 'Still running…' : 'Try again'}
            </button>
            <button type="button" onClick={onClose} className="px-2 py-1 text-xs font-semibold rounded-md border border-neutral-200 hover:bg-neutral-50">Close</button>
          </div>
        </div>
        <div className="flex min-h-0 flex-1 flex-col md:flex-row">
          <aside className="md:w-60 shrink-0 border-b md:border-b-0 md:border-r border-neutral-200 overflow-y-auto px-3 py-3 space-y-3">
            <div className="space-y-1.5">
              <p className="px-1 text-[11px] font-semibold text-neutral-500">Saved stories</p>
              {versions.length === 0 && <p className="px-1 py-2 text-xs text-neutral-500">The first reading is saved when both finish.</p>}
              {versions.map((version) => {
                const look = lookName(version, project, activeId);
                const report = storyRun(version, project, activeId, making);
                const run = runLabel(report.status, making, version.id === activeId);
                const error = report.error;
                return (
                <div key={version.id} className={`rounded-lg border px-2.5 py-2 ${version.id === selected?.id ? 'border-neutral-900 bg-neutral-50' : 'border-neutral-200 bg-white'}`}>
                  <button type="button" onClick={() => chooseVersion(version)} className="w-full text-left">
                    <span className="block text-xs font-semibold text-neutral-900">{version.name || 'Story'}</span>
                    {version.saved_at && <span className="mt-0.5 block text-[10px] text-neutral-500">{savedWhen(version.saved_at)}</span>}
                    {look && <span className="mt-0.5 block text-[10px] text-neutral-700">Look: {look}</span>}
                    {run && run !== 'Still running' && <span className="mt-0.5 block text-[10px] font-semibold text-neutral-800">{run}</span>}
                    {error && <span className="mt-0.5 block text-[10px] text-amber-950 select-text">{error}</span>}
                    {version.id === appliedId && <span className="mt-1 inline-block rounded bg-neutral-900 px-1.5 py-0.5 text-[10px] font-semibold text-white">On the video</span>}
                    {version.id === activeId && making > 0 && <span className="mt-1 inline-block rounded bg-neutral-100 px-1.5 py-0.5 text-[10px] font-semibold text-neutral-700">Still running</span>}
                    {version.id === activeId && version.id !== appliedId && making === 0 && <span className="mt-1 inline-block rounded bg-neutral-100 px-1.5 py-0.5 text-[10px] font-semibold text-neutral-700">Opens with this video</span>}
                  </button>
                  {confirmStory === version.id ? (
                    <div className="mt-1.5 flex gap-1">
                      <button type="button" disabled={working !== ''} onClick={() => { void removeStory(version.id); }} className="rounded border border-neutral-900 bg-neutral-900 px-1.5 py-0.5 text-[10px] font-semibold text-white disabled:opacity-50">Delete</button>
                      <button type="button" onClick={() => setConfirmStory('')} className="rounded border border-neutral-300 bg-white px-1.5 py-0.5 text-[10px] font-semibold">Cancel</button>
                    </div>
                  ) : (
                    <button type="button" onClick={() => setConfirmStory(version.id)} className="mt-1.5 text-[10px] font-semibold text-neutral-600 underline">Delete</button>
                  )}
                </div>
                );
              })}
            </div>
          </aside>
          <div className="min-w-0 flex-1 overflow-y-auto px-5 py-4 space-y-3">
            {linesEdited && !dismissedCutBanner && making === 0 && !confirmRetry && selected?.id === activeId && (
              <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 px-4 py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                <div className="space-y-0.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-semibold text-indigo-900">
                      Lines edited · {beats.length} scenes{captionCount && captionCount !== beats.length ? ` (was ${captionCount})` : ''}
                    </span>
                  </div>
                  <p className="text-xs font-semibold text-neutral-900">Ready to rerun the complete story on your merged &amp; divided lines?</p>
                  <p className="text-[11px] text-neutral-600">AI will re-plan the story, visual lock, pictures, and Remotion animations while keeping every merge and divide intact.</p>
                </div>
                <div className="flex shrink-0 flex-wrap items-center gap-2">
                  <button
                    type="button"
                    disabled={busy || working !== ''}
                    onClick={() => { void retry(true); }}
                    className="rounded-lg bg-neutral-900 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50"
                  >
                    {working === 'retry' ? 'Rerunning…' : 'Rerun complete story'}
                  </button>
                  <button
                    type="button"
                    disabled={busy || working !== ''}
                    onClick={() => openRetryPanel(true)}
                    className="rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-neutral-800 hover:bg-neutral-50 disabled:opacity-50"
                  >
                    Add direction…
                  </button>
                  <button
                    type="button"
                    onClick={() => setDismissedCutBanner(true)}
                    className="rounded-lg px-2 py-1.5 text-[11px] font-medium text-neutral-500 hover:text-neutral-800"
                  >
                    Later
                  </button>
                </div>
              </div>
            )}
            {confirmRetry && (
              <div className="rounded-xl border border-neutral-300 bg-neutral-50 p-3.5 space-y-3 shadow-sm">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-semibold text-neutral-900">Rerun complete story</p>
                    <p className="text-[11px] text-neutral-600 mt-0.5">Keeps your previous story saved in the sidebar and generates a new story, visual lock, pictures, and Remotion animations.</p>
                  </div>
                </div>
                {hasCustomCuts && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <button
                      type="button"
                      onClick={() => setRetryKeepCuts(true)}
                      className={`rounded-lg border p-2.5 text-left transition ${retryKeepCuts ? 'border-neutral-900 bg-white ring-1 ring-neutral-900' : 'border-neutral-200 bg-white/70 hover:bg-white'}`}
                    >
                      <span className="block text-[11px] font-semibold text-neutral-900">Keep my merged &amp; divided scenes ({beats.length} lines)</span>
                      <span className="mt-0.5 block text-[10px] text-neutral-500">Plans and renders the full story on your exact current cuts.</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setRetryKeepCuts(false)}
                      className={`rounded-lg border p-2.5 text-left transition ${!retryKeepCuts ? 'border-neutral-900 bg-white ring-1 ring-neutral-900' : 'border-neutral-200 bg-white/70 hover:bg-white'}`}
                    >
                      <span className="block text-[11px] font-semibold text-neutral-900">Reset to original captions ({captionCount || beats.length} lines)</span>
                      <span className="mt-0.5 block text-[10px] text-neutral-500">Discards manual merges/divides and starts from the raw captions.</span>
                    </button>
                  </div>
                )}
                <input
                  value={retryGuidance}
                  onChange={(event) => setRetryGuidance(event.target.value)}
                  placeholder="Optional direction — e.g. stronger opening visual, 12-15 visual scenes, keep energy high"
                  className="w-full rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs text-neutral-900 placeholder:text-neutral-400"
                />
                <div className="flex flex-wrap items-center gap-2">
                  <button type="button" disabled={working !== ''} onClick={() => { void retry(); }} className="rounded-lg bg-neutral-900 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50">
                    {hasCustomCuts && retryKeepCuts ? `Rerun on these ${beats.length} scenes` : 'Write the story and the scenes'}
                  </button>
                  <button type="button" onClick={() => { setConfirmRetry(false); setRetryGuidance(''); }} className="rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-neutral-800 hover:bg-neutral-50">Cancel</button>
                </div>
              </div>
            )}
            {busy && <p className="text-xs text-neutral-600">Choose look is still reading this video.</p>}
            {working === 'build' && <p className="text-xs text-neutral-600">Reading the talk and making each scene…</p>}
            {making > 0 && working !== 'retry' && (
              <p className="rounded-lg border border-neutral-200 bg-neutral-50 px-3 py-2 text-xs text-neutral-800">{runningCopy}</p>
            )}
            {selected && making === 0 && storyRun(selected, project, activeId, making).error && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-950">
                <CopyableNotice text={storyRun(selected, project, activeId, making).error} />
              </div>
            )}
            {!busy && !beats.length && working !== 'build' && (
              <div className="space-y-2">
                <p className="text-xs text-neutral-600">Both readings start with Choose look. This video does not have them yet.</p>
                <button type="button" onClick={() => { started.current = true; void run({ action: 'build' }, 'build'); }} className="text-[11px] font-semibold rounded-md border border-neutral-300 bg-white px-2 py-1 hover:bg-neutral-50">Read both again</button>
              </div>
            )}
            <div className="rounded-lg border border-neutral-200 bg-neutral-50 p-3 space-y-2">
              <label className="block text-[11px] font-semibold text-neutral-700">
                Name
                <input value={name} onChange={(event) => setName(event.target.value)} className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-normal text-neutral-900" />
              </label>
              <label className="block text-[11px] font-semibold text-neutral-700">
                The story
                <textarea value={story} onChange={(event) => setStory(event.target.value)} rows={2} className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-normal text-neutral-900" />
              </label>
              <label className="block text-[11px] font-semibold text-neutral-700">
                Why this order
                <textarea value={why} onChange={(event) => setWhy(event.target.value)} rows={2} className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-normal text-neutral-900" />
              </label>
              {stored?.story_local && <p className="text-[11px] text-neutral-700"><span className="font-semibold">On this computer. </span>{stored.story_local}</p>}
              <button type="button" disabled={busy || working !== ''} onClick={() => { void saveStory(false); }} className="rounded-md bg-neutral-900 px-2.5 py-1 text-[11px] font-semibold text-white disabled:opacity-50">
                {working === 'save' ? 'Saving…' : 'Save story'}
              </button>
            </div>
            {(beats.length ? beats : storyBeats.map((row) => ({
              index: row.index,
              start: row.start,
              end: row.end,
              text: row.text,
              before: '',
              after: '',
              local: { reason: 'On this computer has not been read for this line yet.' } as Reading,
              online: onlineFromVersion(row, {}),
              choice: {} as CompareBeat['choice'],
            }))).map((beat) => {
              const versionBeat = storyBeats.find((row) => row.index === beat.index) || storyBeats.find((row) => row.text === beat.text);
              const openRow = editing === beat.index;
              const useLocal = openRow || dirtyScenes.includes(beat.index) || !(compareIsNewer && selected?.id === activeId);
              const online = useLocal ? onlineFromVersion(versionBeat, beat.online || {}) : (beat.online || {});
              const media = shownMedia(beat.local || {}, online);
              const drawingPicture = working === `picture-${beat.index}`;
              const drawingMove = working === `move-${beat.index}`;
              return (
                <article key={beat.index} className="rounded-lg border border-neutral-200 p-3 space-y-2">
                  <div className="flex items-start gap-2">
                    <button type="button" onClick={() => onSeek(beat.start)} className="shrink-0 rounded bg-neutral-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-neutral-800 hover:bg-neutral-200">
                      {Number(beat.start).toFixed(2)}s
                    </button>
                    {dividing === beat.index ? (
                      <p className="text-xs text-neutral-900 flex-1">
                        {beat.text.split(/\s+/).filter(Boolean).map((word, wordIndex) => (
                          <button
                            key={`${beat.index}-${wordIndex}-${word}`}
                            type="button"
                            disabled={wordIndex === 0 || working !== '' || making > 0}
                            onClick={() => { void divideScene(beat.index, wordIndex); }}
                            className="mr-1 mb-1 rounded border border-neutral-300 bg-white px-1 py-0.5 text-[11px] font-semibold text-neutral-800 hover:bg-neutral-50 disabled:opacity-40"
                          >
                            {word}
                          </button>
                        ))}
                      </p>
                    ) : (
                      <p className="text-xs text-neutral-900 flex-1">{beat.text}</p>
                    )}
                    <button type="button" onClick={() => openSceneEditor(beat)} className="shrink-0 rounded border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold">
                      {openRow ? 'Close' : 'Edit'}
                    </button>
                  </div>
                  <p className="text-[11px] text-neutral-500">{beat.before ? `Before: ${beat.before}` : 'Start of the talk'}{beat.after ? ` · After: ${beat.after}` : ''}</p>
                  <div className="flex flex-wrap items-center gap-2">
                    {confirmMerge === beat.index ? (
                      <>
                        <p className="text-[11px] text-neutral-700">Merge with the next scene. This picture stays, and both lines stay spoken.</p>
                        <button type="button" disabled={working !== '' || making > 0} onClick={() => { void mergeScene(beat.index); }} className="rounded-md bg-neutral-900 px-2 py-0.5 text-[11px] font-semibold text-white disabled:opacity-50">
                          {working === `merge-${beat.index}` ? 'Merging…' : 'Merge with next'}
                        </button>
                        <button type="button" onClick={() => setConfirmMerge(null)} className="rounded-md border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold">Cancel</button>
                      </>
                    ) : dividing === beat.index ? (
                      <>
                        <p className="text-[11px] text-neutral-700">Pick the word where the second scene starts.</p>
                        <button type="button" onClick={() => setDividing(null)} className="rounded-md border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold">Cancel</button>
                      </>
                    ) : (
                      <>
                        <button
                          type="button"
                          disabled={working !== '' || making > 0 || !beat.after}
                          onClick={() => { setConfirmMerge(beat.index); setDividing(null); }}
                          className="rounded border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold disabled:opacity-40"
                        >
                          Merge with next
                        </button>
                        <button
                          type="button"
                          disabled={working !== '' || making > 0 || beat.text.split(/\s+/).filter(Boolean).length < 2}
                          onClick={() => { setDividing(beat.index); setConfirmMerge(null); }}
                          className="rounded border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold disabled:opacity-40"
                        >
                          Divide
                        </button>
                      </>
                    )}
                  </div>
                  <div className="relative flex h-36 items-center justify-center overflow-hidden rounded-md border border-neutral-200 bg-neutral-100">
                    {media?.kind === 'move' && <video src={media.url} className="h-full w-full bg-white object-contain" muted playsInline controls />}
                    {media?.kind === 'picture' && <img src={media.url} alt="" className="h-full w-full bg-white object-contain" />}
                    {!media && online.rejected_media_url && (
                      <img src={online.rejected_media_url} alt="Rejected preview" className="h-full w-full bg-white object-contain opacity-90" />
                    )}
                    {!media && !online.rejected_media_url && <p className="text-[11px] text-neutral-500">{drawingPicture || drawingMove ? 'Drawing…' : making > 0 && online.show && !(online.media_url || online.move_url || online.note) ? 'This scene is still being made.' : 'None yet'}</p>}
                    {(drawingPicture || drawingMove) && (
                      <p className="absolute bottom-1 left-1 right-1 rounded bg-white/90 px-2 py-0.5 text-[10px] text-neutral-700">
                        {drawingPicture ? 'Asking for the graphic…' : 'Drawing the animation…'}
                      </p>
                    )}
                  </div>
                  {online.rejected_media_url && (
                    <div className="rounded-md border border-amber-300 bg-amber-50 p-2.5 space-y-2">
                      {media && (
                        <img src={online.rejected_media_url} alt="Rejected preview" className="h-32 w-full rounded border border-amber-200 bg-white object-contain" />
                      )}
                      <p className="text-[11px] text-amber-900">
                        <span className="font-semibold">Not applied automatically: </span>
                        {online.rejected_reason || online.note || 'Did not match the selected look.'}
                      </p>
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          disabled={working !== '' || making > 0}
                          onClick={() => { void useRejectedPicture(beat.index); }}
                          className="rounded-md bg-neutral-900 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50"
                        >
                          {working === `accept-${beat.index}` || drawingMove ? 'Applying…' : 'Use this picture & animate'}
                        </button>
                        <button
                          type="button"
                          disabled={working !== '' || making > 0}
                          onClick={() => { void discardRejectedPicture(beat.index); }}
                          className="rounded-md border border-neutral-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-neutral-800 hover:bg-neutral-50 disabled:opacity-50"
                        >
                          {working === `discard-${beat.index}` ? 'Discarding…' : 'Discard'}
                        </button>
                      </div>
                    </div>
                  )}
                  {!drawingPicture && !drawingMove && (() => {
                    const isKinetic = online.look === 'kinetic';
                    const hasStill = Boolean(online.media_url) || isKinetic;
                    const hasMove = Boolean(online.move_url);
                    if (hasStill && hasMove) return null;
                    const hasBrief = Boolean((online.rows && online.rows.length) || online.subject || online.action || online.words);
                    const isSpeakerOnly = !online.show && !hasStill && !hasMove;
                    const stillReason = hasStill
                      ? ''
                      : isSpeakerOnly
                      ? `Stayed on the speaker (${online.reason && online.reason !== 'On the speaker.' ? online.reason : 'conversational or continuation line — click Edit to add a scene'}).`
                      : online.still_error
                      || (online.rejected_reason ? `Rejected by quality check: ${online.rejected_reason}` : '')
                      || (online.note && online.note !== 'The move is on this line.' ? online.note : '')
                      || (making > 0 ? 'Queued — still generating this scene…' : !hasBrief ? 'No characters or action set yet — click Edit to fill "On this line".' : 'Not generated yet — click "Make the picture and the animation" or "Retry failed scenes".');
                    const moveReason = hasMove
                      ? ''
                      : isSpeakerOnly
                      ? 'No scene assigned on this line.'
                      : online.move_error
                      || (!hasStill ? 'Waiting for the static picture first (Remotion animates the still once created).' : (making > 0 ? 'Queued — waiting for Remotion animation render…' : (online.note && online.note !== 'The move is on this line.' ? online.note : 'Animation not rendered yet — click "Make the picture and the animation" to render with Remotion.')));
                    const isProblem = !isSpeakerOnly && making === 0;
                    return (
                      <div className={`rounded-md border px-2.5 py-2 space-y-1 text-[11px] ${isProblem ? 'border-amber-200 bg-amber-50/70 text-amber-950' : 'border-neutral-200 bg-neutral-50 text-neutral-600'}`}>
                        {!hasStill && (
                          <p>
                            <span className="font-semibold">Static not created: </span>
                            {stillReason}
                          </p>
                        )}
                        {!hasMove && (
                          <p>
                            <span className="font-semibold">Animation not created: </span>
                            {moveReason}
                          </p>
                        )}
                      </div>
                    );
                  })()}
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={working !== ''}
                      onClick={() => { void makePicture(beat.index, online); }}
                      className="text-[11px] font-semibold rounded-md border border-neutral-300 bg-white px-2 py-1 hover:bg-neutral-50 disabled:opacity-50"
                    >
                      {drawingPicture ? 'Asking for the graphic…' : drawingMove ? 'Drawing the animation…' : 'Make the picture and the animation'}
                    </button>
                    {media && (
                      <button type="button" disabled={working !== ''} onClick={() => { void run({ action: 'delete', index: beat.index, track: media.track, section: media.kind }, `delete-${media.track}-${media.kind}-${beat.index}`); }} className="rounded border border-neutral-300 bg-white px-1.5 py-0.5 text-[10px] font-semibold disabled:opacity-40">
                        {working === `delete-${media.track}-${media.kind}-${beat.index}` ? 'Deleting…' : 'Delete'}
                      </button>
                    )}
                  </div>
                  {(media || online.show) && (
                    <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                      <span className="text-[10px] font-semibold text-neutral-500">Overlay:</span>
                      {(
                        [
                          { id: 'auto', label: 'Auto' },
                          { id: 'full_cutaway', label: 'Full screen' },
                          { id: 'split_50_50', label: '50/50 split' },
                          { id: 'floating_card', label: 'Floating card' },
                        ] as const
                      ).map((opt) => {
                        const selectedMode = online.overlay_layout || 'auto';
                        const active = selectedMode === opt.id;
                        const resolvedLabel =
                          opt.id === 'auto' && active && online.overlay_layout_resolved
                            ? ` (${online.overlay_layout_resolved === 'full_cutaway' ? 'Full' : online.overlay_layout_resolved === 'split_50_50' ? '50/50' : online.overlay_layout_resolved === 'floating_card' ? 'Card' : 'Strip'})`
                            : '';
                        return (
                          <button
                            key={opt.id}
                            type="button"
                            disabled={working !== '' || making > 0}
                            onClick={() => { void setSceneLayout(beat.index, opt.id); }}
                            className={`rounded-md border px-2 py-0.5 text-[10px] font-semibold transition disabled:opacity-40 ${
                              active
                                ? 'border-neutral-900 bg-neutral-900 text-white'
                                : 'border-neutral-200 bg-white text-neutral-700 hover:bg-neutral-50'
                            }`}
                          >
                            {opt.label}{resolvedLabel}
                          </button>
                        );
                      })}
                    </div>
                  )}
                  {online.note && !drawingPicture && !drawingMove && <p className="text-xs text-neutral-700">{online.note}</p>}
                  {online.prompt && (
                    editingPrompt?.index === beat.index && editingPrompt.kind === 'look' ? (
                      <div className="space-y-1.5">
                        <label className="block text-[11px] font-semibold text-neutral-700">
                          Sent for this look
                          <textarea value={promptDraft} onChange={(event) => setPromptDraft(event.target.value)} rows={8} className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-normal text-neutral-900" />
                        </label>
                        <div className="flex gap-2">
                          <button type="button" disabled={working !== '' || making > 0} onClick={() => { void savePrompt(beat.index, online, beat.online?.rows); }} className="rounded-md bg-neutral-900 px-2 py-0.5 text-[11px] font-semibold text-white disabled:opacity-50">
                            {working === `prompt-${beat.index}` ? 'Saving…' : 'Save prompt'}
                          </button>
                          <button type="button" onClick={() => setEditingPrompt(null)} className="rounded-md border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold">Cancel</button>
                        </div>
                      </div>
                    ) : (
                      <div className="space-y-1">
                        <p className="text-[11px] text-neutral-600 select-text"><span className="font-semibold">Sent for this look. </span>{online.prompt}</p>
                        <button type="button" disabled={working !== '' || making > 0} onClick={() => { setEditingPrompt({ index: beat.index, kind: 'look' }); setPromptDraft(online.prompt || ''); }} className="rounded border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold disabled:opacity-40">Edit</button>
                      </div>
                    )
                  )}
                  {animationText(online, beat.online?.rows) && (
                    editingPrompt?.index === beat.index && editingPrompt.kind === 'move' ? (
                      <div className="space-y-1.5">
                        <label className="block text-[11px] font-semibold text-neutral-700">
                          Sent for the animation
                          <textarea value={promptDraft} onChange={(event) => setPromptDraft(event.target.value)} rows={8} className="mt-1 w-full rounded-md border border-neutral-300 bg-white px-2 py-1.5 text-xs font-normal text-neutral-900" />
                        </label>
                        <div className="flex gap-2">
                          <button type="button" disabled={working !== '' || making > 0} onClick={() => { void savePrompt(beat.index, online, beat.online?.rows); }} className="rounded-md bg-neutral-900 px-2 py-0.5 text-[11px] font-semibold text-white disabled:opacity-50">
                            {working === `prompt-${beat.index}` ? 'Saving…' : 'Save prompt'}
                          </button>
                          <button type="button" onClick={() => setEditingPrompt(null)} className="rounded-md border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold">Cancel</button>
                        </div>
                      </div>
                    ) : (
                      <div className="space-y-1">
                        {animationLine(online, beat.online?.rows)}
                        <button type="button" disabled={working !== '' || making > 0} onClick={() => { setEditingPrompt({ index: beat.index, kind: 'move' }); setPromptDraft(animationText(online, beat.online?.rows)); }} className="rounded border border-neutral-300 bg-white px-2 py-0.5 text-[11px] font-semibold disabled:opacity-40">Edit</button>
                      </div>
                    )
                  )}
                  <details className="rounded-md border border-neutral-200 bg-white px-2 py-1.5">
                    <summary className="cursor-pointer text-[11px] font-semibold text-neutral-600">Sources</summary>
                    <div className="mt-2 space-y-2">
                      {SECTIONS.map((section) => (
                        <div key={section.id} className="grid grid-cols-[5.5rem_1fr_1fr] gap-2 items-stretch">
                          <span className="text-[11px] font-semibold text-neutral-500 self-center">{section.label}</span>
                          {(['local', 'online'] as const).map((track) => {
                            const picked = beat.choice?.[section.id] === track;
                            const reading = track === 'local' ? (beat.local || {}) : online;
                            const fileUrl = section.id === 'picture' ? reading.media_url : section.id === 'move' ? reading.move_url : '';
                            return (
                              <div key={track} className={`rounded-md border px-2 py-1.5 text-[11px] ${picked ? 'border-neutral-900 bg-neutral-50' : 'border-neutral-200 bg-white'}`}>
                                <div className="flex items-center justify-between gap-1">
                                  <button
                                    type="button"
                                    disabled={working !== ''}
                                    onClick={() => { void run({ action: 'choose', index: beat.index, section: section.id, track: picked ? '' : track }, 'choose'); }}
                                    className="text-left font-semibold text-neutral-800 hover:text-neutral-950 disabled:opacity-50"
                                  >
                                    {track === 'local' ? 'On this computer' : 'Online'}
                                  </button>
                                  {fileUrl && (
                                    <button type="button" disabled={working !== ''} onClick={() => { void run({ action: 'delete', index: beat.index, track, section: section.id }, `delete-${track}-${section.id}-${beat.index}`); }} className="rounded border border-neutral-300 bg-white px-1.5 py-0.5 text-[10px] font-semibold disabled:opacity-40">
                                      {working === `delete-${track}-${section.id}-${beat.index}` ? 'Deleting…' : 'Delete'}
                                    </button>
                                  )}
                                </div>
                                <p className="text-neutral-600 mt-0.5">{readingText(section.id, reading)}</p>
                                {section.id === 'picture' && reading.media_url && <img src={reading.media_url} alt="" className="mt-1 h-24 w-auto rounded border border-neutral-200 bg-white" />}
                                {section.id === 'move' && reading.move_url && <video src={reading.move_url} className="mt-1 h-24 w-auto rounded border border-neutral-200 bg-white" muted playsInline controls />}
                              </div>
                            );
                          })}
                        </div>
                      ))}
                    </div>
                  </details>
                  {openRow && versionBeat && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      <label className="text-[11px] text-neutral-600">Characters
                        <input value={versionBeat.characters || ''} onChange={(event) => patchSummary(versionBeat, { characters: event.target.value })} className="mt-0.5 block w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900" />
                      </label>
                      <label className="text-[11px] text-neutral-600">Action
                        <input value={versionBeat.action || ''} onChange={(event) => patchSummary(versionBeat, { action: event.target.value })} className="mt-0.5 block w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900" />
                      </label>
                      <label className="text-[11px] text-neutral-600">Motion
                        <input value={versionBeat.motion || ''} onChange={(event) => patchSummary(versionBeat, { motion: event.target.value })} className="mt-0.5 block w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900" />
                      </label>
                      <label className="text-[11px] text-neutral-600">Words
                        <input value={versionBeat.label || ''} onChange={(event) => patch(versionBeat.index, { label: event.target.value, show: true, kind: 'picture' })} className="mt-0.5 block w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900" />
                      </label>
                      <div className="sm:col-span-2">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[11px] font-semibold text-neutral-700">On this line</span>
                          <button type="button" disabled={(online.rows || []).length >= 4} onClick={() => addPerson(versionBeat)} className="text-[11px] font-semibold text-neutral-700 hover:text-neutral-950 disabled:opacity-40">Add a person</button>
                        </div>
                        {(online.rows || []).length > 0 && (
                          <div className="mt-1 hidden sm:grid sm:grid-cols-[16px_1fr_1fr_1fr_1fr_auto] gap-1 text-[10px] font-semibold uppercase tracking-wide text-neutral-500">
                            <span />
                            <span>Who</span>
                            <span>Does</span>
                            <span>Move</span>
                            <span>When</span>
                            <span />
                          </div>
                        )}
                        <div className="mt-1 space-y-1.5">
                          {(online.rows || []).map((row, rowIndex) => (
                            <div key={`${beat.index}-${rowIndex}`} className="grid grid-cols-1 sm:grid-cols-[16px_1fr_1fr_1fr_1fr_auto] gap-1 items-center">
                              <span className="flex items-center gap-1 text-[10px] font-semibold text-neutral-500">
                                <span className="h-2.5 w-2.5 rounded-full" style={{ background: inkColor(row.ink) }} />
                                <span className="sm:sr-only">{row.ink}</span>
                              </span>
                              <input aria-label="Who" placeholder="Who" value={row.who} onChange={(event) => editPerson(versionBeat, rowIndex, { who: event.target.value })} className="block w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900" />
                              <input aria-label="Does" placeholder="Does" value={row.does} onChange={(event) => editPerson(versionBeat, rowIndex, { does: event.target.value })} className="block w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900" />
                              <input aria-label="Move" placeholder="Move" value={row.move} onChange={(event) => editPerson(versionBeat, rowIndex, { move: event.target.value })} className="block w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900" />
                              <input aria-label="When" placeholder="When" value={row.when} onChange={(event) => editPerson(versionBeat, rowIndex, { when: event.target.value })} className="block w-full rounded border border-neutral-300 px-2 py-1 text-xs text-neutral-900" />
                              <button type="button" onClick={() => removePerson(versionBeat, rowIndex)} className="justify-self-start rounded border border-neutral-300 bg-white px-1.5 py-0.5 text-[10px] font-semibold text-neutral-700">Remove</button>
                            </div>
                          ))}
                        </div>
                        {(online.rows || []).length === 0 && <p className="mt-1 text-[11px] text-neutral-500">This line stays on the speaker.</p>}
                      </div>
                      <div className="sm:col-span-2 flex items-center gap-2 pt-1">
                        <button
                          type="button"
                          disabled={savingScene === beat.index || making > 0}
                          onClick={() => { void saveScene(versionBeat); }}
                          className="rounded-md bg-neutral-900 px-2.5 py-1 text-[11px] font-semibold text-white disabled:opacity-50"
                        >
                          {savingScene === beat.index ? 'Saving…' : 'Save scene'}
                        </button>
                        {dirtyScenes.includes(beat.index) && savingScene !== beat.index && (
                          <span className="text-[11px] text-amber-800">Unsaved changes</span>
                        )}
                        {sceneSaved === beat.index && !dirtyScenes.includes(beat.index) && (
                          <span className="text-[11px] text-neutral-500">Saved on this scene.</span>
                        )}
                      </div>
                    </div>
                  )}
                </article>
              );
            })}
            {note && <CopyableNotice text={note} className="text-xs text-neutral-700" />}
          </div>
        </div>
        <div className="px-5 py-3 border-t border-neutral-200 flex justify-end gap-2">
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
