"""Look 2 (ref. tutorial de cine): color oscuro y cálido + viñeta + grano, pantallas web arriba con el video deslizándose abajo,
captions pequeñas, título "how i made it" y palabra gigante detrás de la cabeza.
Uso: python3 look_tutorial.py entrada_30fps.mp4 salida.mp4 models/modnet.onnx carpeta_de_pantallas/
Las pantallas salen de pantallas/ (node shoot.js) o de capturas reales de tu pantalla.
Los textos y tiempos (ITEMS, SCREENS, BEHIND, CUTS) son de un reel de ejemplo: cámbialos para cada video."""
import math, subprocess, sys, os
import numpy as np, cv2, onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, OUT, MODEL, SCR = sys.argv[1:5]
W, H, FPS = 1080, 1920, 30
VINO, ROSE, ROSE_D, CREAM, WHITE = (101, 23, 26), (232, 180, 168), (201, 139, 130), (243, 221, 212), (255, 255, 255)
F = '/usr/share/fonts/opentype/inter/'
BLACK, BOLD, SEMI = F + 'InterDisplay-Black.otf', F + 'InterDisplay-Bold.otf', F + 'Inter-SemiBold.otf'
SERIF_IT = '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'

def text_img(txt, fp, size, fill, shadow=0.9, tracking=0, gap=0.86, pill=None):
    f = ImageFont.truetype(fp, size)
    lines = txt.split('\n'); asc, desc = f.getmetrics(); lh = int(size * gap)
    ws = [sum(f.getlength(c) + tracking for c in l) - tracking for l in lines]
    pad = 20 + (int(size * 0.45) if pill else 0)
    w, h = int(max(ws)) + 2 * pad, lh * (len(lines) - 1) + asc + desc + 2 * pad - (int(size * .25) if pill else 0)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if pill: d.rounded_rectangle([20, 20, w - 20, h - 20], radius=(h - 40) // 2, fill=pill)
    for i, l in enumerate(lines):
        x = pad
        for c in l:
            d.text((x, pad - (int(size * .12) if pill else 0) + i * lh), c, font=f, fill=fill); x += f.getlength(c) + tracking
    if shadow:
        a = im.split()[3].filter(ImageFilter.GaussianBlur(8))
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: min(255, int(v * shadow))))
        sh.alpha_composite(im); im = sh
    return im

def pop(t, dur=0.16):
    if t <= 0: return 0
    if t >= dur * 2: return 1
    x = t / dur
    return 1 + 0.10 * math.sin(x * math.pi) if x > 1 else 0.6 + 0.5 * x

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)

def paste(frame, im, cx, cy, scale=1.0, alpha=1.0, rot=0, anchor='c'):
    if scale <= 0.01 or alpha <= 0.01: return
    if scale != 1: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1: im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    x = cx - im.width / 2 if anchor == 'c' else cx
    frame.alpha_composite(im, (int(x), int(cy - im.height / 2)))

# ---------------- timeline ----------------
ITEMS = []
def add(s, e, im, cx, cy, rot=0, anchor='c'): ITEMS.append((s, e, im, cx, cy, rot, anchor))
def cap(s, e, txt, cy=1440):  # ref 2: small, lowercase, white, one phrase at a time
    add(s, e, text_img(txt, SEMI, 50, WHITE), 470, cy)
def kin(s, e, txt, size, col, cx, cy, rot=0):  # ref 1: bold, tight, lowercase
    add(s, e, text_img(txt, BLACK, size, col, tracking=-size * 0.045), cx, cy, rot)

cap(0.10, 1.05, 'hice mi propia página web')
cap(1.05, 2.00, 'en una sola tarde')
kin(1.15, 2.00, 'con claude', 150, ROSE, 460, 1250, rot=-3)
# ref 2 chapter title "how i made it" — in ref 1's lettering
add(2.05, 3.60, text_img('how i', BLACK, 190, WHITE, tracking=-9, gap=0.8), 90, 470, anchor='l')
add(2.30, 3.60, text_img('made it', BLACK, 190, ROSE, tracking=-9, gap=0.8), 90, 640, anchor='l')
cap(3.70, 6.15, 'primero le conté mi idea a claude')
cap(6.25, 8.65, 'y me armó todo el código')
cap(11.05, 13.65, 'y así quedó… toda mía')
add(13.85, 15.90, text_img('be your own', SERIF_IT, 92, CREAM), 470, 1060)
kin(14.20, 15.90, 'fairy godmother', 124, ROSE, 470, 1180)
cap(14.60, 15.90, 'tutorial completo en mi perfil ✦'.replace(' ✦', ''), cy=1440)

BEHIND = (8.72, 11.0)
behind_img = text_img("it's\nlive", BLACK, 400, ROSE, shadow=0, tracking=-20, gap=0.78)
label_img = text_img('mi landing', BOLD, 48, CREAM, shadow=0.5, pill=VINO + (255,))

# screens (ref 2): shown in the top of the frame while the footage slides down
SCREENS = [(3.60, 6.20, 'chat'), (6.20, 8.70, 'code'), (11.00, 13.70, 'land')]
SHIFT = 560
SCALE = 0.86
def load(n): return Image.open(os.path.join(SCR, n)).convert('RGBA')
chat = [load(f'chat_{i:02d}.png') for i in range(21)]
code = load('code.png')
land = [load(f'land_{i:02d}.png') for i in range(11)]
def screen_img(kind, lt):
    if kind == 'chat': return chat[min(20, max(0, int((lt - 0.1) / 0.11)))]
    if kind == 'land': return land[min(10, max(0, int((lt - 0.4) / 0.19)))]
    im = code.copy()  # code appears line by line
    reveal = 150 + int(ease((lt - 0.1) / 1.6) * 770)
    a = np.asarray(im).copy(); a[reveal:, 330:, 3] = 0
    return Image.fromarray(a, 'RGBA')

def shift_amount(t):
    v = 0
    for s, e, _ in [(3.60, 8.70, 0), (11.0, 13.70, 0)]:
        v = max(v, ease((t - s) / 0.35) * ease((e - t) / 0.35))
    return int(SHIFT * v)

# ---------------- grade ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - 0.55 * np.clip((((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.45) / (H * 0.6)) ** 2), 0, 1) ** 1.4
vig = vig[..., None]
rng = np.random.default_rng(7)
def grade(rgb):
    x = rgb.astype(np.float32) / 255.0
    x = x ** 1.35 * 0.78                                # darker, crushed mids
    g = x.mean(2, keepdims=True); x = g + (x - g) * 0.82  # a bit desaturated
    x = x * np.array([1.05, 0.96, 0.92], np.float32)     # warm, wine-ish
    x = x * vig
    x = x + rng.standard_normal((H, W, 1), np.float32) * 0.018  # film grain
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)

sess = ort.InferenceSession(MODEL)
def person_mask(rgb):
    x = cv2.resize(rgb, (288, 512), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    m = sess.run(None, {'input': ((x - 0.5) / 0.5).transpose(2, 0, 1)[None]})[0][0, 0]
    return cv2.resize(m, (W, H))
def head_pos(m):
    sub = m[:, int(W * 0.35):] > 0.5; rows = np.where(sub.sum(1) > 25)[0]
    if len(rows) == 0: return None
    xs = np.where(sub[rows[0]:rows[0] + 260].any(0))[0]
    return rows[0], int(W * 0.35) + int(xs.mean())

top_fade = np.clip(np.linspace(1, 0, 300), 0, 1)[:, None, None].astype(np.float32)

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
CUTS = [2.0, 4.0, 6.2, 8.7, 13.7]
sm, head, i = None, None, 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = i / FPS
    rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    z = 1.0
    for c in CUTS:
        if 0 <= t - c < 0.25: z = max(z, 1.08 - 0.08 * (t - c) / 0.25)
    if 8.7 <= t < 11.0: z *= 1 + 0.05 * (t - 8.7) / 2.3
    if z > 1.001:
        rgb = cv2.warpAffine(rgb, cv2.getRotationMatrix2D((W / 2, H * 0.42), 0, z), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    in_behind = BEHIND[0] <= t < BEHIND[1]
    if in_behind:
        m = person_mask(rgb); sm = m if sm is None else 0.5 * sm + 0.5 * m
        hp = head_pos(sm)
        if hp: head = hp if head is None else (int(.8 * head[0] + .2 * hp[0]), int(.8 * head[1] + .2 * hp[1]))
    g = grade(rgb)
    if t < 0.35: g = (g * (t / 0.35)).astype(np.uint8)  # fade in from black
    sh = shift_amount(t)
    if sh:
        out = np.zeros_like(g); out[sh:] = g[:H - sh]
        n = min(300, H - sh); out[sh:sh + n] = (out[sh:sh + n] * (1 - top_fade[:n])).astype(np.uint8)
        g = out
    frame = Image.fromarray(g).convert('RGBA')

    if in_behind:
        lt = t - BEHIND[0]
        s = 0.88 + 0.12 * ease(lt / 0.3) + 0.02 * lt
        a = min(1, lt / 0.15) * min(1, (BEHIND[1] - t) / 0.15)
        hw = behind_img.width * s / 2
        cx = min(max(head[1] if head else W / 2, hw + 30), W - 140 - hw)
        cy = (head[0] + 30) if head else 560
        txt = Image.new('RGBA', (W, H), (0, 0, 0, 0)); paste(txt, behind_img, cx, cy, s, a)
        under = frame.copy(); under.alpha_composite(txt)
        mm = np.clip((sm - 0.15) / 0.7, 0, 1)[..., None]
        frame = Image.fromarray((np.asarray(under, np.float32) * (1 - mm) + np.asarray(frame, np.float32) * mm).astype(np.uint8), 'RGBA')

    for s, e, kind in SCREENS:
        if s <= t < e:
            lt = t - s
            first = not any(e2 == s for _, e2, _ in SCREENS)
            last = not any(s2 == e for s2, _, _ in SCREENS)
            a = (ease(lt / 0.3) if first else min(1, lt / 0.12)) * (ease((e - t) / 0.3) if last else 1)
            yo = (1 - ease(lt / 0.35)) * -60 if first else 0
            paste(frame, screen_img(kind, lt), W / 2, 250 + 430 * SCALE + yo, SCALE * (0.97 + 0.03 * ease(lt / 0.4)), a)
            if kind == 'land' and lt > 0.6:
                paste(frame, label_img, 800, 925, pop(lt - 0.6), min(1, (e - t) / 0.15), rot=-4)

    for s, e, im, cx, cy, rot, anc in ITEMS:
        if s <= t < e:
            paste(frame, im, cx, cy, pop(t - s), min(1, (e - t) / 0.08), rot, anc)

    enc.stdin.write(np.asarray(frame.convert('RGB')).tobytes())
    i += 1
enc.stdin.close(); enc.wait(); dec.wait(); print('frames', i)
