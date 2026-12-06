---
name: editar-reel
description: Editar un Reel de Instagram para That Fairy of Tech a partir de los clips en input/. Úsala cuando pidan editar, armar, cortar, subtitular o renderizar un Reel o video vertical.
---

# Editar un Reel

Antes de empezar, relee las reglas de voz de `CLAUDE.md` (las captions son Spanglish tal cual ella habla, sin reescribir nada) y la guía `brand/estilo.md`.

## 1. Preparar el entorno

```bash
./setup.sh
```

Es idempotente: en una sesión nueva instala todo; si ya está instalado, solo lo verifica. Si un paso falla por red (403 del proxy), dile qué host se bloqueó; no inventes resultados.

## 2. Revisar los clips con ffprobe

Lista lo que hay en `input/` y revisa cada clip:

```bash
for f in input/*; do
  echo "== $f"
  ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels:stream_side_data=rotation -of compact "$f"
done
```

Avísale (antes de seguir) si encuentras:

- **Sin audio**, o audio mono/muy bajo: mide el volumen con `ffmpeg -i CLIP -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"`. Un `mean_volume` por debajo de -30 dB suele ser demasiado bajo.
- **Horizontal** (ancho > alto, o rotación ±90): se recortará al centro. Pregúntale si prefiere `--fit blur` (clip completo sobre fondo desenfocado).
- **Resolución baja** (< 720 px de ancho en vertical) o **fps raros** (< 24).
- **Clips muy cortos** (< 1 s), seguramente accidentales.
- El **orden**: los clips se unen en orden alfabético. Confirma que el orden de nombres es el de la historia; si no, renómbralos (`01_...`, `02_...`).

## 3. Correr el pipeline

```bash
pipeline/edit_reel --name NOMBRE --lower-third "TEMA DEL REEL"
```

Opciones útiles (`pipeline/edit_reel --help` para todas):

| Opción | Para qué |
|---|---|
| `--lang auto` | Por defecto. Mejor para Spanglish. Usa `es`/`en` solo si la detección se equivoca. |
| `--min-silence 0.7` | Silencios más largos se cortan. Súbelo (1.0) si el ritmo queda muy apurado para el storytelling. |
| `--no-cut` | No quitar silencios. |
| `--intro` | Agrega el intro con logo (por defecto no: el gancho va primero). |
| `--no-outro` | Sin el CTA final. |
| `--fit blur` | Para clips horizontales. |
| `--engine ffmpeg` | Captions simples con FFmpeg (si Remotion falla, el pipeline cae aquí solo). |

## 4. Revisar antes de entregar

1. **Captions**: lee `output/NOMBRE.srt` completo. Compara con lo que ella dice: solo corrige palabras mal oídas por Whisper, nunca su forma de hablar. Si corriges algo, vuelve a renderizar.
2. **Video final**: verifica con ffprobe que sea 1080x1920, H.264 + AAC, y que la duración tenga sentido.
3. **Visual**: saca 3 fotogramas (inicio, mitad, outro) y míralos:
   ```bash
   ffmpeg -loglevel error -i output/NOMBRE.mp4 -vf "select='eq(n\,15)+eq(n\,300)',scale=360:-1" -vsync 0 /tmp/frame_%02d.png
   ```
   Que las captions no queden tapadas por la interfaz de Instagram y que no haya cortes raros.

## 5. Entregar

- Entrega `output/NOMBRE.mp4` (compártelo con la herramienta para enviar archivos) junto con el `.srt` y la transcripción `.txt`.
- Resume: duración original → final, silencios quitados, idioma detectado y cualquier palabra de las captions que te haya generado duda.
- Si te lo pide, propone una descripción para el post en su tono: cálido, storytelling, Spanglish natural.
- **Nunca** hagas commit de videos, audios ni nada de `input/` u `output/`.
