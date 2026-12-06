import {AbsoluteFill, Img, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {brand, colors, fonts, logoSrc} from '../brand';

// Intro corto: logo + nombre con un "pop" y destellos.
export const Intro: React.FC<{title?: string}> = ({title = brand.name}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const pop = spring({frame, fps, config: {damping: 12}});
  const textIn = spring({frame: frame - 8, fps, config: {damping: 200}});
  const fadeOut = interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 45%, ${colors.primary}55, ${colors.background} 65%)`,
        justifyContent: 'center',
        alignItems: 'center',
        opacity: fadeOut,
      }}
    >
      <Sparkles frame={frame} />
      <Img src={logoSrc()} style={{width: 320, height: 320, transform: `scale(${pop})`}} />
      <div
        style={{
          marginTop: 48,
          fontFamily: fonts.display,
          fontSize: 84,
          fontWeight: 800,
          color: colors.text,
          textAlign: 'center',
          opacity: textIn,
          transform: `translateY(${(1 - textIn) * 40}px)`,
        }}
      >
        {title}
      </div>
    </AbsoluteFill>
  );
};

const Sparkles: React.FC<{frame: number}> = ({frame}) => {
  const dots = [
    [220, 520, 0], [860, 600, 6], [300, 1350, 3], [800, 1280, 9], [540, 380, 12],
  ];
  return (
    <>
      {dots.map(([x, y, delay], i) => {
        const t = Math.max(0, frame - delay);
        const s = Math.abs(Math.sin(t / 6));
        return (
          <div
            key={i}
            style={{
              position: 'absolute', left: x, top: y, width: 18, height: 18,
              borderRadius: 9, background: i % 2 ? colors.secondary : colors.accent,
              transform: `scale(${s * 1.6})`, boxShadow: `0 0 24px ${colors.accent}`,
            }}
          />
        );
      })}
    </>
  );
};
