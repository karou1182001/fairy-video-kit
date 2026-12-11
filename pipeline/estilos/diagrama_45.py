"""Diagrama del ángulo de 45° dibujado encima del globo (reel "snow globe").

Solo blanco, sin círculo: base punteada (la pantalla), la línea del plástico y el
cateto punteado que cierra el triángulo. La línea sigue el ángulo de la mano y,
La línea copia el giro de los dedos de la mano: dedos abiertos = línea abierta a la
derecha; cuando la mano gira, la línea gira con ella hacia 45°.
Cuando ella dice "45" llega a 45°, se cierra el triángulo y aparece "45°".

Uso: python3 diagrama_45.py entrada.mp4 hand.json salida.mp4
  hand.json: sale de mano_angulo.py (ver abajo el formato)
El globo se sigue con flujo óptico desde un punto inicial (C0 en T_C0).
"""
import json, math, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, HAND, OUT = sys.argv[1:4]
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
W, H, FPS = 1080, 1920, 30
T_IN, T_45, T_OUT = 22.80, 23.80, 24.78   # entra ("plastic") / dice "45" / corte de toma
T_C0, C0, R = 22.95, (600, 1075), 290                    # centro del globo en T_C0 y radio aprox.
WH = (255, 255, 255)

def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

# ---- seguir el globo (flujo óptico, mediana del movimiento dentro del círculo) ----
def track():
    cap = cv2.VideoCapture(SRC); a, b = T_IN - 0.15, T_OUT + 0.05
    cap.set(cv2.CAP_PROP_POS_FRAMES, round(a * FPS)); g = []
    for _ in range(round((b - a) * FPS) + 1):
        ok, f = cap.read()
        if not ok: break
        g.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
    ts = [round(a * FPS) / FPS + k / FPS for k in range(len(g))]
    i0 = min(range(len(ts)), key=lambda i: abs(ts[i] - T_C0))
    def run(seq):
        c = np.array(C0, float); out = {seq[0]: c.copy()}
        for p_, q_ in zip(seq, seq[1:]):
            m = np.zeros_like(g[p_]); cv2.circle(m, tuple(map(int, c)), 200, 255, -1)
            p = cv2.goodFeaturesToTrack(g[p_], 200, 0.01, 8, mask=m)
            if p is not None:
                q, st, _ = cv2.calcOpticalFlowPyrLK(g[p_], g[q_], p, None, winSize=(31, 31), maxLevel=4)
                d = (q - p)[st[:, 0] == 1].reshape(-1, 2)
                if len(d) > 5: c += np.median(d, 0)
            out[q_] = c.copy()
        return out
    res = {**run(list(range(i0, -1, -1))), **run(list(range(i0, len(g))))}
    xs = np.array([res[i] for i in range(len(g))])
    k = np.ones(5) / 5   # suavizar un poco el temblor
    xs = np.stack([np.convolve(np.pad(xs[:, j], 2, mode='edge'), k, 'valid') for j in (0, 1)], 1)
    return ts, xs

TS, CS = track()
def center(t): return np.array([np.interp(t, TS, CS[:, 0]), np.interp(t, TS, CS[:, 1])])

# ---- la línea copia el giro de los dedos de la mano derecha ----
# hand.json: [[t, [ang_palma, ang_dedos, [x, y]] o null], ...]; ang_dedos = nudillo medio -> punta (grados, 0 = derecha).
# Dedos abiertos (~125°) = línea abierta a la derecha (A_OPEN); dedos girados (~58°) = 45°.
A_OPEN, F_OPEN, F_CLOSED = 140.0, 125.0, 58.0
T_LOST = 23.55   # después de esto la mano sale de cuadro (borrosa) y la línea termina sola en 45°
hand = [h for h in json.load(open(HAND)) if h[1] and T_IN - 0.2 <= h[0] <= T_LOST]
HT = np.array([h[0] for h in hand]); HF = np.array([h[1][1] for h in hand])
HF = np.array([np.median(HF[max(0, i - 1):i + 2]) for i in range(len(HF))])           # quita saltos sueltos
HF = np.convolve(np.pad(HF, 1, mode='edge'), np.ones(3) / 3, 'valid')                 # suaviza
T_HAND = HT[-1]
def from_hand(t):
    f = float(np.interp(t, HT, HF))
    k = min(1.15, max(0, (F_OPEN - f) / (F_OPEN - F_CLOSED)))
    return A_OPEN + (45 - A_OPEN) * k
def angle(t):
    if t <= T_HAND: return from_hand(t)
    return from_hand(T_HAND) + (45 - from_hand(T_HAND)) * ease((t - T_HAND) / max(0.05, T_45 - T_HAND))

def dline(d, p, q, w, a=255, dash=18, gap=12):
    L = math.dist(p, q); k = 0
    while k * (dash + gap) < L:
        s = k * (dash + gap) / L; e = min(1, (k * (dash + gap) + dash) / L)
        d.line([(p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s),
                (p[0] + (q[0] - p[0]) * e, p[1] + (q[1] - p[1]) * e)], fill=WH + (a,), width=w); k += 1

F45 = ImageFont.truetype(FONT, 64)
def layer(t):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c = center(t); th = angle(t); tr = math.radians(th)
    fade = ease((t - T_IN) / 0.2) * (1 - ease((t - (T_OUT - 0.12)) / 0.12))
    A = int(255 * fade)
    by = c[1] + R * 0.55; half = math.sqrt(R * R - (R * 0.55) ** 2)
    px = c[0] + half * 0.62
    # base punteada (la pantalla), se dibuja de derecha a izquierda
    gb = ease((t - T_IN) / 0.2)
    dline(d, (c[0] + half, by), (c[0] + half - 2 * half * gb, by), 5, int(A * 0.9))
    # plástico: crece desde el pivote y sigue el ángulo
    dx, dy = -math.cos(tr), -math.sin(tr); ox, oy = px - c[0], by - c[1]
    b = 2 * (ox * dx + oy * dy); cc = ox * ox + oy * oy - R * R
    L = (-b + math.sqrt(b * b - 4 * cc)) / 2 * ease((t - T_IN - 0.05) / 0.15)
    tip = (px + dx * L, by + dy * L)
    locked = t >= T_45
    d.line([(px, by), tip], fill=WH + (A,), width=8 if locked else 6)
    d.arc([px - 70, by - 70, px + 70, by + 70], 180, 180 + th, fill=WH + (A,), width=4)
    # cateto punteado que cierra el triángulo
    gc = ease((t - T_IN - 0.12) / 0.25)
    if gc > 0 and L > 1:
        dline(d, tip, (tip[0], tip[1] + (by - tip[1]) * gc), 5, A)
    if locked:
        k = ease((t - T_45) / 0.25); s = 22
        d.line([(tip[0] + s, by), (tip[0] + s, by - s), (tip[0], by - s)], fill=WH + (int(A * k),), width=4)
        sc = 0.6 + 0.4 * k
        f = ImageFont.truetype(FONT, max(10, int(64 * sc))); txt = '45°'
        tx = px - 92 * math.cos(tr / 2) - f.getlength(txt) - 6; ty = by - 92 * math.sin(tr / 2) - 46 * sc
        d.text((tx, ty), txt, font=f, fill=WH + (int(A * k),))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.55)))
    out.alpha_composite(sh)
    if locked:   # brillo corto al cerrar
        gl = max(0, 1 - (t - T_45) / 0.5)
        if gl > 0:
            glow = lay.filter(ImageFilter.GaussianBlur(12)); glow.putalpha(glow.split()[3].point(lambda v: int(v * gl)))
            out.alpha_composite(glow)
    out.alpha_composite(lay)
    return out

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                        '-i', '-', '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                        '-pix_fmt', 'yuv420p', '-c:a', 'copy', OUT], stdin=subprocess.PIPE)
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = n / FPS
    if T_IN <= t <= T_OUT:
        fr = Image.frombytes('RGB', (W, H), buf).convert('RGBA'); fr.alpha_composite(layer(t))
        buf = fr.convert('RGB').tobytes()
    enc.stdin.write(buf); n += 1
enc.stdin.close(); enc.wait()
print('listo', OUT, n, 'cuadros')
