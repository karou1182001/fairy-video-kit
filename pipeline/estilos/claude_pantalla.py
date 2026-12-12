"""Pantallita de Claude arriba, con la toma de ella bajada (reel "snow globe").

Escena 1: el prompt se escribe al ritmo de su voz y Claude responde con Pepper's ghost
y los materiales. Escena 2: el prompt largo queda fijo arriba y la respuesta baja en
scroll lento mientras dice "Claude walked me through the steps".
Las palabras del prompt dicho en voz alta no llevan caption (HIDE en captions_pro.py).

Uso: python3 claude_pantalla.py entrada.mp4 salida.mp4
"""
import math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

SRC, OUT = sys.argv[1:3]
W, H, FPS = 1080, 1920, 30
FD = '/usr/share/fonts/opentype/inter/'
CREAM, INK, MUTED, CORAL, BUB = (250, 247, 242), (40, 36, 34), (120, 112, 106), (217, 119, 87), (236, 230, 220)
SHIFT, PANEL = 520, (50, 250, 1030, 950)
def F(n, s): return ImageFont.truetype(FD + n, s)
FU, FR, FB = F('Inter-Medium.otf', 32), F('Inter-Regular.otf', 31), F('Inter-SemiBold.otf', 31)
FM = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 26)
def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def smooth(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)

# ---- escenas: tiempos del video (v14) ----
P1 = 'how do I fake an island inside a snow globe?'
R1 = [('p', "It's a magic trick called *Pepper's *ghost. You'll need:"), ('b', 'A clear glass bowl'), ('b', 'A clear plastic sheet'),
      ('b', 'An iPad or tablet'), ('b', 'A video with a black background'), ('p', 'Put the plastic at *45° above the screen.')]
P2 = ('Build an app that pulls my current Spotify song, shows a video, then goes back to the island. Each song gets its own '
      'Christmas video. It runs on an iPad under my snow globe with the pepper ghost effect.')
R2 = [('p', "Love this! Here's how to build it:"),
      ('n', "1. *Connect to Spotify. Create an app in the Spotify Developer Dashboard and log in once, so it can read what you're playing."),
      ('n', '2. *Check the current song. Every few seconds, ask the Web API\'s "currently playing" endpoint.'),
      ('n', '3. *Match songs to videos. Keep a list: song → Christmas video. Any other song goes back to the island.'),
      ('n', '4. *Play it on the iPad. A full-screen web page on a black background, with the video flipped so the reflection reads right.'),
      ('c', "const song = await getNowPlaying()\nplay(videos[song.id] ?? 'island.mp4')"),
      ('n', '5. *Back to the island. When the song ends or pauses, fade back to the island loop.'),
      ('p', 'Want me to write the full code?')]
# (inicio, fin, entra_en, prompt, escribe_desde, escribe_hasta, respuesta, responde_desde, responde_hasta, scroll_desde, scroll_hasta)
SCENES = [
    (16.13, 20.55, 16.13, P1, 16.80, 18.50, R1, 18.70, 19.70, None, None),   # toma completa: entra con el corte
    (32.63, 44.50, 35.70, P2, 35.95, 40.70, R2, 40.90, 41.50, 41.20, 44.40),  # entra deslizando con "So I need an app"
]

def wrap(txt, f, maxw, d):
    lines = [[]]
    for w in txt.split():
        if lines[-1] and d.textlength(' '.join(lines[-1] + [w]), font=f) > maxw: lines.append([])
        lines[-1].append(w)
    return [' '.join(l) for l in lines]
def star(d, x, y):
    for k in range(8):
        a = math.radians(k * 45); d.line([(x, y), (x + 14 * math.cos(a), y + 14 * math.sin(a))], fill=CORAL + (255,), width=5)
def rich(d, x, y, txt, maxw, lh=44):
    for i, l in enumerate(wrap(txt, FR, maxw, d)):
        xx = x
        for w in l.split():
            b = w.startswith('*'); ww = w.strip('*'); f = FB if b else FR
            col = CORAL if b and ww.strip('.,:') in ("Pepper's", 'ghost') else INK
            d.text((xx, y + i * lh), ww, font=f, fill=col + (255,)); xx += d.textlength(ww + ' ', font=f)
        last = i
    return y + (last + 1) * lh
def reply_img(blocks, width, shown):
    im = Image.new('RGBA', (width, 2400), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 6; star(d, 18, 24); x = 60; mw = width - x - 30
    total = sum(len(b[1]) for b in blocks); budget = int(total * shown); used = 0
    for kind, txt in blocks:
        if used >= budget: break
        t = txt[:budget - used]; used += len(txt)
        if kind == 'p': y = rich(d, x, y, t, mw) + 12
        elif kind == 'b': d.ellipse([x + 6, y + 16, x + 16, y + 26], fill=INK + (255,)); y = rich(d, x + 34, y, t, mw - 34) + 4
        elif kind == 'n':
            n, rest = t.split(' ', 1) if ' ' in t else (t, '')
            d.text((x, y), n, font=FB, fill=CORAL + (255,)); y = rich(d, x + 40, y, rest or ' ', mw - 40) + 10
        elif kind == 'c':
            ls = t.split('\n'); h = len(ls) * 36 + 30
            d.rounded_rectangle([x, y, x + mw, y + h], radius=14, fill=(44, 40, 38, 255))
            for i, l in enumerate(ls): d.text((x + 20, y + 15 + i * 36), l, font=FM, fill=(235, 228, 218, 255))
            y += h + 18
    return im.crop((0, 0, width, max(10, y)))
_full = {}

def panel(sc, t):
    x0, y0, x1, y1 = PANEL; pw = x1 - x0
    lay = Image.new('RGBA', (pw, y1 - y0), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, pw - 1, y1 - y0 - 1], radius=34, fill=CREAM + (255,))
    for i, c in enumerate([(236, 106, 94), (244, 190, 80), (98, 197, 84)]): d.ellipse([30 + i * 30, 28, 46 + i * 30, 44], fill=c + (255,))
    d.text((pw / 2, 36), 'Claude', font=F('Inter-SemiBold.otf', 26), fill=MUTED + (255,), anchor='mm')
    d.line([(0, 70), (pw, 70)], fill=(228, 222, 214, 255), width=2)
    _, _, _, prompt, w0, w1, rep, r0, r1, s0, s1 = sc
    typed = min(1, max(0, (t - w0) / (w1 - w0)))
    p = prompt[:int(len(prompt) * typed)]
    if p:   # burbuja del prompt (fija arriba)
        lines = wrap(p, FU, 620, d); bw = max(d.textlength(l, font=FU) for l in lines) + 48; bh = len(lines) * 44 + 36; bx1 = pw - 36
        full_h = len(wrap(prompt, FU, 620, d)) * 44 + 36
        d.rounded_rectangle([bx1 - bw, 94, bx1, 94 + bh], radius=26, fill=BUB + (255,))
        for i, l in enumerate(lines): d.text((bx1 - bw + 24, 112 + i * 44), l, font=FU, fill=INK + (255,))
        if typed < 1 and int(t * 2.5) % 2 == 0:
            cx = bx1 - bw + 24 + d.textlength(lines[-1], font=FU) + 4
            d.rectangle([cx, 114 + (len(lines) - 1) * 44, cx + 3, 148 + (len(lines) - 1) * 44], fill=CORAL + (255,))
        top = 94 + full_h + 24
        shown = min(1, max(0, (t - r0) / (r1 - r0)))
        if shown > 0:
            key = id(rep)
            if key not in _full: _full[key] = reply_img(rep, pw - 40, 1.0)
            r = _full[key] if shown >= 1 else reply_img(rep, pw - 40, shown)
            vh = (y1 - y0) - top - 10
            scroll = 0
            if s0 is not None: scroll = max(0, _full[key].height - vh + 30) * smooth((t - s0) / (s1 - s0))
            view = Image.new('RGBA', (pw, vh), (0, 0, 0, 0)); view.alpha_composite(r, (20, int(10 - scroll)) if scroll < r.height else (20, 0))
            m = Image.new('L', view.size, 255); md = ImageDraw.Draw(m)
            for k in range(40): md.line([(0, vh - 1 - k), (pw, vh - 1 - k)], fill=int(255 * k / 40))
            if scroll > 0:
                for k in range(30): md.line([(0, k), (pw, k)], fill=int(255 * k / 30))
            view.putalpha(ImageChops.multiply(view.split()[3], m))
            lay.alpha_composite(view, (0, top))
    return lay

def frame(fr, t, sc):
    k = 1.0 if sc[2] <= sc[0] + 0.01 else ease((t - sc[2]) / 0.45)
    k *= 1.0   # sale con el corte de toma
    if k <= 0: return fr
    src = fr.convert('RGB'); sh = int(SHIFT * k)
    out = Image.new('RGB', (W, H))
    bg = src.resize((W // 8, H // 8)).filter(ImageFilter.GaussianBlur(3)).resize((W, H)); bg = Image.eval(bg, lambda v: int(v * 0.45))
    out.paste(bg); out.paste(src.crop((0, 0, W, H - sh)), (0, sh))
    g = Image.new('L', (W, 140), 0); gd = ImageDraw.Draw(g)
    for y in range(140): gd.line([(0, y), (W, y)], fill=int(255 * (1 - y / 140) * k))
    out.paste(bg.crop((0, sh, W, sh + 140)), (0, sh), g)
    o = out.convert('RGBA')
    p = panel(sc, t); p.putalpha(p.split()[3].point(lambda v: int(v * k)))
    big = Image.new('RGBA', (W, H), (0, 0, 0, 0)); big.alpha_composite(p, (PANEL[0], int(PANEL[1] - 60 * (1 - k))))
    shd = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shd.putalpha(big.split()[3].filter(ImageFilter.GaussianBlur(24)).point(lambda v: int(v * 0.6)))
    o.alpha_composite(shd); o.alpha_composite(big)
    return o

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                        '-i', '-', '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                        '-pix_fmt', 'yuv420p', '-c:a', 'copy', OUT], stdin=subprocess.PIPE)
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = n / FPS
    for sc in SCENES:
        if sc[0] <= t < sc[1] and t >= sc[2]:
            buf = frame(Image.frombytes('RGB', (W, H), buf).convert('RGBA'), t, sc).convert('RGB').tobytes(); break
    enc.stdin.write(buf); n += 1
enc.stdin.close(); enc.wait()
print('listo', OUT, n, 'cuadros')
