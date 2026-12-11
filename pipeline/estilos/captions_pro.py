"""Subtítulos "pro" (blanco + rosegold, una sola letra: Inter Display Bold).
- Frases cortas en una línea, palabra por palabra al ritmo de la voz.
- Palabras clave en rosegold; momentos "hero" con la palabra clave grande.
- Posición según la toma (entre cara y globo, debajo de la cara, arriba en la demo...).
Uso: python3 captions_pro.py video.mp4 words.json salida.mp4
Los CHUNKS, ZONES y SHOTS de abajo son del reel "snow globe": cámbialos para cada video.
"""
import json, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, WORDS, OUT = sys.argv[1:4]
W, H, FPS = 1080, 1920, 30
WHITE, ROSE = (255, 255, 255), (232, 180, 168)
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
SAFE_L, SAFE_R = 60, W - 160          # derecha: íconos de Instagram
CX = (SAFE_L + SAFE_R) / 2

words = json.load(open(WORDS))
FIX = {64: 'magic', 74: 'clear plastic.', 83: 'Boom!', 163: 'about…?', 73: 'secret?'}  # errores de transcripción
for i, t in FIX.items(): words[i]['text'] = t
words[72]['text'] = 'The'

# ---- tomas (tiempos del video ya cortado) -> zona vertical del texto (centro del bloque, px) ----
SHOTS = [(0.0, 'globo_cerca'), (8.78, 'charla'), (16.12, 'compu'), (20.50, 'materiales'), (21.52, 'bowl'),
         (24.76, 'globo_medio'), (31.97, 'compu'), (43.84, 'demo'), (55.14, 'globo_cerca')]
ZONES = {'globo_cerca': 960, 'charla': 1330, 'compu': 1360, 'materiales': 560, 'bowl': 1470,
         'globo_medio': 1085, 'demo': 700}

def zone_at(t):
    z = SHOTS[0][1]
    for s, name in SHOTS:
        if t >= s: z = name
    return ZONES[z]

# ---- frases: (primera palabra, última palabra, estilo, palabras clave) ----
N, HERO, TITLE, BOOM, FINAL = 'n', 'hero', 'title', 'boom', 'final'
CHUNKS = [
    (0, 4, N, {3, 4}), (5, 9, N, {9}), (10, 14, N, set()), (15, 17, HERO, {16, 17}),
    (18, 21, N, {21}), (22, 24, N, {24}), (25, 28, N, set()), (29, 30, N, set()), (31, 34, N, set()),
    (35, 37, N, {37}), (38, 40, HERO, {40}),
    (41, 44, N, set()), (45, 48, TITLE, {47, 48}),
    (49, 51, N, {51}), (52, 57, N, set()), (58, 61, N, {60, 61}),
    (62, 65, N, {64, 65}), (66, 68, HERO, {67, 68}),
    (69, 71, N, set()), (72, 73, N, set()), (74, 74, HERO, {74}),
    (75, 80, N, set()), (81, 82, HERO, {81, 82}),
    (83, 83, BOOM, {83}), (84, 87, N, {86, 87}),
    (88, 92, N, set()), (93, 95, N, {93}), (96, 97, N, {97}), (98, 99, N, {99}),
    (100, 104, N, {104}), (105, 109, N, {107}), (110, 112, N, {112}),
    (113, 117, N, {117}), (118, 122, N, {121, 122}), (123, 128, N, set()), (129, 132, N, set()), (133, 135, N, {135}),
    (136, 138, N, {136}), (139, 141, N, {141}),
    (142, 146, N, {146}), (147, 150, HERO, {149, 150}),
    (151, 153, N, set()), (154, 157, N, {157}), (158, 161, N, {160, 161}), (162, 163, N, set()), (164, 165, N, set()),
    (166, 169, N, {168}), (170, 173, N, {171}), (174, 176, N, {176}),
    (177, 181, N, {179}), (182, 183, FINAL, {182, 183}),
]

_fonts = {}
def font(size):
    if size not in _fonts: _fonts[size] = ImageFont.truetype(FONT, size)
    return _fonts[size]

def layout(chunk):
    """lista de líneas; cada línea = lista de (índice_palabra, texto, tamaño, color)."""
    a, b, style, kw = chunk
    toks = [(i, words[i]['text'], ROSE if i in kw else WHITE) for i in range(a, b + 1)]
    if style == N:
        return [[(i, t, 68, c) for i, t, c in toks]]
    if style == BOOM:
        return [[(i, t, 230, WHITE) for i, t, c in toks]]
    if style == TITLE:   # "how I / made it."
        return [[(i, t, 120, WHITE) for i, t, c in toks if i not in kw], [(i, t, 130, ROSE) for i, t, c in toks if i in kw]]
    big = 210 if style == FINAL else 150
    small = [(i, t, 68, WHITE) for i, t, c in toks if i not in kw]
    large = [(i, t, big, ROSE) for i, t, c in toks if i in kw]
    return [l for l in (small, large) if l]

def fit(lines):
    """reduce cada línea para que quepa en la zona segura."""
    out = []
    for line in lines:
        wd = sum(font(s).getlength(t + ' ') for _, t, s, _ in line) - font(line[-1][2]).getlength(' ')
        k = min(1.0, (SAFE_R - SAFE_L) / wd)
        out.append([(i, t, max(30, int(s * k)), c) for i, t, s, c in line])
    return out

def chunk_times(ci):
    a, b = CHUNKS[ci][0], CHUNKS[ci][1]
    start = words[a]['start'] - 0.06
    end = words[b]['end'] + 0.5
    if ci + 1 < len(CHUNKS): end = min(end, words[CHUNKS[ci + 1][0]]['start'] - 0.06)
    if CHUNKS[ci][2] == FINAL: end = 99
    return start, max(end, words[b]['end'] + 0.12)

TIMES = [chunk_times(i) for i in range(len(CHUNKS))]
for i in range(len(TIMES) - 1):  # nunca dos frases a la vez
    nxt = TIMES[i + 1][0]
    if TIMES[i][1] > nxt: TIMES[i] = (TIMES[i][0], nxt)
LAYOUTS = [fit(layout(c)) for c in CHUNKS]

def ease_out(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

def draw_chunk(ci, t):
    lines = LAYOUTS[ci]; style = CHUNKS[ci][2]; s0, e0 = TIMES[ci]
    out_a = min(1, (e0 - t) / 0.08)
    heights = [max(font(s).getmetrics()[0] + font(s).getmetrics()[1] for _, _, s, _ in l) for l in lines]
    gaps = [int(h * (0.86 if i else 1)) for i, h in enumerate(heights)]
    total = sum(int(h * 0.92) for h in heights)
    y = zone_at(s0 + 0.1) - total / 2
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for li, line in enumerate(lines):
        lw = sum(font(s).getlength(tx + ' ') for _, tx, s, _ in line) - font(line[-1][2]).getlength(' ')
        x = CX - lw / 2
        lh = heights[li]
        for i, tx, s, col in line:
            f = font(s); ws = words[i]['start']
            p = ease_out((t - ws + 0.02) / 0.14)
            if style in (HERO, FINAL, BOOM) and s > 100: p = ease_out((t - ws + 0.02) / 0.10)
            if p > 0:
                a = int(255 * p * out_a)
                dy = (1 - p) * (18 if s < 100 else 40)
                base = y + (lh - (f.getmetrics()[0] + f.getmetrics()[1]))
                if s > 100 and p < 1:  # palabra grande: entra con escala
                    sc = 0.75 + 0.25 * p + 0.06 * math.sin(p * math.pi)
                    tw = f.getlength(tx); img = Image.new('RGBA', (int(tw) + 20, s + 60), (0, 0, 0, 0))
                    ImageDraw.Draw(img).text((10, 10), tx, font=f, fill=col + (a,))
                    img = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
                    layer.alpha_composite(img, (int(x + tw / 2 - img.width / 2), int(base + s / 2 - img.height / 2 + 10)))
                else:
                    d.text((x, base + dy), tx, font=f, fill=col + (a,))
            x += f.getlength(tx + ' ')
        y += int(lh * 0.92)
    return layer

def shadow(layer):
    a = layer.split()[3]
    sh = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * 0.8))))
    tight = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    tight.putalpha(a.filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.45)))
    sh.alpha_composite(tight); sh.alpha_composite(layer)
    return sh

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium',
                        '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = n / FPS
    frame = Image.frombuffer('RGB', (W, H), buf).convert('RGBA')
    for ci, (s0, e0) in enumerate(TIMES):
        if s0 <= t < e0:
            lay = draw_chunk(ci, t)
            if CHUNKS[ci][2] == BOOM:  # pequeño temblor en Boom!
                k = max(0, 1 - (t - s0) / 0.35)
                lay = lay.transform(lay.size, Image.AFFINE, (1, 0, math.sin(t * 90) * 10 * k, 0, 1, 0))
            frame.alpha_composite(shadow(lay))
    enc.stdin.write(frame.convert('RGB').tobytes()); n += 1
enc.stdin.close(); enc.wait(); dec.wait()
print('listo', OUT)
