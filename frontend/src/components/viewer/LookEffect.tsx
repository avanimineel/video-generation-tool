import React, { useEffect, useRef, useState } from 'react';

interface LookEffectProps {
  effect: string;
  width: number;
  height: number;
  time: number;
  start?: number;
  end?: number;
  media?: string;
  move?: string;
  clip?: string;
  overlayLayout?: string;
  overlayTop?: number;
  overlayHeight?: number;
  overlayWidth?: number;
  overlayRadius?: number;
  overlayBorder?: string;
  overlayFit?: string;
  focusX?: number;
  focusY?: number;
}

export const LookEffect: React.FC<LookEffectProps> = ({
  effect,
  width,
  height,
  time,
  start = 0,
  end,
  media = '',
  move = '',
  clip = '',
  overlayLayout = '',
  overlayTop = 0.04,
  overlayHeight = 0.22,
  overlayWidth = 0.88,
  overlayRadius = 0,
  overlayBorder = '',
  overlayFit = '',
  focusX = 0.5,
  focusY = 0.48,
}) => {
  const [moveFailed, setMoveFailed] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const source = (!moveFailed && move) || media || clip;
  const elapsed = Math.max(0, time - start);
  const rawIn = Math.min(1, elapsed / 0.28);
  const easeIn = 1 - (1 - rawIn) * (1 - rawIn) * (1 - rawIn);
  const remain = typeof end === 'number' && Number.isFinite(end) ? end - time : 99;
  const fadeOut = remain >= 0 && remain < 0.18 ? Math.max(0, remain / 0.18) : 1;
  const opacity = media || move ? easeIn * fadeOut : 1;
  const video = /\.(mp4|webm|mov)(\?|$)/i.test(source);
  const hasMedia = Boolean(media || move);
  const layout = (overlayLayout || (hasMedia ? 'strip' : '')).toLowerCase();
  const isFull = hasMedia && layout === 'full_cutaway';
  const isSplit = hasMedia && layout === 'split_50_50';
  const isCard = hasMedia && layout === 'floating_card';
  const frame = effect === 'paper_purple' || hasMedia;

  const boxWidth = !frame || isFull ? width : isSplit ? width : width * overlayWidth;
  const boxHeight = !frame || isFull ? height : isSplit ? height * (overlayHeight || 0.5) : height * overlayHeight;
  const boxLeft = !frame || isFull || isSplit ? 0 : width * ((1 - overlayWidth) / 2);
  const boxTop = !frame || isFull || isSplit ? 0 : height * overlayTop;
  const scaledRadius = isCard ? Math.round((overlayRadius || 18) * (width / 1080)) : 0;
  const slideY = isCard || isSplit ? (1 - easeIn) * 14 : 0;
  const popScale = isCard ? 0.94 + 0.06 * easeIn : 1;
  const fit: 'cover' | 'contain' = (overlayFit === 'cover' || isFull || isSplit || isCard) ? 'cover' : 'contain';
  const objPos = `${Math.round(focusX * 100)}% ${Math.round(focusY * 100)}%`;

  const wrapper: React.CSSProperties = {
    position: 'absolute',
    width: boxWidth,
    height: boxHeight,
    left: boxLeft,
    top: boxTop,
    pointerEvents: 'none',
    zIndex: isFull ? 16 : isSplit ? 17 : 18,
    overflow: 'hidden',
    opacity,
    borderRadius: scaledRadius,
    border: isCard && overlayBorder ? `${Math.max(1.5, Math.round(width * 0.0022))}px solid ${overlayBorder}` : undefined,
    borderBottom: isSplit ? `${Math.max(2, Math.round(height * 0.0025))}px solid ${overlayBorder || '#1F2933'}` : undefined,
    boxShadow: isCard
      ? '0 14px 36px rgba(0, 0, 0, 0.28)'
      : isSplit
      ? '0 10px 26px rgba(0, 0, 0, 0.22)'
      : undefined,
    transform: slideY || popScale !== 1 ? `translateY(${slideY.toFixed(1)}px) scale(${popScale.toFixed(4)})` : undefined,
    transformOrigin: 'center center',
    backgroundColor: isCard || isSplit || isFull ? '#F4F1EA' : undefined,
  };

  const mediaStyle: React.CSSProperties = {
    width: '100%',
    height: '100%',
    objectFit: fit,
    objectPosition: objPos,
    display: 'block',
  };

  useEffect(() => {
    const node = videoRef.current;
    if (!node || !video) return;
    if (Math.abs(node.currentTime - elapsed) > 0.35) node.currentTime = elapsed;
    if (node.paused) void node.play().catch(() => undefined);
  }, [elapsed, video, source]);

  if (!source) return null;
  return (
    <div style={wrapper}>
      {video ? (
        <video
          ref={videoRef}
          key={source}
          src={source}
          muted
          playsInline
          loop
          onError={() => setMoveFailed(true)}
          style={mediaStyle}
        />
      ) : (
        <img src={source} alt="" style={mediaStyle} />
      )}
    </div>
  );
};
