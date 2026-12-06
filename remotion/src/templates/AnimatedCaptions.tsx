import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {colors, fonts} from '../brand';
import type {CaptionChunk} from '../types';

// Captions estilo reel: pocas palabras a la vez y la palabra que se está
// diciendo resaltada. El texto se muestra EXACTAMENTE como viene del .srt/JSON.
export const AnimatedCaptions: React.FC<{captions: CaptionChunk[]; offsetSeconds?: number}> = ({
  captions,
  offsetSeconds = 0,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps + offsetSeconds;
  const chunk = captions.find((c) => t >= c.start && t < c.end);
  if (!chunk) return null;

  const chunkFrame = Math.round((t - chunk.start) * fps);
  const enter = spring({frame: chunkFrame, fps, config: {damping: 14, mass: 0.6}});
  const words = chunk.words.length ? chunk.words : [{start: chunk.start, end: chunk.end, text: chunk.text}];

  return (
    // Zona segura de Instagram: lejos de la barra inferior y de los íconos de la derecha.
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', paddingTop: 1180}}>
      <div
        style={{
          maxWidth: 860,
          textAlign: 'center',
          fontFamily: fonts.display,
          fontWeight: 900,
          fontSize: 76,
          lineHeight: 1.15,
          color: colors.text,
          WebkitTextStroke: `10px ${colors.captionStroke}`,
          paintOrder: 'stroke fill',
          transform: `scale(${0.85 + enter * 0.15})`,
          opacity: enter,
        }}
      >
        {words.map((w, i) => {
          const active = t >= w.start && t < w.end;
          return (
            <span
              key={i}
              style={{
                color: active ? colors.captionHighlight : colors.text,
                display: 'inline-block',
                transform: active ? 'scale(1.08)' : 'scale(1)',
                margin: '0 10px',
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
