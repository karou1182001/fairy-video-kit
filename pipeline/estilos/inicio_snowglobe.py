"""Último paso del reel "snow globe": ritmo del inicio.

La primera frase ("I built a snow globe that connects to my Spotify,") va un poquito
más rápida, y se acortan los silencios del gancho. El momento de levantar el globo
sale completo, a velocidad normal. No hay zoom ni efectos.
Va al final porque cambia la duración: todo lo anterior usa los tiempos sin este paso.

Uso: python3 inicio_snowglobe.py entrada.mp4 salida.mp4
"""
import subprocess, sys
SRC, OUT = sys.argv[1:3]
FAST = (0.0, 2.85, 1.12)                       # primera frase, un poquito más rápida (la voz conserva el tono)
CUTS = [(3.43, 3.76), (5.20, 5.84), (7.25, 8.05)]   # silencios: después de "this", antes de "not real", la espera antes de levantar el globo
DUR = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC],
                           capture_output=True, text=True).stdout)
segs = [(FAST[0], FAST[1], FAST[2])]; s = FAST[1]
for a, b in CUTS: segs.append((s, a, 1.0)); s = b
segs.append((s, DUR, 1.0))
fc = []
# Sincronía labios/voz: cada segmento arranca en un cuadro exacto y el audio dura lo mismo que su
# video (n cuadros). Antes el audio era un poco más largo y la voz se iba atrasando corte tras corte.
for i, (a, b, sp) in enumerate(segs):
    n = round((b - a) / sp * 30); d = n / 30
    k = round(a * 30); a = k / 30; b = a + d * sp
    fc.append(f'[0:v]trim=start_frame={k}:end={b + 0.1},setpts=(PTS-STARTPTS)/{sp},fps=30,tpad=stop_mode=clone:stop=3,trim=end_frame={n},setpts=PTS-STARTPTS[v{i}]')
    fc.append(f'[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,atempo={sp},apad=pad_dur=0.2,atrim=end={d:.6f},asetpts=PTS-STARTPTS,'
              f'afade=t=in:d=0.02,afade=t=out:st={max(0, d - 0.03):.6f}:d=0.03[a{i}]')
fc.append(''.join(f'[v{i}][a{i}]' for i in range(len(segs))) + f'concat=n={len(segs)}:v=1:a=1[v][a]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                '-movflags', '+faststart', OUT], check=True)
print('listo', OUT)
