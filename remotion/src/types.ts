export type Word = {start: number; end: number; text: string};
// Un "chunk" es lo que aparece en pantalla a la vez (pocas palabras).
export type CaptionChunk = {start: number; end: number; text: string; words: Word[]};

export type ReelProps = {
  videoSrc: string; // ruta dentro de remotion/public/
  durationInSeconds: number; // duración del video principal (ya sin silencios)
  captions: CaptionChunk[];
  showIntro: boolean;
  showOutro: boolean;
  showLowerThird: boolean;
  lowerThirdTitle: string;
  lowerThirdSubtitle: string;
};
