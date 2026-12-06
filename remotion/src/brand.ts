import {continueRender, delayRender, staticFile} from 'remotion';
import brandJson from '../../brand/brand.json';

export const brand = brandJson;
export const colors = brandJson.colors;
export const logoSrc = () => staticFile(`brand/${brandJson.logo}`);

const fontFamily = (key: 'display' | 'body') => {
  const file = brandJson.fonts[`${key}File` as 'displayFile' | 'bodyFile'];
  return file ? `Fairy${key}, ${brandJson.fonts[key]}` : brandJson.fonts[key];
};
export const fonts = {display: fontFamily('display'), body: fontFamily('body')};

// Carga las fuentes de brand/fonts/ si están configuradas en brand.json.
let loaded = false;
export const loadBrandFonts = () => {
  if (loaded || typeof document === 'undefined') return;
  loaded = true;
  (['display', 'body'] as const).forEach((key) => {
    const file = brandJson.fonts[`${key}File` as 'displayFile' | 'bodyFile'];
    if (!file) return;
    const handle = delayRender(`Cargando fuente ${file}`);
    const face = new FontFace(`Fairy${key}`, `url(${staticFile(`brand/fonts/${file}`)})`);
    face
      .load()
      .then((f) => document.fonts.add(f))
      .catch((err) => console.error('No se pudo cargar la fuente', file, err))
      .finally(() => continueRender(handle));
  });
};
loadBrandFonts();
