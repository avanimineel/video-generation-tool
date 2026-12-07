import React from 'react';

interface LookEffectProps {
  effect: string;
  width: number;
  height: number;
  time: number;
  start?: number;
  media?: string;
  clip?: string;
}

export const LookEffect: React.FC<LookEffectProps> = ({ effect, width, height, time, start = 0, media = '', clip = '' }) => {
  const source = media || clip;
  if (!source) return null;
  const elapsed = Math.max(0, time - start);
  const raw = Math.min(1, elapsed / 0.45);
  const opacity = media ? 1 - (1 - raw) * (1 - raw) : 1;
  const video = /\.(mp4|webm|mov)(\?|$)/i.test(source);
  const box: React.CSSProperties = {
    position: 'absolute',
    inset: 0,
    width,
    height,
    pointerEvents: 'none',
    zIndex: 16,
    overflow: 'hidden',
    opacity,
  };
  if (video) {
    return <video src={source} muted playsInline style={box} />;
  }
  const frame = effect === 'paper_purple' || Boolean(media);
  return (
    <img
      src={source}
      alt=""
      style={frame ? { ...box, width: width * 0.72, height: height * 0.42, left: width * 0.14, top: height * 0.28 } : box}
    />
  );
};
