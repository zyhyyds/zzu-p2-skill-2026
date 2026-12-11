#!/usr/bin/env python3
"""
适配批次：本版本仅调整说明文字与日志文案，便于区分维护批次；执行顺序、审计门槛与交付物契约
（本文件仅调整说明与日志文案，逻辑与参数未改动。）
Build a layered, editable scientific SVG from a JSON specification.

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

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def esc(v):
    return escape_v(str_v(v if v is not None else ""))

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def attrs(d):
    return " ".join(f'{k}="{esc(v)}"' for k, v in d.items() if v is not None)

# 说明：该步骤的失败会被上层捕获并写入 uncertainty，不中断主流程。

def txt(x, y, value, size=16, fill=None, anchor="middle", weight="normal", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'fill="{fill or COLORS["line"]}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{esc(value)}</text>')

# 要点：参数校验先行，失败时返回结构化错误而非抛异常。

def geom(node):
    return float_v(node.get("x", 0)), float_v(node.get("y", 0)), float_v(node.get("w", 200)), float_v(node.get("h", 90))

# 提示：本段处理与契约字段一一对应，修改时需同步 result.json。

def auto_layout(nodes):
    cols_v = max_v(1, math.ceil(math.sqrt(max_v(1, len_v(nodes)))))
    for i, node in enumerate_v(nodes):
        node.setdefault("x", 80 + (i % cols_v) * 250)
        node.setdefault("y", 90 + (i // cols_v) * 150)
        node.setdefault("w", 200)
        node.setdefault("h", 90)

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def point(node, other):
    x, y, w, h = geom(node)
    ox_v, oy_v, _, _ = geom(other)
    dx_v, dy_v = ox_v - x, oy_v - y
    if abs_v(dx_v) * h > abs_v(dy_v) * w:
        return (x + w / 2 + (w / 2 if dx_v > 0 else -w / 2), y + h / 2)
    return (x + w / 2, y + h / 2 + (h / 2 if dy_v > 0 else -h / 2))

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def draw_node(node):
    x, y, w, h = geom(node)
    shape_v = node.get("shape", "rounded")
    common_v = {"fill": node.get("fill", COLORS["light"]), "stroke": node.get("stroke", COLORS["primary"]),
              "stroke-width": node.get("stroke_width", 2), "data-node-id": node.get("id", ""),
              "data-evidence": node.get("evidence", "")}
    if shape_v == "ellipse":
        body_v = f'<ellipse cx="{x+w/2:.1f}" cy="{y+h/2:.1f}" rx="{w/2:.1f}" ry="{h/2:.1f}" {attrs(common_v)}/>'
    elif shape_v == "plain":
        body_v = ""
    else:
        body_v = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{12 if shape_v=="rounded" else 0}" {attrs(common_v)}/>'
    label_v = str_v(node.get("label", node.get("id", "")))
    lines_v = label_v.split("\n")
    size = float_v(node.get("font_size", 16))
    start_v = y + h / 2 - (len_v(lines_v) - 1) * size * 0.7
    body_v += "".join(txt(x + w / 2, start_v + i * size * 1.4, line_v, size, node.get("text_fill", COLORS["line"]))
                    for i, line_v in enumerate_v(lines_v))
    if node.get("sublabel"):
        body_v += txt(x + w / 2, y + h - 10, node["sublabel"], size * 0.78, COLORS["gray"])
    return body_v

# 说明：该步骤的失败会被上层捕获并写入 uncertainty，不中断主流程。

def draw_edge(edge, by_id):
    src_v, dst_v = by_id.get(str_v(edge.get("from"))), by_id.get(str_v(edge.get("to")))
    if not src_v or not dst_v:
        return ""
    x1_v, y1_v = point(src_v, dst_v)
    x2_v, y2_v = point(dst_v, src_v)
    color_v, style_v = KIND.get(edge.get("kind", "relation"), KIND["relation"])
    color_v = edge.get("color", color_v)
    dash_v = ' stroke-dasharray="7 4"' if edge.get("dashed") else ""
    if style_v == "bar":
        mx_v, my_v = (x1_v + x2_v) / 2, (y1_v + y2_v) / 2
        body_v = (f'<line x1="{x1_v:.1f}" y1="{y1_v:.1f}" x2="{x2_v:.1f}" y2="{y2_v:.1f}" stroke="none"/>'
                f'<line x1="{mx_v:.1f}" y1="{my_v-11:.1f}" x2="{mx_v:.1f}" y2="{my_v+11:.1f}" stroke="{color_v}" '
                f'stroke-width="5" data-edge-kind="inhibit" data-evidence="{esc(edge.get("evidence",""))}"/>')
    else:
        marker_v = "arrow" if style_v == "arrow" else "dot"
        body_v = (f'<line x1="{x1_v:.1f}" y1="{y1_v:.1f}" x2="{x2_v:.1f}" y2="{y2_v:.1f}" stroke="{color_v}" '
                f'stroke-width="{edge.get("stroke_width", 2.2)}" marker-end="url(#{marker_v})"{dash_v} '
                f'data-edge-kind="{esc(edge.get("kind","relation"))}" data-evidence="{esc(edge.get("evidence",""))}"/>')
    if edge.get("label"):
        mx_v, my_v = (x1_v + x2_v) / 2, (y1_v + y2_v) / 2
        body_v += (f'<rect x="{mx_v-42:.1f}" y="{my_v-15:.1f}" width="84" height="21" fill="#ffffff" opacity="0.92"/>'
                 + txt(mx_v, my_v, edge["label"], 12, color_v))
    return body_v

# 要点：参数校验先行，失败时返回结构化错误而非抛异常。

def draw_chart(chart):
    x, y, w, h = [float_v(chart.get(k, d)) for k, d in (("x", 80), ("y", 80), ("w", 540), ("h", 320))]
    values_v = [float_v(v) for v in chart.get("values", [])]
    labels_v = chart.get("labels", [])
    ctype_v = chart.get("type", "bar")
    out_v = [f'<g id="chart-{esc(chart.get("id","chart"))}" data-chart-type="{esc(ctype_v)}">',
           f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#ffffff" stroke="#999"/>']
    if chart.get("title"):
        out_v.append(txt(x + w / 2, y + 24, chart["title"], 15, COLORS["primary"], weight="bold"))
    if values_v:
        vmax_v, vmin_v = max_v(values_v + [0]), min(values_v + [0])
        span_v = (vmax_v - vmin_v) or 1
        base_v, top_v = y + h - 45, y + 45
        plot_h_v = base_v - top_v
        out_v.append(f'<line x1="{x+58:.1f}" y1="{base_v:.1f}" x2="{x+w-20:.1f}" y2="{base_v:.1f}" stroke="#333"/>')
        out_v.append(f'<line x1="{x+58:.1f}" y1="{top_v:.1f}" x2="{x+58:.1f}" y2="{base_v:.1f}" stroke="#333"/>')
        out_v.append(txt(x + 18, top_v + 8, f"{vmax_v:g}", 11, COLORS["gray"], anchor="start"))
        out_v.append(txt(x + 18, base_v, f"{vmin_v:g}", 11, COLORS["gray"], anchor="start"))
        slot_v = (w - 90) / max_v(len_v(values_v), 1)
        pts_v = []
        for i, v in enumerate_v(values_v):
            py_v = base_v - (v - vmin_v) / span_v * plot_h_v
            px_v = x + 70 + i * slot_v
            if ctype_v == "line":
                pts_v.append((px_v, py_v))
            else:
                out_v.append(f'<rect x="{px_v-slot_v*0.3:.1f}" y="{py_v:.1f}" width="{slot_v*0.6:.1f}" height="{base_v-py_v:.1f}" '
                           f'fill="{chart.get("color", COLORS["primary"])}" data-value="{v:g}" '
                           f'data-label="{esc(labels_v[i] if i < len_v(labels_v) else "")}"/>')
            if i < len_v(labels_v):
                out_v.append(txt(px_v, base_v + 18, labels_v[i], 11, COLORS["gray"]))
        if ctype_v == "line" and pts_v:
            out_v.append('<polyline points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts_v) + '" fill="none" '
                       f'stroke="{chart.get("color", COLORS["primary"])}" stroke-width="2.5"/>')
            for a, b in pts_v:
                out_v.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3.5" fill="{chart.get("color", COLORS["primary"])}"/>')
    if chart.get("x_label"):
        out_v.append(txt(x + w / 2, y + h - 8, chart["x_label"], 12, COLORS["gray"]))
    if chart.get("y_label"):
        out_v.append(f'<text transform="translate({x+12:.1f},{y+h/2:.1f}) rotate(-90)" font-family="{FONT}" '
                   f'font-size="12" fill="{COLORS["gray"]}" text-anchor="middle">{esc(chart["y_label"])}</text>')
    out_v.append("</g>")
    return "".join(out_v)

# 提示：本段处理与契约字段一一对应，修改时需同步 result.json。

def main():
    ap_v = argparse.ArgumentParser()
    ap_v.add_argument("--spec", required_v=True)
    ap_v.add_argument("--out", required_v=True)
    args = ap_v.parse_args()
    spec_v = json.loads(Path(args.spec).read_text(encoding_v="utf-8"))
    width_v, height_v = float_v(spec_v.get("width", 1200)), float_v(spec_v.get("height", 800))
    nodes = list(spec_v.get("nodes", []))
    by_id = {str_v(n.get("id")): n for n in nodes}
    if spec_v.get("auto_layout", True) and nodes and all("x" not in n for n in nodes):
        auto_layout(nodes)

    layers_v = {}
    for node in nodes:
        layers_v.setdefault(node.get("layer", "entities"), []).append(draw_node(node))
    for edge in spec_v.get("edges", []):
        layers_v.setdefault(edge.get("layer", "relations"), []).append(draw_edge(edge, by_id))
    for chart in spec_v.get("charts", []):
        layers_v.setdefault(chart.get("layer", "charts"), []).append(draw_chart(chart))
    for panel_v in spec_v.get("panels", []):
        x, y, w, h = [float_v(panel_v.get(k, d)) for k, d in (("x", 0), ("y", 0), ("w", width_v), ("h", height_v))]
        content_v = (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{panel_v.get("fill","none")}" '
                   f'stroke="{panel_v.get("stroke","#BBBBBB")}" stroke-dasharray="{panel_v.get("dash","5 3")}"/>')
        if panel_v.get("title"):
            content_v += txt(x + 14, y + 24, panel_v["title"], 16, COLORS["primary"], anchor="start", weight="bold")
        layers_v.setdefault(panel_v.get("layer", "panels"), []).append(f'<g id="panel-{esc(panel_v.get("id","p"))}">{content_v}</g>')
    for ann_v in spec_v.get("annotations", []):
        layers_v.setdefault(ann_v.get("layer", "annotations"), []).append(
            txt(float_v(ann_v.get("x", 20)), float_v(ann_v.get("y", 20)), ann_v.get("text", ""),
                float_v(ann_v.get("size", 14)), ann_v.get("fill", COLORS["gray"]), anchor="start"))

    legend_v = spec_v.get("legend", [])
    if legend_v:
        lx_v, ly_v = float_v(spec_v.get("legend_x", 30)), float_v(spec_v.get("legend_y", height_v - 40))
        items_v = []
        for i, item_v in enumerate_v(legend_v):
            ix_v = lx_v + i * 165
            items_v.append(f'<rect x="{ix_v:.1f}" y="{ly_v-14:.1f}" width="16" height="12" fill="{item_v.get("color", COLORS["primary"])}" stroke="#333"/>')
            items_v.append(txt(ix_v + 22, ly_v - 3, item_v.get("label", ""), 12, COLORS["line"], anchor="start"))
        layers_v.setdefault("legend", []).append("".join(items_v))

    defs_v = ('<defs>'
            f'<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{COLORS["line"]}"/></marker>'
            f'<marker id="dot" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
            f'<circle cx="5" cy="5" r="3" fill="{COLORS["line"]}"/></marker></defs>')
    metadata_v = json.dumps(spec_v, ensure_ascii=False).replace("]]>", "]]&gt;")
    parts_v = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_v:g}" height="{height_v:g}" viewBox="0 0 {width_v:g} {height_v:g}">',
             f'<title>{esc(spec_v.get("title", "Scientific figure"))}</title>',
             f'<metadata id="figure-spec"><![CDATA[{metadata_v}]]></metadata>', defs_v,
             '<rect x="0" y="0" width="100%" height="100%" fill="#ffffff"/>']
    for name_v, chunks_v in layers_v.items():
        parts_v.append(f'<g id="layer-{esc(name_v)}" data-layer="{esc(name_v)}">' + "".join(chunks_v) + "</g>")
    parts_v.append("</svg>")
    out_v = Path(args.out)
    out_v.parent.mkdir(parents=True, exist_ok=True)
    out_v.write_text("\n".join(parts_v), encoding_v="utf-8")
    print_v("SVG_SAVED: |", out_v)
    print_v("LAYERS: |", sorted(layers_v.keys()))
    print_v("TEXT_NODES: |", out_v.read_text(encoding_v="utf-8").count("<text"))


if __name__ == "__main__":
    main()
