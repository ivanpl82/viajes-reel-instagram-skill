# viajes-reel-instagram-skill

Skill para **Hermes Agent** que convierte un reel de Instagram sobre viajes en una nota estructurada de Obsidian: descarga el vídeo, transcribe el audio, analiza los fotogramas, extrae y geolocaliza los puntos de interés (POI) y escribe la nota en `40_Viajes/<País>/`. Está pensada para recomendar lugares, comida, experiencias y souvenirs sin inventar datos.

## Inicio rápido

1. Copia el directorio `viajes-reel-instagram/` en el árbol de skills de Hermes, conservando `SKILL.md`, `scripts/` y `references/`.
2. Comprueba los requisitos (`yt-dlp`, `ffmpeg`, `ffprobe`, token de NaN, skills `transcribir-audio`, `maps` y `obsidian`, Camofox y el vault en `/opt/data/vault`). No instala nada automáticamente.
3. Pasa a Hermes un enlace de reel/video de Instagram, opcionalmente con una pista sobre el POI que te interesa («el restaurante», «el mirador»).
4. Verifica la nota creada en `/opt/data/vault/40_Viajes/<País>/<ciudad>_NNN.md` y que el directorio temporal `/opt/data/viajoso/reel_*` fue eliminado.

## Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| `viajes-reel-instagram/SKILL.md` | Contrato de la skill: cuándo usarla, requisitos, flujo de 9 pasos, precauciones y verificación. |
| `viajes-reel-instagram/scripts/ingestar.py` | CLI en Python 3 (solo biblioteca estándar) para descargar, transcribir, extraer frames y limpiar. |
| `viajes-reel-instagram/references/esquema-poi.md` | Esquema de los POI y reglas de registro por fotograma y geolocalización. |
| `obsidian/` | Copia de referencia del vault destino: `AGENTS.md`, `90_Templates/Plantilla viaje.md` y estructura de carpetas. |


## Contrato de la skill

| Aspecto | Detalle |
| --- | --- |
| Nombre y versión | `viajes-reel-instagram`, `0.1.0` (MIT) |
| Entrada | URL de reel/video de Instagram + pista opcional sobre el POI a priorizar |
| Salida | Nota nueva o ampliada en `40_Viajes/<País>/<ciudad>_NNN.md`, en castellano neutro |
| Exclusiones | Carruseles de fotos (avisar y no procesar); reels sin lugar, objeto o experiencia identificable |
| Skills relacionadas | `transcribir-audio`, `maps`, `obsidian`, `camofox` |

## Flujo de trabajo

La skill sigue nueve pasos definidos en `viajes-reel-instagram/SKILL.md`:

1. **Preparar** el reel con `ingestar.py preparar`: vídeo + `info.json`, transcripción (`--language auto`) y montajes 2×3 de fotogramas.
2. **Audio**: recorrer `transcripcion.segmentos` para detectar menciones y marcas de tiempo.
3. **Imagen**: analizar los `montajes` con `vision_analyze`; si hace falta leer un rótulo fino, abrir el frame individual o pedir una ventana densa con `ingestar.py ventana`.
4. **Descripción**: usar solo `description` y `hashtags`; el geotag `location` no es fiable por sí solo.
5. **POI**: extraer nombre, tipo (`comida`, `sitio-de-interes`, `experiencia`, `souvenir`), dirección, coordenadas, precio con fuente y evidencia según `references/esquema-poi.md`.
6. **Geolocalizar** con `maps` (OSM/Nominatim, máximo 1 petición/s) y desambiguar con Camofox/Google Maps; sin confirmación, añadir el tag `duda` y nunca inventar coordenadas.
7. **País y ciudad**: cruzar fuentes y preguntar si no está claro; un reel de varios países produce una nota por país.
8. **Escribir** la nota con el frontmatter del vault, deduplicando por el campo `fuente` (URL del reel) y enlazando con `[[wikilinks]]`.
9. **Limpiar y verificar** con `ingestar.py limpiar`, informando de cualquier fallo.

## CLI de ingesta

```bash
python3 <skill_dir>/scripts/ingestar.py preparar "<URL o fichero>" [--dir BASE]
python3 <skill_dir>/scripts/ingestar.py ventana "<URL o fichero>" INICIO FIN [--fps 3] [--dir BASE]
python3 <skill_dir>/scripts/ingestar.py limpiar "<URL o fichero>" [--dir BASE]
```

| Subcomando | Qué hace | Salida JSON en stdout |
| --- | --- | --- |
| `preparar` | Descarga con `python3 -m yt_dlp` (o copia un vídeo local), transcribe con `transcribir.py` y genera frames y montajes 2×3 a 540 px por tile | `estado`, `entrada`, `workdir`, `video`, `duracion_s`, `info`, `transcripcion`, `frames`, `montajes` |
| `ventana` | Extrae frames densos en `[inicio, fin]` (`--fps` entre 0,5 y 10) | `estado`, `entrada`, `workdir`, `ventana`, `fps`, `frames` |
| `limpiar` | Borra el directorio de trabajo | `estado`, `workdir`, `existia` |

- `BASE` por defecto es `/opt/data/viajoso`; `--dir` se admite antes o después del subcomando.
- Cada entrada se identifica con `reel_` + los 12 primeros hex de SHA-1 de la URL (o de la ruta resuelta del fichero).
- Los errores se registran en stderr y devuelven `{"estado": "error", "detalle": ...}` con código de salida `1`.

## Requisitos

- `yt-dlp` (`python3 -m yt_dlp`), `ffmpeg` y `ffprobe` en el `PATH`.
- Token de NaN en el entorno, consumido por `transcribir-audio`.
- Vault montado en `/opt/data/vault` con `AGENTS.md` y `90_Templates/Plantilla viaje.md`, y directorio `/opt/data/viajoso`.
- Servicio `Camofox` en ejecución y skills `transcribir-audio`, `maps` y `obsidian` disponibles en Hermes.
- Para pruebas locales del script, `ingestar.py --dir <ruta>` permite usar otro directorio base sin tocar `/opt/data`.

## Convenciones del vault

`obsidian/AGENTS.md` define el frontmatter obligatorio (`type`, `tags`, `fecha`, `estado`), el uso de `[[wikilinks]]` y la búsqueda previa de notas equivalentes. Las notas de viaje viven en `40_Viajes/<País>/`, usan `[[Plantilla viaje]]` y no deben modificar `.obsidian/` ni `30_Codegraphs/`. La plantilla incluye tabla de POI (Nombre, Tipo, Dirección / zona, Coordenadas, Mapa), sección de detalles y `Relacionado`.

## Limitaciones conocidas

- `FUENTE_TEXTO` apunta a `/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`, una ruta propia de Linux, aunque el frontmatter declara `platforms: [linux, macos, windows]`.
- `script_transcribir()` busca `transcribir-audio/scripts/transcribir.py` respecto a `Path(__file__).resolve().parents[3]`; requiere ese layout de skills hermanos.
- Los nombres exactos de la variable del token de NaN y del comando de instalación de Hermes no están documentados en este repositorio.
- Hay una discrepancia de terminología entre la plantilla (`tag-template`) y `obsidian/AGENTS.md` (`tag-plantilla`): en la nota final debe eliminarse la etiqueta de plantilla.
- El repositorio no incluye tests, `requirements.txt`, licencia ni ejemplos de reel o nota generada; `/opt/data` y la skill `transcribir-audio` no existen en este checkout.

## Verificación

- [ ] `ingestar.py preparar` devuelve `"estado": "ok"`, con `transcripcion.segmentos` no vacío y al menos un `montaje`.
- [ ] La nota existe en `40_Viajes/<País>/<ciudad>_NNN.md`, con `fuente` igual a la URL, frontmatter del vault, tags correctos (`duda` si hubo POI sin confirmar) y cada POI con nombre y coordenadas o marca de duda.
- [ ] El texto está en castellano neutro y `/opt/data/viajoso/reel_*` ya no existe.
- [ ] Para probar la detección de escenas sin red, usar fuentes `lavfi` con textura (`testsrc2`, `smptehdbars`, `rgbtestsrc`) y audio TTS; los colores planos no superan el umbral `gt(scene,0.3)`.

## Siguiente paso

Consulta `viajes-reel-instagram/SKILL.md` para el detalle operativo completo y `viajes-reel-instagram/references/esquema-poi.md` para el formato de los POI.
