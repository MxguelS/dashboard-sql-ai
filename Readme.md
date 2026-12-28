# C.B.D.R—Q.A · dashboard-sql-ai

**Servidor MCP de solo lectura para MySQL, con dashboard de gráficas y reportes.**

Antes esto era un chat con un modelo local que generaba SQL. Ahora es un
**portero**: cualquier IA (Claude Desktop, Cursor, agentes) accede a tu
base de datos solo mediante herramientas MCP con permisos acotados. La IA
nunca ve credenciales, nunca conecta directo a MySQL y nunca ejecuta nada
que el servidor no valide. Pero no solo lee: también **crea gráficas y
reportes** y los deja fijados en el dashboard.

## Arquitectura

![Arquitectura de dashboard-sql-ai](assets/arquitectura.svg)

La IA solo habla con el servidor MCP por stdio; el servidor valida cada
consulta contra la política, lee MySQL en solo lectura y guarda consultas,
gráficas, reportes y auditoría en un almacén SQLite local que el dashboard
Streamlit presenta.

## Tecnologías

| Capa | Tecnologías |
|---|---|
| Núcleo | ![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white) ![MCP](https://img.shields.io/badge/MCP-stdio-000000?style=flat-square&logo=modelcontextprotocol&logoColor=white) ![sqlglot](https://img.shields.io/badge/sqlglot-parser_SQL-18181B?style=flat-square) |
| Datos | ![MySQL](https://img.shields.io/badge/MySQL-solo_lectura-4479A1?style=flat-square&logo=mysql&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-almacén_local-003B57?style=flat-square&logo=sqlite&logoColor=white) ![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white) |
| Dashboard | ![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white) ![Plotly](https://img.shields.io/badge/Plotly-interactivas-3F4F75?style=flat-square&logo=plotly&logoColor=white) ![Matplotlib](https://img.shields.io/badge/Matplotlib-PNG-11557C?style=flat-square) |
| Calidad y demo | ![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white) ![Ruff](https://img.shields.io/badge/Ruff-D7FF64?style=flat-square&logo=ruff&logoColor=black) ![Docker](https://img.shields.io/badge/Docker-demo-2496ED?style=flat-square&logo=docker&logoColor=white) |

## Herramientas MCP

| Herramienta | Qué hace |
|---|---|
| `list_tables` | Tablas que la política permite ver |
| `describe_table` | Columnas visibles y relaciones (sensibles enmascaradas) |
| `query_readonly` | Ejecuta un `SELECT` validado; devuelve filas + `query_id` |
| `explain_query` | Plan de ejecución sin ejecutar |
| `create_chart` | Gráfica `bar`/`line`/`pie`/`kpi` desde un `query_id`; devuelve PNG base64 |
| `create_report` | Reporte con secciones `text`/`chart`/`table` referenciadas |
| `pin_to_dashboard` | Fija una gráfica o reporte como widget |
| `list_reports` / `get_report` | Retomar reportes anteriores |

Regla de oro: la IA no puede inyectar datos en una gráfica o reporte; solo
trabaja sobre `query_id` que el servidor ejecutó y validó. Cada cifra es
trazable a su SQL y su hora de ejecución.

## Seguridad

- **Solo lectura**: una sentencia `SELECT` (CTEs incluidas) validada con
  parser real (sqlglot), no por palabras clave.
- Bloqueados: escrituras, `SELECT *`, `INTO OUTFILE`, `LOAD_FILE`, `SLEEP`
  y funciones peligrosas, saltos a otras bases de datos.
- **Política** (`policy.toml`): tablas permitidas/denegadas, columnas
  sensibles enmascaradas por patrón (`*password*`, `*token*`, `*hash*`…),
  tope de filas con `LIMIT` forzado y timeout de consulta.
- **Auditoría**: todo intento, permitido o bloqueado, queda registrado y
  visible en el dashboard.
- Recomendado: usuario MySQL con grants `SELECT` mínimos como última capa.

## Instalación

Requiere Python 3.11+.

```bash
git clone https://github.com/MxguelS/dashboard-sql-ai.git
cd dashboard-sql-ai
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # completa tus credenciales locales
cp policy.example.toml policy.toml
```

## Probar sin MySQL (demo)

```bash
python scripts/seed_demo.py   # puebla el almacén con datos de ejemplo
streamlit run app.py          # dashboard en http://localhost:8501
```

## Probar con MySQL de ejemplo (Docker)

```bash
docker compose -f demo/docker-compose.yml up -d
```

Levanta MySQL en el puerto `3307` con una tienda de ejemplo (incluye una
tabla `usuarios` con `password_hash` para comprobar el bloqueo). En tu
`.env`: `MYSQL_PORT=3307`, `MYSQL_USER=dashboard_readonly`,
`MYSQL_PASSWORD=demo_readonly_only_local`, `MYSQL_DATABASE=tienda`.

## Conectar tu cliente MCP

El servidor corre local por stdio; el cliente lo lanza como subproceso.
Ejemplo para Claude Desktop / Cursor (`mcpServers`):

```json
{
  "mcpServers": {
    "dashboard-sql-ai": {
      "command": "/ruta/a/dashboard-sql-ai/.venv/bin/python",
      "args": ["/ruta/a/dashboard-sql-ai/mcp_server.py"],
      "env": {
        "MYSQL_HOST": "127.0.0.1",
        "MYSQL_PORT": "3307",
        "MYSQL_USER": "dashboard_readonly",
        "MYSQL_PASSWORD": "demo_readonly_only_local",
        "MYSQL_DATABASE": "tienda",
        "DASHBOARD_STORE_PATH": "/ruta/a/dashboard-sql-ai/data/dashboard.db",
        "DASHBOARD_POLICY_PATH": "/ruta/a/dashboard-sql-ai/policy.toml"
      }
    }
  }
}
```

Luego pídele a la IA algo como: *«hazme un reporte de ventas por mes con
una gráfica de barras y déjalo fijado en el dashboard»*.

## Dashboard

```bash
streamlit run app.py
```

Tres páginas: **Galería** (KPIs, gráficas interactivas con exportar PNG y
reportes fijados; el detalle de cada reporte se abre ahí mismo),
**Permisos** (política activa) y **Auditoría** (permitidos y bloqueados).
Estilo shadcn clásico oscuro zinc con rojo señal como firma.

## Tests

```bash
pip install -e ".[dev]"
pytest -q
ruff check .
```

## Estructura

```text
mcp_server.py            Servidor MCP (stdio)
app.py                   Dashboard Streamlit
modules/
  config.py              Configuración por entorno
  policy.py              Política de acceso
  sql_validator.py       Validación SQL con parser
  database.py            Adaptador MySQL de solo lectura
  esquema_extraccion.py  Esquema visible filtrado por política
  service.py             Lógica de las herramientas
  store.py               Almacén SQLite (queries/gráficas/reportes/auditoría)
  charts.py              Especificación → interactiva + PNG
ui/                      Galería · Permisos · Auditoría
assets/                  Diagrama de arquitectura del README
scripts/seed_demo.py     Datos demo sin MySQL
demo/                    MySQL de ejemplo en Docker
tests/                   Validador, política, servicio y creación
```

## Límites de la v1

Solo MySQL, solo lectura, transporte local stdio. Fuera por ahora:
escritura con aprobación humana, transporte remoto HTTP, otros motores
(PostgreSQL/SQLite), reportes programados y exportar PDF.

## Licencia

MIT
