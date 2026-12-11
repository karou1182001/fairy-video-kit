"""Alinea el guion corregido (texto exacto de ella) con los tiempos por palabra de Whisper.
Uso: python3 alinear_guion.py words_whisper.json guion.txt salida.json
Las palabras iguales copian su tiempo; las corregidas se reparten en el hueco entre vecinas.
"""
import json, re, sys, difflib
wj, script, out = sys.argv[1:4]
W = json.load(open(wj))
toks = open(script).read().split()
norm = lambda s: re.sub(r"[^a-z0-9']", '', s.lower().replace('’', "'"))
a = [norm(w['text']) for w in W]; b = [norm(t) for t in toks]
res = [None] * len(toks)
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal':
        for k in range(j2 - j1): res[j1 + k] = [W[i1 + k]['start'], W[i1 + k]['end']]
    elif j2 > j1:
        if i2 > i1: t0, t1 = W[i1]['start'], W[i2 - 1]['end']
        else:
            t0 = W[i1 - 1]['end'] if i1 > 0 else 0.0
            t1 = W[i1]['start'] if i1 < len(W) else t0 + 0.3 * (j2 - j1)
        L = [max(1, len(b[j])) for j in range(j1, j2)]; tot = sum(L); t = t0
        for k, j in enumerate(range(j1, j2)):
            d = (t1 - t0) * L[k] / tot; res[j] = [t, t + d]; t += d
words = [dict(text=toks[j], start=round(res[j][0], 3), end=round(res[j][1], 3)) for j in range(len(toks))]
json.dump(words, open(out, 'w'), ensure_ascii=False, indent=0)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != 'equal': print(f"{tag}: whisper {' '.join(w['text'] for w in W[i1:i2])!r} -> guion {' '.join(toks[j1:j2])!r}")
