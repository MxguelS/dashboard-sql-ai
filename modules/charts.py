"""Gráficas desde una sola especificación: interactiva + PNG.

La especificación referencia columnas de un query_id ya ejecutado; el
servidor dibuja con los datos reales. Paleta shadcn zinc con rojo señal
como serie principal.
"""

from __future__ import annotations

import base64
import io

CHART_TYPES = ("bar", "line", "pie", "kpi")
SERIES_COLORS = ["#e5484d", "#fafafa", "#a1a1aa", "#52525b", "#d4d4d8"]
BACKGROUND = "#09090b"
FOREGROUND = "#fafafa"
MUTED = "#a1a1aa"
GRID = "#27272a"


def validate_spec(spec: dict, columns: list[str]) -> dict:
    chart_type = spec.get("type", "bar")
    if chart_type not in CHART_TYPES:
        raise ValueError(f"Tipo de gráfica no soportado: {chart_type}. Usa {CHART_TYPES}.")
    x, y = spec.get("x"), spec.get("y")
    if chart_type == "kpi":
        if y not in columns:
            raise ValueError(f"La columna KPI '{y}' no existe. Columnas: {columns}")
    else:
        for axis, col in (("x", x), ("y", y)):
            if col not in columns:
                raise ValueError(
                    f"La columna {axis}='{col}' no existe. Columnas: {columns}"
                )
    return {
        "type": chart_type,
        "x": x,
        "y": y,
        "title": str(spec.get("title") or "Sin título")[:160],
    }


def _series(spec: dict, rows: list[dict]) -> tuple[list, list]:
    if spec["type"] == "kpi":
        values = [r.get(spec["y"]) for r in rows]
        return ["total"], [values[0] if values else 0]
    return [r.get(spec["x"]) for r in rows], [r.get(spec["y"]) for r in rows]


def plotly_figure(spec: dict, rows: list[dict]):
    """Figura interactiva para el dashboard Streamlit."""
    import plotly.graph_objects as go

    labels, values = _series(spec, rows)
    if spec["type"] == "bar":
        trace = go.Bar(x=labels, y=values, marker_color=SERIES_COLORS[0])
    elif spec["type"] == "line":
        trace = go.Scatter(
            x=labels, y=values, mode="lines+markers",
            line=dict(color=SERIES_COLORS[0], width=2),
            marker=dict(color=SERIES_COLORS[0]),
        )
    elif spec["type"] == "pie":
        trace = go.Pie(labels=labels, values=values, marker=dict(colors=SERIES_COLORS))
    else:  # kpi
        trace = go.Indicator(mode="number", value=values[0] if values else 0)
    fig = go.Figure(trace)
    fig.update_layout(
        title=spec["title"],
        paper_bgcolor=BACKGROUND,
        plot_bgcolor=BACKGROUND,
        font=dict(color=FOREGROUND),
        xaxis=dict(gridcolor=GRID, color=MUTED),
        yaxis=dict(gridcolor=GRID, color=MUTED),
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig


def png_base64(spec: dict, rows: list[dict]) -> str:
    """PNG exportable renderizado en el servidor (matplotlib)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels, values = _series(spec, rows)
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    fig.patch.set_facecolor(BACKGROUND)
    ax.set_facecolor(BACKGROUND)
    if spec["type"] == "bar":
        ax.bar([str(v) for v in labels], values, color=SERIES_COLORS[0])
    elif spec["type"] == "line":
        ax.plot([str(v) for v in labels], values, color=SERIES_COLORS[0], marker="o")
    elif spec["type"] == "pie":
        ax.pie(values, labels=[str(v) for v in labels], colors=SERIES_COLORS,
               textprops={"color": FOREGROUND})
    else:
        ax.axis("off")
        ax.text(0.5, 0.5, str(values[0] if values else 0), ha="center", va="center",
                fontsize=42, color=FOREGROUND, weight="bold")
    ax.set_title(spec["title"], color=FOREGROUND)
    ax.tick_params(colors=MUTED)
    for spine in ax.spines.values():
        spine.set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", facecolor=BACKGROUND)
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode("ascii")
