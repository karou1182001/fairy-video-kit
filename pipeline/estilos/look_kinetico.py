"""Look 1 (ref. kinético): texto palabra por palabra, B&W -> color, palabra gigante DETRÁS de la cabeza, palabra en arco.
Uso: python3 look_kinetico.py entrada_30fps.mp4 salida.mp4 models/modnet.onnx
Los textos y tiempos (WORDS, BEHIND, ARCH, CUTS) son de un reel de ejemplo: cámbialos para cada video."""
import math, subprocess, sys
import numpy as np, cv2, onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, OUT, MODEL = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS = 1080, 1920, 30
VINO, ROSA, BLUSH, CREAM = (101, 23, 26), (240, 130, 196), (235, 209, 216), (255, 214, 213)
F = '/usr/share/fonts/opentype/inter/'
BLACK = F + 'InterDisplay-Black.otf'
BOLD = F + 'InterDisplay-Bold.otf'
SEMI = F + 'Inter-SemiBold.otf'
SERIF_IT = '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'

def font(p, s):
    try: return ImageFont.truetype(p, s)
    except OSError: return ImageFont.truetype(BLACK, s)

def text_img(txt, fpath, size, fill, shadow=True, tracking=0, lines_gap=0.86):
    """RGBA image of (multi-line) text, tight leading, optional soft shadow."""
    f = font(fpath, size)
    lines = txt.split('\n')
    asc, desc = f.getmetrics()
    lh = int(size * lines_gap)
    widths = [f.getlength(l) + tracking * max(len(l) - 1, 0) for l in lines]
    w, h = int(max(widths)) + 40, lh * (len(lines) - 1) + asc + desc + 40
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = 20
        for ch in l:
            d.text((x, 20 + i * lh), ch, font=f, fill=fill)
            x += f.getlength(ch) + tracking
    if shadow:
        a = im.split()[3].filter(ImageFilter.GaussianBlur(7))
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: min(255, int(v * 0.9))))
        sh.alpha_composite(im); im = sh
    return im

def pop(t, dur=0.18):
    """scale for a pop-in with a small overshoot."""
    if t <= 0: return 0
    if t >= dur * 2: return 1
    x = t / dur
    return 1 + 0.12 * math.sin(x * math.pi) if x > 1 else 0.55 + 0.57 * x

def paste(frame, im, cx, cy, scale=1.0, alpha=1.0, rot=0):
    if scale <= 0.01 or alpha <= 0.01: return
    if scale != 1: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    frame.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

# ---------- timeline (output seconds) ----------
# A 0-2 B&W hook | B 2-4 | C 4-6.2 reveal | D 6.2-8.7 slow-mo flip | E 8.7-13.7 face | F 13.7-15.9 walk away
WORDS = []  # (start, end, image, cx, cy, rot)
def word(s, e, txt, fp, size, fill, cx, cy, rot=0, **kw):
    WORDS.append((s, e, text_img(txt, fp, size, fill, **kw), cx, cy, rot))

# Ref 2 style: small, lowercase, white, one phrase at a time, mid-frame
CAP = dict(fp=SEMI, size=56, fill=(255, 255, 255))
def cap(s, e, txt, cy=1180): word(s, e, txt, CAP['fp'], CAP['size'], CAP['fill'], 480, cy)
cap(0.10, 1.00, 'pov: por fin cerré el laptop')
cap(1.00, 2.00, 'y me fui al salón')
cap(2.05, 3.10, 'le dije a mi stylist:')
# Ref 1 style: big kinetic word in brand color
word(3.05, 4.00, 'sorpréndeme', BLACK, 150, ROSA, 480, 1050, rot=4, shadow=True)
cap(4.10, 5.10, 'y pues…', cy=1250)
# Ref 2 "how i made it" style: stacked bold title, then ref-1 word-by-word in alternating spots
word(6.25, 6.85, 'new', BLACK, 230, (255, 255, 255), 300, 520, rot=-5)
word(6.75, 7.45, 'hair', BLACK, 230, ROSA, 640, 720, rot=4)
word(7.45, 8.05, 'new', BLACK, 230, (255, 255, 255), 330, 1150, rot=3)
word(7.95, 8.70, 'era', BLACK, 260, ROSA, 620, 1330, rot=-4)
# F: tagline (brand), soft serif italic + bold
word(13.85, 15.90, 'be your own', SERIF_IT, 92, CREAM, 470, 1080)
word(14.25, 15.90, 'fairy godmother', BLACK, 118, ROSA, 470, 1200)

BEHIND = (8.75, 11.60)      # giant word behind her head (ref 1 "EL MOMENTO")
ARCH = (11.55, 13.70)       # arched word around her head (ref 1 "acompáñanos")
behind_img = text_img('GLOW\nUP', BLACK, 340, VINO, shadow=False, tracking=-12, lines_gap=0.80)
LABEL = (4.95, 6.15)        # ref 2 object labels ("dome", "scissors & tape")
label_img = text_img('el reveal ✦', BOLD, 64, (255, 255, 255))
label_img = text_img('el reveal', BOLD, 66, (255, 255, 255))

# ---------- segmentation ----------
sess = ort.InferenceSession(MODEL)
def person_mask(rgb):
    x = cv2.resize(rgb, (288, 512), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    x = ((x - 0.5) / 0.5).transpose(2, 0, 1)[None]
    m = sess.run(None, {'input': x})[0][0, 0]
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)

def head_pos(m):
    """top of head + center x of the main subject (right 60% of frame; left is the mirror)."""
    sub = m[:, int(W * 0.35):] > 0.5
    rows = np.where(sub.sum(1) > 25)[0]
    if len(rows) == 0: return None
    top = rows[0]
    band = sub[top:top + 260]
    xs = np.where(band.any(0))[0]
    return top, int(W * 0.35) + int(xs.mean())

def arch_layer(text, cx, cy, radius, size, fill, t):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    f = font(BLACK, size)
    total = sum(f.getlength(c) for c in text) + 4 * len(text)
    ang_span = total / radius
    a = -math.pi / 2 - ang_span / 2
    n_vis = len(text) * min(1, t / 0.5)  # letters appear one by one
    for i, ch in enumerate(text):
        cw = f.getlength(ch) + 4
        mid = a + cw / 2 / radius
        a += cw / radius
        if i >= n_vis: break
        ci = Image.new('RGBA', (size * 2, size * 2), (0, 0, 0, 0))
        ImageDraw.Draw(ci).text((size, size), ch, font=f, fill=fill, anchor='mm')
        ci = ci.rotate(-math.degrees(mid + math.pi / 2), resample=Image.BICUBIC)
        x, y = cx + radius * math.cos(mid), cy + radius * math.sin(mid)
        layer.alpha_composite(ci, (int(x - size), int(y - size)))
    return layer

def sparkle(d, x, y, r, col):
    pts = [(x, y - r), (x + r * .22, y - r * .22), (x + r, y), (x + r * .22, y + r * .22),
           (x, y + r), (x - r * .22, y + r * .22), (x - r, y), (x - r * .22, y - r * .22)]
    d.polygon(pts, fill=col)

# ---------- render loop ----------
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
CUTS = [2.0, 4.0, 6.2, 8.7, 13.7]
smooth_m, head = None, None
i = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = i / FPS
    rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()

    # punch-in zoom on every cut (ref 1 jump-cut energy), slow push on the face segment
    z = 1.0
    for c in CUTS:
        if 0 <= t - c < 0.25: z = max(z, 1.10 - 0.10 * (t - c) / 0.25)
    if 8.7 <= t < 13.7: z *= 1.0 + 0.06 * (t - 8.7) / 5.0
    if z > 1.001:
        M = cv2.getRotationMatrix2D((W / 2, H * 0.42), 0, z)
        rgb = cv2.warpAffine(rgb, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    # B&W opening, colour pops on the first cut (ref 1)
    if t < 2.0:
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        g = cv2.convertScaleAbs(g, alpha=1.15, beta=-12)
        rgb = np.dstack([g] * 3)
    elif t < 2.12:  # tiny flash on the colour pop
        rgb = cv2.addWeighted(rgb, 0.6, np.full_like(rgb, 255), 0.4, 0)

    frame = Image.fromarray(rgb).convert('RGBA')

    in_behind = BEHIND[0] <= t < BEHIND[1]
    in_arch = ARCH[0] <= t < ARCH[1]
    if in_behind or in_arch:
        m = person_mask(rgb)
        smooth_m = m if smooth_m is None else 0.5 * smooth_m + 0.5 * m
        hp = head_pos(smooth_m)
        if hp: head = hp if head is None else (int(0.8 * head[0] + 0.2 * hp[0]), int(0.8 * head[1] + 0.2 * hp[1]))

    if in_behind:
        lt = t - BEHIND[0]
        s = 0.85 + 0.15 * min(1, lt / 0.35) + 0.02 * lt
        a = min(1, lt / 0.2) * min(1, (BEHIND[1] - t) / 0.2)
        cy = (head[0] + 110) if head else 640
        hw = behind_img.width * s / 2
        cx = min(max(head[1] if head else W / 2, hw + 30), W - 140 - hw)
        txt = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        paste(txt, behind_img, cx, cy, s, a)
        under = frame.copy(); under.alpha_composite(txt)
        mm = np.clip((smooth_m - 0.15) / 0.7, 0, 1)[..., None]
        fr = np.asarray(frame).astype(np.float32); un = np.asarray(under).astype(np.float32)
        frame = Image.fromarray((un * (1 - mm) + fr * mm).astype(np.uint8), 'RGBA')

    if in_arch and head:
        lt = t - ARCH[0]
        r = 330
        cx, cy = head[1], head[0] + r - 60
        frame.alpha_composite(arch_layer('season 2 loading', cx, cy, r, 84, ROSA + (255,), lt))
        d = ImageDraw.Draw(frame)
        for k, (dx, dy, rr) in enumerate([(-300, -40, 34), (290, 10, 26), (-210, 180, 20), (250, 220, 30), (40, -150, 22)]):
            tw = 0.5 + 0.5 * math.sin(lt * 7 + k * 1.7)
            if lt > 0.15 * k: sparkle(d, cx + dx, cy - r + 120 + dy, rr * (0.6 + 0.6 * tw), CREAM + (int(255 * (0.4 + 0.6 * tw)),))

    if LABEL[0] <= t < LABEL[1]:
        lt = t - LABEL[0]
        paste(frame, label_img, 300, 420, pop(lt))
        d = ImageDraw.Draw(frame)
        d.line([(300, 470), (470, 560)], fill=(255, 255, 255, int(255 * min(1, lt / 0.2))), width=5)

    for s, e, im, cx, cy, rot in WORDS:
        if s <= t < e:
            a = min(1, (e - t) / 0.08)
            paste(frame, im, cx, cy, pop(t - s), a, rot)

    enc.stdin.write(np.asarray(frame.convert('RGB')).tobytes())
    i += 1
    if i % 60 == 0: print(f'{t:.1f}s', flush=True)
enc.stdin.close(); enc.wait(); dec.wait()
print('frames', i)
