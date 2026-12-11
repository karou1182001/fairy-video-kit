#!/usr/bin/env bash
# setup.sh — prepara el kit de Reels de That Fairy of Tech en una sesión nueva.
# Instala: FFmpeg, Node 22, Remotion (dependencias del proyecto), HyperFrames,
# yt-dlp y faster-whisper con el modelo "small" ya descargado.
# Se puede correr las veces que quieras: lo que ya está instalado se salta.
set -euo pipefail

cd "$(dirname "$0")"
KIT="$(pwd)"
HYPERFRAMES_VERSION="0.10.15"
WHISPER_MODEL="small"

say()  { printf '\n\033[95m✨ %s\033[0m\n' "$*"; }
ok()   { printf '   \033[92m✔\033[0m %s\n' "$*"; }
SUDO=""; [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null && SUDO="sudo"
APT_UPDATED=0
apt_install() {
  if [ "$APT_UPDATED" -eq 0 ]; then $SUDO apt-get update -qq; APT_UPDATED=1; fi
  DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y -qq "$@" >/dev/null
}

say "1/6 FFmpeg"
command -v ffmpeg >/dev/null || apt_install ffmpeg
ok "$(ffmpeg -version | head -1 | cut -d' ' -f1-3)"

say "2/6 Node 22"
NODE_MAJOR="$(node -v 2>/dev/null | sed 's/^v\([0-9]*\).*/\1/' || true)"
if [ -z "$NODE_MAJOR" ] || [ "$NODE_MAJOR" -lt 22 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | $SUDO -E bash - >/dev/null
  apt_install nodejs
fi
ok "node $(node -v) · npm $(npm -v)"

say "3/6 Remotion (dependencias de remotion/)"
(cd remotion && npm install --no-audit --no-fund --loglevel=error)
(cd remotion && node scripts/sync-brand.mjs >/dev/null)
if [ ! -x "${REMOTION_CHROME:-/opt/pw-browsers/chromium}" ]; then
  (cd remotion && npx remotion browser ensure)   # baja Chrome headless si no hay uno
fi
ok "remotion $(node -p "require('./remotion/node_modules/remotion/package.json').version")"

say "4/6 HyperFrames"
if [ "$(hyperframes --version 2>/dev/null | tail -1)" != "$HYPERFRAMES_VERSION" ]; then
  npm install -g --no-audit --no-fund --loglevel=error "hyperframes@$HYPERFRAMES_VERSION"
fi
ok "hyperframes $(hyperframes --version 2>/dev/null | tail -1)"

say "5/6 yt-dlp y faster-whisper"
PIP=(python3 -m pip install -q --upgrade --root-user-action=ignore)
"${PIP[@]}" yt-dlp faster-whisper 2>&1 | grep -v -i "warning" || true
ok "yt-dlp $(yt-dlp --version)"
ok "faster-whisper $(python3 -c 'import faster_whisper; print(faster_whisper.__version__)')"

say "6/6 Modelo de Whisper \"$WHISPER_MODEL\""
load_model='from faster_whisper import WhisperModel; WhisperModel("'"$WHISPER_MODEL"'", device="cpu", compute_type="int8")'
if ! python3 -c "$load_model" 2>/dev/null; then
  # Plan B: descarga clásica de Hugging Face (sin el protocolo Xet)
  HF_HUB_DISABLE_XET=1 python3 -c "$load_model"
fi
ok "modelo $WHISPER_MODEL listo"

say "Extra: efectos de los looks (texto detrás de la persona)"
"${PIP[@]}" onnxruntime opencv-python-headless pillow numpy 2>&1 | grep -v -i "warning" || true
mkdir -p "$KIT/models"
if [ ! -s "$KIT/models/modnet.onnx" ]; then
  curl -fsSL -o "$KIT/models/modnet.onnx" https://huggingface.co/Xenova/modnet/resolve/main/onnx/model.onnx \
    || echo "  ! no se pudo bajar modnet.onnx (el texto detrás de la cabeza no funcionará)"
fi
[ -s "$KIT/models/modnet.onnx" ] && ok "modelo de recorte de persona listo"
# detector de cara (subtítulos que nunca tapan la cara) + librería gráfica que necesita MediaPipe
apt-get install -y -qq libegl1 libgles2 >/dev/null 2>&1 || true
"${PIP[@]}" mediapipe 2>&1 | grep -v -i "warning" || true
if [ ! -s "$KIT/models/face_landmarker.task" ]; then
  curl -fsSL -o "$KIT/models/face_landmarker.task" https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task \
    || echo "  ! no se pudo bajar face_landmarker.task"
fi
[ -s "$KIT/models/face_landmarker.task" ] && ok "detector de cara listo"

chmod +x "$KIT/pipeline/edit_reel"
say "Todo listo. Pon tus clips en input/ y corre: pipeline/edit_reel"
