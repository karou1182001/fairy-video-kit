"""Reel "snow globe": versión un poquito más lenta en las partes que se habían acelerado.

En el corte (snowglobe_cut.py) algunas explicaciones van a 1.10–1.15x. Este paso las frena a la mitad
de esa aceleración (1.15x → 1.075x, 1.10x → 1.05x...). Lo demás queda igual. Trabaja sobre el video
ya terminado en la línea de tiempo del corte (antes de inicio_snowglobe.py), así que captions,
escenas y sonidos se frenan junto con la voz y siguen calzando. Cortes en cuadro exacto: los labios
siguen sincronizados.

Además, las frases de NORMAL quedan a la velocidad real en que ella habló.

Uso: python3 ritmo_snowglobe.py entrada.mp4 salida.mp4 [cuanto=0.5]
  cuanto: qué parte de la aceleración se quita (0 = igual que antes, 1 = velocidad normal).
"""
import ast, os, subprocess, sys
SRC, OUT = sys.argv[1:3]
CUANTO = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
FPS = 30
# los segmentos salen del propio script de corte, para que los tiempos coincidan siempre
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snowglobe_cut.py')).read()
SEGS = ast.literal_eval(src.split('SEGS = ', 1)[1].split(']', 1)[0] + ']')
NF = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                         'stream=nb_read_packets', '-of', 'csv=p=0', SRC], capture_output=True, text=True).stdout)
# frases que ella pidió a velocidad real (tiempos del corte, es decir de la entrada de este paso)
NORMAL = [
    (12.53, 13.63),   # "I was like, It's December."
    (38.45, 40.90),   # "shows a video based on it, and then goes back to the island."
]
fac, f0 = [1.0] * NF, 0
for s, e, sp, z in SEGS:
    n = round((e - s) / sp * FPS)
    new = 1 + (sp - 1) * (1 - CUANTO)
    for j in range(f0, min(f0 + n, NF)): fac[j] = sp / new
    for a, b in NORMAL:                                  # dentro de la frase: sin ninguna aceleración
        for j in range(max(f0, round(a * FPS)), min(f0 + n, round(b * FPS), NF)): fac[j] = sp
    f0 += n
# tramos seguidos con el mismo factor
merged = []
for j, k in enumerate(fac):
    if merged and abs(merged[-1][2] - k) < 1e-9: merged[-1] = (merged[-1][0], j + 1, k)
    else: merged.append((j, j + 1, k))
fc = []
for i, (a, b, k) in enumerate(merged):
    m = round((b - a) * k)
    fc.append(f'[0:v]trim=start_frame={a}:end_frame={b},setpts=(PTS-STARTPTS)*{k:.6f},fps={FPS},'
              f'tpad=stop_mode=clone:stop=3,trim=end_frame={m},setpts=PTS-STARTPTS[v{i}]')
    at = f'atempo={1 / k:.6f},' if abs(k - 1) > 1e-9 else ''
    fc.append(f'[0:a]atrim={a / FPS:.6f}:{b / FPS:.6f},asetpts=PTS-STARTPTS,{at}apad=pad_dur=0.2,'
              f'atrim=end={m / FPS:.6f},asetpts=PTS-STARTPTS[a{i}]')
    print(f'{a / FPS:6.2f}–{b / FPS:6.2f}s  x{k:.3f}')
fc.append(''.join(f'[v{i}][a{i}]' for i in range(len(merged))) + f'concat=n={len(merged)}:v=1:a=1[v][a]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k',
                '-movflags', '+faststart', OUT], check=True)
print('listo', OUT)
