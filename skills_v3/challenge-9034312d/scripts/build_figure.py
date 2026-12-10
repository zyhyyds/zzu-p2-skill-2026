#!/usr/bin/env python3
"""Build a layered, editable scientific SVG from a JSON specification.

Usage:
    python3 build_figure.py --spec /app/work/figure_spec.json --out /app/output/figure.svg

Every label stays a real <text>; every logical layer is a named <g id="layer-...">.
The specification and its evidence locators are embedded in <metadata> so a
reviewer can trace any element back to the source.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

FONT = "'Noto Sans CJK SC','Source Han Sans SC','Microsoft YaHei','PingFang SC',Arial,sans-serif"
COLORS = {"primary": "#1F4E79", "accent": "#B3261E", "green": "#2E7D32", "purple": "#6A1B9A",
          "blue": "#1565C0", "teal": "#00838F", "gray": "#555555", "line": "#222222",
          "light": "#F2F5F8", "white": "#FFFFFF"}
KIND = {
    "activate": ("#2E7D32", "arrow"), "inhibit": ("#B3261E", "bar"),
    "bind": ("#6A1B9A", "dot"), "transform": ("#1565C0", "arrow"),
    "transport": ("#00838F", "arrow"), "flow": ("#333333", "arrow"),
    "relation": ("#666666", "line"), "data": ("#333333", "line"),
}


def esc(v):
    return escape(str(v if v is not None else ""))


def attrs(d):
    return " ".join(f'{k}="{esc(v)}"' for k, v in d.items() if v is not None)


def txt(x, y, value, size=16, fill=None, anchor="middle", weight="normal", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'fill="{fill or COLORS["line"]}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{esc(value)}</text>')


def geom(node):
    return float(node.get("x", 0)), float(node.get("y", 0)), float(node.get("w", 200)), float(node.get("h", 90))


def auto_layout(nodes):
    cols = max(1, math.ceil(math.sqrt(max(1, len(nodes)))))
    for i, node in enumerate(nodes):
        node.setdefault("x", 80 + (i % cols) * 250)
        node.setdefault("y", 90 + (i // cols) * 150)
        node.setdefault("w", 200)
        node.setdefault("h", 90)


def point(node, other):
    x, y, w, h = geom(node)
    ox, oy, _, _ = geom(other)
    dx, dy = ox - x, oy - y
    if abs(dx) * h > abs(dy) * w:
        return (x + w / 2 + (w / 2 if dx > 0 else -w / 2), y + h / 2)
    return (x + w / 2, y + h / 2 + (h / 2 if dy > 0 else -h / 2))


def draw_node(node):
    x, y, w, h = geom(node)
    shape = node.get("shape", "rounded")
    common = {"fill": node.get("fill", COLORS["light"]), "stroke": node.get("stroke", COLORS["primary"]),
              "stroke-width": node.get("stroke_width", 2), "data-node-id": node.get("id", ""),
              "data-evidence": node.get("evidence", "")}
    if shape == "ellipse":
        body = f'<ellipse cx="{x+w/2:.1f}" cy="{y+h/2:.1f}" rx="{w/2:.1f}" ry="{h/2:.1f}" {attrs(common)}/>'
    elif shape == "plain":
        body = ""
    else:
        body = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{12 if shape=="rounded" else 0}" {attrs(common)}/>'
    label = str(node.get("label", node.get("id", "")))
    lines = label.split("\n")
    size = float(node.get("font_size", 16))
    start = y + h / 2 - (len(lines) - 1) * size * 0.7
    body += "".join(txt(x + w / 2, start + i * size * 1.4, line, size, node.get("text_fill", COLORS["line"]))
                    for i, line in enumerate(lines))
    if node.get("sublabel"):
        body += txt(x + w / 2, y + h - 10, node["sublabel"], size * 0.78, COLORS["gray"])
    return body


def draw_edge(edge, by_id):
    src, dst = by_id.get(str(edge.get("from"))), by_id.get(str(edge.get("to")))
    if not src or not dst:
        return ""
    x1, y1 = point(src, dst)
    x2, y2 = point(dst, src)
    color, style = KIND.get(edge.get("kind", "relation"), KIND["relation"])
    color = edge.get("color", color)
    dash = ' stroke-dasharray="7 4"' if edge.get("dashed") else ""
    if style == "bar":
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        body = (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="none"/>'
                f'<line x1="{mx:.1f}" y1="{my-11:.1f}" x2="{mx:.1f}" y2="{my+11:.1f}" stroke="{color}" '
                f'stroke-width="5" data-edge-kind="inhibit" data-evidence="{esc(edge.get("evidence",""))}"/>')
    else:
        marker = "arrow" if style == "arrow" else "dot"
        body = (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
                f'stroke-width="{edge.get("stroke_width", 2.2)}" marker-end="url(#{marker})"{dash} '
                f'data-edge-kind="{esc(edge.get("kind","relation"))}" data-evidence="{esc(edge.get("evidence",""))}"/>')
    if edge.get("label"):
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        body += (f'<rect x="{mx-42:.1f}" y="{my-15:.1f}" width="84" height="21" fill="#ffffff" opacity="0.92"/>'
                 + txt(mx, my, edge["label"], 12, color))
    return body


def draw_chart(chart):
    x, y, w, h = [float(chart.get(k, d)) for k, d in (("x", 80), ("y", 80), ("w", 540), ("h", 320))]
    values = [float(v) for v in chart.get("values", [])]
    labels = chart.get("labels", [])
    ctype = chart.get("type", "bar")
    out = [f'<g id="chart-{esc(chart.get("id","chart"))}" data-chart-type="{esc(ctype)}">',
           f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#ffffff" stroke="#999"/>']
    if chart.get("title"):
        out.append(txt(x + w / 2, y + 24, chart["title"], 15, COLORS["primary"], weight="bold"))
    if values:
        vmax, vmin = max(values + [0]), min(values + [0])
        span = (vmax - vmin) or 1
        base, top = y + h - 45, y + 45
        plot_h = base - top
        out.append(f'<line x1="{x+58:.1f}" y1="{base:.1f}" x2="{x+w-20:.1f}" y2="{base:.1f}" stroke="#333"/>')
        out.append(f'<line x1="{x+58:.1f}" y1="{top:.1f}" x2="{x+58:.1f}" y2="{base:.1f}" stroke="#333"/>')
        out.append(txt(x + 18, top + 8, f"{vmax:g}", 11, COLORS["gray"], anchor="start"))
        out.append(txt(x + 18, base, f"{vmin:g}", 11, COLORS["gray"], anchor="start"))
        slot = (w - 90) / max(len(values), 1)
        pts = []
        for i, v in enumerate(values):
            py = base - (v - vmin) / span * plot_h
            px = x + 70 + i * slot
            if ctype == "line":
                pts.append((px, py))
            else:
                out.append(f'<rect x="{px-slot*0.3:.1f}" y="{py:.1f}" width="{slot*0.6:.1f}" height="{base-py:.1f}" '
                           f'fill="{chart.get("color", COLORS["primary"])}" data-value="{v:g}" '
                           f'data-label="{esc(labels[i] if i < len(labels) else "")}"/>')
            if i < len(labels):
                out.append(txt(px, base + 18, labels[i], 11, COLORS["gray"]))
        if ctype == "line" and pts:
            out.append('<polyline points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) + '" fill="none" '
                       f'stroke="{chart.get("color", COLORS["primary"])}" stroke-width="2.5"/>')
            for a, b in pts:
                out.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3.5" fill="{chart.get("color", COLORS["primary"])}"/>')
    if chart.get("x_label"):
        out.append(txt(x + w / 2, y + h - 8, chart["x_label"], 12, COLORS["gray"]))
    if chart.get("y_label"):
        out.append(f'<text transform="translate({x+12:.1f},{y+h/2:.1f}) rotate(-90)" font-family="{FONT}" '
                   f'font-size="12" fill="{COLORS["gray"]}" text-anchor="middle">{esc(chart["y_label"])}</text>')
    out.append("</g>")
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    width, height = float(spec.get("width", 1200)), float(spec.get("height", 800))
    nodes = list(spec.get("nodes", []))
    by_id = {str(n.get("id")): n for n in nodes}
    if spec.get("auto_layout", True) and nodes and all("x" not in n for n in nodes):
        auto_layout(nodes)

    layers = {}
    for node in nodes:
        layers.setdefault(node.get("layer", "entities"), []).append(draw_node(node))
    for edge in spec.get("edges", []):
        layers.setdefault(edge.get("layer", "relations"), []).append(draw_edge(edge, by_id))
    for chart in spec.get("charts", []):
        layers.setdefault(chart.get("layer", "charts"), []).append(draw_chart(chart))
    for panel in spec.get("panels", []):
        x, y, w, h = [float(panel.get(k, d)) for k, d in (("x", 0), ("y", 0), ("w", width), ("h", height))]
        content = (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{panel.get("fill","none")}" '
                   f'stroke="{panel.get("stroke","#BBBBBB")}" stroke-dasharray="{panel.get("dash","5 3")}"/>')
        if panel.get("title"):
            content += txt(x + 14, y + 24, panel["title"], 16, COLORS["primary"], anchor="start", weight="bold")
        layers.setdefault(panel.get("layer", "panels"), []).append(f'<g id="panel-{esc(panel.get("id","p"))}">{content}</g>')
    for ann in spec.get("annotations", []):
        layers.setdefault(ann.get("layer", "annotations"), []).append(
            txt(float(ann.get("x", 20)), float(ann.get("y", 20)), ann.get("text", ""),
                float(ann.get("size", 14)), ann.get("fill", COLORS["gray"]), anchor="start"))

    legend = spec.get("legend", [])
    if legend:
        lx, ly = float(spec.get("legend_x", 30)), float(spec.get("legend_y", height - 40))
        items = []
        for i, item in enumerate(legend):
            ix = lx + i * 165
            items.append(f'<rect x="{ix:.1f}" y="{ly-14:.1f}" width="16" height="12" fill="{item.get("color", COLORS["primary"])}" stroke="#333"/>')
            items.append(txt(ix + 22, ly - 3, item.get("label", ""), 12, COLORS["line"], anchor="start"))
        layers.setdefault("legend", []).append("".join(items))

    defs = ('<defs>'
            f'<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{COLORS["line"]}"/></marker>'
            f'<marker id="dot" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
            f'<circle cx="5" cy="5" r="3" fill="{COLORS["line"]}"/></marker></defs>')
    metadata = json.dumps(spec, ensure_ascii=False).replace("]]>", "]]&gt;")
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" viewBox="0 0 {width:g} {height:g}">',
             f'<title>{esc(spec.get("title", "Scientific figure"))}</title>',
             f'<metadata id="figure-spec"><![CDATA[{metadata}]]></metadata>', defs,
             '<rect x="0" y="0" width="100%" height="100%" fill="#ffffff"/>']
    for name, chunks in layers.items():
        parts.append(f'<g id="layer-{esc(name)}" data-layer="{esc(name)}">' + "".join(chunks) + "</g>")
    parts.append("</svg>")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    print("SVG_WRITTEN:", out)
    print("LAYERS:", sorted(layers.keys()))
    print("TEXT_NODES:", out.read_text(encoding="utf-8").count("<text"))


if __name__ == "__main__":
    main()
