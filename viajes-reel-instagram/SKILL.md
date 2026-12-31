---
name: viajes-reel-instagram
description: "Analiza un reel de Instagram y crea una nota de viaje."
version: 0.1.0
author: Ivan, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [viajes, instagram, poi, obsidian, transcripcion, geolocalizacion]
    related_skills: [transcribir-audio, maps, obsidian, camofox]
---

# Reels de Instagram → nota de viaje en Obsidian

Cuando el usuario pasa un reel de Instagram (recomendaciones de sitios que ver, hacer, comer o
comprar en algún lugar del mundo), esta skill lo ingiere: transcribe el audio, lee la descripción y
analiza fotogramas para extraer los POI (sitios, objetos, comida, experiencias), los geolocaliza y
crea o amplía una nota en `40_Viajes/<País>/` del vault de Obsidian.

## When to Use

- El usuario pasa un enlace de Instagram (reel/video) con recomendaciones de un lugar.
- El usuario añade una pista antes o después del enlace («me interesó el restaurante», «el
  mirador»): esa pista es el POI, objeto o comida que hay que priorizar en el resumen y en los
  detalles de la nota.
- **No usar** para carruseles de fotos: avisar al usuario y no procesarlo. Tampoco crea notas
  si no hay ningún lugar, objeto o experiencia identificable.

## Prerequisites

- `yt-dlp` (`python3 -m yt_dlp`), `ffmpeg` y `ffprobe`. Comprobar antes; si falta algo, parar y
  decirlo (prohibido instalar nada sin autorización).
- Token de NaN en el entorno: lo consume `transcribir-audio`.
- Vault en `/opt/data/vault`: leer `/opt/data/vault/AGENTS.md` y usar la plantilla
  `90_Templates/Plantilla viaje.md`.
- Directorio `/opt/data/viajoso`
- Servicio `Camofox` corriendo.

## Flujo

1. **Preparar** (mecánico, deja el trabajo en `/opt/data/viajoso/`):
   ```bash
   python3 <skill_dir>/scripts/ingestar.py preparar "<URL del reel>"
   ```
   Descarga vídeo + `info.json` de yt-dlp, transcribe con Whisper (`--language auto`) y crea
   frames (1 frame/2 s si dura ≤ 90 s; si dura más: escenas + 1 frame/4 s) con montajes 2×3 (tile
   de 540 px). Imprime un JSON con `workdir`, `video`, `duracion_s`, `info` (`description`,
   `hashtags`, `location`), `transcripcion` (texto + `segmentos` con segundos), `frames` y `montajes`.
2. **Leer el audio**: recorre `transcripcion.segmentos` y anota qué promociona (objeto, lugar o
   actividad) y los segundos en que lo nombra o donde se note énfasis en la voz.
3. **Leer frames**: pasa cada `jpg` de `montajes` a `vision_analyze` y registra por frame: `t`,
   rótulos (texto en pantalla), objeto/venue de primer plano y paisaje/landmark. Si un rótulo u
   objeto no se lee en el montaje, abre el frame individual (`frames.periodicos` / `escenas`); si
   hay candidato, saca una ventana densa:
   ```bash
   python3 <skill_dir>/scripts/ingestar.py ventana "<URL>" <inicio> <fin> --fps 3
   ```
   Si el objeto que menciona el audio no aparece en ningún frame, probablemente habla de un lugar.
4. **Leer la descripción**: de `info` usa solo `description` y `hashtags`; recoge enlaces y tags y
   quédate con lo que tenga que ver con el lugar u objeto promocionado. **`location`/geotag puede
   no corresponder** (se subió desde otro sitio): úsalo solo si lo confirman descripción, audio o
   frames.
5. **Extraer los POIs** con el esquema de `references/esquema-poi.md`: nombre, tipo (`comida`,
   `sitio-de-interes`, `experiencia`, `souvenir`), dirección, coordenadas, precio con fuente y
   evidencia (audio/rótulo/caption). Uno por sitio; si el reel menciona varios sitios, una fila
   por sitio en la tabla.
6. **Geolocalizar** con la skill `maps` (`search` con nombre + ciudad + país). Si devuelve varios
   resultados, desambiguar con `browser_navigate` (Camofox, búsqueda de Google Maps); si no hay
   éxito, o si `maps` no devuelve nada, documéntalo y añade el tag `duda`. Nunca inventes
   coordenadas.
7. **Resolver país y ciudad** cruzando `location`, descripción, audio y geocodificación; si no
   está claro, preguntar antes de crear carpeta. Si el reel cubre varios países, una nota por país
   con los POIs del suyo (según su geolocalización).
8. **Escribir la nota** en `40_Viajes/<País>/`; si la carpeta del país no existe, créala ahí.
   Nombre: `<ciudad>_NNN.md` (`NNN` incremental desde 001: máximo de `<ciudad>_*.md` en la carpeta
   + 1). Antes, busca si ya hay una nota con la URL del reel en `fuente`: si existe, amplíala en
   vez de duplicar. Sigue `AGENTS.md` y la plantilla: frontmatter `type: nota`, `tags` (los del
   tipo que corresponda + `duda` si aplica), `fecha` de hoy, `estado: activo`, `pais`, `ciudad`,
   `fuente` (URL del reel), `cuenta`. Redacta en **castellano neutro**, con tildes y signos.
   Enlaza con `[[wikilinks]]` las notas del mismo país. `write_file` está bloqueado en
   `/opt/data/vault`: escribe con `execute_code` y ruta absoluta.
9. **Limpieza y verificación**: borra el directorio de trabajo con
   `python3 <skill_dir>/scripts/ingestar.py limpiar "<URL o fichero>"`. Si algo falla, avisa al
   usuario con el detalle del fallo y limpia también. Después comprueba la nota.

## Pitfalls

- **Idioma**: `transcribir-audio` usa `es` por defecto; aquí siempre `--language auto` (el script
  ya lo pasa). El castellano es el idioma de la nota, no de la transcripción.
- **Carruseles**: `ingestar.py` falla si la entrada no es un vídeo; avisa al usuario.
- **Login**: si yt-dlp falla con login/privado, para y dilo; no pidas credenciales.
- **`maps` = OpenStreetMap/Nominatim**, no Google Maps; Google se usa solo vía Camofox para
  desambiguar. Máximo 1 req/s (lo gestiona el script de `maps`).
- **Precios**: solo los que diga el vídeo/caption, con la fecha del vídeo; si vienen de web, con su
  URL. Nunca los deduzcas.
- **Nada de compras**, ni instalar paquetes, ni tocar `.obsidian/` ni `30_Codegraphs/`, ni
  renombrar o borrar notas existentes.
- **Sin POIs identificables** tras todo el análisis: avisar y no crear nota vacía.
- **Montajes**: 2×3 a 540 px/tile (1080×2880) sirven para barrido, no para leer rótulos finos: para
  eso, frame individual a resolución completa.
- **JPEG desde vídeo con ffmpeg**: al sacar varios fotogramas con `-vf "select=…,showinfo"` añade
  `-pix_fmt yuvj420p`; el encoder mjpeg rechaza el rango YUV limitado («Non full-range YUV is
  non-standard») y el comando acaba con «Nothing was written into output file». Un solo frame con
  `-frames:v 1` no lo necesita.
- **Probar la detección de escenas**: `select='gt(scene,0.3)'` sobre colores planos da puntuaciones
  ínfimas (≈0,0003) y no dispara ningún corte; usa fuentes con textura para el vídeo sintético
  (`testsrc2`, `smptehdbars`, `rgbtestsrc`), que sí superan 0,6 en el corte.

## Verificación

- `ingestar.py preparar` termina con `"estado": "ok"`, `transcripcion.segmentos` no vacío y al
  menos un `montaje`.
- Prueba sin red del pipeline: vídeo sintético con fuentes `lavfi` con textura (`testsrc2`,
  `smptehdbars`, `rgbtestsrc`) y audio TTS de `texto-a-voz`; los frames de escena deben caer en los
  segundos donde cambia la fuente y los montajes en 2×3 con el `t=` legible (comprobable con
  `vision_analyze`).
- La nota existe en `40_Viajes/<País>/<ciudad>_NNN.md` con frontmatter del vault, `fuente` = URL y
  los tags correctos (más `duda` si algún POI quedó sin confirmar); cada POI tiene nombre y
  coordenadas o la marca de duda.
- El texto está en castellano sin faltas y el directorio `/opt/data/viajoso/reel_*` ya no existe.
