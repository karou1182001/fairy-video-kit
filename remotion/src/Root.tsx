import {AbsoluteFill, Composition} from 'remotion';
import {brand, colors} from './brand';
import {INTRO_SECONDS, OUTRO_SECONDS, Reel} from './Reel';
import {AnimatedCaptions} from './templates/AnimatedCaptions';
import {Intro} from './templates/Intro';
import {LowerThird} from './templates/LowerThird';
import {Outro} from './templates/Outro';
import {DEMO_FRAMES, ReferenciasDemo} from './templates/ReferenciasDemo';
import type {CaptionChunk, ReelProps} from './types';

const FPS = 30;
const SIZE = {width: 1080, height: 1920, fps: FPS};

// Captions de ejemplo (Spanglish) para previsualizar en el Studio.
const demoCaptions: CaptionChunk[] = [
  {start: 0, end: 1.2, text: 'Hola mis hadas', words: [
    {start: 0, end: 0.4, text: 'Hola'}, {start: 0.4, end: 0.7, text: 'mis'}, {start: 0.7, end: 1.2, text: 'hadas'}]},
  {start: 1.2, end: 2.6, text: 'hoy les cuento about', words: [
    {start: 1.2, end: 1.5, text: 'hoy'}, {start: 1.5, end: 1.7, text: 'les'}, {start: 1.7, end: 2.1, text: 'cuento'},
    {start: 2.1, end: 2.6, text: 'about'}]},
  {start: 2.6, end: 4, text: 'my first tech job', words: [
    {start: 2.6, end: 2.9, text: 'my'}, {start: 2.9, end: 3.2, text: 'first'}, {start: 3.2, end: 3.5, text: 'tech'},
    {start: 3.5, end: 4, text: 'job'}]},
];

const DemoBg: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill style={{background: `linear-gradient(${colors.background}, ${colors.primary}66)`}}>{children}</AbsoluteFill>
);

const defaultReel: ReelProps = {
  videoSrc: '',
  durationInSeconds: 4,
  captions: demoCaptions,
  showIntro: true,
  showOutro: true,
  showLowerThird: true,
  lowerThirdTitle: brand.name,
  lowerThirdSubtitle: brand.handle,
};

export const Root: React.FC = () => (
  <>
    {/* El reel completo: lo usa pipeline/edit_reel con --props */}
    <Composition
      id="Reel"
      component={Reel}
      {...SIZE}
      durationInFrames={1}
      defaultProps={defaultReel}
      calculateMetadata={({props}) => ({
        durationInFrames: Math.round(
          ((props.showIntro ? INTRO_SECONDS : 0) + props.durationInSeconds + (props.showOutro ? OUTRO_SECONDS : 0)) * FPS,
        ),
      })}
    />

    {/* Plantillas sueltas para ver y ajustar cada pieza */}
    <Composition id="Intro" component={Intro} {...SIZE} durationInFrames={Math.round(INTRO_SECONDS * FPS)} />
    <Composition
      id="Captions"
      component={() => (
        <DemoBg>
          <AnimatedCaptions captions={demoCaptions} />
        </DemoBg>
      )}
      {...SIZE}
      durationInFrames={4 * FPS}
    />
    <Composition
      id="LowerThird"
      component={() => (
        <DemoBg>
          <LowerThird />
        </DemoBg>
      )}
      {...SIZE}
      durationInFrames={4 * FPS}
    />
    <Composition id="Outro" component={Outro} {...SIZE} durationInFrames={Math.round(OUTRO_SECONDS * FPS)} />
    <Composition id="ReferenciasDemo" component={ReferenciasDemo} {...SIZE} durationInFrames={DEMO_FRAMES + Math.round(OUTRO_SECONDS * FPS)} />
  </>
);
