---
name: editar-reel
description: Editar un Reel de Instagram para That Fairy of Tech a partir de sus clips en Google Drive (Editor/Videos originales), o analizar un video de Editor/Referencias. Úsala cuando pidan editar, armar, cortar, subtitular o renderizar un Reel o video vertical.
---

# Editar un Reel

## Flujo de trabajo (resumen)

### Dónde viven los archivos
- Los videos NUNCA van al repo.
- Mis archivos viven en Google Drive, en la carpeta "Editor":
  - `Editor/Videos originales` → clips para editar
  - `Editor/Referencias` → videos e imágenes de referencia de estilo
  - `Editor/Videos terminados` → Reels finales
- Solo se usa la carpeta Editor. No tocar nada más de mi Drive.

### Cómo se edita
1. La edición se hace en un chat de Claude con Google Drive conectado.
2. Clonar este repo y correr `setup.sh`.
3. Leer `CLAUDE.md`, `brand/estilo.md` y `brand/referencias/`.
4. Descargar los clips nuevos de `Editor/Videos originales`.
5. Revisar su calidad con ffprobe y avisar si llegaron comprimidos.
6. Editar con el pipeline y los templates de `remotion/`.
7. Entregar el MP4 (y subirlo a `Editor/Videos terminados` si es posible).

### Referencias
- Cuando analicemos un video de `Editor/Referencias`, guardar en `brand/referencias/` los screenshots clave y una nota con lo aprendido (ritmo, captions, transiciones, colores). Actualizar `brand/estilo.md`.
- Lo que aprendamos editando también se guarda en el repo, para que no se pierda entre sesiones.

---

Antes de empezar, relee las reglas de voz de `CLAUDE.md` (las captions son Spanglish tal cual ella habla, sin reescribir nada), la guía `brand/estilo.md` y las notas de `brand/referencias/`.

## 1. Preparar el entorno

```bash
./setup.sh
```

Es idempotente: en una sesión nueva instala todo; si ya está instalado, solo lo verifica. Si un paso falla por red (403 del proxy), dile qué host se bloqueó; no inventes resultados.

## 2. Bajar los clips de Drive

Con el conector de Google Drive, busca la carpeta `Editor/Videos originales` y lista los clips nuevos (los que no se han editado: compara con `Editor/Videos terminados` y, si dudas, pregúntale cuáles). Descárgalos a `input/` **con su nombre original**.

- Solo lee y escribe dentro de la carpeta `Editor`. No busques, abras ni muevas nada fuera de ella.
- Si un clip no se puede descargar (por tamaño o porque el conector no lo permite), díselo y pídele que lo suba al chat. No sigas con una versión de menor calidad sin avisarle.

## 3. Revisar los clips con ffprobe

Revisa cada clip de `input/`:

```bash
for f in input/*; do
  echo "== $f"
  ffprobe -v error -show_entries format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,bit_rate,sample_rate,channels:stream_side_data=rotation -of compact "$f"
done
```

Avísale (antes de seguir) si encuentras:

- **Llegó comprimido**: video de un teléfono suele venir en 1080p o 4K a ~10-50 Mbps. Si ves **menos de ~5 Mbps en 1080p**, resolución menor a 1080 en el lado corto, o audio por debajo de ~96 kb/s, probablemente pasó por WhatsApp, por una vista previa de Drive o por otra app que lo recomprimió. Pídele el archivo original.
- **Sin audio**, o audio mono/muy bajo: mide el volumen con `ffmpeg -i CLIP -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"`. Un `mean_volume` por debajo de -30 dB suele ser demasiado bajo.
- **Horizontal** (ancho > alto, o rotación ±90): se recortará al centro. Pregúntale si prefiere `--fit blur` (clip completo sobre fondo desenfocado).
- **Resolución baja** (< 720 px de ancho en vertical) o **fps raros** (< 24).
- **Clips muy cortos** (< 1 s), seguramente accidentales.
- El **orden**: los clips se unen en orden alfabético. Confirma que el orden de nombres es el de la historia; si no, renómbralos (`01_...`, `02_...`).

## 4. Editar con el pipeline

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

## 4b. Elegir un look

Además del pipeline básico (captions de voz), hay 3 looks guardados (ver la tabla "Looks guardados" en `brand/estilo.md`):
- **Kinético**: `pipeline/estilos/look_kinetico.py`.
- **Tutorial de cine**: `pipeline/estilos/look_tutorial.py` con pantallas de `pipeline/estilos/pantallas/` o su grabación de pantalla.
- **Tarjetas**: composición Remotion `ReferenciasDemo` (assets en `remotion/public/demo/`, que no va al repo).

Pregúntale qué look quiere si no lo dice. Los textos y tiempos dentro de cada script son de un ejemplo: cámbialos por los de su video y usa sus palabras reales (Whisper). Primero corta el clip a 30 fps con FFmpeg y luego pásale el look.

## 5. Revisar antes de entregar

1. **Captions**: lee `output/NOMBRE.srt` completo. Compara con lo que ella dice: solo corrige palabras mal oídas por Whisper, nunca su forma de hablar. Si corriges algo, vuelve a renderizar.
2. **Video final**: verifica con ffprobe que sea 1080x1920, H.264 + AAC, y que la duración tenga sentido.
3. **Visual**: saca 3 fotogramas (inicio, mitad, outro) y míralos:
   ```bash
   ffmpeg -loglevel error -i output/NOMBRE.mp4 -vf "select='eq(n\,15)+eq(n\,300)',scale=360:-1" -vsync 0 /tmp/frame_%02d.png
   ```
   Que las captions no queden tapadas por la interfaz de Instagram y que no haya cortes raros.

## 6. Entregar

- Entrega `output/NOMBRE.mp4` (compártelo con la herramienta para enviar archivos) junto con el `.srt` y la transcripción `.txt`.
- Si el conector de Drive lo permite, súbelo a `Editor/Videos terminados`. Si no se puede (tamaño, permisos), díselo: no lo subas a ningún otro lugar.
- Resume: duración original → final, silencios quitados, idioma detectado y cualquier palabra de las captions que te haya generado duda.
- Si te lo pide, propone una descripción para el post en su tono: cálido, storytelling, Spanglish natural.
- **Nunca** hagas commit de videos, audios ni nada de `input/` u `output/`.

## 7. Guardar lo aprendido

Lo que se aprende editando se guarda en el repo para que no se pierda entre sesiones:

- Una preferencia nueva de estilo ("me gustan los cortes más rápidos", "captions más grandes") → propón el cambio a `brand/estilo.md` y, si aplica, a los valores por defecto del pipeline o de `remotion/`.
- Haz commit + push de esos cambios (nunca de videos ni de nada en `input/` u `output/`).

## Analizar un video de referencia

Cuando pida analizar algo de `Editor/Referencias`:

1. Descárgalo con el conector de Drive a una carpeta temporal fuera del repo (el video **no** va al repo).
2. Saca los fotogramas clave con FFmpeg (detección de cambios de escena), por ejemplo:
   ```bash
   ffmpeg -i REF.mp4 -vf "select='gt(scene,0.3)',scale=540:-1" -vsync vfr /tmp/ref/escena_%03d.jpg
   ```
   Elige los más representativos y guárdalos en `brand/referencias/NOMBRE/`.
3. Mide el ritmo: número de cortes, duración promedio de cada plano y duración total (`ffprobe` y la detección de escenas).
4. Escribe `brand/referencias/NOMBRE/notas.md` con lo aprendido: ritmo, captions (tamaño, posición, estilo, animación), transiciones, colores, gancho y estructura. Agrega una fila a `brand/referencias/README.md`.
5. Propón los cambios a `brand/estilo.md` y aplícalos cuando ella diga que sí. Commit + push.
