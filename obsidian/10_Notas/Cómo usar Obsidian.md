---
type: nota
tags:
  - obsidian
  - guía
  - opencode
fecha: 2026-12-29
estado: activo
---

# Cómo usar este vault de Obsidian

Nota de referencia: cómo está organizado el vault, qué mecánicas de Obsidian uso y cómo se conecta con opencode y Graphify.

## Qué es un vault

No es una base de datos: es una carpeta con ficheros `.md` y una carpeta oculta `.obsidian/` con los ajustes (grafo, plugins, apariencia). Todo lo que se hace en la app se puede hacer editando los ficheros, y viceversa.

Ruta en el host: `/home/ivan/Documentos/IA/obsidian/Cerebro` (montada en el contenedor de Hermes como `/opt/data/vault`).

## Estructura de carpetas

| Carpeta | Uso |
|---|---|
| `00_Inbox` | Todo lo que entra sin clasificar (capturas, ideas, dictados). Se vacía cada semana. |
| `10_Notas` | Notas permanentes: una idea por nota, título que sea un sustantivo, enlazadas con `[[...]]`. |
| `20_Proyectos` | Notas por proyecto; una nota índice por proyecto con enlaces a sus notas. |
| `30_Codegraphs` | **Generado** por `graphify export obsidian`: un subdirectorio por repo. No editar a mano. |
| `90_Templates` | Plantillas para el plugin core *Templates*. |

## Mecánica de uso

### Enlaces

- `[[Nombre de nota]]` y con alias `[[Nombre de nota|lo que se ve]]`.
- Enlazar es lo que alimenta el grafo: enlazar dentro del texto, no solo al final.

### Propiedades (frontmatter YAML)

Campos que uso: `type: nota|proyecto|daily`, `tags`, `fecha`, `estado: activo|pausado|hecho`, `alias`. Son consultables y los agentes también los escriben.

### Tags y carpetas

- La **carpeta** responde "de qué tipo es" (nota, proyecto, codegraph).
- El **tag** responde "de qué trata" (`#idea`, `#decisión`, `#almería`).
- No hacer una carpeta por tema ni duplicar la misma cosa en tag y carpeta.

### Daily notes y plantillas

- Ajustes → *Daily notes*: apuntar a una carpeta (p. ej. `00_Inbox/Daily` o `40_Diario`). Escribir en la nota de hoy y mover lo que merezca la pena a `10_Notas`.
- Ajustes → *Templates*: carpeta `90_Templates`. Tener una plantilla de nota y otra de proyecto con `type`, `fecha` y secciones vacías.
- Para fechas automáticas y variables, el plugin de comunidad **Templater**; el core no lo hace.

### Búsqueda

`tag:#decisión`, `path:"20_Proyectos"`, `file:X`, `-path:30_Codegraphs`, `/regex/`, `task:todo`, `line:(palabra otra)`.

Para ver solo las notas humanas (sin el ruido del código): `-path:30_Codegraphs`.

### Grafo

Colores configurados en `.obsidian/graph.json` (el primer grupo que coincide pinta el nodo):

| Consulta | Color | Qué pinta |
|---|---|---|
| `tag:#graphify/AMBIGUOUS` | rojo `#E03131` | nodos cuya procedencia no se resolvió |
| `tag:#graphify/INFERRED` | naranja `#F08C00` | nodos deducidos, no leídos del código |
| `tag:#graphify/EXTRACTED` | verde `#2F9E44` | nodos sacados del código fuente |
| `tag:#graphify/code` | azul `#4C6EF5` | nodos de código sin etiqueta de procedencia |
| `file:_COMMUNITY_` | violeta `#9C36B5` | notas de comunidad `_COMMUNITY_*.md` |

Las notas humanas se quedan con el color por defecto. El *local graph* (profundidad 2–3) va mejor mientras se escribe.

### Dataview y Bases

- **Dataview** (plugin de comunidad): tablas y listas por frontmatter, p. ej. `TABLE estado FROM "20_Proyectos"`. Las notas `_COMMUNITY_*.md` de Graphify ya traen bloques Dataview.
- **Bases**: plugin core de consultas; opcional.

### Copias

`git init` en el vault (en el host) y commits periódicos: gratis y con historial. Añadir `.obsidian/workspace*.json` a `.gitignore` (es estado de interfaz y solo genera conflictos). Si uso Obsidian Sync, no mezclarlo con git en las mismas notas sin decidir quién manda.

## Conectar con opencode

Tres formas, de menos a más fricción. **Aviso de versión**: la documentación V2 de opencode anida los servidores en `mcp.servers.<nombre>` y usa `disabled`; la V1 los cuelga de `mcp` con `enabled`. No escribir el JSON a mano: usar `opencode mcp add`, que lo genera con el esquema correcto.

### A. Sin MCP: abrir opencode en el vault

```bash
opencode ~/Documentos/IA/obsidian/Cerebro
```

Le da la carpeta como proyecto y lee/escribe notas con sus herramientas normales. Es lo único necesario para "pídeme que tome notas". Inconveniente: solo ve el vault; si se abre opencode en un repo, el vault no está accesible.

### B. MCPVault (recomendado para tener el vault desde cualquier proyecto)

Servidor MCP local stdio: lee los ficheros directamente, no necesita la app de Obsidian abierta ni plugins, confina las operaciones a la raíz del vault y admite `--read-only`. Requiere Node 22.12+.

```bash
opencode mcp add obsidian --global -- npx -y @bitbonsai/mcpvault@latest /home/ivan/Documentos/IA/obsidian/Cerebro
opencode mcp list
```

`--global` lo guarda en `~/.config/opencode/opencode.json` para todos los proyectos. Con `--read-only` al final de los args, solo lectura.

JSON equivalente (V2):

```jsonc
"mcp": { "servers": { "obsidian": {
  "type": "local",
  "command": ["npx", "@bitbonsai/mcpvault@latest", "/home/ivan/Documentos/IA/obsidian/Cerebro"]
}}}
```

### C. Plugin Local REST API con su servidor MCP

Para cuando hace falta *la app abierta*: nota activa, comandos de Obsidian, tags vivos (20 herramientas). Endpoint `https://127.0.0.1:27124/mcp/` con API key, `oauth: false`, certificado autofirmado. Obsidian debe estar abierto. Más frágil; usarlo solo si se necesita ese acceso.

### D. Obsidian CLI (complemento, no MCP)

Instalador 1.12.7: Ajustes → General → *Command line interface*.

```bash
obsidian search query="..."
obsidian create name="..." content="..."
obsidian daily:append content="- [ ] tarea"
obsidian tags counts
obsidian read
```

Requiere la app de escritorio corriendo (el primer comando la arranca). Opencode puede llamarlo por su herramienta de shell sin gastar contexto en herramientas MCP.

### Reglas para que opencode escriba igual que yo

`AGENTS.md` en la raíz del vault (opencode lo carga si trabaja dentro; también se puede apuntar desde la config global con `"instructions": ["~/Documentos/IA/obsidian/Cerebro/AGENTS.md"]`):

```markdown
# Convenciones del vault
- Escribe en español.
- 00_Inbox captura; 10_Notas notas permanentes (una idea por nota);
  20_Proyectos notas de proyecto; 30_Codegraphs es GENERADO: no lo edites a mano.
- Frontmatter obligatorio: type (nota|proyecto|daily), tags, fecha.
- Enlaza con [[wikilinks]] dentro del texto; no crees notas duplicadas: busca antes.
- No borres ni renombres notas existentes sin preguntar.
```

## Graphify + opencode

```bash
graphify install --platform opencode    # registra su skill
graphify extract . --code-only          # en la raíz del repo: graphify-out/graph.json
graphify export obsidian --dir <vault>/30_Codegraphs/<repo>
```

Los nodos de código aparecen ya coloreados en el grafo (verde EXTRACTED, naranja INFERRED, rojo AMBIGUOUS, azul código, violeta comunidades).

## Lo que haría

1. Empezar por **A** (opencode dentro del vault) una semana.
2. Si se trabaja desde repos y hacen falta notas, añadir **B** en modo lectura.
3. Dejar **C** para cuando el agente tenga que actuar sobre la nota abierta.
4. Un solo servidor MCP: cada uno mete ~15–20 herramientas al prompt y compiten con las de código.

## Salvedades

- MCPVault y el servidor del plugin son de la comunidad; Obsidian no tiene MCP oficial.
- El JSON de opencode cambia entre V1 y V2.
- La CLI de Obsidian exige la app de escritorio abierta.
- Si opencode está en otra máquina, la ruta del vault no es `/home/ivan/Documentos/IA/obsidian/Cerebro`.
