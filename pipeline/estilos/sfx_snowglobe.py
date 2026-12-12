"""Efectos de sonido del reel "snow globe", sintetizados (sin librerías ni licencias).

Teclado al escribir los prompts, "pop" cuando Claude responde, whoosh cuando entra la
pantalla, campanita cuando el ángulo llega a 45°, golpe + brillitos en "Boom!",
pop/tick del cuadrito de Spotify. Todo va bajito, debajo de la voz.

Uso: python3 sfx_snowglobe.py video.mp4 sfx.wav video_con_sfx.mp4
  sfx.wav queda aparte para moverlo o quitarlo en CapCut.
"""
import subprocess, sys, wave
import numpy as np

SRC, WAV, OUT = sys.argv[1:4]
SR = 48000
DUR = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC],
                           capture_output=True, text=True).stdout)
mix = np.zeros(int((DUR + 1) * SR))
rng = np.random.default_rng(7)
def db(x): return 10 ** (x / 20)
def put(sig, t, gain_db):
    i = int(t * SR); j = min(len(mix), i + len(sig)); mix[i:j] += sig[:j - i] * db(gain_db)
def env(n, a=0.002, d=0.05):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def bandnoise(n, lo, hi):
    x = rng.standard_normal(n); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < lo) | (f > hi)] = 0; y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)
def sine(freq, n, phase=0):
    t = np.arange(n) / SR
    if callable(freq): return np.sin(2 * np.pi * np.cumsum(freq(t)) / SR)
    return np.sin(2 * np.pi * freq * t + phase)

def key():      # tecla de laptop: click agudo + golpecito
    n = int(0.045 * SR); f = rng.uniform(0.85, 1.2)
    return bandnoise(n, 1800 * f, 7000 * f) * env(n, 0.0005, 0.006) + 0.5 * sine(140 * f, n) * env(n, 0.001, 0.012)
def pop(f0=700, f1=1150, d=0.09):
    n = int(d * SR); return sine(lambda t: f0 + (f1 - f0) * np.minimum(1, t / 0.03), n) * env(n, 0.002, d / 3)
def whoosh(d=0.55, up=True):
    n = int(d * SR); x = bandnoise(n, 300, 6000); t = np.arange(n) / n
    shape = np.sin(np.pi * t) ** 2
    lp = np.convolve(x, np.ones(9) / 9, 'same') if up else x
    return lp * shape
def chime(base=1568.0, d=1.2):
    n = int(d * SR); s = sum(a * sine(base * m, n) * env(n, 0.002, d / k) for m, a, k in [(1, 1, 3), (1.5, 0.5, 4), (2, 0.35, 5), (3.01, 0.15, 7)])
    return s / np.abs(s).max()
def boom(d=1.4):
    n = int(d * SR); sub = sine(lambda t: 40 + 50 * np.exp(-t / 0.12), n) * env(n, 0.004, 0.45)
    hit = bandnoise(n, 60, 900) * env(n, 0.001, 0.05)
    return (sub + 0.5 * hit) / 1.3
def sparkles(d=1.3, k=14):
    n = int(d * SR); s = np.zeros(n)
    for _ in range(k):
        i = int(rng.uniform(0, 0.8) * SR); m = int(0.25 * SR); f = rng.uniform(2500, 6000)
        p = sine(f, m) * env(m, 0.001, 0.06) * rng.uniform(0.3, 1)
        s[i:i + m] += p[:max(0, min(m, n - i))]
    return s / (np.abs(s).max() + 1e-9)

# ---- teclado: sigue las letras que aparecen en la pantalla de Claude (claude_pantalla.py) ----
P1 = 'how do I fake an island inside a snow globe?'
P2 = ('Build an app that pulls my current Spotify song, shows a video, then goes back to the island. Each song gets its own '
      'Christmas video. It runs on an iPad under my snow globe with the pepper ghost effect.')
for text, a, b in [(P1, 16.80, 18.50), (P2, 35.95, 40.70)]:
    last = -1
    for i, ch in enumerate(text):
        t = a + (b - a) * i / len(text)
        if t - last >= 0.065 + rng.uniform(0, 0.03):      # ritmo humano: no un click por letra
            put(key() * (1.4 if ch == ' ' else 1), t, -16 + rng.uniform(-3, 1)); last = t

# A ella solo le gustaron el teclado y los whoosh: el resto queda apagado (EXTRAS = True para volverlos a poner)
EXTRAS = False
put(whoosh(0.55), 35.55, -24)                  # entra la pantalla de Claude deslizando
put(whoosh(0.4), 22.80, -30)                   # aparece el diagrama
if EXTRAS:
  put(pop(520, 820, 0.08), 16.15, -26)          # aparece la pantalla de Claude (con el corte)
  put(pop(), 18.70, -22); put(pop(), 40.90, -22)   # Claude responde
  put(chime(), 23.80, -21)                       # el ángulo llega a 45°
  put(boom(), 25.30, -12); put(sparkles(), 25.36, -24)   # "Boom!"
  put(pop(600, 900, 0.07), 45.00, -24)           # aparece el cuadrito de Spotify
  for t in (45.22, 48.62, 51.12): put(pop(1100, 1500, 0.05), t, -25)   # cambia la canción

pk = np.abs(mix).max()
if pk > db(-3): mix *= db(-3) / pk
pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
with wave.open(WAV, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', WAV, '-filter_complex',
                '[1:a]aformat=sample_rates=48000:channel_layouts=stereo[s];[0:a][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=disabled[a]',
                '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', OUT], check=True)
print('listo', OUT, WAV)
