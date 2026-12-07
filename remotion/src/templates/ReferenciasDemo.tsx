import React from 'react';
import {
  AbsoluteFill, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import {colors} from '../brand';
import {Outro} from './Outro';

// Demo "le pasé 3 referencias a Claude": estilo de tarjetas + slots (referencia 3),
// pantallas (referencia 2) y letras gruesas (referencia 1), en vinotinto, rosegold y negro.
// Archivos en public/demo/ (no van al repo).

const SANS = '"Inter Display", Inter, sans-serif';
const SERIF = '"Liberation Serif", Georgia, serif';
const ROSE = colors.captionHighlight; // rosegold
const VINO = colors.primary;
const NEGRO = colors.background;
const CREAM = colors.cream;
const d = (f: string) => staticFile(`demo/${f}`);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const DEMO_FRAMES = 510;

// ---------- caption mixta: palabras en sans + una palabra clave en serif itálica ----------
type W = {f: number; w: string; it?: boolean};
const MixedCaption: React.FC<{words: W[]; end: number; y?: number}> = ({words, end, y = 1400}) => {
  const frame = useCurrentFrame();
  if (frame < words[0].f || frame >= end) return null;
  return (
    <div style={{position: 'absolute', top: y, left: 60, right: 170, textAlign: 'center', lineHeight: 1.15}}>
      {words.map((w, i) => {
        const p = interpolate(frame - w.f, [0, 5], [0, 1], clamp);
        if (frame < w.f) return null;
        return (
          <span key={i} style={{
            display: 'inline-block', marginRight: 14, opacity: p, transform: `translateY(${(1 - p) * 14}px)`,
            fontFamily: w.it ? SERIF : SANS, fontStyle: w.it ? 'italic' : 'normal',
            fontWeight: w.it ? 400 : 700, fontSize: w.it ? 74 : 52, color: w.it ? ROSE : 'white',
            textShadow: '0 2px 18px rgba(0,0,0,.6)', letterSpacing: w.it ? -1 : -0.5,
          }}>{w.w}</span>
        );
      })}
    </div>
  );
};

const Card: React.FC<{w: number; h: number; style?: React.CSSProperties; children?: React.ReactNode}> = ({w, h, style, children}) => (
  <div style={{position: 'absolute', width: w, height: h, borderRadius: 34, overflow: 'hidden',
    boxShadow: '0 30px 70px rgba(0,0,0,.55)', border: '2px solid rgba(232,180,168,.25)', ...style}}>{children}</div>
);

// contenido de cada referencia (ilustrativo, sin usar los videos de otras creadoras)
const LetrasCard: React.FC<{s?: number}> = ({s = 1}) => (
  <AbsoluteFill style={{background: `radial-gradient(circle at 30% 20%, ${VINO}, ${NEGRO} 80%)`, justifyContent: 'center', padding: 30 * s}}>
    <div style={{fontFamily: SANS, fontWeight: 900, fontSize: 112 * s, lineHeight: 0.82, letterSpacing: -6 * s, color: ROSE}}>
      new<br /><span style={{color: 'white'}}>hair</span><br />new<br />era
    </div>
  </AbsoluteFill>
);
const PantallaCard: React.FC = () => (
  <AbsoluteFill style={{background: '#000'}}>
    <Img src={d('land_04.png')} style={{width: '170%', marginLeft: '-35%', marginTop: 30}} />
    <Img src={d('chat_20.png')} style={{position: 'absolute', width: '150%', left: '-25%', bottom: -60, opacity: 0.95}} />
  </AbsoluteFill>
);
const ColorCard: React.FC<{s?: number}> = ({s = 1}) => (
  <AbsoluteFill style={{background: CREAM, justifyContent: 'center', alignItems: 'center', gap: 22 * s}}>
    {[VINO, ROSE, '#000'].map((c, i) => (
      <div key={i} style={{width: 150 * s, height: 150 * s, borderRadius: '50%', background: c, border: `${4 * s}px solid white`,
        boxShadow: '0 8px 20px rgba(0,0,0,.25)'}} />
    ))}
  </AbsoluteFill>
);

// ---------- escena 1: gancho (texto grande serif + sans, como la ref 3) ----------
const Hook: React.FC = () => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig();
  const a = spring({frame, fps, config: {damping: 14}});
  const b = spring({frame: frame - 8, fps, config: {damping: 14}});
  const c = spring({frame: frame - 16, fps, config: {damping: 14}});
  return (
    <AbsoluteFill>
      <OffthreadVideo src={d('salon.mp4')} startFrom={300} muted style={{transform: `scale(${1.08 - frame * 0.0012})`}} />
      <AbsoluteFill style={{background: 'linear-gradient(rgba(0,0,0,.55), transparent 45%)'}} />
      <div style={{position: 'absolute', top: 270, width: '100%', textAlign: 'center', fontFamily: SERIF, fontStyle: 'italic',
        fontSize: 230, color: ROSE, letterSpacing: -4, transform: `scale(${a})`, textShadow: '0 6px 30px rgba(0,0,0,.5)'}}>antes</div>
      <div style={{position: 'absolute', top: 560, left: 50, fontFamily: SANS, fontWeight: 800, fontSize: 66, color: 'white',
        opacity: b, transform: `translateX(${(1 - b) * -60}px)`}}>de que claude</div>
      <div style={{position: 'absolute', top: 640, right: 190, fontFamily: SANS, fontWeight: 800, fontSize: 66, color: 'white',
        opacity: c, transform: `translateX(${(1 - c) * 60}px)`}}>me editara</div>
    </AbsoluteFill>
  );
};

// ---------- fondo: pared de reels propios, borrosa ----------
const Wall: React.FC<{blur: number}> = ({blur}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: NEGRO, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: -120, top: -200, width: 1320, display: 'flex', flexWrap: 'wrap', gap: 18,
        transform: `rotate(-6deg) translateY(${-frame * 0.8}px)`, filter: `blur(${blur}px) brightness(.55)`}}>
        {Array.from({length: 32}).map((_, i) => (
          <Img key={i} src={d(`w${i % 16}.jpg`)} style={{width: 248, height: 440, objectFit: 'cover', borderRadius: 18}} />
        ))}
      </div>
      <AbsoluteFill style={{background: `radial-gradient(circle at 50% 45%, transparent, ${NEGRO}CC 85%)`}} />
    </AbsoluteFill>
  );
};

// círculo "a mano" que se dibuja (ref 3)
const HandCircle: React.FC<{x: number; y: number; w: number; h: number; start: number}> = ({x, y, w, h, start}) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame - start, [0, 12], [0, 1], clamp);
  const len = 2000;
  return (
    <svg style={{position: 'absolute', left: x, top: y, overflow: 'visible'}} width={w} height={h}>
      <path d={`M ${w * 0.55} 4 C ${w * 1.05} 0, ${w * 1.04} ${h}, ${w * 0.5} ${h - 2} C ${-w * 0.05} ${h + 4}, ${-w * 0.04} ${h * 0.05}, ${w * 0.62} ${h * 0.12}`}
        fill="none" stroke={ROSE} strokeWidth={7} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - p)} />
    </svg>
  );
};

// ---------- escena 2: llegan las 3 referencias ----------
const Referencias: React.FC = () => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig();
  const cards = [<LetrasCard key={0} s={0.85} />, <PantallaCard key={1} />, <ColorCard key={2} s={0.7} />];
  return (
    <AbsoluteFill>
      <Wall blur={interpolate(frame, [0, 15], [0, 14], clamp)} />
      {cards.map((c, i) => {
        const s = spring({frame: frame - 6 - i * 7, fps, config: {damping: 13}});
        const x = 70 + i * 300;
        return (
          <React.Fragment key={i}>
            <Card w={270} h={480} style={{left: x, top: 520 + (1 - s) * 1100, transform: `rotate(${(i - 1) * 4 * s}deg)`}}>{c}</Card>
            <div style={{position: 'absolute', left: x, width: 270, top: 455 + (1 - s) * 1100, textAlign: 'center', color: CREAM,
              fontFamily: SANS, fontWeight: 600, fontSize: 30}}>referencia {i + 1}</div>
          </React.Fragment>
        );
      })}
      <MixedCaption end={80} y={1150} words={[
        {f: 4, w: 'le'}, {f: 8, w: 'pasé'}, {f: 12, w: '3'}, {f: 16, w: 'videos'}, {f: 20, w: 'de'}, {f: 25, w: 'referencia', it: true},
        {f: 40, w: 'a'}, {f: 44, w: 'claude'},
      ]} />
    </AbsoluteFill>
  );
};

// ---------- escena 3: el chat ----------
const Chat: React.FC = () => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig();
  const inn = spring({frame, fps, config: {damping: 15}});
  const msg = 'sorpréndeme ✦';
  const typed = msg.slice(0, Math.max(0, Math.floor((frame - 18) / 2.2)));
  return (
    <AbsoluteFill>
      <Wall blur={14} />
      <div style={{position: 'absolute', left: 70, right: 170, top: 700, transform: `scale(${0.8 + 0.2 * inn})`, opacity: inn,
        background: '#161012', borderRadius: 36, padding: 34, border: '2px solid #3a2a2d', boxShadow: '0 30px 80px rgba(0,0,0,.6)'}}>
        <div style={{display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 30}}>
          {[1, 2, 3].map((n) => {
            const p = spring({frame: frame - 3 - n * 3, fps, config: {damping: 14}});
            return (
              <div key={n} style={{transform: `scale(${p})`, background: '#2a1a1d', color: CREAM, borderRadius: 14, padding: '10px 16px',
                fontFamily: SANS, fontSize: 24, fontWeight: 600}}>▶ referencia-{n}.mov</div>
            );
          })}
        </div>
        <div style={{fontFamily: SANS, fontSize: 52, fontWeight: 600, color: 'white', minHeight: 70}}>
          {typed}<span style={{opacity: frame % 16 < 8 ? 1 : 0, color: ROSE}}>|</span>
        </div>
        <div style={{display: 'flex', justifyContent: 'flex-end'}}>
          <div style={{width: 64, height: 64, borderRadius: 18, background: ROSE, color: NEGRO, fontSize: 38, fontWeight: 900,
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: SANS}}>↑</div>
        </div>
      </div>
      <HandCircle x={75} y={800} w={440} h={115} start={50} />
      <MixedCaption end={80} y={1260} words={[{f: 6, w: 'y'}, {f: 9, w: 'le'}, {f: 12, w: 'dije:'}, {f: 40, w: 'sorpréndeme', it: true}]} />
    </AbsoluteFill>
  );
};

// ---------- escena 4: tarjeta de ella + tarjeta de contenido + 3 slots que se llenan (ref 3) ----------
const SECTIONS = [
  {from: 0, to: 55, card: <LetrasCard />, slot: <LetrasCard s={0.32} />,
    words: [{f: 2, w: 'de'}, {f: 6, w: 'una'}, {f: 10, w: 'tomó'}, {f: 15, w: 'las'}, {f: 20, w: 'letras,', it: true}]},
  {from: 55, to: 110, card: <PantallaCard />, slot: <PantallaCard />,
    words: [{f: 57, w: 'de'}, {f: 61, w: 'otra,'}, {f: 66, w: 'las'}, {f: 71, w: 'pantallas,', it: true}]},
  {from: 110, to: 170, card: <ColorCard />, slot: <ColorCard s={0.28} />,
    words: [{f: 112, w: 'y'}, {f: 115, w: 'los'}, {f: 120, w: 'colores…'}, {f: 132, w: 'los', it: true}, {f: 137, w: 'míos.', it: true}]},
];
const Collector: React.FC = () => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig();
  const inn = spring({frame, fps, config: {damping: 15}});
  const out = interpolate(frame, [160, 175], [1, 0], clamp);
  const cur = SECTIONS.find((s) => frame >= s.from && frame < s.to) ?? SECTIONS[2];
  return (
    <AbsoluteFill style={{background: `radial-gradient(circle at 50% 30%, ${VINO}, ${NEGRO} 75%)`}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${out})`, opacity: out}}>
        <Card w={420} h={746} style={{left: 70, top: 270, transform: `translateX(${(1 - inn) * -500}px)`}}>
          <OffthreadVideo src={d('salon.mp4')} startFrom={186} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
        </Card>
        <Card w={420} h={746} style={{left: 520, top: 270, transform: `translateX(${(1 - inn) * 600}px)`}}>
          {SECTIONS.map((s, i) => {
            const p = spring({frame: frame - s.from, fps, config: {damping: 16}});
            return frame >= s.from ? (
              <div key={i} style={{position: 'absolute', inset: 0, transform: `translateY(${(1 - p) * 760}px)`}}>{s.card}</div>
            ) : null;
          })}
        </Card>
        {SECTIONS.map((s, i) => {
          const p = spring({frame: frame - (s.to - 12), fps, config: {damping: 12}});
          return (
            <div key={i} style={{position: 'absolute', left: 70 + i * 300, top: 1060, width: 270, height: 170, borderRadius: 26,
              background: VINO, boxShadow: 'inset 0 4px 14px rgba(0,0,0,.45)', border: '2px solid rgba(232,180,168,.25)', overflow: 'hidden'}}>
              {frame >= s.to - 12 ? (
                <div style={{position: 'absolute', inset: 0, transform: `scale(${p})`, borderRadius: 26, overflow: 'hidden'}}>{s.slot}</div>
              ) : null}
            </div>
          );
        })}
      </div>
      {SECTIONS.map((s, i) => <MixedCaption key={i} end={s.to} y={1290} words={s.words} />)}
    </AbsoluteFill>
  );
};

// ---------- escena 5: "y esto hizo" + el resultado ----------
const Resultado: React.FC = () => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig();
  const t = spring({frame, fps, config: {damping: 12}});
  return (
    <AbsoluteFill style={{background: NEGRO}}>
      <Sequence from={22}><OffthreadVideo src={d('final.mp4')} muted /></Sequence>
      {frame < 26 ? (
        <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', background: NEGRO, opacity: interpolate(frame, [20, 26], [1, 0], clamp)}}>
          <div style={{textAlign: 'center', transform: `scale(${t})`}}>
            <span style={{fontFamily: SANS, fontWeight: 800, fontSize: 80, color: 'white'}}>y esto </span>
            <span style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 120, color: ROSE}}>hizo</span>
          </div>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};

export const ReferenciasDemo: React.FC = () => (
  <AbsoluteFill style={{background: NEGRO}}>
    <Sequence durationInFrames={66}><Hook /></Sequence>
    <Sequence from={66} durationInFrames={80}><Referencias /></Sequence>
    <Sequence from={146} durationInFrames={80}><Chat /></Sequence>
    <Sequence from={226} durationInFrames={176}><Collector /></Sequence>
    <Sequence from={402} durationInFrames={108}><Resultado /></Sequence>
    <Sequence from={DEMO_FRAMES}><Outro /></Sequence>
  </AbsoluteFill>
);
