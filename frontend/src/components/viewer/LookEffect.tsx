import React, { useEffect, useRef, useState } from 'react';

interface LookEffectProps {
  effect: string;
  width: number;
  height: number;
  time: number;
  start?: number;
  media?: string;
  move?: string;
  clip?: string;
  overlayTop?: number;
  overlayHeight?: number;
  overlayWidth?: number;
}

export const LookEffect: React.FC<LookEffectProps> = ({ effect, width, height, time, start = 0, media = '', move = '', clip = '', overlayTop = 0.04, overlayHeight = 0.22, overlayWidth = 0.88 }) => {
  const [moveFailed, setMoveFailed] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const source = (!moveFailed && move) || media || clip;
  const elapsed = Math.max(0, time - start);
  const raw = Math.min(1, elapsed / 0.45);
  const opacity = media || move ? 1 - (1 - raw) * (1 - raw) : 1;
  const video = /\.(mp4|webm|mov)(\?|$)/i.test(source);
  const frame = effect === 'paper_purple' || Boolean(media || move);
  const box: React.CSSProperties = {
    position: 'absolute',
    inset: frame ? undefined : 0,
    width: frame ? width * overlayWidth : width,
    height: frame ? height * overlayHeight : height,
    left: frame ? width * ((1 - overlayWidth) / 2) : 0,
    top: frame ? height * overlayTop : 0,
    pointerEvents: 'none',
    zIndex: 16,
    overflow: 'hidden',
    opacity,
    objectFit: 'contain',
  };

  useEffect(() => {
    const node = videoRef.current;
    if (!node || !video) return;
    if (Math.abs(node.currentTime - elapsed) > 0.35) node.currentTime = elapsed;
    if (node.paused) void node.play().catch(() => undefined);
  }, [elapsed, video, source]);

  if (!source) return null;
  if (video) {
    return (
      <video
        ref={videoRef}
        key={source}
        src={source}
        muted
        playsInline
        loop
        onError={() => setMoveFailed(true)}
        style={box}
      />
    );
  }
  return <img src={source} alt="" style={box} />;
};
