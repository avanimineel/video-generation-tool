/** One person on a spoken line. Keep this in step with backend/app/services/scene_beats.py. */

export interface SceneRow {
  who: string;
  does: string;
  move: string;
  when: string;
  ink: string;
}

export const INKS = ['slate', 'mustard', 'burnt orange'] as const;

const MOVE_GROUPS: [string[], string][] = [
  [['leave', 'leaves', 'leaving', 'goodbye'], 'Drift out'],
  [['walk', 'walks', 'walking', 'enter', 'enters', 'entering', 'come', 'comes', 'coming', 'open', 'opens', 'opening', 'run', 'runs'], 'Rise, then a slow push'],
  [['greet', 'greets', 'greeting', 'sit', 'sits', 'sitting', 'offer', 'offers', 'offering', 'hold'], 'Hold'],
];

const BEATS = new Set(MOVE_GROUPS.flatMap(([words]) => words));
const MATCH_SKIP = new Set(['when', 'your', 'into', 'with', 'from', 'that', 'this', 'them', 'they', 'have', 'been', 'will', 'then', 'than', 'after', 'before']);

export function inkColor(ink: string) {
  if (ink === 'mustard') return '#E5B83B';
  if (ink === 'burnt orange') return '#D97A36';
  return '#3B6E9C';
}

function clip(value: string, limit = 80) {
  return value.replace(/\s+/g, ' ').trim().slice(0, limit).trim();
}

function tokens(text: string): string[] {
  return (text || '').toLowerCase().match(/[a-z0-9']+/g) ?? [];
}

function parts(text: string) {
  const clean = (text || '').replace(/\s+/g, ' ').trim();
  if (!clean) return [];
  return clean.split(/\s*(?:,|;|\band\b)\s*/i).map((bit) => bit.replace(/^[\s.]+|[\s.]+$/g, '')).filter(Boolean);
}

function moveParts(text: string) {
  const clean = (text || '').replace(/\s+/g, ' ').trim();
  if (!clean) return [];
  return clean.split(/\s*(?:;|\band\b|\|)\s*/i).map((bit) => bit.replace(/^[\s.]+|[\s.]+$/g, '')).filter(Boolean);
}

function isBeat(text: string) {
  return tokens(text).some((token) => BEATS.has(token));
}

function moveFor(text: string) {
  const words = new Set(tokens(text));
  for (const [group, move] of MOVE_GROUPS) {
    if (group.some((word) => words.has(word))) return move;
  }
  return 'Hold';
}

function moving(who: string) {
  return tokens(who).some((token) => token.startsWith('mov') || ['walk', 'walking', 'enter', 'entering', 'leave', 'leaving'].includes(token));
}

function seated(who: string) {
  return tokens(who).some((token) => ['sit', 'sits', 'sitting', 'seat', 'seated', 'room'].includes(token));
}

function pickWho(clause: string, whos: string[]) {
  if (!whos.length) return 'Person';
  const words = new Set(tokens(clause));
  const has = (list: string[]) => list.some((word) => words.has(word));
  if (has(['leave', 'leaves', 'leaving', 'walk', 'walks', 'walking', 'enter', 'enters', 'entering', 'come', 'comes', 'open', 'opens', 'run', 'runs'])) {
    return whos.find(moving) || whos[0];
  }
  if (has(['greet', 'greets', 'greeting', 'sit', 'sits', 'sitting', 'offer', 'offers', 'seat', 'seated'])) {
    return whos.find(seated) || whos[1] || whos[0];
  }
  return whos[0];
}

function matchAction(clause: string, actions: string[]) {
  const keys = new Set(tokens(clause).filter((token) => token.length >= 4 && !MATCH_SKIP.has(token)));
  let best = '';
  let bestN = 0;
  for (const action of actions) {
    const shared = tokens(action).filter((token) => keys.has(token)).length;
    if (shared > bestN) {
      best = action;
      bestN = shared;
    }
  }
  return best || clause;
}

function whenPhrase(clause: string, does: string, spoken: string) {
  const line = (spoken || '').replace(/\s+/g, ' ').trim();
  for (const phrase of [clause, does]) {
    const clean = (phrase || '').replace(/\s+/g, ' ').trim();
    if (clean && line && line.toLowerCase().includes(clean.toLowerCase())) {
      const start = line.toLowerCase().indexOf(clean.toLowerCase());
      return line.slice(start, start + clean.length).replace(/^[\s,.]+|[\s,.]+$/g, '');
    }
  }
  return clip(clause || does || line, 80);
}

export function assignInk(rows: SceneRow[]): SceneRow[] {
  const next = rows.map((row) => ({ ...row }));
  paint(next);
  return next;
}

function paint(rows: SceneRow[]) {
  const seen = new Map<string, string>();
  let count = 0;
  for (const row of rows) {
    const who = row.who || 'Person';
    const kept = seen.get(who);
    if (kept) {
      row.ink = kept;
      continue;
    }
    const ink = INKS.includes(row.ink as typeof INKS[number]) ? row.ink : INKS[count % INKS.length];
    row.ink = ink;
    seen.set(who, ink);
    count += 1;
  }
}

function applyMotion(rows: SceneRow[], motion: string) {
  const moves = moveParts(motion);
  if (!moves.length || !rows.length) return;
  if (moves.length === rows.length) {
    rows.forEach((row, index) => { row.move = clip(moves[index], 80); });
    return;
  }
  if (moves.length === 1) {
    const travel = rows.filter((row) => row.move !== 'Hold');
    const target = travel.length === 1 ? travel[0] : (travel.length ? undefined : rows[0]);
    if (target) {
      target.move = clip(moves[0], 80);
      return;
    }
  }
  rows.forEach((row, index) => {
    if (moves[index]) row.move = clip(moves[index], 80);
  });
}

export function sceneRows(characters: string, action: string, motion: string, spoken: string): SceneRow[] {
  const whos = parts(characters).slice(0, 4);
  const actions = parts(action);
  let clauses = parts(spoken).filter(isBeat);
  if (!clauses.length) clauses = [...actions];
  if (!clauses.length && !whos.length) return [];
  if (!clauses.length) clauses = whos.map(() => '');
  const people = whos.length ? whos : ['Person'];
  const rows: SceneRow[] = [];
  for (const clause of clauses) {
    if (rows.length >= 4) break;
    const does = clause ? matchAction(clause, actions) : (actions[rows.length] || '');
    rows.push({
      who: pickWho(clause || does, people),
      does: clip(does || clause || 'Hold', 140),
      move: moveFor(clause || does),
      when: whenPhrase(clause, does, spoken),
      ink: '',
    });
  }
  const used = new Set(rows.map((row) => row.who));
  for (const who of people) {
    if (rows.length >= 4 || used.has(who)) continue;
    rows.push({
      who,
      does: 'Hold',
      move: 'Hold',
      when: rows[0]?.when || clip(spoken, 80),
      ink: '',
    });
    used.add(who);
  }
  applyMotion(rows, motion);
  paint(rows);
  return rows;
}

export function animationBrief(rows: SceneRow[], card?: { enter?: string; during?: string; scale?: number[] }) {
  const parts = rows.map((row) => {
    const who = row.who || 'Person';
    const named = row.ink ? `${who}, ${row.ink}` : who;
    return `${named}: ${row.does || 'Hold'}. Move: ${row.move || 'Hold'}. When “${row.when || ''}”.`;
  });
  let text = parts.join(' ');
  if (text && card?.enter) {
    const start = card.scale?.[0] ?? 1;
    const end = card.scale?.[1] ?? start;
    text += ` Card: ${card.enter}, then ${card.during}, scale ${start} to ${end}.`;
  }
  return text;
}

export function joinWho(rows: SceneRow[]) {
  const seen: string[] = [];
  for (const row of rows) {
    if (row.who && !seen.includes(row.who)) seen.push(row.who);
  }
  return seen.join(' and ');
}

export function joinDoes(rows: SceneRow[]) {
  return rows.map((row) => row.does).filter(Boolean).join(', ');
}

export function joinMove(rows: SceneRow[]) {
  const seen: string[] = [];
  for (const row of rows) {
    if (row.move && !seen.includes(row.move)) seen.push(row.move);
  }
  return seen.join(' and ');
}
