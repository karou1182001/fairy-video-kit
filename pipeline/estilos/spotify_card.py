"""Cuadrito "now playing" estilo Spotify, chiquito arriba a la izquierda (reel "snow globe").

Vidrio oscuro con borde claro, portada, nombre corto de la canción, logo verde, corazón,
barra de progreso y controles. Cuando cambia la canción, cambia el cuadrito justo antes de
que cambie la isla. (La línea punteada al globo existe pero está apagada: SIGNAL.)

Uso: python3 spotify_card.py entrada.mp4 salida.mp4 [carpeta_portadas]
  Portadas: <carpeta>/<clave>.jpg|png (snow, bells, libre). Si no hay, se dibuja una de muestra.
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

MAIN = __name__ == '__main__'
SRC, OUT = (sys.argv[1:3] if MAIN else (None, None))
COVERS = sys.argv[3] if MAIN and len(sys.argv) > 3 else None
W, H, FPS = 1080, 1920, 30
FD = '/usr/share/fonts/opentype/inter/'
WH, GREEN = (255, 255, 255), (30, 215, 96)
X, Y, CW, CH = 60, 300, 420, 190                  # zona reservada arriba a la izquierda
T_ON, T_OFF = 45.00, 55.82                         # "Let's play a song" → corte de toma
GLOBE = (560, 1130)                                # adonde llega la línea de luz (tope del globo)
LEAD = 0.45                                        # el cuadrito cambia este tiempo antes que la isla
SIGNAL = False                                     # línea punteada cuadrito→globo (a ella no le gustó: apagada)
# (momento en que cambia la isla, clave de portada, nombre corto)
SONGS = [(45.67, 'snow', 'Let It Snow!'), (49.07, 'bells', 'Jingle Bells'), (51.57, 'libre', 'Libre Soy')]
SONG_LEN = 185.0

def F(n, s): return ImageFont.truetype(FD + n, s)
def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

def cover(key, s):
    if COVERS:
        for ext in ('jpg', 'png', 'jpeg', 'webp'):
            p = os.path.join(COVERS, f'{key}.{ext}')
            if os.path.exists(p):
                im = Image.open(p).convert('RGB'); m = min(im.size)
                return im.crop(((im.width - m) // 2, (im.height - m) // 2, (im.width + m) // 2, (im.height + m) // 2)).resize((s, s), Image.LANCZOS)
    cols = {'snow': ((150, 215, 255), (20, 60, 120)), 'bells': ((200, 30, 40), (20, 90, 50)), 'libre': ((140, 190, 255), (60, 30, 120))}[key]
    a = Image.new('RGB', (s, s)); d = ImageDraw.Draw(a); rng = np.random.default_rng(len(key))
    for y in range(s):
        k = y / s; d.line([(0, y), (s, y)], fill=tuple(int(cols[0][i] * (1 - k) + cols[1][i] * k) for i in range(3)))
    for _ in range(18):
        x, y = rng.integers(0, s, 2); r = int(rng.integers(1, 3)); d.ellipse([x - r, y - r, x + r, y + r], fill=WH)
    return a
COV = {k: cover(k, 64) for _, k, _ in SONGS}

def logo(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN + (255,))
    for w, yo, lw in [(0.62, -0.28, 0.14), (0.50, 0.02, 0.12), (0.38, 0.28, 0.10)]:
        rr = r * w * 1.6
        d.arc([cx - rr, cy + r * yo - rr * 0.3, cx + rr, cy + r * yo + rr * 0.8], 205, 335, fill=(0, 0, 0, 255), width=max(2, int(r * lw)))

def song_at(t):
    cur, k = None, -1
    for i, (tg, *_r) in enumerate(SONGS):
        if t >= tg - LEAD: cur, k = SONGS[i], i
    return cur, k

def static_card(fr, t, alpha):
    """Vidrio + borde + controles (lo que no cambia)."""
    box = (X, Y, X + CW, Y + CH)
    m = Image.new('L', (CW, CH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, CW - 1, CH - 1], radius=22, fill=int(255 * alpha))
    fr.paste(fr.crop(box).filter(ImageFilter.GaussianBlur(14)), box[:2], m)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    A = int(255 * alpha)
    d.rounded_rectangle(box, radius=22, fill=(8, 8, 10, int(175 * alpha)), outline=(255, 255, 255, int(150 * alpha)), width=2)
    logo(d, X + CW - 36, Y + 38, 20)
    hx, hy = X + CW - 36, Y + 80   # corazón
    d.polygon([(hx - 10, hy - 2), (hx, hy + 9), (hx + 10, hy - 2)], fill=GREEN + (A,))
    d.ellipse([hx - 10, hy - 8, hx + 1, hy + 3], fill=GREEN + (A,)); d.ellipse([hx - 1, hy - 8, hx + 10, hy + 3], fill=GREEN + (A,))
    cy, cx = Y + CH - 40, X + CW / 2
    d.ellipse([cx - 23, cy - 23, cx + 23, cy + 23], outline=(255, 255, 255, int(90 * alpha)), width=2)
    d.rectangle([cx - 8, cy - 11, cx - 3, cy + 11], fill=WH + (A,)); d.rectangle([cx + 3, cy - 11, cx + 8, cy + 11], fill=WH + (A,))
    for s_ in (-1, 1):
        bx = cx + s_ * 92
        d.polygon([(bx - s_ * 7, cy - 10), (bx - s_ * 7, cy + 10), (bx + s_ * 6, cy)], fill=WH + (A,))
        d.rectangle([min(bx + s_ * 6, bx + s_ * 9), cy - 10, max(bx + s_ * 6, bx + s_ * 9), cy + 10], fill=WH + (A,))
    sx = X + 34
    d.line([(sx - 9, cy - 6), (sx + 9, cy + 6)], fill=GREEN + (A,), width=3); d.line([(sx - 9, cy + 6), (sx + 9, cy - 6)], fill=GREEN + (A,), width=3)
    d.ellipse([sx - 2, cy + 11, sx + 2, cy + 15], fill=GREEN + (A,))
    dx = X + CW - 34
    d.rounded_rectangle([dx - 3, cy - 9, dx + 8, cy + 9], radius=2, outline=WH + (A,), width=2)
    d.line([(dx - 9, cy - 6), (dx - 9, cy + 4)], fill=WH + (A,), width=2)
    return lay

FT = F('Inter-SemiBold.otf', 30)
def song_layer(lay, song, k_in, alpha, t):
    d = ImageDraw.Draw(lay); tg, key, name = song
    a = int(255 * alpha * k_in); dy = (1 - k_in) * 14
    cv = COV[key].convert('RGBA'); cv.putalpha(Image.new('L', cv.size, 0))
    m = Image.new('L', cv.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 63, 63], radius=10, fill=a); cv.putalpha(m)
    lay.alpha_composite(cv, (X + 20, int(Y + 20 + dy)))
    d.text((X + 98, Y + 34 + dy), name, font=FT, fill=WH + (a,))
    # barra de progreso (avanza en tiempo real desde que empieza la canción)
    p = min(1, 0.02 + max(0, t - (tg - LEAD)) / SONG_LEN)
    by, x0, x1 = Y + 108, X + 20, X + CW - 20
    d.rounded_rectangle([x0, by - 2, x1, by + 2], radius=2, fill=(120, 120, 120, int(255 * alpha)))
    px = x0 + (x1 - x0) * p
    d.rounded_rectangle([x0, by - 2, px, by + 2], radius=2, fill=WH + (int(255 * alpha),))
    d.ellipse([px - 6, by - 6, px + 6, by + 6], fill=WH + (int(255 * alpha),))

def signal(fr, k, fade):
    p0, p1 = (X + CW * 0.62, Y + CH + 6), GLOBE
    c = ((p0[0] + p1[0]) / 2 + 160, (p0[1] + p1[1]) / 2)
    pts = [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * c[0] + s * s * p1[0], (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * c[1] + s * s * p1[1]) for s in np.linspace(0, 1, 61)]
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    n = int(60 * min(1, k * 1.3))
    for i in range(0, n, 3): d.line([pts[i], pts[i + 1]], fill=WH + (int(170 * fade),), width=4)
    x, y = pts[int(60 * min(1, k))]
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([x - 26, y - 26, x + 26, y + 26], fill=WH + (int(200 * fade),))
    fr.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=WH + (int(255 * fade),)); fr.alpha_composite(lay)

def frame(fr, t):
    alpha = ease((t - T_ON) / 0.3) * (1 - ease((t - (T_OFF - 0.15)) / 0.15))
    if alpha <= 0: return fr
    lay = static_card(fr, t, alpha)
    song, i = song_at(t)
    if song:
        ts = song[0] - LEAD
        k_out, k_in = ease((t - ts) / 0.12), ease((t - ts - 0.1) / 0.25)   # primero sale la anterior, luego entra la nueva
        if k_out < 1 and i > 0: song_layer(lay, SONGS[i - 1], 1 - k_out, alpha, t)
        if k_in > 0: song_layer(lay, song, k_in, alpha, t)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.45)))
    fr.alpha_composite(sh); fr.alpha_composite(lay)
    for tg, *_r in (SONGS if SIGNAL else []):   # línea de luz: del cuadrito al globo, llega justo cuando cambia la isla
        if tg - LEAD <= t <= tg + 0.35:
            signal(fr, (t - (tg - LEAD)) / LEAD, 1 - ease((t - tg) / 0.35) if t > tg else 1)
    return fr

def main():
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                            '-pix_fmt', 'yuv420p', '-c:a', 'copy', OUT], stdin=subprocess.PIPE)
    n = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = n / FPS
        if T_ON <= t <= T_OFF:
            buf = frame(Image.frombytes('RGB', (W, H), buf).convert('RGBA'), t).convert('RGB').tobytes()
        enc.stdin.write(buf); n += 1
    enc.stdin.close(); enc.wait()
    print('listo', OUT, n, 'cuadros')

if MAIN: main()
