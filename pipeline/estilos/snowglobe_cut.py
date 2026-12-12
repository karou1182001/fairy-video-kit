"""Corte de 'Snow globe v11': quita silencios, acelera explicaciones y agrega efectos (zooms de corte, punch en 'Boom!', flash).
Ejemplo de edición manual con criterio: los segmentos se eligieron mirando la transcripción y las tomas.
Uso: python3 snowglobe_cut.py input/snowglobe.mp4 output/snowglobe_v12.mp4
"""
import subprocess, sys, math, os, tempfile
import numpy as np, cv2

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 30

# (inicio, fin, velocidad, zoom_base) en segundos del video original
SEGS = [
    (0.00, 2.86, 1.00, 1.00),   # I built a snow globe that connects to my Spotify,
    (3.14, 8.80, 1.00, 1.00),   # but this island inside it is not real. (+ levanta el globo)  (sin zoom: a ella no le gusta en el inicio)
    (8.80, 14.40, 1.10, 1.00),  # I missed doing tech just for fun ... is December?
    (14.60, 16.08, 1.10, 1.12), # Let's add some magic.
    (16.08, 22.58, 1.15, 1.00), # Let me show you how I made it. I asked Claude ... Pepper's ghost.
    (22.80, 23.80, 1.10, 1.00), # You will need (materiales)
    (24.28, 28.02, 1.12, 1.00), # The secret? Clear plastic. ... 45 degrees.
    (28.10, 30.90, 1.00, 1.00), # (revelación) Boom! A floating Christmas island. — sin cortes adentro: los labios deben calzar
    (30.90, 35.30, 1.10, 1.00), # Oh, but you have to flip the video ... backwards.
    (35.30, 36.25, 1.00, 1.00), # (isla ya volteada)
    (37.22, 50.87, 1.15, 1.00), # Now it needs to react ... Let's try it.
    (50.87, 54.30, 1.00, 1.00), # Let's play a song. -> Let it Snow
    (57.08, 59.60, 1.00, 1.00), # Let's play something else. -> Jingle Bells
    (61.28, 64.48, 1.00, 1.00), # What about...? -> Libre soy. That's it.
    (64.60, 69.70, 1.00, 1.00), # Now it reacts to every song ... If the magic doesn't exist, build it.
]
# segmentos que siguen a otro de la misma toma alternan zoom para esconder el corte (zoom_base)

# Sincronía labios/voz: el video arranca en un cuadro exacto del original (24 fps) y el audio se corta
# desde ESE mismo cuadro. Antes el audio salía del tiempo pedido y el video del cuadro siguiente: la voz
# quedaba hasta 1/24 s atrasada. La duración de cada segmento (y la línea de tiempo) no cambia.
SRC_FPS = eval(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                               "-of", "csv=p=0", SRC], capture_output=True, text=True).stdout.strip())

def nframes(s, e, sp): return round((e - s) / sp * FPS)

def out_times():
    t, m = 0.0, []
    for s, e, sp, z in SEGS:
        d = nframes(s, e, sp) / FPS
        m.append((t, t + d, s, sp, z)); t += d
    return m, t
MAP, TOTAL = out_times()

def src_to_out(x):
    for o0, o1, s, sp, z in MAP:
        if s <= x <= s + (o1 - o0) * sp: return o0 + (x - s) / sp
    raise ValueError(x)

BOOM = src_to_out(28.58)      # punch-in + flash
FINAL = src_to_out(67.20)     # empuje lento en la frase final
HOOK_END = MAP[0][1]

# ---------- paso 1: cortar + velocidad + audio con micro-fundidos ----------
tmp = tempfile.mkdtemp()
fc = []
for i, (s, e, sp, z) in enumerate(SEGS):
    n = nframes(s, e, sp); d = n / FPS
    k = round(s * SRC_FPS); s = k / SRC_FPS; e = max(e, s + d * sp)   # inicio en cuadro exacto
    fc.append(f"[0:v]trim=start_frame={k}:end={e + 0.1},setpts=(PTS-STARTPTS)/{sp},fps={FPS},tpad=stop_mode=clone:stop=3,trim=end_frame={n},setpts=PTS-STARTPTS[v{i}];")
    fade = min(0.03, d / 4)
    at = f"atempo={sp}," if sp != 1 else ""
    fc.append(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,{at}apad=pad_dur=0.2,atrim=end={d:.6f},asetpts=PTS-STARTPTS,afade=t=in:d={fade},afade=t=out:st={d - fade:.6f}:d={fade}[a{i}];")
fc.append("".join(f"[v{i}][a{i}]" for i in range(len(SEGS))) + f"concat=n={len(SEGS)}:v=1:a=1[v][a]")
open(f"{tmp}/fc.txt", "w").write("\n".join(fc))
cut = f"{tmp}/cut.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex_script", f"{tmp}/fc.txt", "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-c:a", "aac", "-b:a", "256k", cut], check=True)

# ---------- paso 2: efectos cuadro a cuadro ----------
def zoom_at(t):
    z = 1.0
    for o0, o1, s, sp, zb in MAP:
        if o0 <= t < o1: z = zb
    if BOOM <= t < BOOM + 0.9:                                           # Boom!: punch rápido que se relaja
        k = (t - BOOM) / 0.9
        z *= 1.0 + 0.18 * (1 - k) ** 2
    if t >= FINAL: z *= 1.0 + 0.06 * min(1, (t - FINAL) / (TOTAL - FINAL))  # cierre: empuje lento
    return z

def flash_at(t):
    if BOOM <= t < BOOM + 0.12: return 0.55 * (1 - (t - BOOM) / 0.12)
    return 0.0

dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", cut, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", cut, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
i = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = i / FPS
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    z = zoom_at(t)
    if z > 1.001:
        M = cv2.getRotationMatrix2D((W / 2, H * 0.40), 0, z)   # centro un poco arriba: la cara
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    fl = flash_at(t)
    if fl: f = cv2.addWeighted(f, 1 - fl, np.full_like(f, 255), fl, 0)
    enc.stdin.write(f.tobytes()); i += 1
enc.stdin.close(); enc.wait(); dec.wait()
print(f"listo: {OUT}  {TOTAL:.1f}s (antes 69.7s), boom en {BOOM:.2f}s")
