# Convenciones del vault de Obsidian

Este repositorio es un vault de Obsidian. Las notas son ficheros Markdown; la carpeta oculta `.obsidian/` guarda la configuración de la app: no editarla salvo petición expresa.

## Idioma

- Escribe en español.

## Estructura

| Carpeta         | Uso                                                                                                                                                     |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `00_Inbox`      | Captura rápida sin clasificar.                                                                                                                          |
| `10_Notas`      | Notas permanentes: una idea por nota, título que sea un sustantivo.                                                                                     |
| `20_Proyectos`  | Notas por proyecto; una nota índice por proyecto con enlaces al resto.                                                                                  |
| `30_Codegraphs` | **Generado** por `graphify export obsidian`: un subdirectorio por repo. No lo edites ni lo borres a mano; para actualizarlo usa el comando de Graphify. |
| `40_Viajes`     | Notas para futuros viajes                                                                                                                               |
| `90_Templates`  | Plantillas del plugin Templates.                                                                                                                        |

## Al crear notas

- Frontmatter obligatorio:

```yaml
---
type: nota        # nota | proyecto | daily
tags: []
fecha: 2026-12-29   # la del día real (AAAA-MM-DD)
estado: activo    # activo | pausado | hecho
---
```

- Enlaza con `[[wikilinks]]` dentro del texto, no solo al final. Usa `[[Nota|texto visible]]` cuando convenga.
- Antes de crear una nota, busca si ya existe una equivalente (`search`) y amplíala en lugar de duplicarla.
- Un tema por nota; si la nota crece demasiado, sepárala y enlaza las partes.
- No inventes etiquetas nuevas si ya existe una equivalente; usa los tags existentes (`#idea`, `#decisión`, `#obsidian`, …).

### 40_viajes

* Quiero que mantengas una estructura de carpetas por paises.
* Enlaza con `[[wikilinks]]` aquellas notas que tengan que ver con un mismo pais.
* Escribe las notas que tengan que ver con un pais dentro de su carpeta.
* Utiliza la plantilla [[Plantilla viaje]]
* Si un POI ya está documentado en otra nota, enlázalo en vez de repetirlo.
* Elimina el tag `tag-plantilla` de la nota nueva para que los tags queden limpios con los que insertes.

## Al modificar o borrar

- No borres ni renombres notas existentes sin preguntar.
- No muevas notas fuera de su carpeta sin preguntar.
- Respeta el formato existente: no reescribas una nota entera para un cambio pequeño.
- No toques `.obsidian/` ni `30_Codegraphs/`.

## Herramientas

- Búsqueda en el vault: `tag:#...`, `path:"20_Proyectos"`, `file:...`, `-path:30_Codegraphs`.
- Grafo: `graphify` (si el repo lo tiene) y exportaciones a `30_Codegraphs/<repo>`.
