import {AbsoluteFill, Img, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {brand, colors, fonts, logoSrc} from '../brand';

// Cierre con llamado a la acción.
export const Outro: React.FC<{cta?: string}> = ({cta = `Sígueme en ${brand.handle}`}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const logoIn = spring({frame, fps, config: {damping: 12}});
  const ctaIn = spring({frame: frame - 10, fps, config: {damping: 14}});
  const pulse = 1 + Math.sin(frame / 5) * 0.03;

  return (
    <AbsoluteFill
      style={{
        background: `linear-gradient(160deg, ${colors.background}, ${colors.primary}AA)`,
        justifyContent: 'center',
        alignItems: 'center',
      }}
    >
      <Img src={logoSrc()} style={{width: 260, height: 260, transform: `scale(${logoIn})`}} />
      <div
        style={{
          marginTop: 60,
          maxWidth: 900,
          padding: '28px 56px',
          borderRadius: 72,
          background: colors.accent,
          color: colors.background,
          fontFamily: fonts.display,
          fontWeight: 900,
          fontSize: 60,
          lineHeight: 1.2,
          textAlign: 'center',
          transform: `scale(${ctaIn * pulse})`,
          boxShadow: `0 0 60px ${colors.secondary}88`,
        }}
      >
        {cta}
      </div>
    </AbsoluteFill>
  );
};
