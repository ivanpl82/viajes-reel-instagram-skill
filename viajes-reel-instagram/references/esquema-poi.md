# Esquema del análisis (POIs) antes de escribir la nota

Guarda este JSON en `<workdir>/pois.json` (o solo mental) antes de geolocalizar y redactar: es lo que
se vuelca a la tabla de POIs de la nota y evita perder datos.

```json
{
  "pais": "Italia",
  "ciudad": "Roma",
  "tags": ["comida", "sitio-de-interes"],
  "resumen": "2–4 frases en castellano neutro sobre qué recomienda el vídeo y por qué.",
  "pois": [
    {
      "nombre": "Trattoria da Mario",
      "tipo": "comida",
      "direccion": "Via del Corso 12, Roma",
      "lat": 41.9028,
      "lon": 12.4964,
      "estado_geo": "ok",
      "enlace": "https://www.google.com/maps/search/?api=1&query=41.9028,12.4964",
      "precio": "pasta 14 € (según el vídeo, dic-2026)",
      "evidencia": ["audio 00:42", "rótulo 00:45", "caption"],
      "notas": "cocina romana clásica; reservar"
    }
  ]
}
```

## Campos

| Campo | Valores |
|---|---|
| `pais`, `ciudad` | En castellano; si hay duda razonada, pregunta antes de crear la carpeta. |
| `tags` | Uno o varios de `comida`, `sitio-de-interes`, `experiencia`, `souvenir`; añade `duda` si algún POI quedó sin confirmar. |
| `pois[].tipo` | `comida` \| `sitio-de-interes` \| `experiencia` \| `souvenir`. |
| `pois[].estado_geo` | `ok` (coordenadas confirmadas por `maps`), `duda` (varios candidatos sin resolver o sin resultado), `sin_geo` (no localizable). |
| `pois[].enlace` | URL de Google Maps si hay coords; si no, búsqueda de Google Maps con nombre + ciudad. |
| `pois[].precio` | Solo si el vídeo/caption lo dice, con la fecha entre paréntesis; si viene de web, la URL en `evidencia`. |
| `pois[].evidencia` | De dónde sale: `audio mm:ss`, `rótulo mm:ss`, `frame mm:ss`, `caption`, `location`, `web:<url>`. |
| `pois[].notas` | Horario, recomendación, propina, advertencia. |

## Qué registrar por frame (paso de visión)

Para cada `jpg` de `montajes` (tiene 6 tiles con su `t` impreso):

- `t`: segundo del frame.
- `rotulos`: texto en pantalla (rótulos del creador, letreros de tiendas, carteles).
- `objeto`: objeto, comida o venue en primer plano.
- `paisaje`: landmark, paisaje o ciudad (candidato a `sitio-de-interes`).

Regla: si el audio menciona algo a los `t` segundos y el factor que aparece en ese frame es
coherente, se refuerza la identificación; si el audio menciona un objeto que no aparece en ningún
frame, probablemente este hablando del lugar. Cuando dudes del rótulo o del objeto, pide una ventana
densa (`ingestar.py ventana <URL> <inicio> <fin> --fps 3`).

## Geolocalización

- `maps search "nombre, ciudad, país"` → `lat`/`lon`, `display_name`, `type`.
- Si devuelve varios candidatos: `browser_navigate` (Camofox) a la búsqueda de Google Maps y elige.
- Si no hay éxito o `maps` da cero resultados: `estado_geo: duda` y añade el tag `duda` a la nota.
- Si un POI ya está documentado en otra nota del país, enlázala en la tarea nueva con `[[wikilink]]`
  en vez de repetir los datos.
