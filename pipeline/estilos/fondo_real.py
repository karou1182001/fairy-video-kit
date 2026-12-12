"""Hace más creíble que ella está frente a la pared de listones (reel "snow globe").

La toma ya venía recortada sobre un fondo. Aquí, en las tomas con esa pared:
  1. se vuelve a separar a la persona del fondo (MODNet, suavizado en el tiempo),
  2. el fondo se desenfoca un poco (profundidad de campo: la cámara enfoca a ella),
  3. una sombra muy suave de ella cae sobre la pared,
  4. "light wrap": la luz del fondo envuelve un poquito los bordes del pelo,
  5. el borde se suaviza y todo lleva el mismo grano fino.

Uso: python3 fondo_real.py entrada.mp4 salida.mp4
"""
import subprocess, sys, os
import numpy as np, cv2, onnxruntime as ort

SRC, OUT = sys.argv[1:3]
W, H, FPS = 1080, 1920, 30
SHOTS = [(8.79, 16.13), (16.13, 20.467), (21.533, 24.87), (32.63, 44.50)]   # tomas con la pared de listones
LAPTOP = [(16.13, 20.467), (32.63, 44.50)]                               # tomas con la laptop delante
MW, MH = 384, 672
sess = ort.InferenceSession(os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'modnet.onnx'))
rng = np.random.default_rng(5)

def matte(f):
    x = cv2.resize(f, (MW, MH), interpolation=cv2.INTER_AREA).astype(np.float32)
    x = (x - 127.5) / 127.5
    a = sess.run(None, {'input': x.transpose(2, 0, 1)[None]})[0][0, 0]
    return cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)

def blur_bg(f, a, s):
    w = (1 - a)[..., None]
    num = cv2.GaussianBlur(f * w, (0, 0), s); den = cv2.GaussianBlur(w, (0, 0), s)[..., None] if w.ndim == 3 else cv2.GaussianBlur(w, (0, 0), s)
    return num / np.maximum(den.reshape(H, W, 1), 1e-3)

def protect_laptop(f, a):
    # la laptop está delante de ella: que no se desenfoque (plateada = poco color y clara, a la derecha)
    hsv = cv2.cvtColor(f, cv2.COLOR_RGB2HSV)
    m = ((hsv[..., 1] < 45) & (hsv[..., 2] > 80)).astype(np.uint8); m[:, :640] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    m = cv2.dilate(m, np.ones((15, 15), np.uint8)).astype(np.float32)
    return np.maximum(a, cv2.GaussianBlur(m, (0, 0), 3))

def process(f, a, laptop=False):
    if laptop: a = protect_laptop(f, a)
    f = f.astype(np.float32)
    a = np.clip((a - 0.04) / 0.92, 0, 1)
    a = cv2.GaussianBlur(a, (0, 0), 1.2)
    bg = blur_bg(f, a, 7) * 0.93                                         # fondo desenfocado y un pelín más oscuro
    sh = cv2.GaussianBlur(np.roll(a, (26, 14), (0, 1)), (0, 0), 38)      # sombra suave sobre la pared
    bg *= (1 - 0.32 * sh)[..., None]
    out = a[..., None] * f + (1 - a[..., None]) * bg
    edge = np.clip(a * (1 - cv2.GaussianBlur(a, (0, 0), 10)) * 2.2, 0, 1)[..., None]
    wrap = cv2.GaussianBlur(bg, (0, 0), 18)
    out = out * (1 - 0.35 * edge) + wrap * 0.35 * edge                   # light wrap en los bordes
    out += rng.normal(0, 2.6, (H, W))[..., None]                         # mismo grano para persona y fondo
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', SRC, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                            '-pix_fmt', 'yuv420p', '-c:a', 'copy', OUT], stdin=subprocess.PIPE)
    n = 0; prev = None
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = n / FPS; n += 1
        shot = next((s for s in SHOTS if s[0] <= t < s[1]), None)
        if shot:
            f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            a = matte(f)
            if prev is not None and prev[0] == shot: a = 0.55 * a + 0.45 * prev[1]   # sin parpadeo entre cuadros
            prev = (shot, a)
            buf = process(f, a, laptop=shot in LAPTOP).tobytes()
        enc.stdin.write(buf)
    enc.stdin.close(); enc.wait()
    print('listo', OUT)
