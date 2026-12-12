"""Reemplaza la toma de los materiales (reel "snow globe") por la toma nueva.

Misma duración que la original, con los mismos colores que las otras tomas (se iguala el
tono y la temperatura en Lab con tomas vecinas; el brillo casi no se toca) y los nombres de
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
GRADE = "crop=iw:iw*16/9,scale=1080:1920:flags=lanczos,hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.55:5:5:0"   # 4K → 1080 nítido y limpio
REF_T = [17.5, 19.0, 22.0, 23.0, 38.0]   # tomas vecinas: los colores se igualan a estas
LUM_MATCH = 0.25                          # el brillo solo se acerca un poco (que se vean los materiales de abajo)
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Medium.otf', 34)   # un poco más gruesita: para pausar y leer
# (texto, punto sobre el objeto, posición del texto, alineación) en el primer cuadro
LABELS = [('iPad with\nyour video/app', (770, 470),  (805, 440),  'l'),   # en la madera, a la derecha del iPad (se lee mejor que sobre la nieve)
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

def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

def lab_stats(imgs):
    L = np.concatenate([cv2.cvtColor(i, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32) for i in imgs])
    return L.mean(0), L.std(0)
def grab_ref(t):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', BASE, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(H, W, 3)
RM, RS = lab_stats([grab_ref(t) for t in REF_T])
CM, CS = lab_stats(frames[::4])
TM = np.array([CM[0] + (RM[0] - CM[0]) * LUM_MATCH, RM[1], RM[2]])          # tono y temperatura de las otras tomas
TS = np.array([CS[0], CS[1] + (RS[1] - CS[1]) * 0.8, CS[2] + (RS[2] - CS[2]) * 0.8])
def grade(f):
    x = cv2.cvtColor(f, cv2.COLOR_RGB2LAB).astype(np.float32)
    x = (x - CM) / np.maximum(CS, 1e-3) * TS + TM
    return cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)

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
