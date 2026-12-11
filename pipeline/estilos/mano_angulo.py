"""Ángulo de la mano derecha cuadro a cuadro (para diagrama_45.py).
Uso: python3 mano_angulo.py video.mp4 salida.json t_inicio t_fin
Guarda [[t, [ang_palma, ang_dedos, [x_muñeca, y_muñeca]] o null], ...]. Prueba varios recortes
para no perder la mano cuando se mueve rápido."""
import os, cv2, numpy as np, math, json, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
import sys
V, OUTJ, T0, T1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
det=vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
  base_options=BaseOptions(model_asset_path=os.path.join(os.path.dirname(__file__), '..', '..', 'models', 'hand_landmarker.task')),
  running_mode=vision.RunningMode.IMAGE,num_hands=3,min_hand_detection_confidence=0.15,min_hand_presence_confidence=0.15))
cap=cv2.VideoCapture(V); fps=30; cap.set(1,round(T0*fps)); out=[]
for k in range(round((T1-T0)*fps)):
    ok,f=cap.read(); t=T0+k/fps
    best=None
    for (x0,y0,x1,y1) in [(0,0,1080,1920),(540,0,1080,1920),(540,600,1080,1500),(540,1100,1080,1920)]:
        crop=cv2.cvtColor(f[y0:y1,x0:x1],cv2.COLOR_BGR2RGB)
        r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(crop)))
        for lm in r.hand_landmarks:
            P=[(x0+p.x*(x1-x0),y0+p.y*(y1-y0)) for p in lm]
            if P[0][0]<720: continue   # solo la mano de la derecha
            a=math.degrees(math.atan2(-(P[9][1]-P[0][1]),P[9][0]-P[0][0]))
            a2=math.degrees(math.atan2(-(P[12][1]-P[9][1]),P[12][0]-P[9][0]))
            best=(round(a,1),round(a2,1),[round(P[0][0]),round(P[0][1])]); break
        if best: break
    out.append([round(t,3),best]); print(round(t,2),best)
json.dump(out,open(OUTJ,'w'))
