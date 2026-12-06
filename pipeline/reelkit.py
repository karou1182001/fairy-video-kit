"""reelkit: funciones compartidas del kit de Reels (las usa pipeline/edit_reel)."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
W, H, FPS = 1080, 1920, 30

# Ayuda a Whisper a NO traducir y a escribir el Spanglish tal cual se dice.
SPANGLISH_PROMPT = (
    "Hola mis hadas! Hoy les cuento about my journey in tech, "
    "cómo conseguí mi first job como software engineer y qué aprendí, so let's go."
)


def log(msg: str) -> None:
    print(f"\033[95m✨ {msg}\033[0m", flush=True)


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, **kw)


def ffprobe_json(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(out)


def duration(path: Path) -> float:
    return float(ffprobe_json(path)["format"]["duration"])


def has_audio(path: Path) -> bool:
    return any(s.get("codec_type") == "audio" for s in ffprobe_json(path)["streams"])


# ---------------------------------------------------------------- 1-2. clips

def normalize(clip: Path, dest: Path, fit: str) -> None:
    """Pasa un clip a 1080x1920 @30fps, H.264 + AAC estéreo 48 kHz."""
    if fit == "crop":  # llena la pantalla y recorta lo que sobra
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
        fc = f"[0:v]{vf},fps={FPS},setsar=1,format=yuv420p[v]"
    else:  # "blur": el clip completo encima de una versión desenfocada de sí mismo
        fc = (
            f"[0:v]split[a][b];"
            f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5[bg];"
            f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS},setsar=1,format=yuv420p[v]"
        )
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip)]
    if not has_audio(clip):
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        audio_map = ["-map", "1:a", "-shortest"]
    else:
        audio_map = ["-map", "0:a:0"]
    cmd += ["-filter_complex", fc, "-map", "[v]", *audio_map,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(dest)]
    run(cmd)


def concat(parts: list[Path], dest: Path) -> None:
    if len(parts) == 1:
        shutil.copy(parts[0], dest)
        return
    listfile = dest.with_suffix(".txt")
    listfile.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", str(listfile), "-c", "copy", str(dest)])


# ---------------------------------------------------------------- 3. silencios

def detect_silences(path: Path, noise_db: float, min_silence: float) -> list[tuple[float, float]]:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
         f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    total = duration(path)
    silences, start = [], None
    for line in res.stderr.splitlines():
        if m := re.search(r"silence_start: (-?[\d.]+)", line):
            start = max(0.0, float(m.group(1)))
        elif (m := re.search(r"silence_end: ([\d.]+)", line)) and start is not None:
            silences.append((start, float(m.group(1))))
            start = None
    if start is not None:  # silencio hasta el final
        silences.append((start, total))
    return silences


def keep_segments(total: float, silences: list[tuple[float, float]], pad: float) -> list[tuple[float, float]]:
    """Lo que NO es silencio, dejando `pad` segundos de aire a cada lado del corte."""
    keep, cursor = [], 0.0
    for s, e in silences:
        a, b = cursor, min(total, s + pad)
        if b - a > 0.05:
            keep.append((a, b))
        cursor = max(cursor, e - pad)
    if total - cursor > 0.05:
        keep.append((cursor, total))
    return keep


def cut(src: Path, segments: list[tuple[float, float]], dest: Path) -> None:
    parts = []
    for i, (a, b) in enumerate(segments):
        parts.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[a{i}];")
    labels = "".join(f"[v{i}][a{i}]" for i in range(len(segments)))
    script = "".join(parts) + f"{labels}concat=n={len(segments)}:v=1:a=1[v][a]"
    script_file = dest.with_suffix(".filter")
    script_file.write_text(script)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
         "-filter_complex_script", str(script_file), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-c:a", "aac", "-b:a", "192k", "-r", str(FPS), str(dest)])


# ---------------------------------------------------------------- 4-5. captions

@dataclass
class Word:
    start: float
    end: float
    text: str


def load_audio_16k(path: Path):
    """Audio mono 16 kHz como float32, decodificado con FFmpeg (evita depender de PyAV)."""
    import numpy as np

    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000",
         "-f", "s16le", "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def transcribe(path: Path, model_name: str, language: str | None) -> tuple[list[Word], str, str]:
    from faster_whisper import WhisperModel

    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        load_audio_16k(path),
        language=language,          # None = detección automática (mejor para Spanglish)
        task="transcribe",          # nunca traducir
        word_timestamps=True,
        initial_prompt=SPANGLISH_PROMPT,
        condition_on_previous_text=False,
        beam_size=5,
    )
    words, full = [], []
    for seg in segments:
        full.append(seg.text.strip())
        for w in seg.words or []:
            if w.word.strip():
                words.append(Word(w.start, w.end, w.word.strip()))
    return words, " ".join(full), info.language


def chunk_words(words: list[Word], max_words: int, max_secs: float) -> list[list[Word]]:
    chunks, cur = [], []
    for w in words:
        if cur and (
            len(cur) >= max_words
            or w.end - cur[0].start > max_secs
            or w.start - cur[-1].end > 0.5          # pausa natural
            or re.search(r"[.!?…]$", cur[-1].text)   # fin de frase
        ):
            chunks.append(cur)
            cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    return chunks


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(chunks: list[list[Word]], dest: Path) -> None:
    lines = []
    for i, c in enumerate(chunks, 1):
        end = c[-1].end
        if i < len(chunks):  # sin parpadeo entre captions pegados
            nxt = chunks[i][0].start
            end = nxt if nxt - end < 0.3 else end
        lines.append(f"{i}\n{srt_time(c[0].start)} --> {srt_time(end)}\n{' '.join(w.text for w in c)}\n")
    dest.write_text("\n".join(lines), encoding="utf-8")


def captions_json(chunks: list[list[Word]]) -> list[dict]:
    out = []
    for i, c in enumerate(chunks):
        end = c[-1].end
        if i + 1 < len(chunks) and chunks[i + 1][0].start - end < 0.3:
            end = chunks[i + 1][0].start
        out.append({
            "start": c[0].start, "end": end, "text": " ".join(w.text for w in c),
            "words": [{"start": w.start, "end": w.end, "text": w.text} for w in c],
        })
    return out


# ---------------------------------------------------------------- 6. render

def render_remotion(video: Path, captions: list[dict], dur: float, out: Path, name: str,
                    options: dict | None = None) -> None:
    """Renderiza la composición "Reel" de remotion/ con el video ya editado.

    options: claves opcionales de ReelProps (showIntro, showOutro, showLowerThird,
    lowerThirdTitle, lowerThirdSubtitle, cta, captionStyle).
    """
    rdir = ROOT / "remotion"
    if not (rdir / "node_modules").exists():
        raise RuntimeError("Faltan dependencias de Remotion: corre ./setup.sh")
    public = rdir / "public" / "reel"
    public.mkdir(parents=True, exist_ok=True)
    shutil.copy(video, public / f"{name}.mp4")
    props = {"videoSrc": f"reel/{name}.mp4", "durationInSeconds": dur, "captions": captions}
    props.update(options or {})
    props_file = public / f"{name}.props.json"
    props_file.write_text(json.dumps(props, ensure_ascii=False))
    run(["node", "scripts/sync-brand.mjs"], cwd=rdir, stdout=subprocess.DEVNULL)
    run(["npx", "remotion", "render", "src/index.ts", "Reel", str(out.resolve()),
         f"--props={props_file}", "--codec=h264", "--crf=18", "--log=error"], cwd=rdir)


def ass_color(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def render_ffmpeg(video: Path, srt: Path, out: Path) -> None:
    brand = json.loads((ROOT / "brand" / "brand.json").read_text())
    c = brand["colors"]
    style = (f"FontName={brand['fonts']['display'] if brand['fonts']['display'] != 'sans-serif' else 'DejaVu Sans'},"
             f"FontSize=16,Bold=1,PrimaryColour={ass_color(c['text'])},"
             f"OutlineColour={ass_color(c['captionStroke'])},BorderStyle=1,Outline=3,Shadow=0,"
             f"Alignment=2,MarginV=110")
    fonts_dir = ROOT / "brand" / "fonts"
    srt_arg = str(srt).replace(":", r"\:").replace("'", r"\'")
    vf = f"subtitles='{srt_arg}':fontsdir='{fonts_dir}':force_style='{style}'"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf", vf,
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "copy",
         "-movflags", "+faststart", str(out)])
