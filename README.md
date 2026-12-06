# fairy-video-kit ✨

Kit de edición de Reels de **That Fairy of Tech** ([@thatfairyoftech](https://instagram.com/thatfairyoftech)). Corre en la nube con Claude Code; los videos nunca entran al repo: viven en Google Drive, en la carpeta `Editor` (originales, referencias y terminados). El flujo completo está en `CLAUDE.md`.

## Empezar

```bash
./setup.sh                 # instala todo (una vez por sesión)
# pon tus clips en input/
pipeline/edit_reel --name mi-reel --lower-third "Mi primer trabajo en tech"
# → output/mi-reel.mp4 + output/mi-reel.srt + output/mi-reel.txt
```

## Qué hace `pipeline/edit_reel`

1. Pasa cada clip de `input/` a vertical 1080x1920 @ 30 fps (en orden alfabético).
2. Los une y **quita los silencios largos** (> 0.7 s, dejando un respiro natural).
3. **Transcribe con faster-whisper** (modelo `small`, detección automática para Spanglish, sin traducir).
4. Genera captions `.srt` de pocas palabras y la transcripción completa.
5. Renderiza con **Remotion**: captions animados con la palabra actual resaltada, lower third y outro con el CTA "Sígueme en @thatfairyoftech". El intro con logo es opcional (`--intro`).

## Estructura

```
setup.sh              instalador (FFmpeg, Node 22, Remotion, HyperFrames, yt-dlp, faster-whisper)
pipeline/edit_reel    el pipeline completo (funciones en pipeline/reelkit.py)
remotion/             plantillas: Intro, Captions, LowerThird, Outro, Reel
brand/                logo, colores, fuentes, estilo.md y referencias/ (placeholders por ahora)
input/  output/       tus clips y resultados (ignorados por git)
CLAUDE.md             reglas de voz y estilo
.claude/skills/editar-reel/   el proceso paso a paso para Claude
```

## Personalizar la marca

Edita `brand/brand.json` (colores y fuentes) y reemplaza `brand/logo.svg`. Para ver las plantillas en vivo: `cd remotion && npm run studio`.
