"""Reemplaza la toma de los materiales (reel "snow globe") por la toma nueva.

Misma duración que la original, color tipo película (más oscuro, cálido, contraste suave,
viñeta, brillo de la pantalla del iPad como fuente de luz, grano fino) y los nombres de
los materiales al ladito, delicados: punto + línea fina + texto Inter Light en blanco.
Las etiquetas siguen el pequeño movimiento de la cámara. Se queda el audio original.

Uso: python3 materiales_snowglobe.py base.mp4 toma_nueva.mov salida.mp4
"""
import subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE, CLIP, OUT = sys.argv[1:4]
W, H, FPS = 1080, 1920, 30
F0, F1 = 614, 646              # cuadros de la toma original (20.467–21.533 s)
CLIP_T0 = 2.60                 # de dónde se toma el pedazo de la toma nueva (la isla quieta)
GRADE = ("crop=iw:iw*16/9,scale=1080:1920:flags=lanczos,hqdn3d=2:2:3:3,"
         "eq=brightness=0.03:contrast=1.10:saturation=0.95:gamma=1.08,"
         "colorbalance=rs=0.07:gs=0.02:bs=-0.08:rm=0.10:gm=0.03:bm=-0.08:rh=0.05:gh=0.02:bh=-0.04,"
         "curves=master='0/0.02 0.25/0.24 0.6/0.64 1/0.97'")   # más luz y más cálido (amarillito): que se vean los de abajo
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Medium.otf', 36)   # un poco más gruesita: para pausar y leer
# (texto, punto sobre el objeto, posición del texto, alineación) en el primer cuadro
LABELS = [('iPad with\nyour video/app', (330, 640),  (110, 720),  'l'),   # debajo del caption "You would need…"
          ('glass bowl',          (930, 980),  (820, 860),  'l'),
          ('tape',                (150, 1180), (70, 1290),  'l'),
          ('clear plastic sheet', (330, 1345), (70, 1400),  'l'),
          ('scissors',            (640, 1640), (700, 1520), 'l')]

n = F1 - F0
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(CLIP_T0), '-i', CLIP, '-frames:v', str(n), '-vf', GRADE, '-r', str(FPS),
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
frames = [np.frombuffer(raw[i * W * H * 3:(i + 1) * W * H * 3], np.uint8).reshape(H, W, 3) for i in range(n)]

# movimiento de cámara (traslación) respecto al primer cuadro
g0 = cv2.cvtColor(frames[0], cv2.COLOR_RGB2GRAY).astype(np.float32)
shift = [(0.0, 0.0)]
for f in frames[1:]:
    (dx, dy), _ = cv2.phaseCorrelate(g0, cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32)); shift.append((dx, dy))

# luz de película: la pantalla del iPad ilumina, las esquinas de abajo caen a sombra
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
light = 0.86 + 0.32 * np.exp(-(((xx - 430) / 800) ** 2 + ((yy - 420) / 1300) ** 2))   # la pantalla ilumina, pero abajo también se ve
light = np.clip(light, 0, 1.08)[..., None]
rng = np.random.default_rng(3)

def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def grade(f):
    x = f.astype(np.float32) * light
    lum = x.mean(2)
    bright = np.where(lum[..., None] > 175, x, 0).astype(np.uint8)
    bloom = cv2.GaussianBlur(bright, (0, 0), 22).astype(np.float32)
    x = 255 - (255 - x) * (255 - bloom * 0.45) / 255          # brillo suave (screen)
    x += rng.normal(0, 3.2, x.shape[:2])[..., None]          # grano fino
    return np.clip(x, 0, 255).astype(np.uint8)

def labels(img, k, dx, dy):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, (txt, (px, py), (tx, ty), al) in enumerate(LABELS):
        a = ease((k - 0.06 * i) / 0.25)
        if a <= 0: continue
        px, py, tx, ty = px + dx, py + dy, tx + dx, ty + dy
        A = int(235 * a)
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(255, 255, 255, A))
        ex, ey = (tx - 12, ty + 22)
        d.line([(px, py), (px + (ex - px) * a, py + (ey - py) * a)], fill=(255, 255, 255, int(170 * a)), width=2)
        d.multiline_text((tx, ty + (1 - a) * 8), txt, font=FONT, fill=(255, 255, 255, A), spacing=6)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.6)))
    img.alpha_composite(sh); img.alpha_composite(lay)

new = []
for i, f in enumerate(frames):
    im = Image.fromarray(grade(f)).convert('RGBA'); labels(im, i / FPS, *shift[i]); new.append(im.convert('RGB').tobytes())

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', BASE, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-i', BASE, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                        '-pix_fmt', 'yuv420p', '-c:a', 'copy', OUT], stdin=subprocess.PIPE)
k = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    enc.stdin.write(new[k - F0] if F0 <= k < F1 else buf); k += 1
enc.stdin.close(); enc.wait()
print('listo', OUT, 'cámara se movió máx', round(max(abs(a) + abs(b) for a, b in shift), 1), 'px')
