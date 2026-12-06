import {AbsoluteFill, OffthreadVideo, Sequence, staticFile, useVideoConfig} from 'remotion';
import {AnimatedCaptions} from './templates/AnimatedCaptions';
import {Intro} from './templates/Intro';
import {LowerThird} from './templates/LowerThird';
import {Outro} from './templates/Outro';
import type {ReelProps} from './types';

export const INTRO_SECONDS = 1.5;
export const OUTRO_SECONDS = 3;
export const LOWER_THIRD_SECONDS = 4;

// Reel completo: [intro] + video con captions y lower third + [outro con CTA].
export const Reel: React.FC<ReelProps> = (p) => {
  const {fps} = useVideoConfig();
  const intro = p.showIntro ? Math.round(INTRO_SECONDS * fps) : 0;
  const main = Math.max(1, Math.round(p.durationInSeconds * fps));
  const outro = Math.round(OUTRO_SECONDS * fps);

  return (
    <AbsoluteFill style={{background: 'black'}}>
      {p.showIntro && (
        <Sequence durationInFrames={intro} name="Intro">
          <Intro />
        </Sequence>
      )}
      <Sequence from={intro} durationInFrames={main} name="Video">
        {p.videoSrc ? <OffthreadVideo src={staticFile(p.videoSrc)} /> : null}
        <AnimatedCaptions captions={p.captions} />
        {p.showLowerThird && (
          <Sequence durationInFrames={Math.min(main, Math.round(LOWER_THIRD_SECONDS * fps))} name="LowerThird">
            <LowerThird title={p.lowerThirdTitle} subtitle={p.lowerThirdSubtitle} />
          </Sequence>
        )}
      </Sequence>
      {p.showOutro && (
        <Sequence from={intro + main} durationInFrames={outro} name="Outro">
          <Outro />
        </Sequence>
      )}
    </AbsoluteFill>
  );
};
