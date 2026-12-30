import {loadFont} from '@remotion/google-fonts/Inter';
import React from 'react';
import {AbsoluteFill, Easing, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

const {fontFamily} = loadFont('normal', {weights: ['400'], subsets: ['latin']});

export type CaptionLine = {
  text: string;
  startMs: number;
  endMs: number;
  timestampMs: number | null;
  confidence: number | null;
};

export type MotionCard = {
  enter: string;
  during: string;
  exit: string;
  inFrames: number;
  outFrames: number;
  scale: number[];
  drift: number;
  ease: string;
  model?: string;
  look?: string;
  cadenceFps?: number;
  reveal?: string;
  frameStyle?: string;
  bg?: string;
  focusX?: number;
  focusY?: number;
  panX?: number;
  panY?: number;
  tiltDeg?: number;
  cueAtPct?: number;
};

export type CharacterRow = {
  who: string;
  does: string;
  move: string;
  when: string;
  ink: string;
};

export type Track = {
  id: string;
  template: string;
  from: number;
  durationInFrames: number;
  effect: string;
  look?: string;
  title: string;
  easing: string;
  blend: string;
  vfx: string;
  endScale: number;
  media: string;
  move: string;
  motion?: MotionCard;
  rows?: CharacterRow[];
  subject?: string;
};

export type ShortFormProps = {
  fps: number;
  width: number;
  height: number;
  durationInFrames: number;
  stylePack: string;
  source: string;
  story: Record<string, string>;
  captions: CaptionLine[];
  tracks: Track[];
};

const GROUND: Record<string, string> = {
  direct_response: '#1c1917',
  explainer: '#f4efe4',
  documentary: '#111111',
};

export const calculateShortForm = ({props}: {props: ShortFormProps}) => {
  return {
    durationInFrames: Math.max(1, Math.round(props.durationInFrames || 30)),
    fps: props.fps || 30,
    width: props.width || 1080,
    height: props.height || 1920,
  };
};

const ease = {
  easing: Easing.bezier(0.16, 1, 0.3, 1),
  extrapolateLeft: 'clamp' as const,
  extrapolateRight: 'clamp' as const,
};

function steppedFrame(frame: number, fps: number, effect: string) {
  if (effect !== 'paper_craft' && effect !== 'scrapbook') return frame;
  const step = Math.max(1, Math.round(fps / 12));
  return Math.floor(frame / step) * step;
}

function motionPose(track: Track, frame: number) {
  const span = Math.max(1, track.durationInFrames);
  const motion = track.motion;
  if (!motion) {
    return {
      opacity: interpolate(frame, [0, 6], [0, 1], ease),
      scale: 1,
      translateY: 0,
    };
  }
  const inn = Math.min(Math.max(4, motion.inFrames || 12), span);
  const enter = motion.enter || 'rise';
  const during = motion.during || 'push';
  const start = motion.scale?.[0] ?? 1;
  const end = motion.scale?.[1] ?? (during === 'hold' ? start : 1.06);
  const drift = motion.drift ?? 0;
  const opacity = enter === 'cut' ? 1 : interpolate(frame, [0, inn], [0, 1], ease);
  const scaleSpan = during === 'hold' ? inn : Math.max(1, span - 1);
  const scale = interpolate(frame, [0, scaleSpan], [start, end], ease);
  const fromY = enter === 'rise' ? 36 : 0;
  const toY = during === 'hold' && enter !== 'rise' ? 0 : drift;
  const ySpan = during === 'drift' ? Math.max(1, span - 1) : inn;
  const translateY = interpolate(frame, [0, ySpan], [fromY, toY], ease);
  return {opacity, scale, translateY};
}

function PunchScale({tracks, children}: {tracks: Track[]; children: React.ReactNode}) {
  const frame = useCurrentFrame();
  const hit = tracks.find((track) => track.template === 'source_reframe' && frame >= track.from && frame < track.from + track.durationInFrames);
  let scale = 1;
  if (hit) {
    const local = frame - hit.from;
    const motion = hit.motion;
    if (motion?.scale && motion.scale.length >= 2) {
      const inn = Math.min(motion.inFrames || 12, Math.max(1, hit.durationInFrames));
      const span = motion.during === 'push' ? Math.max(1, hit.durationInFrames - 1) : inn;
      scale = interpolate(local, [0, span], [motion.scale[0] || 1, motion.scale[1] || hit.endScale || 1.12], ease);
    } else {
      scale = interpolate(local, [0, Math.max(1, hit.durationInFrames - 1)], [1, hit.endScale || 1.15], ease);
    }
  }
  return (
    <AbsoluteFill style={{scale}}>
      {children}
    </AbsoluteFill>
  );
}

function Weather({effect}: {effect: string}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const local = steppedFrame(frame, fps, effect);
  if (effect === 'fog') {
    const opacity = interpolate(local, [0, 0.4 * fps], [0, 0.45], ease);
    return <AbsoluteFill style={{background: '#e7e5e4', opacity}} />;
  }
  if (effect === 'rain') {
    return (
      <AbsoluteFill>
        {Array.from({length: 18}, (_, index) => (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: `${(index * 53) % 100}%`,
              top: interpolate((local + index * 4) % 30, [0, 30], [-10, 110], ease),
              width: 2,
              height: 36,
              background: 'rgba(255,255,255,0.55)',
            }}
          />
        ))}
      </AbsoluteFill>
    );
  }
  if (effect === 'confetti') {
    return (
      <AbsoluteFill>
        {Array.from({length: 12}, (_, index) => (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: `${(index * 17) % 90}%`,
              top: interpolate((local + index * 6) % 40, [0, 40], [-8, 100], ease),
              width: 14,
              height: 8,
              background: ['#b45309', '#1d4ed8', '#b91c1c', '#a16207'][index % 4],
            }}
          />
        ))}
      </AbsoluteFill>
    );
  }
  if (effect === 'light_leak') {
    const opacity = interpolate(local % 20, [0, 10, 20], [0.15, 0.45, 0.15], ease);
    return <AbsoluteFill style={{background: 'linear-gradient(120deg, rgba(251,146,60,0.0), rgba(251,146,60,0.85))', opacity}} />;
  }
  return null;
}

function pictureSrc(picture: string) {
  if (!picture) return '';
  if (picture.startsWith('http://') || picture.startsWith('https://') || picture.startsWith('data:') || picture.startsWith('file://') || picture.startsWith('/')) {
    return picture;
  }
  return staticFile(picture);
}

const INK: Record<string, string> = {
  slate: '#3B6E9C',
  mustard: '#E5B83B',
  'burnt orange': '#D97A36',
};

const ANIMALS = new Set(['dog', 'dogs', 'cat', 'cats', 'bird', 'birds', 'horse', 'horses', 'cow', 'cows', 'goat', 'goats', 'sheep', 'rabbit', 'rabbits', 'fish', 'lion', 'tiger', 'elephant', 'monkey', 'mouse', 'chicken', 'duck', 'pig', 'fox', 'wolf', 'deer', 'bear', 'snake', 'frog', 'bee', 'butterfly', 'animal', 'animals', 'pet', 'pets']);
const PLANTS = new Set(['flower', 'flowers', 'plant', 'plants', 'tree', 'trees', 'rose', 'roses', 'garden', 'seed', 'seeds']);
const BOOKS = new Set(['book', 'books', 'letter']);

function characterKind(who: string): 'person' | 'animal' | 'plant' | 'book' | 'object' {
  const words = who.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
  if (words.some((word) => ANIMALS.has(word))) return 'animal';
  if (words.some((word) => PLANTS.has(word))) return 'plant';
  if (words.some((word) => BOOKS.has(word))) return 'book';
  if (words.some((word) => ['seat', 'seats', 'chair', 'chairs', 'table', 'tables', 'door', 'doors', 'window', 'windows', 'dinner', 'food', 'plate', 'cup', 'bag', 'phone', 'gift', 'ball', 'toy', 'house', 'home', 'school', 'village', 'room', 'clinic'].includes(word))) {
    return 'object';
  }
  return 'person';
}

function beatWindow(beats: CharacterRow[], frame: number, span: number) {
  const count = Math.max(1, beats.length);
  const beatSpan = Math.max(1, Math.floor(span / count));
  const index = Math.min(count - 1, Math.floor(frame / beatSpan));
  const local = frame - index * beatSpan;
  const localSpan = index === count - 1 ? Math.max(1, span - index * beatSpan) : beatSpan;
  return {beat: beats[index] || beats[0], local, localSpan, index};
}

function characterPose(move: string, frame: number, span: number) {
  const inn = Math.min(12, Math.max(4, Math.round(span * 0.25)));
  const text = (move || 'Hold').toLowerCase();
  const walk = text.includes('walk') || text.includes('slide') || text.includes('across') || text.includes('push');
  const wave = text.includes('wave') || text.includes('greet');
  const leave = text.includes('drift') || text.includes('leave');
  const rise = text.includes('rise') || text.includes('get up');
  const offer = text.includes('offer');
  const sit = text === 'sit' || text.startsWith('sit');
  const leaveStart = Math.max(inn, Math.round(span * 0.42));
  const opacity = leave
    ? interpolate(frame, [0, inn, leaveStart, Math.max(leaveStart + 1, span - 1)], [1, 1, 1, 0], ease)
    : walk
      ? 1
      : interpolate(frame, [0, inn], [0, 1], ease);
  const translateY = rise
    ? interpolate(frame, [0, Math.max(1, span - 1)], [64, 0], ease)
    : sit
      ? 28
      : walk
        ? interpolate(
            frame,
            [0, Math.max(2, Math.round(span * 0.25)), Math.max(3, Math.round(span * 0.5)), Math.max(4, Math.round(span * 0.75)), Math.max(5, span - 1)],
            [10, 0, 10, 0, 4],
            ease,
          )
        : 0;
  const translateX = leave
    ? interpolate(frame, [leaveStart, Math.max(leaveStart + 1, span - 1)], [0, -420], ease)
    : walk
      ? interpolate(frame, [0, Math.max(1, span - 1)], [-420, 0], ease)
      : offer
        ? interpolate(frame, [0, Math.max(1, span - 1)], [0, 36], ease)
        : 0;
  const waveTurn = wave || leave
    ? interpolate(frame, [0, Math.max(2, Math.round(span * 0.18)), Math.max(3, Math.round(span * 0.36)), Math.max(4, Math.round(span * 0.54))], [-8, 78, -8, 78], ease)
    : offer
      ? interpolate(frame, [0, Math.max(1, span - 1)], [-8, 48], ease)
      : -8;
  const seated = sit ? 1 : rise ? interpolate(frame, [0, Math.max(1, span - 1)], [1, 0], ease) : 0;
  return {opacity, translateY, translateX, waveTurn, seated};
}

function personCount(who: string) {
  const words = who.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
  if (words.some((word) => ['family', 'parents', 'girls', 'children', 'daughters', 'people', 'toddlers', 'kids', 'elders', 'mentors', 'friends', 'students', 'teachers'].includes(word))) {
    return 3;
  }
  return 1;
}

function PersonShape({ink, size, waveTurn, seated}: {ink: string; size: number; waveTurn: number; seated: number}) {
  const body = size * (0.78 - seated * 0.28);
  return (
    <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', position: 'relative'}}>
      <div style={{width: size * 0.42, height: size * 0.42, borderRadius: size, background: ink, boxShadow: '0 6px 0 rgba(0,0,0,0.08)'}} />
      <div style={{width: size * (0.62 + seated * 0.12), height: body, marginTop: 6, borderRadius: '22px 22px 10px 10px', background: ink}} />
      <div
        style={{
          position: 'absolute',
          right: -size * 0.08,
          top: size * 0.46,
          width: Math.max(10, size * 0.16),
          height: size * 0.52,
          borderRadius: 8,
          background: ink,
          rotate: `${waveTurn}deg`,
          transformOrigin: 'top center',
        }}
      />
    </div>
  );
}

function CharacterFigure({who, ink, beats, span}: {who: string; ink: string; beats: CharacterRow[]; span: number}) {
  const frame = useCurrentFrame();
  const {beat, local, localSpan} = beatWindow(beats, frame, span);
  const pose = characterPose(beat.move, local, localSpan);
  const color = INK[ink] || INK.slate;
  const kind = characterKind(who);
  const group = kind === 'person' ? personCount(who) : 1;
  return (
    <div
      style={{
        opacity: pose.opacity,
        translate: `${pose.translateX}px ${pose.translateY}px`,
        minWidth: group > 1 ? 168 : 110,
        height: 210,
        display: 'flex',
        flexDirection: 'row',
        alignItems: 'flex-end',
        justifyContent: 'center',
        gap: 8,
      }}
    >
      {kind === 'person' ? Array.from({length: group}, (_, person) => (
        <PersonShape key={person} ink={color} size={group > 1 ? 78 : 108} waveTurn={pose.waveTurn} seated={pose.seated} />
      )) : null}
      {kind === 'animal' ? (
        <div style={{position: 'relative', width: 120, height: 90}}>
          <div style={{position: 'absolute', left: 8, bottom: 18, width: 86, height: 48, borderRadius: 24, background: color}} />
          <div style={{position: 'absolute', right: 4, bottom: 42, width: 36, height: 36, borderRadius: 18, background: color}} />
        </div>
      ) : null}
      {kind === 'plant' ? (
        <div style={{position: 'relative', width: 90, height: 150}}>
          <div style={{position: 'absolute', left: 22, top: 8, width: 46, height: 46, borderRadius: 23, background: '#E5B83B'}} />
          <div style={{position: 'absolute', left: 40, top: 50, width: 12, height: 90, background: color}} />
          <div style={{position: 'absolute', left: 50, top: 78, width: 34, height: 18, borderRadius: 10, background: color}} />
        </div>
      ) : null}
      {kind === 'book' ? (
        <div style={{display: 'flex', width: 120, height: 84, boxShadow: '0 6px 0 rgba(0,0,0,0.08)'}}>
          <div style={{flex: 1, background: color, borderRadius: '6px 0 0 6px'}} />
          <div style={{flex: 1, background: '#F5F0E6', border: `5px solid ${color}`, borderRadius: '0 6px 6px 0'}} />
        </div>
      ) : null}
      {kind === 'object' ? (
        <div style={{width: 108, height: 78, borderRadius: 10, background: color, boxShadow: '0 6px 0 rgba(0,0,0,0.08)'}} />
      ) : null}
    </div>
  );
}

function Card({track}: {track: Track}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const local = steppedFrame(frame, fps, track.effect);
  const pose = motionPose(track, local);
  const picture = track.move || track.media;
  const stream = track.template.includes('stream') || track.effect === 'live_frame';
  const order: string[] = [];
  const grouped: Record<string, CharacterRow[]> = {};
  for (const row of track.rows || []) {
    if (!row.who) continue;
    if (!grouped[row.who]) {
      grouped[row.who] = [];
      order.push(row.who);
    }
    grouped[row.who].push(row);
  }
  const rows = order.slice(0, 4).map((who) => ({who, ink: grouped[who][0].ink, beats: grouped[who]}));
  const room = `${track.subject || ''} ${rows.map((row) => row.who).join(' ')}`.toLowerCase().includes('room');
  return (
    <AbsoluteFill style={{...pose, justifyContent: 'flex-start', alignItems: 'center'}}>
      <div
        style={{
          width: '88%',
          height: '22%',
          marginTop: '4%',
          background: '#f4efe4',
          border: stream ? '8px solid #111' : '1px solid #d6d3d1',
          boxShadow: '0 18px 40px rgba(0,0,0,0.18)',
          overflow: 'hidden',
          display: 'flex',
          alignItems: 'flex-end',
          justifyContent: 'center',
          position: 'relative',
        }}
      >
        {picture && !rows.length ? (
          picture.endsWith('.mp4') ? (
            <OffthreadVideo src={pictureSrc(picture)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
          ) : (
            <Img src={pictureSrc(picture)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
          )
        ) : !rows.length ? (
          <div style={{padding: 36, fontFamily, fontSize: 42, lineHeight: 1.25, color: '#1c1917', textAlign: 'center'}}>
            {track.title}
          </div>
        ) : null}
        {rows.length ? (
          <div
            style={{
              position: 'absolute',
              left: 0,
              right: 0,
              top: 0,
              bottom: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 22,
              background: '#F5F0E6',
            }}
          >
            {room ? (
              <div
                style={{
                  position: 'absolute',
                  left: '10%',
                  right: '10%',
                  top: '16%',
                  bottom: '14%',
                  border: '8px solid #3B6E9C',
                  borderRadius: 8,
                  background: 'rgba(245,240,230,0.2)',
                }}
              />
            ) : null}
            {rows.filter((row) => !row.who.toLowerCase().includes('room')).map((row) => (
              <CharacterFigure key={row.who} who={row.who} ink={row.ink} beats={row.beats} span={Math.max(1, track.durationInFrames)} />
            ))}
          </div>
        ) : null}
        {stream ? <div style={{position: 'absolute', left: '14%', right: '14%', bottom: '22%', height: 10, background: '#111'}} /> : null}
      </div>
    </AbsoluteFill>
  );
}

function Moved({track, children}: {track: Track; children: React.ReactNode}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pose = motionPose(track, steppedFrame(frame, fps, track.effect));
  return <AbsoluteFill style={pose}>{children}</AbsoluteFill>;
}

function Y2kSparkle({size, fill, stroke = '#141418'}: {size: number; fill: string; stroke?: string}) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
      <path
        d="M32 2C34 21 43 30 62 32C43 34 34 43 32 62C30 43 21 34 2 32C21 30 30 21 32 2Z"
        fill={fill}
        stroke={stroke}
        strokeWidth="3.5"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function SceneStill({track}: {track: Track}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const motion = track.motion;
  const span = Math.max(2, track.durationInFrames);
  const look = (track.look || motion?.look || track.effect || 'flat_vector').toLowerCase();
  const isY2k = look === 'y2k_scrapbook' || look === 'y2k_scrapbook_scene' || (motion?.frameStyle || '').toLowerCase() === 'y2k_zine';
  const cadence = motion?.cadenceFps || (
    isY2k ? 10 : look === 'paper_cut' || look === 'collage' ? 12 : look === 'comic' || look === 'anime' || look === 'clay' || look === 'cinematic' ? 24 : 30
  );
  const step = Math.max(1, Math.round(fps / Math.max(6, Math.min(30, cadence))));
  const local = step > 1 ? Math.floor(frame / step) * step : frame;
  const stepIndex = Math.floor(frame / Math.max(1, step));

  const inn = Math.min(Math.max(4, motion?.inFrames || (isY2k ? 6 : 10)), Math.max(4, Math.floor(span * 0.45)));
  const reveal = (motion?.reveal || (
    isY2k ? 'sticker_slap' : look === 'whiteboard' ? 'wipe' : look === 'comic' || look === 'anime' ? 'panel' : look === 'watercolor' || look === 'cinematic' || look === 'stock' ? 'fade' : 'pop'
  )).toLowerCase();
  const frameStyle = (motion?.frameStyle || (
    isY2k ? 'y2k_zine' : look === 'comic' ? 'comic_ink' : look === 'paper_cut' || look === 'collage' ? 'paper_card' : look === 'cinematic' ? 'vignette' : 'clean'
  )).toLowerCase();
  const bg = motion?.bg || (
    isY2k ? '#F3EFE6' : look === 'whiteboard' ? '#FFFFFF' : look === 'paper_cut' ? '#F5F0E6' : look === 'cinematic' ? '#1C2430' : '#F4F1EA'
  );

  const startScale = motion?.scale?.[0] ?? 1.0;
  const endScale = motion?.scale?.[1] ?? (motion?.during === 'hold' ? startScale : 1.07);
  const focusX = Math.max(0.2, Math.min(0.8, motion?.focusX ?? 0.5));
  const focusY = Math.max(0.2, Math.min(0.8, motion?.focusY ?? 0.5));
  const panX = motion?.panX ?? 0;
  const panY = motion?.panY ?? (motion?.drift ?? -16);
  const tiltDeg = motion?.tiltDeg ?? (isY2k ? 2.2 : 0);
  const cuePct = Math.max(0.15, Math.min(0.85, motion?.cueAtPct ?? 0.35));
  const cueFrame = Math.max(inn + 1, Math.min(span - 3, Math.round(span * cuePct)));

  const enterProgress = interpolate(local, [0, inn], [0, 1], ease);
  const baseScale = interpolate(local, [0, span - 1], [startScale, endScale], ease);
  const popOffset = reveal === 'pop'
    ? interpolate(local, [0, inn], [-0.05, 0], ease)
    : reveal === 'sticker_slap'
      ? interpolate(local, [0, Math.max(2, Math.round(inn * 0.5)), inn], [0.16, -0.02, 0], ease)
      : 0;
  const cuePulse = interpolate(
    local,
    [Math.max(0, cueFrame - 6), cueFrame, Math.min(span - 1, cueFrame + 10)],
    [0, motion?.during === 'hold' ? 0.008 : 0.016, 0],
    ease,
  );
  const scale = Math.max(0.92, baseScale + popOffset + cuePulse);

  const boilRot = isY2k ? [-1.1, 0.9, -0.6, 1.2][stepIndex % 4] : 0;
  const boilX = isY2k ? [-3, 2, 3, -2][stepIndex % 4] : 0;
  const boilY = isY2k ? [2, -3, 1, -2][stepIndex % 4] : 0;
  const slapTilt = reveal === 'sticker_slap'
    ? interpolate(local, [0, Math.max(2, Math.round(inn * 0.55)), inn], [-4.5, 1.8, 0], ease)
    : 0;

  const riseY = motion?.enter === 'cut'
    ? 0
    : reveal === 'sticker_slap'
      ? interpolate(local, [0, inn], [-26, 0], ease)
      : interpolate(local, [0, inn], [motion?.enter === 'rise' ? 28 : 10, 0], ease);
  const moveX = interpolate(local, [0, span - 1], [0, panX], ease) + boilX;
  const moveY = riseY + interpolate(local, [0, span - 1], [0, panY], ease) + boilY;
  const rotate = isY2k
    ? slapTilt + boilRot + interpolate(local, [0, span - 1], [-tiltDeg * 0.35, tiltDeg * 0.35], ease)
    : look === 'paper_cut' || look === 'collage'
      ? Math.sin((local / Math.max(1, fps)) * Math.PI * 1.1) * (tiltDeg || 1.0)
      : interpolate(local, [0, span - 1], [0, tiltDeg], ease);
  const opacity = motion?.enter === 'cut'
    ? 1
    : reveal === 'sticker_slap'
      ? interpolate(local, [0, Math.max(2, Math.min(4, inn))], [0, 1], ease)
      : enterProgress;
  const wipeRight = reveal === 'wipe' ? interpolate(local, [0, Math.min(span - 2, Math.max(14, inn * 2))], [100, 0], ease) : 0;

  const picture = track.move || track.media;
  const insetPad = frameStyle === 'y2k_zine' ? 42 : frameStyle === 'comic_ink' ? 22 : frameStyle === 'paper_card' ? 18 : 0;

  // Multi-layer staggered entrances for Y2K mixed-media scrapbook
  const backingScale = isY2k ? interpolate(local, [0, 4], [1.14, 1], ease) : 1;
  const backingOpacity = isY2k ? interpolate(local, [0, 3], [0, 1], ease) : 0;
  const backingRot = isY2k ? -3.2 + [-0.5, 0.4, -0.3, 0.5][stepIndex % 4] : 0;
  const cardDelay = isY2k ? 2 : 0;
  const cardLocal = Math.max(0, local - cardDelay);
  const cardScale = isY2k
    ? Math.max(0.92, interpolate(cardLocal, [0, Math.max(2, Math.round(inn * 0.5)), inn], [1.18, 0.97, 1.0], ease) + cuePulse)
    : scale;
  const cardRot = isY2k ? interpolate(cardLocal, [0, inn], [-4.5, 0.8], ease) + boilRot * 0.7 : 0;
  const cardOpacity = isY2k ? interpolate(cardLocal, [0, 3], [0, 1], ease) : opacity;

  const tapeLeftStart = Math.min(span - 2, Math.max(4, Math.round(inn * 0.65)));
  const tapeRightStart = Math.min(span - 2, tapeLeftStart + 3);
  const tapeLeftScale = isY2k ? interpolate(local, [tapeLeftStart, tapeLeftStart + 4], [1.32, 1], ease) : 1;
  const tapeLeftOpacity = isY2k ? interpolate(local, [tapeLeftStart, tapeLeftStart + 3], [0, 0.94], ease) : 0;
  const tapeRightScale = isY2k ? interpolate(local, [tapeRightStart, tapeRightStart + 4], [1.32, 1], ease) : 1;
  const tapeRightOpacity = isY2k ? interpolate(local, [tapeRightStart, tapeRightStart + 3], [0, 0.94], ease) : 0;
  const sparkleScale = isY2k
    ? interpolate(local, [Math.max(0, cueFrame - 2), cueFrame + 2, cueFrame + 6], [0, 1.24, 1], ease)
    : 0;
  const sparkleSpin = isY2k ? [-12, 10, -8, 14][stepIndex % 4] : 0;
  const scribbleDraw = isY2k
    ? interpolate(local, [Math.max(0, cueFrame - 4), Math.min(span - 1, cueFrame + 10)], [320, 0], ease)
    : 320;
  const gridShift = isY2k ? [0, 2, -2, 1][stepIndex % 4] : 0;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: bg,
        backgroundImage: isY2k
          ? 'linear-gradient(rgba(20,20,24,0.08) 1.5px, transparent 1.5px), linear-gradient(90deg, rgba(20,20,24,0.08) 1.5px, transparent 1.5px)'
          : undefined,
        backgroundSize: isY2k ? '44px 44px' : undefined,
        backgroundPosition: isY2k ? `${gridShift}px ${-gridShift}px` : undefined,
        overflow: 'hidden',
      }}
    >
      {/* Layer 1 (Y2K only): Ripped neon cyber-pink & acid-lime torn magazine backing scrap */}
      {isY2k ? (
        <AbsoluteFill style={{padding: 28, opacity: backingOpacity, pointerEvents: 'none'}}>
          <div
            style={{
              width: '100%',
              height: '100%',
              background: 'linear-gradient(155deg, #FF3EA5 0%, #FF3EA5 48%, #C8FF00 48%, #C8FF00 100%)',
              border: '3px solid #141418',
              boxShadow: '12px 14px 0 rgba(20,20,24,0.85)',
              clipPath: 'polygon(1% 2%, 22% 0%, 49% 2%, 77% 0%, 99% 2%, 98% 28%, 100% 56%, 98% 84%, 99% 99%, 71% 98%, 43% 100%, 16% 98%, 0% 99%, 2% 72%, 0% 42%, 2% 16%)',
              transform: `rotate(${backingRot.toFixed(2)}deg) scale(${backingScale.toFixed(3)})`,
            }}
          />
        </AbsoluteFill>
      ) : null}

      {/* Layer 2: Hero Cutout / Scene Frame */}
      <AbsoluteFill
        style={{
          padding: insetPad,
          opacity: cardOpacity,
          clipPath: reveal === 'wipe' ? `inset(0 ${wipeRight.toFixed(1)}% 0 0)` : undefined,
        }}
      >
        <div
          style={{
            width: '100%',
            height: '100%',
            overflow: 'hidden',
            position: 'relative',
            background: bg,
            border:
              frameStyle === 'y2k_zine'
                ? '14px solid #FFFFFF'
                : frameStyle === 'comic_ink'
                  ? '12px solid #111111'
                  : frameStyle === 'paper_card'
                    ? '2px solid rgba(30,30,30,0.12)'
                    : undefined,
            outline: frameStyle === 'y2k_zine' ? '3.5px solid #141418' : undefined,
            borderRadius: frameStyle === 'y2k_zine' ? 6 : frameStyle === 'paper_card' ? 14 : 0,
            boxShadow:
              frameStyle === 'y2k_zine'
                ? '12px 14px 0 rgba(20,20,24,0.92)'
                : frameStyle === 'paper_card' || frameStyle === 'soft_shadow'
                  ? '0 22px 54px rgba(30,30,30,0.22)'
                  : undefined,
            transform: isY2k ? `scale(${cardScale.toFixed(4)}) rotate(${cardRot.toFixed(2)}deg)` : undefined,
          }}
        >
          {picture ? (
            <Img
              src={pictureSrc(picture)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                transformOrigin: `${(focusX * 100).toFixed(1)}% ${(focusY * 100).toFixed(1)}%`,
                transform: `translate(${moveX.toFixed(1)}px, ${moveY.toFixed(1)}px) scale(${scale.toFixed(4)}) rotate(${rotate.toFixed(2)}deg)`,
              }}
            />
          ) : null}
          {isY2k ? (
            <div
              style={{
                position: 'absolute',
                inset: 0,
                pointerEvents: 'none',
                backgroundImage: 'radial-gradient(rgba(20,20,24,0.14) 1.3px, transparent 1.3px)',
                backgroundSize: '12px 12px',
                opacity: 0.24,
              }}
            />
          ) : null}
          {frameStyle === 'vignette' ? (
            <div
              style={{
                position: 'absolute',
                inset: 0,
                pointerEvents: 'none',
                background: 'radial-gradient(circle at 50% 45%, rgba(0,0,0,0) 58%, rgba(16,20,28,0.34) 100%)',
              }}
            />
          ) : null}
          {frameStyle === 'soft_wash' ? (
            <div
              style={{
                position: 'absolute',
                inset: 0,
                pointerEvents: 'none',
                boxShadow: 'inset 0 0 60px rgba(246,241,231,0.65)',
              }}
            />
          ) : null}
        </div>

        {/* Layer 3 & 4 (Y2K only): Staggered corner tape strips, animated marker scribble, and 4-point chrome/neon sparkles */}
        {isY2k ? (
          <>
            <div
              style={{
                position: 'absolute',
                top: 16,
                left: 14,
                width: 196,
                height: 52,
                background: 'linear-gradient(135deg, rgba(217,222,232,0.92), rgba(255,255,255,0.76), rgba(0,212,255,0.42))',
                border: '2.5px solid rgba(20,20,24,0.75)',
                boxShadow: '4px 5px 0 rgba(20,20,24,0.45)',
                opacity: tapeLeftOpacity,
                transform: `rotate(-26deg) scale(${tapeLeftScale.toFixed(3)})`,
                pointerEvents: 'none',
              }}
            />
            <div
              style={{
                position: 'absolute',
                top: 22,
                right: 12,
                width: 186,
                height: 48,
                background: 'linear-gradient(135deg, rgba(255,62,165,0.84), rgba(255,255,255,0.75))',
                border: '2.5px solid rgba(20,20,24,0.75)',
                boxShadow: '4px 5px 0 rgba(20,20,24,0.45)',
                opacity: tapeRightOpacity,
                transform: `rotate(24deg) scale(${tapeRightScale.toFixed(3)})`,
                pointerEvents: 'none',
              }}
            />
            {/* Hand-drawn Y2K cyan/pink marker scribble swoop drawing on at cueFrame */}
            <svg
              width="320"
              height="90"
              viewBox="0 0 320 90"
              fill="none"
              style={{
                position: 'absolute',
                bottom: 54,
                right: 36,
                pointerEvents: 'none',
                filter: 'drop-shadow(3px 4px 0 rgba(20,20,24,0.85))',
              }}
            >
              <path
                d="M12 64 C 78 24, 152 82, 224 34 C 258 14, 286 24, 306 16"
                stroke="#00D4FF"
                strokeWidth="12"
                strokeLinecap="round"
                strokeDasharray="320"
                strokeDashoffset={scribbleDraw}
              />
              <path
                d="M12 64 C 78 24, 152 82, 224 34 C 258 14, 286 24, 306 16"
                stroke="#141418"
                strokeWidth="3.5"
                strokeLinecap="round"
                strokeDasharray="320"
                strokeDashoffset={scribbleDraw}
              />
            </svg>
            {sparkleScale > 0.02 ? (
              <>
                <div
                  style={{
                    position: 'absolute',
                    top: 96,
                    right: 46,
                    transform: `scale(${sparkleScale.toFixed(3)}) rotate(${sparkleSpin}deg)`,
                    filter: 'drop-shadow(4px 5px 0 rgba(20,20,24,0.9))',
                    pointerEvents: 'none',
                  }}
                >
                  <Y2kSparkle size={92} fill="#C8FF00" />
                </div>
                <div
                  style={{
                    position: 'absolute',
                    bottom: 102,
                    left: 42,
                    transform: `scale(${(sparkleScale * 0.9).toFixed(3)}) rotate(${-sparkleSpin}deg)`,
                    filter: 'drop-shadow(4px 5px 0 rgba(20,20,24,0.9))',
                    pointerEvents: 'none',
                  }}
                >
                  <Y2kSparkle size={74} fill="#FF3EA5" />
                </div>
                <div
                  style={{
                    position: 'absolute',
                    top: 176,
                    right: 128,
                    transform: `scale(${(sparkleScale * 0.68).toFixed(3)}) rotate(${sparkleSpin * 1.4}deg)`,
                    filter: 'drop-shadow(3px 4px 0 rgba(20,20,24,0.8))',
                    pointerEvents: 'none',
                  }}
                >
                  <Y2kSparkle size={48} fill="#00D4FF" />
                </div>
              </>
            ) : null}
          </>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
}

function TrackView({track}: {track: Track}) {
  const effect = track.effect || track.vfx;
  if (track.template === 'source_reframe') return null;
  if (track.template === 'scene_still') {
    return <SceneStill track={track} />;
  }
  if (effect === 'fog' || effect === 'rain' || effect === 'confetti' || effect === 'light_leak') {
    return <Moved track={track}><Weather effect={effect} /></Moved>;
  }
  if (track.template === 'kinetic_typography') {
    return <Card track={{...track, media: '', move: ''}} />;
  }
  return <Card track={track} />;
}

function CaptionLineView({line}: {line: CaptionLine}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const opacity = interpolate(frame, [0, 0.12 * fps], [0, 1], ease);
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: '18%'}}>
      <div
        style={{
          opacity,
          maxWidth: 900,
          background: 'rgba(0,0,0,0.72)',
          color: '#fff',
          fontFamily,
          fontSize: 42,
          lineHeight: 1.3,
          textAlign: 'center',
          padding: '16px 28px',
          borderRadius: 8,
        }}
      >
        {line.text}
      </div>
    </AbsoluteFill>
  );
}

export const ShortForm: React.FC<ShortFormProps> = ({stylePack, source, captions, tracks}) => {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: GROUND[stylePack] || GROUND.documentary}}>
      <PunchScale tracks={tracks}>
        {source ? <OffthreadVideo src={pictureSrc(source)} style={{width: '100%', height: '100%', objectFit: 'cover'}} /> : null}
      </PunchScale>
      {tracks.map((track) => (
        <Sequence key={track.id || `${track.template}-${track.from}`} from={track.from} durationInFrames={Math.max(1, track.durationInFrames)}>
          <TrackView track={track} />
        </Sequence>
      ))}
      {captions.map((line) => {
        const from = Math.max(0, Math.round((line.startMs / 1000) * fps));
        const end = Math.max(from + 1, Math.round((line.endMs / 1000) * fps));
        return (
          <Sequence key={`${line.timestampMs}-${line.text}`} from={from} durationInFrames={end - from}>
            <CaptionLineView line={line} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
