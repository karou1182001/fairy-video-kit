# Estilo de That Fairy of Tech

Guía visual y de edición de los Reels. Lo que está marcado como _pendiente_ lo completamos juntas; las reglas de voz están en `CLAUDE.md`.

## Esencia

- **Tono:** cálido, cercano, storytelling, como contarle algo a una amiga. Nunca corporativo ni de "gurú".
- **Idioma:** Spanglish tal cual hablo, en voz y en captions.
- **Sensación visual:** _pendiente: 3 palabras (ej. mágica, luminosa, cercana)._

## Mensaje de marca

- **Marca:** That Fairy of Tech · [@thatfairyoftech](https://www.instagram.com/thatfairyoftech/). El Instagram es la referencia principal de la marca.
- **Frase de marca:** "Be your own fairy godmother". Es la idea central: ser tu propia hada madrina en tu camino en tech. Se puede usar en cierres, ganchos o textos en pantalla (en inglés, tal cual).
- **De qué trata:** acompañarla mientras se adapta al mundo Big Tech, siendo ingeniera latina, contado como historia ("Come with me…").
- **Cómo se habla:** en primera persona, cercana, invitando a la comunidad a participar ("What do you want to see here?").
- **Series en historias destacadas:** "season 1" y "Silicon Hills".

## Colores

Paleta de marca (dic 2026): **vinotinto, rosegold y negro**.


| Color | Hex | Uso | Clave en brand.json |
|---|---|---|---|
| Vinotinto | `#65171A` | Color principal: pills/etiquetas, fondos con frase, acentos | `primary` |
| Rosegold | `#E8B4A8` | Texto grande (palabras clave), palabra resaltada en captions | `captionHighlight` |
| Rosegold oscuro | `#C98B82` | Degradados, detalles | `secondary` |
| Rosegold claro | `#E8C2B6` | Botón del CTA, barra del lower third | `accent` |
| Crema | `#F3DDD4` | Texto sobre vinotinto o negro | `cream` |
| Negro | `#0B0708` / `#000000` | Fondos (intro, outro, pantallas), borde de captions | `background`, `black`, `captionStroke` |
| Blanco | `#FFFFFF` | Captions pequeñas sobre video | `text` |

Combinaciones que ya uso en mi perfil:
- Texto crema en mayúsculas espaciadas sobre vino ("Be your own fairy godmother").
- Fondo rosa blush con letras oscuras y anotaciones a mano ("Get to know me").
- Mi nombre en rosa fuerte, letra alta y condensada, sobre foto.

## Tipografía

Lo que se ve en mi perfil (nombres exactos _pendientes_):
- **Display condensada y gruesa**, en mayúsculas ("GET TO KNOW ME").
- **Serif alta y condensada** para mi nombre, en rosa fuerte ("MARIA ZAPATA").
- **Mayúsculas finas con mucho espaciado** para frases ("BE YOUR OWN FAIRY GODMOTHER").
- **Letra manuscrita** para anotaciones y preguntas ("What do you want to see here?").

Cuando tenga los archivos: van en `fonts/` y su nombre en `brand.json → fonts.displayFile` / `fonts.bodyFile`.

## Captions

- Pocas palabras a la vez (máx. 4) y la palabra que digo resaltada en el color de acento.
- Texto blanco con borde negro grueso, legible sobre cualquier fondo.
- Posición: zona segura de Instagram, en la parte media-baja (nunca en los 250 px de arriba, los ~400 px de abajo ni los ~150 px de la derecha).

## Estructura del Reel

1. **Gancho primero**: sin intro con logo por defecto (`--intro` solo si lo pido).
2. **Historia**: quitar silencios largos, nunca contenido sin permiso.
3. **Lower third** con el tema en los primeros segundos, cuando aplica.
4. **Outro** con el llamado "Sígueme en @thatfairyoftech".

## Ritmo y música

- Cortes: silencios de más de 0.7 s. Si se siente apurado para la historia, subir a 1.0 s.
- Música: _pendiente_ (tipo de música y volumen debajo de mi voz).

## Looks guardados

Tres estilos listos para reusar (detalles en `referencias/`):

| Look | Cuándo | Cómo |
|---|---|---|
| **Kinético** | Reels de vida, momentos, "glow up" | `pipeline/estilos/look_kinetico.py`: letras gruesas en minúscula palabra por palabra (Inter Display Black, tracking apretado), B&W → color, palabra gigante detrás de la cabeza, palabra en arco con destellos |
| **Tutorial de cine** | Tutoriales de proyectos con Claude | `pipeline/estilos/look_tutorial.py`: color oscuro y cálido + viñeta + grano, pantallas web arriba (`pipeline/estilos/pantallas/` o mi grabación de pantalla) con el video abajo, captions pequeñas blancas, título "how i made it", etiqueta vinotinto |
| **Tarjetas** | Reels que explican un proceso paso a paso | Remotion `ReferenciasDemo`: gancho serif itálica + sans, pared de reels borrosa, tarjetas, chat, círculo a mano, casillas que se llenan |

Reglas comunes: **letras del look kinético** (me gustan), palabra clave en serif itálica rosegold, colores vinotinto / rosegold / negro, outro siempre. El texto detrás de la cabeza usa el modelo `models/modnet.onnx` (lo baja `setup.sh`).

## Referencias

En `referencias/` van ejemplos de Reels, capturas o moodboards que me gustan. Para cada uno, una línea en `referencias/README.md`: qué me gusta de él.
