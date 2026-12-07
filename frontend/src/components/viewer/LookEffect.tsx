import React from 'react';

interface PaperCast {
  style?: string;
  action?: string;
}

interface PaperCut {
  word?: string;
  points?: number[][];
  ink?: number[];
  delay?: number;
  windup?: boolean;
  travel?: boolean;
  slot?: number;
}

interface LookEffectProps {
  effect: string;
  width: number;
  height: number;
  time: number;
  start?: number;
  subject?: string;
  badge?: boolean;
  place?: string;
  action?: string;
  setting?: string;
  cast?: PaperCast[];
  props?: string[];
  cuts?: PaperCut[];
  board?: { kind?: string; label?: string; left?: string; right?: string; line?: string; index?: number; ink?: string; full?: boolean; characters?: string; action?: string; motion?: string };
}

const BITS = [0.08, 0.17, 0.29, 0.41, 0.53, 0.66, 0.74, 0.88, 0.13, 0.37, 0.61, 0.82];


function boardProgress(elapsed: number) {
  const step = Math.floor(Math.max(0, elapsed) * 12) / 12;
  const raw = Math.min(1, step / 0.45);
  return 1 - (1 - raw) ** 3;
}

function shownLine(text: string, progress: number) {
  const words = (text || '').split(/\s+/).filter(Boolean);
  if (!words.length || progress <= 0) return '';
  const count = Math.max(1, Math.ceil(Math.min(1, progress) * words.length));
  return words.slice(0, count).join(' ');
}

export const LookEffect: React.FC<LookEffectProps> = ({ effect, width, height, time, start = 0, subject = '', badge = false, place = '', action = '', setting = '', cast = [], props = [], cuts = [], board }) => {
  const box: React.CSSProperties = {
    position: 'absolute',
    inset: 0,
    width,
    height,
    pointerEvents: 'none',
    zIndex: 16,
    overflow: 'hidden',
  };
  if (effect === 'camera') {
    const arm = Math.max(18, width * 0.08);
    const mark = (left: number, top: number, flipX: boolean, flipY: boolean): React.CSSProperties => ({
      position: 'absolute',
      left,
      top,
      width: arm,
      height: arm,
      borderColor: 'rgba(255,255,255,0.9)',
      borderStyle: 'solid',
      borderTopWidth: flipY ? 0 : 3,
      borderBottomWidth: flipY ? 3 : 0,
      borderLeftWidth: flipX ? 0 : 3,
      borderRightWidth: flipX ? 3 : 0,
    });
    return (
      <div style={box}>
        <div style={mark(width * 0.05, height * 0.05, false, false)} />
        <div style={mark(width * 0.95 - arm, height * 0.05, true, false)} />
        <div style={mark(width * 0.05, height * 0.95 - arm, false, true)} />
        <div style={mark(width * 0.95 - arm, height * 0.95 - arm, true, true)} />
        <div style={{ position: 'absolute', left: width / 2 - 10, top: height / 2 - 10, width: 20, height: 20, border: '2px solid rgba(255,255,255,0.75)', borderRadius: '50%' }} />
        <div style={{ position: 'absolute', left: width * 0.07, top: height * 0.08, width: 10, height: 10, borderRadius: '50%', background: '#e11d2e' }} />
      </div>
    );
  }
  if (effect === 'confetti') {
    return (
      <div style={box}>
        {BITS.map((seed, index) => (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: (seed * width + index * 17) % width,
              top: ((seed * height + time * 40) % height),
              width: index % 3 === 0 ? 5 : 8,
              height: index % 2 === 0 ? 12 : 7,
              background: ['#f5d000', '#ff4d8d', '#49c6ff', '#9dffb0', '#fff'][index % 5],
              transform: `rotate(${(index * 24) % 80}deg)`,
              opacity: 0.9,
            }}
          />
        ))}
      </div>
    );
  }
  if (effect === 'paper') {
    return (
      <div style={{ ...box, background: 'rgba(214,196,160,0.28)', boxShadow: 'inset 0 0 40px rgba(90,60,30,0.25)' }}>
        {[0.2, 0.38, 0.55, 0.72].map((y) => (
          <div key={y} style={{ position: 'absolute', left: 0, top: height * y, width, height: 1, background: 'rgba(110,80,40,0.45)', transform: 'rotate(-2deg)' }} />
        ))}
      </div>
    );
  }
  if (effect === 'fog') {
    return <div style={{ ...box, background: 'linear-gradient(to top, rgba(230,236,240,0.72), rgba(230,236,240,0.18) 42%, transparent 68%)' }} />;
  }
  if (effect === 'film') {
    const bar = height * 0.07;
    return (
      <div style={box}>
        <div style={{ position: 'absolute', left: 0, top: 0, width, height: bar, background: '#000' }} />
        <div style={{ position: 'absolute', left: 0, bottom: 0, width, height: bar, background: '#000' }} />
        <div style={{ position: 'absolute', inset: 0, backgroundImage: 'radial-gradient(rgba(255,255,255,0.35) 0.6px, transparent 0.6px)', backgroundSize: '7px 9px', opacity: 0.35 }} />
      </div>
    );
  }
  if (effect === 'streaming') {
    return (
      <div style={{ ...box, border: '3px solid rgba(255,255,255,0.85)' }}>
        <div style={{ position: 'absolute', left: 0, top: height * 0.84, width: width * 0.55, height: height * 0.08, background: 'rgba(0,0,0,0.55)' }} />
      </div>
    );
  }
  if (effect === 'glitch') {
    return (
      <div style={box}>
        {[0.18, 0.41, 0.63].map((y, index) => (
          <div key={y} style={{ position: 'absolute', left: index === 1 ? -8 : 6, top: height * y, width, height: 8 + index * 4, background: index === 1 ? 'rgba(0,230,255,0.45)' : 'rgba(255,0,90,0.4)' }} />
        ))}
      </div>
    );
  }
  if (effect === 'storm') {
    const flash = Math.floor(time * 3) % 5 === 0;
    return (
      <div style={{ ...box, background: 'linear-gradient(to bottom, rgba(8,14,32,0.55), transparent 34%)' }}>
        {BITS.map((seed, index) => (
          <div key={index} style={{ position: 'absolute', left: (seed * width) % width, top: (seed * height + time * 80) % height, width: 1, height: 16, background: 'rgba(200,220,255,0.7)', transform: 'rotate(18deg)' }} />
        ))}
        {flash && <div style={{ position: 'absolute', left: width * 0.58, top: 0, width: 3, height: height * 0.55, background: 'rgba(255,255,255,0.9)', transform: 'skewX(-18deg)' }} />}
      </div>
    );
  }
  if (effect === 'light_leak') {
    return (
      <div style={{ ...box, background: 'radial-gradient(circle at 8% 0%, rgba(255,150,40,0.55), transparent 42%), radial-gradient(circle at 100% 100%, rgba(255,50,90,0.35), transparent 46%)' }} />
    );
  }
  if (effect === 'flat_vector') {
    const rise = (time * 8) % 8;
    return (
      <div style={{ ...box, background: 'rgba(236,228,210,0.35)' }}>
        <div style={{ position: 'absolute', left: width * 0.1, top: height * 0.2 + rise, width: width * 0.16, height: width * 0.16, borderRadius: '50%', background: '#148c96' }} />
        <div style={{ position: 'absolute', left: width * 0.32, top: height * 0.24, width: width * 0.24, height: height * 0.1, background: '#e65a46' }} />
        {[0.22, 0.38, 0.16].map((level, index) => (
          <div key={level} style={{ position: 'absolute', left: width * (0.66 + index * 0.08), top: height * (0.42 - level), width: width * 0.06, height: height * level, background: '#1e325a' }} />
        ))}
      </div>
    );
  }
  if (effect === 'scrapbook') {
    return (
      <div style={box}>
        <div style={{ position: 'absolute', left: width * 0.08, top: height * 0.14, width: width * 0.48, height: height * 0.46, background: '#fffdf6', boxShadow: '6px 8px 0 rgba(40,30,20,0.25)' }} />
        <div style={{ position: 'absolute', left: width * 0.14, top: height * 0.22, width: width * 0.36, height: height * 0.28, background: '#b4c8be' }} />
        <div style={{ position: 'absolute', left: width * 0.16, top: height * 0.1, width: width * 0.16, height: height * 0.045, background: 'rgba(170,210,160,0.85)' }} />
        <div style={{ position: 'absolute', left: width * 0.58, top: height * 0.62, width: width * 0.2, height: height * 0.08, background: '#ffd678', transform: 'rotate(8deg)' }} />
      </div>
    );
  }
  if (effect === 'flat_infographic') {
    return (
      <div style={box}>
        <div style={{ position: 'absolute', left: width * 0.42, top: height * 0.16, width: width * 0.5, height: height * 0.6, background: 'rgba(255,255,255,0.92)' }}>
          <div style={{ position: 'absolute', left: width * 0.04, top: height * 0.06, width: width * 0.08, height: width * 0.08, borderRadius: '50%', background: '#148c96' }} />
          {[0.34, 0.22, 0.28].map((span, index) => (
            <div key={span} style={{ position: 'absolute', left: width * 0.04, top: height * (0.2 + index * 0.1), width: width * span, height: height * 0.045, background: ['#e65a46', '#1e325a', '#f0b428'][index] }} />
          ))}
        </div>
      </div>
    );
  }
  if (effect === 'paper_purple') {
    const kind = board?.kind === 'cut' || !board?.kind ? 'mark' : board.kind;
    const progress = boardProgress(time - start);
    const cream = '#F5F0E6';
    const accent = board?.ink || '#3B6E9C';
    const phrase = shownLine(board?.line || board?.label || subject, progress);
    const full = kind === 'gauge' || kind === 'bars' || kind === 'line' || kind === 'mark' || kind === 'choice';
    const specks = [[0.04, 0.04, '#3B6E9C'], [0.9, 0.04, '#E5B83B'], [0.9, 0.9, '#D97A36'], [0.04, 0.9, '#A39E93']];
    const mark = (cuts[0] && cuts[0].points && cuts[0].points.length >= 3) ? cuts[0] : null;
    const span = Math.min(width, height) * 0.34 * (0.2 + 0.8 * progress);
    const polygon = mark ? (mark.points || []).map(point => `${point[0] * 100}% ${point[1] * 100}%`).join(', ') : '';
    return (
      <div style={{ ...box, background: full ? cream : 'transparent' }}>
        {full && progress > 0.15 && specks.map((speck, index) => (
          <div key={index} style={{ position: 'absolute', left: width * Number(speck[0]), top: height * Number(speck[1]), width: Math.max(6, Math.min(width, height) * 0.035 * progress), height: Math.max(6, Math.min(width, height) * 0.035 * progress), background: String(speck[2]) }} />
        ))}
        {full && (
          <div style={{ position: 'absolute', left: width * 0.1, top: height * 0.14, width: width * 0.8, color: '#1E1E1E', fontFamily: 'Courier New, monospace', fontSize: Math.max(16, width * 0.045), lineHeight: 1.35 }}>{phrase}</div>
        )}
        {kind === 'picture' && (
          <>
            {phrase && (
              <div style={{ position: 'absolute', left: width * 0.08, top: height * 0.12, width: width * 0.84, color: '#1E1E1E', fontFamily: 'Courier New, monospace', fontSize: Math.max(16, width * 0.04), lineHeight: 1.35 }}>{phrase}</div>
            )}
            {(board?.characters || board?.action) && (
              <div style={{ position: 'absolute', left: width * (0.12 + 0.42 * progress), top: height * 0.42, width: Math.max(36, width * 0.12), height: height * 0.42 }}>
                <div style={{ width: '46%', height: '22%', margin: '0 auto', borderRadius: '50%', background: '#F5DCC4' }} />
                <div style={{ width: '70%', height: '48%', margin: '4px auto 0', borderRadius: 12, background: '#3B6E9C' }} />
              </div>
            )}
            {(board?.characters || board?.action) && (
              <div style={{ position: 'absolute', left: width * 0.08, top: height * 0.62, width: width * 0.4, color: '#1E1E1E', fontWeight: 800, fontSize: Math.max(12, width * 0.03) }}>{board?.characters || board?.action}</div>
            )}
            {(board?.left || board?.right) && progress > 0.25 && (
              <>
                <div style={{ position: 'absolute', left: width * 0.08, top: height * 0.74, width: width * 0.36, color: '#1E1E1E', fontWeight: 800, fontSize: Math.max(12, width * 0.03) }}>{board?.left}</div>
                <div style={{ position: 'absolute', left: width * 0.52, top: height * 0.74, width: width * 0.36, color: '#1E1E1E', fontWeight: 800, fontSize: Math.max(12, width * 0.03) }}>{board?.right}</div>
              </>
            )}
          </>
        )}
        {kind === 'gauge' && (
          <>
            <div style={{ position: 'absolute', left: width * 0.16, top: height * 0.34, width: width * 0.68, height: width * 0.34, borderTopLeftRadius: width, borderTopRightRadius: width, background: 'linear-gradient(90deg, #3B6E9C 0 33%, #E5B83B 33% 66%, #D97A36 66% 100%)', transform: `scaleY(${0.2 + 0.8 * progress})`, transformOrigin: 'bottom center' }} />
            <div style={{ position: 'absolute', left: width * 0.38, top: height * 0.3, width: width * 0.24, textAlign: 'center', color: '#E5B83B', fontWeight: 800, fontSize: Math.max(12, width * 0.032) }}>{board?.label}</div>
            <div style={{ position: 'absolute', left: width * 0.48, top: height * 0.5, width: 4, height: height * 0.18, background: '#1E1E1E', transformOrigin: 'bottom center', transform: `rotate(${-90 + 90 * progress}deg)` }} />
            <div style={{ position: 'absolute', left: width * 0.12, top: height * 0.78, color: '#3B6E9C', fontSize: Math.max(12, width * 0.035), fontWeight: 800 }}>{progress > 0.35 ? board?.left : ''}</div>
            <div style={{ position: 'absolute', left: width * 0.62, top: height * 0.78, color: '#D97A36', fontSize: Math.max(12, width * 0.035), fontWeight: 800 }}>{progress > 0.35 ? board?.right : ''}</div>
          </>
        )}
        {kind === 'bars' && (
          <>
            <div style={{ position: 'absolute', left: width * 0.22, bottom: height * 0.28, width: width * 0.2, height: height * 0.22 * progress, borderRadius: 14, background: '#D97A36' }} />
            <div style={{ position: 'absolute', left: width * 0.54, bottom: height * 0.28, width: width * 0.22, height: height * 0.38 * progress, borderRadius: 14, background: '#3B6E9C' }} />
            <div style={{ position: 'absolute', left: width * 0.22, top: height * 0.74, color: '#D97A36', fontWeight: 800, fontSize: Math.max(12, width * 0.032) }}>{progress > 0.4 ? board?.left : ''}</div>
            <div style={{ position: 'absolute', left: width * 0.54, top: height * 0.74, color: '#3B6E9C', fontWeight: 800, fontSize: Math.max(12, width * 0.032) }}>{progress > 0.4 ? board?.right : ''}</div>
          </>
        )}
        {kind === 'mark' && progress > 0.02 && (
          <div style={{ position: 'absolute', left: width * 0.5 - span / 2, top: height * (0.58 - 0.06 * progress) - span / 2, width: span, height: span, background: accent, clipPath: polygon ? `polygon(${polygon})` : undefined, borderRadius: polygon ? 0 : '46% 54% 48% 52%', boxShadow: '8px 10px 0 rgba(30,30,30,0.18)' }} />
        )}
        {kind === 'line' && progress > 0.35 && (
          <div style={{ position: 'absolute', left: width * 0.14, top: height * 0.62, width: width * 0.72, minHeight: height * 0.09, borderRadius: 28, background: '#D97A36', color: '#FFFFFF', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, letterSpacing: 0.5, textAlign: 'center', padding: '8px 12px', fontSize: Math.max(13, width * 0.032) }}>{board?.label}</div>
        )}
        {kind === 'choice' && progress > 0.2 && (
          <>
            <div style={{ position: 'absolute', left: width * 0.1, top: height * 0.46, width: width * 0.36, minHeight: height * 0.16, borderRadius: 16, background: '#FFFFFF', color: '#3B6E9C', display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', padding: 12, fontWeight: 800, fontSize: Math.max(14, width * 0.035) }}>{board?.left}</div>
            <div style={{ position: 'absolute', left: width * 0.54, top: height * 0.46, width: width * 0.36, minHeight: height * 0.16, borderRadius: 16, background: '#FFFFFF', color: '#D97A36', display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', padding: 12, fontWeight: 800, fontSize: Math.max(14, width * 0.035) }}>{board?.right}</div>
          </>
        )}
        {kind === 'card' && progress > 0.02 && (
          <div style={{ position: 'absolute', left: width * 0.08, top: height * (-0.2 + 0.32 * progress), width: width * 0.84, minHeight: height * 0.16, borderRadius: 22, background: '#FFFFFF', boxShadow: '0 10px 0 rgba(30,30,30,0.08)', display: 'flex', alignItems: 'center', gap: 12, padding: '12px 16px', color: '#1E1E1E', fontFamily: 'Georgia, serif', fontWeight: 700, fontSize: Math.max(16, width * 0.038), lineHeight: 1.3 }}>
            <span style={{ width: Math.max(28, width * 0.07), height: Math.max(28, width * 0.07), borderRadius: '50%', background: (board?.index || 0) % 2 === 0 ? '#E5B83B' : '#3B6E9C', color: '#FFFFFF', display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 'none' }}>{(board?.index || 0) + 1}</span>
            <span>{phrase}</span>
          </div>
        )}
        {kind === 'cover' && progress > 0.02 && (
          <div style={{ position: 'absolute', left: width * 0.5 - (Math.min(width, height) * 0.42 * (0.25 + 0.75 * progress)) / 2, top: height * 0.32, width: Math.min(width, height) * 0.42 * (0.25 + 0.75 * progress), height: Math.min(width, height) * 0.42 * (0.25 + 0.75 * progress), borderRadius: 24, background: accent, color: '#FFFFFF', display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', padding: 16, fontFamily: 'Georgia, serif', fontWeight: 700, fontSize: Math.max(16, width * 0.04) }}>{board?.label}</div>
        )}
        {kind === 'pill' && progress > 0.02 && (
          <div style={{ position: 'absolute', left: width * 0.5 - (width * 0.7 * (0.3 + 0.7 * progress)) / 2, top: height * 0.62, width: width * 0.7 * (0.3 + 0.7 * progress), height: height * 0.09, borderRadius: 28, background: '#E5B83B', color: '#1E1E1E', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, letterSpacing: 1, fontSize: Math.max(13, width * 0.032) }}>{board?.label}</div>
        )}
      </div>
    );
  }
  if (effect === 'paper_craft') {
    return (
      <div style={box}>
        <div style={{ position: 'absolute', left: width * 0.24, top: height * 0.3, width: width * 0.48, height: height * 0.42, borderRadius: '46% 54% 48% 52%', background: 'rgba(40,30,20,0.28)' }} />
        <div style={{ position: 'absolute', left: width * 0.22, top: height * 0.28, width: width * 0.48, height: height * 0.42, borderRadius: '46% 54% 48% 52%', background: '#e8d6b8' }} />
        <div style={{ position: 'absolute', left: width * 0.34, top: height * 0.32, width: 0, height: 0, borderLeft: `${width * 0.12}px solid transparent`, borderRight: `${width * 0.12}px solid transparent`, borderBottom: `${height * 0.14}px solid #c45c4a` }} />
        <div style={{ position: 'absolute', left: width * 0.4, top: height * 0.48, width: width * 0.12, height: height * 0.16, background: '#46828c' }} />
      </div>
    );
  }
  return (
    <div style={{ ...box, background: 'radial-gradient(circle at 50% 40%, rgba(8,10,30,0.15), rgba(6,8,28,0.55))' }}>
      {BITS.map((seed, index) => (
        <div key={index} style={{ position: 'absolute', left: (seed * width * 1.3) % width, top: (seed * height * 1.7) % height, width: index % 4 === 0 ? 3 : 2, height: index % 4 === 0 ? 3 : 2, borderRadius: '50%', background: '#fff', opacity: (Math.floor(time * 2) + index) % 5 === 0 ? 0.35 : 1 }} />
      ))}
    </div>
  );
};
