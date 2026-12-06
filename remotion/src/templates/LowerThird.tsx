import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {brand, colors, fonts} from '../brand';

// Cintillo con nombre y tema. Entra desde la izquierda y sale al final.
export const LowerThird: React.FC<{title?: string; subtitle?: string}> = ({
  title = brand.name,
  subtitle = brand.handle,
}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const enter = spring({frame, fps, config: {damping: 16}});
  const exit = interpolate(frame, [durationInFrames - 10, durationInFrames], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const x = (1 - enter) * -700 + exit * -700;

  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', paddingTop: 260, paddingLeft: 60}}>
      <div style={{transform: `translateX(${x}px)`, display: 'flex', alignItems: 'stretch'}}>
        <div style={{width: 14, borderRadius: 7, background: colors.accent, marginRight: 22}} />
        <div
          style={{
            background: `${colors.background}E6`,
            borderRadius: 24,
            padding: '22px 34px',
            border: `3px solid ${colors.primary}`,
          }}
        >
          <div style={{fontFamily: fonts.display, fontWeight: 800, fontSize: 54, color: colors.text}}>{title}</div>
          <div style={{fontFamily: fonts.body, fontWeight: 600, fontSize: 38, color: colors.secondary}}>{subtitle}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
