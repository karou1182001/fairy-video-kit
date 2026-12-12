"""Subtítulos "pro": una sola letra (Inter Display Bold), blanco + rosegold en palabras clave.

Reglas (aprendidas con el reel "snow globe"):
- Texto palabra por palabra, alineado al guion corregido por ella (pipeline/alinear_guion.py).
- Tamaños para Instagram: normal 54 px, palabra grande máx. ~96 px. Nada en los 285 px de arriba,
  bajo 1520 px ni en los 160 px de la derecha.
- NUNCA sobre su cara ni sobre la isla: se detectan en cada frase (MediaPipe + brillo/color)
  y el texto va al espacio libre más cercano a la zona preferida de la toma.
- Se reservan los espacios de las pantallas que se agregan después (web de Claude, diagrama, celular).

Uso: python3 captions_pro.py video.mp4 words.json salida.mp4 [--preview hoja.jpg]   (salida "-" = solo hoja)
CHUNKS, SHOTS y RESERVED son del reel "snow globe": cámbialos para cada video.
"""
import json, math, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, WORDS, OUT = sys.argv[1:4]
PREVIEW = sys.argv[sys.argv.index('--preview') + 1] if '--preview' in sys.argv else None
W, H, FPS = 1080, 1920, 30
WHITE, ROSE = (255, 255, 255), (232, 180, 168)
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
TOP, BOTTOM, LEFT, RIGHT = 285, 1520, 60, W - 160
SIZE_N, SIZE_BIG, SIZE_BOOM, SIZE_FINAL = 54, 92, 120, 104
FACE_MODEL = '/home/user/fairy-video-kit/models/face_landmarker.task'

words = json.load(open(WORDS))

# ---- tomas del corte (segundos) y zona preferida (centro y del texto) ----
SHOTS = [(0.0, 'globo_cerca'), (8.79, 'charla'), (16.13, 'compu'), (20.55, 'materiales'), (21.53, 'bowl'),
         (24.87, 'globo_medio'), (32.63, 'compu'), (44.50, 'demo'), (55.82, 'globo_cerca')]
PREF = {'globo_cerca': 960, 'charla': 1330, 'compu': 1360, 'materiales': 560, 'bowl': 1420,
        'globo_medio': 1060, 'demo': 560}
ISLAND_SHOTS = {'globo_cerca', 'globo_medio', 'demo'}
HIDE = {21,   # "45 degrees" no sale como caption: lo dice el diagrama de 45° (diagrama_45.py)
        17,   # "You would need…": en esa toma se leen los materiales
        13, 14, 31, 32, 33, 34, 35}   # prompts dichos en voz alta: ya se escriben en la pantalla de Claude (claude_pantalla.py)
CX_CHUNK = {8: 560}   # "It's December." centrado sobre ella
PREF_CHUNK = {20: 330, 21: 360}   # "You have to put it at / 45 degrees": arriba, sobre la cabeza (abajo va el diagrama)

def shot_at(t):
    z = SHOTS[0][1]
    for s, n in SHOTS:
        if t >= s: z = n
    return z

# ---- espacios reservados para pantallas (se agregan después) ----
# (desde palabra, hasta palabra, caja reservada x0,y0,x1,y1, banda x del texto, y fija o None)
RESERVED = [
    # web de Claude arriba. Mientras la pantalla no exista, y=None (texto bajo la cara);
    # cuando se agregue y el video baje, poner y=990 (justo debajo de la pantalla).
    (49, 68, (0, 0, W, 950), (LEFT, RIGHT), 1000),    # pantalla de Claude arriba (claude_pantalla.py): texto justo debajo
    (137, 151, (0, 0, W, 950), (LEFT, RIGHT), 1000),
    (76, 83, (260, 720, W, 1270), (LEFT, RIGHT), None),  # diagrama de 45° sobre el globo (diagrama_45.py)
    (155, 174, (40, 280, 500, 510), (500, RIGHT), 395),   # cuadrito de Spotify arriba a la izquierda (spotify_card.py); texto a su derecha
]

# ---- frases: (primera, última, estilo, palabras clave) ----
N, HERO, BOOM, FINAL = 'n', 'hero', 'boom', 'final'
CHUNKS = [
    (0, 4, N, {3, 4}), (5, 9, N, {9}), (10, 14, N, set()), (15, 17, HERO, {16, 17}),
    (18, 21, N, {21}), (22, 24, N, {24}), (25, 30, N, set()), (31, 34, N, set()),
    (35, 36, HERO, {36}), (37, 40, N, {40}),
    (41, 44, N, set()), (45, 48, HERO, {47, 48}),
    (49, 51, N, {51}), (52, 57, N, {55}), (58, 61, N, {60, 61}),
    (62, 65, N, {64, 65}), (66, 68, N, {67, 68}),
    (69, 71, N, set()), (72, 73, N, set()), (74, 75, HERO, {75}),
    (76, 81, N, set()), (82, 83, HERO, {82, 83}),
    (84, 84, BOOM, {84}), (85, 88, N, {87, 88}),
    (89, 93, N, set()), (94, 96, N, {94}), (97, 98, N, {98}), (99, 100, N, {100}),
    (101, 105, N, {105}), (106, 110, N, {108}), (111, 113, N, {113}),
    (114, 118, N, {118}), (119, 123, N, {122, 123}), (124, 129, N, set()), (130, 133, N, set()), (134, 136, N, {136}),
    (137, 139, N, {137}), (140, 142, N, {142}),
    (143, 147, N, {147}), (148, 151, N, {150, 151}),
    (152, 154, N, set()), (155, 158, N, {158}), (159, 162, N, {161, 162}), (163, 164, N, set()), (165, 166, N, set()),
    (167, 170, N, {169}), (171, 174, N, {172}), (175, 177, N, {177}),
    (178, 182, N, {180}), (183, 184, FINAL, {183, 184}),
]

_f = {}
def font(s):
    if s not in _f: _f[s] = ImageFont.truetype(FONT, s)
    return _f[s]
def width(line): return sum(font(s).getlength(t + ' ') for _, t, s, _ in line) - font(line[-1][2]).getlength(' ')
def lheight(line): return max(sum(font(s).getmetrics()) for _, _, s, _ in line)

def reserved_for(ci):
    a, b = CHUNKS[ci][:2]
    for r in RESERVED:
        if r[0] <= a <= r[1] or r[0] <= b <= r[1]: return r
    return None

def layout(ci, band):
    a, b, style, kw = CHUNKS[ci]
    toks = [(i, words[i]['text'], ROSE if i in kw else WHITE) for i in range(a, b + 1)]
    if style == N: lines = [[(i, t, SIZE_N, c) for i, t, c in toks]]
    elif style == BOOM: lines = [[(i, t, SIZE_BOOM, WHITE) for i, t, c in toks]]
    else:
        big = SIZE_FINAL if style == FINAL else SIZE_BIG
        lines = [l for l in ([(i, t, SIZE_N, WHITE) for i, t, c in toks if i not in kw],
                             [(i, t, big, ROSE) for i, t, c in toks if i in kw]) if l]
    maxw = band[1] - band[0]
    out = []
    for line in lines:   # si no cabe: partir en dos líneas (texto normal) o achicar (grande)
        if width(line) <= maxw: out.append(line); continue
        if line[0][2] == SIZE_N and len(line) > 1:
            best = min(range(1, len(line)), key=lambda k: abs(width(line[:k]) - width(line[k:])))
            for part in (line[:best], line[best:]):
                k = min(1, maxw / width(part)); out.append([(i, t, int(s * k), c) for i, t, s, c in part])
        else:
            k = maxw / width(line); out.append([(i, t, int(s * k), c) for i, t, s, c in line])
    return out

def block_size(lines):
    return max(width(l) for l in lines), sum(int(lheight(l) * 0.95) for l in lines)

def chunk_times():
    T = []
    for a, b, style, _ in CHUNKS:
        s = words[a]['start'] - 0.04
        e = 1e9 if style == FINAL else words[b]['end'] + 0.45
        T.append([s, e])
    for i in range(len(T) - 1): T[i][1] = min(T[i][1], T[i + 1][0])
    return T
TIMES = chunk_times()

# ---------------- detección de cara e isla ----------------
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
LM = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=FACE_MODEL), running_mode=vision.RunningMode.IMAGE, num_faces=2))

DUR = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC],
                           capture_output=True, text=True).stdout)

def grab(t):
    t = min(max(0, t), DUR - 0.15)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', SRC, '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3)

def face_boxes(f):
    small = np.ascontiguousarray(cv2.resize(f, (540, 960)))
    r = LM.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=small))
    out = []
    for p in r.face_landmarks:
        xs = [q.x * W for q in p]; ys = [q.y * H for q in p]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); fw, fh = x1 - x0, y1 - y0
        out.append((x0 - 0.12 * fw, y0 - 0.30 * fh, x1 + 0.12 * fw, y1 + 0.10 * fh))  # frente/pelo y mentón
    return out

def island_box(f):
    hsv = cv2.cvtColor(f, cv2.COLOR_RGB2HSV)
    m = (((hsv[..., 1] > 90) & (hsv[..., 2] > 110)) | (hsv[..., 2] > 215)).astype(np.uint8)
    m[: int(H * 0.35)] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1: return None
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    x, y, w, h, area = st[k]
    if area < 0.02 * W * H: return None
    return (x - 20, y - 40, x + w + 20, y + h + 20)

def overlap(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))

PLACE, DEBUG = [], []
for ci in range(len(CHUNKS)):
    s, e = TIMES[ci]; e = min(e, s + 4)
    res = reserved_for(ci)
    band = res[3] if res else (LEFT, RIGHT)
    lines = layout(ci, band)
    bw, bh = block_size(lines)
    cx = CX_CHUNK.get(ci, (band[0] + band[1]) / 2)
    shot = shot_at((s + e) / 2)
    forb = [res[2]] if res else []
    fixed = res is not None and res[4] is not None
    if not fixed:
        for t in (s + 0.05, (s + e) / 2, e - 0.05):
            f = grab(t)
            forb += face_boxes(f)
            if shot_at(t) in ISLAND_SHOTS:
                ib = island_box(f)
                if ib: forb.append(ib)
    if fixed:
        y = res[4]
    else:
        best = None
        for yc in range(int(TOP + bh / 2), int(BOTTOM - bh / 2) + 1, 8):
            box = (cx - bw / 2 - 24, yc - bh / 2 - 18, cx + bw / 2 + 24, yc + bh / 2 + 18)
            score = sum(overlap(box, fb) for fb in forb) * 10 + abs(yc - PREF_CHUNK.get(ci, PREF[shot]))
            if best is None or score < best[0]: best = (score, yc)
        y = best[1]
    PLACE.append((lines, cx, y, bh)); DEBUG.append(forb)

# ---------------- dibujo ----------------
def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

def draw(ci, t):
    lines, cx, yc, bh = PLACE[ci]; style = CHUNKS[ci][2]; s0, e0 = TIMES[ci]
    fade_out = min(1, (e0 - t) / 0.08)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    y = yc - bh / 2
    for line in lines:
        lh = lheight(line); x = cx - width(line) / 2
        for i, tx, s, col in line:
            f = font(s); p = ease((t - words[i]['start'] + 0.04) / 0.13)
            if p > 0:
                a = int(255 * p * fade_out)
                base = y + lh - sum(f.getmetrics())
                if s > 80 and p < 1:   # palabra grande: entra con un poco de escala
                    sc = 0.82 + 0.18 * p + 0.04 * math.sin(p * math.pi)
                    tw = f.getlength(tx); img = Image.new('RGBA', (int(tw) + 20, s + 50), (0, 0, 0, 0))
                    ImageDraw.Draw(img).text((10, 10), tx, font=f, fill=col + (a,))
                    img = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
                    layer.alpha_composite(img, (int(x + tw / 2 - img.width / 2), int(base + s / 2 - img.height / 2 + 12)))
                else:
                    d.text((x, base + (1 - p) * 12), tx, font=f, fill=col + (a,))
            x += f.getlength(tx + ' ')
        y += int(lh * 0.95)
    if style == BOOM:
        k = max(0, 1 - (t - s0) / 0.3)
        layer = layer.transform(layer.size, Image.AFFINE, (1, 0, math.sin(t * 80) * 6 * k, 0, 1, 0))
    return layer

def with_shadow(layer):
    a = layer.split()[3]
    sh = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(8)).point(lambda v: min(255, int(v * 0.8))))
    t2 = Image.new('RGBA', layer.size, (0, 0, 0, 0)); t2.putalpha(a.filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.45)))
    sh.alpha_composite(t2); sh.alpha_composite(layer); return sh

if PREVIEW:  # hoja con todas las frases (texto completo, cajas de cara/isla/reservas en rojo)
    thumbs = []
    for ci in range(len(CHUNKS)):
        s, e = TIMES[ci]; t = min(e - 0.05, words[CHUNKS[ci][1]]['end'] + 0.1)
        fr = Image.fromarray(grab(t)).convert('RGBA'); fr.alpha_composite(with_shadow(draw(ci, t)))
        dd = ImageDraw.Draw(fr)
        for b in DEBUG[ci]: dd.rectangle(b, outline=(255, 60, 60, 255), width=5)
        dd.rectangle((LEFT, TOP, RIGHT, BOTTOM), outline=(80, 200, 255, 255), width=3)
        dd.text((20, 20), f'{ci + 1:02d}  {s:.1f}s', font=font(60), fill=(255, 255, 0, 255))
        thumbs.append(fr.convert('RGB').resize((216, 384)))
    cols = 10; rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new('RGB', (cols * 216, rows * 384))
    for k, im in enumerate(thumbs): sheet.paste(im, ((k % cols) * 216, (k // cols) * 384))
    sheet.save(PREVIEW, quality=85); print('hoja', PREVIEW)
    if OUT == '-': sys.exit(0)

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium',
                        '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = n / FPS
    fr = Image.frombuffer('RGB', (W, H), buf).convert('RGBA')
    for ci, (s0, e0) in enumerate(TIMES):
        if s0 <= t < e0 and ci not in HIDE: fr.alpha_composite(with_shadow(draw(ci, t)))
    enc.stdin.write(fr.convert('RGB').tobytes()); n += 1
enc.stdin.close(); enc.wait(); dec.wait(); print('listo', OUT)
