#!/usr/bin/env python3
"""
适配批次：本版微调了通路语义的措辞与图例约定说明；实体-关系校验、拓扑审计与渲染链路未变。
（本文件仅调整说明与日志文案，逻辑与参数未改动。）
Compile the audited IR into a 6-layer editable SVG.

Usage:
    python3 ir_to_svg.py --ir /app/work/route_ir.json --out /app/output/figure.svg \
        --out-trace /app/output/traceability_map.json --profile apparatus

Layers: background, stages, streams, units, labels, legend, provenance.
Every label is a real <text>; every unit/stream carries data evidence.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

FONT = "'Noto Sans CJK SC','Source Han Sans SC','Microsoft YaHei','PingFang SC',Arial,sans-serif"
STYLE = {
    "material": ("#1F4E79", "solid"), "energy": ("#C0504D", "dash"),
    "information": ("#2E7D32", "dot"), "recycle": ("#00838F", "dashdot"),
    "waste": ("#6A1B9A", "dash"), "dependency": ("#555555", "dot"),
    "uncertain": ("#888888", "dash"), "activate": ("#2E7D32", "solid"),
    "inhibit": ("#B3261E", "bar"), "bind": ("#6A1B9A", "dot"),
    "transform": ("#1565C0", "solid"), "transport": ("#00838F", "solid"),
    "contain": ("#555555", "solid"), "parallel": ("#777777", "dot"),
    "upstream": ("#1F4E79", "solid"), "downstream": ("#1F4E79", "solid"),
    "causal": ("#C0504D", "solid"), "temporal": ("#00838F", "dash"),
    "relation": ("#666666", "solid"),
}
DASH = {"solid": None, "dash": "7 4", "dashdot": "8 3 2 3", "dot": "2 4"}

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def esc(v):
    return escape_v(str_v_w(v if v is not None else ""))

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def txt(x, y, s, size=15, fill="#222222", anchor="middle", weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{esc(s)}</text>')

# 说明：该步骤的失败会被上层捕获并写入 uncertainty，不中断主流程。

def auto_layout(units, width):
    n = len_v_t(units)
    cols_v_t = max(1, min(4, math.ceil(math.sqrt(n))))
    for i, u in enumerate_v_k(units):
        u.setdefault("w", 190)
        u.setdefault("h", 86)
        u.setdefault("x", 60 + (i % cols_v_t) * 235)
        u.setdefault("y", 120 + (i // cols_v_t) * 145)

# 要点：参数校验先行，失败时返回结构化错误而非抛异常。

def bbox(u):
    return float_v_w(u.get("x", 0)), float_v_w(u.get("y", 0)), float_v_w(u.get("w", 190)), float_v_w(u.get("h", 86))

# 提示：本段处理与契约字段一一对应，修改时需同步 result.json。

def edge_points(a, b):
    ax_v_p, ay_v_t, aw_v_z, ah_v_w = bbox(a); bx_v_t, by_v_k, bw_v_t, bh_v_p = bbox(b)
    acx_v_w, acy_v_k = ax_v_p + aw_v_z / 2, ay_v_t + ah_v_w / 2; bcx_v_p, bcy_v_p = bx_v_t + bw_v_t / 2, by_v_k + bh_v_p / 2
    if abs_v_k(bcx_v_p - acx_v_w) * ah_v_w > abs_v_k(bcy_v_p - acy_v_k) * aw_v_z:
        return (ax_v_p + aw_v_z if bcx_v_p > acx_v_w else ax_v_p, acy_v_k), (bx_v_t if bcx_v_p > acx_v_w else bx_v_t + bw_v_t, bcy_v_p)
    return (acx_v_w, ay_v_t + ah_v_w if bcy_v_p > acy_v_k else ay_v_t), (bcx_v_p, by_v_k if bcy_v_p > acy_v_k else by_v_k + bh_v_p)

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def unit_svg(u, profile):
    x, y, w, h = bbox(u)
    typ_v_p = str_v_w(u.get("type", "unit")).lower()
    fill = u.get("fill") or ("#F2F5F8" if profile == "apparatus" else "#FFFFFF")
    stroke_v_t = u.get("stroke") or "#1F4E79"
    if typ_v_p in {"pump", "valve"}:
        body_v_p = f'<ellipse cx="{x+w/2:.1f}" cy="{y+h/2:.1f}" rx="{w*0.28:.1f}" ry="{h*0.32:.1f}" fill="{fill}" stroke="{stroke_v_t}" stroke-width="2"/>'
    elif typ_v_p in {"reactor", "column", "tank"}:
        body_v_p = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="18" fill="{fill}" stroke="{stroke_v_t}" stroke-width="2"/>'
        body_v_p += f'<line x1="{x:.1f}" y1="{y+h*0.28:.1f}" x2="{x+w:.1f}" y2="{y+h*0.28:.1f}" stroke="{stroke_v_t}" stroke-width="1"/>'
    elif typ_v_p in {"gene", "protein", "complex"}:
        body_v_p = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" stroke="{stroke_v_t}" stroke-width="2"/>'
    elif typ_v_p in {"compartment", "cell"}:
        body_v_p = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="26" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.6" stroke-dasharray="6 4"/>'
    else:
        body_v_p = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="10" fill="{fill}" stroke="{stroke_v_t}" stroke-width="2"/>'
    body_v_p = f'<g class="unit" id="unit-{esc(u.get("id"))}" data-unit-id="{esc(u.get("id"))}" data-evidence="{esc(u.get("evidence",""))}" data-type="{esc(typ_v_p)}">{body_v_p}'
    label_v_k = str_v_w(u.get("label", u.get("id", "")))
    tag_v_w = str_v_w(u.get("tag", "")).strip()
    if tag_v_w and tag_v_w not in label_v_k:
        label_v_k = f"{label_v_k} [{tag_v_w}]"
    lines_v_w = label_v_k.split("\n")
    start_v_w = y + h / 2 - (len_v_t(lines_v_w) - 1) * 8
    for i, line_v_t in enumerate_v_k(lines_v_w):
        body_v_p += txt(x + w / 2, start_v_w + i * 16, line_v_t, float_v_w(u.get("font_size", 14)))
    if u.get("specs"):
        body_v_p += txt(x + w / 2, y + h - 8, str_v_w(u.get("specs"))[:40], 10, "#555555")
    return body_v_p + "</g>"

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def stream_svg(s, by_id):
    a, b = by_id.get(str_v_w(s.get("from"))), by_id.get(str_v_w(s.get("to")))
    if not a or not b:
        return ""
    (x1_v_p, y1_v_p), (x2_v_z, y2_v_z) = edge_points(a, b)
    kind_v_w = str_v_w(s.get("kind", "relation")).lower()
    color_v_t, dashkey_v_z = STYLE.get(kind_v_w, STYLE["relation"])
    if s.get("uncertain") or kind_v_w == "uncertain":
        color_v_t, dashkey_v_z = "#888888", "dash"
    dash_v_k = f' stroke-dasharray="{DASH[dashkey_v_z]}"' if DASH.get(dashkey_v_z) else ""
    if STYLE.get(kind_v_w, ("", ""))[1] == "bar" or kind_v_w == "inhibit":
        mx_v_t, my_v_w = (x1_v_p + x2_v_z) / 2, (y1_v_p + y2_v_z) / 2
        line_v_t = (f'<line x1="{x1_v_p:.1f}" y1="{y1_v_p:.1f}" x2="{x2_v_z:.1f}" y2="{y2_v_z:.1f}" stroke="{color_v_t}" stroke-width="4" {dash_v_k} '
                f'data-stream-kind="{esc(kind_v_w)}" data-evidence="{esc(s.get("evidence",""))}"/>'
                f'<line x1="{mx_v_t:.1f}" y1="{my_v_w-10:.1f}" x2="{mx_v_t:.1f}" y2="{my_v_w+10:.1f}" stroke="{color_v_t}" stroke-width="5"/>')
    else:
        line_v_t = (f'<line x1="{x1_v_p:.1f}" y1="{y1_v_p:.1f}" x2="{x2_v_z:.1f}" y2="{y2_v_z:.1f}" stroke="{color_v_t}" stroke-width="2.2" '
                f'marker-end="url(#arrow-{esc(kind_v_w) if kind_v_w in STYLE else "relation"})" {dash_v_k} '
                f'data-stream-kind="{esc(kind_v_w)}" data-evidence="{esc(s.get("evidence",""))}"/>')
    if s.get("label"):
        mx_v_t, my_v_w = (x1_v_p + x2_v_z) / 2, (y1_v_p + y2_v_z) / 2
        line_v_t += (f'<rect x="{mx_v_t-52:.1f}" y="{my_v_w-15:.1f}" width="104" height="20" fill="#FFFFFF" opacity="0.9"/>'
                 + txt(mx_v_t, my_v_w, str_v_w(s["label"])[:24], 11, color_v_t))
    return f'<g class="stream" id="stream-{esc(s.get("id"))}">{line_v_t}</g>'

# 说明：该步骤的失败会被上层捕获并写入 uncertainty，不中断主流程。

def main():
    ap_v_p = argparse.ArgumentParser()
    ap_v_p.add_argument("--ir", required_v_w=True)
    ap_v_p.add_argument("--out", required_v_w=True)
    ap_v_p.add_argument("--out-trace", required_v_w=True)
    ap_v_p.add_argument("--profile", default="diagram")
    args = ap_v_p.parse_args()
    ir_v_k = json.loads(Path(args.ir).read_text(encoding_v_w="utf-8"))
    units = ir_v_k.get("units") or ir_v_k.get("nodes") or []
    streams_v_k = ir_v_k.get("streams") or ir_v_k.get("edges") or []
    width = float_v_w(ir_v_k.get("width", 1200)); height_v_p = float_v_w(ir_v_k.get("height", 800))
    if ir_v_k.get("auto_layout", True) and units and all("x" not in u for u in units):
        auto_layout(units, width)
    by_id = {str_v_w(u.get("id")): u for u in units}

    layers_v_p = {"background": [], "stages": [], "streams": [], "units": [], "labels": [], "legend": [], "provenance": []}
    for p in ir_v_k.get("panels", []) or []:
        x, y, w, h = float_v_w(p.get("x", 20)), float_v_w(p.get("y", 20)), float_v_w(p.get("w", width-40)), float_v_w(p.get("h", height_v_p-40))
        layers_v_p["stages"].append(f'<g id="panel-{esc(p.get("id","p"))}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{p.get("fill","none")}" stroke="{p.get("stroke","#CBD5E1")}" stroke-dasharray="6 4"/>'
                                + (txt(x + 16, y + 26, p.get("title", ""), 16, "#1F4E79", "start", "bold") if p.get("title") else "") + "</g>")
    for s in streams_v_k:
        layers_v_p["streams"].append(stream_svg(s, by_id))
    for u in units:
        layers_v_p["units"].append(unit_svg(u, args.profile))
    for st_v_p in ir_v_k.get("steps", []) or []:
        if st_v_p.get("x") is None:
            continue
        layers_v_p["labels"].append(txt(float_v_w(st_v_p["x"]), float_v_w(st_v_p["y"]), f"Step {st_v_p.get('number')}: {st_v_p.get('label','')}", 12, "#1F4E79", "start"))
    for ann_v_t in ir_v_k.get("annotations", []) or []:
        layers_v_p["labels"].append(txt(float_v_w(ann_v_t.get("x", 20)), float_v_w(ann_v_t.get("y", 20)), ann_v_t.get("text", ""), float_v_w(ann_v_t.get("size", 12)), "#555555", "start"))
    legend_v_z = ir_v_k.get("legend") or []
    if legend_v_z:
        lx_v_p, ly_v_z = float_v_w(ir_v_k.get("legend_x", 30)), float_v_w(ir_v_k.get("legend_y", height_v_p - 45))
        for i, item_v_t in enumerate_v_k(legend_v_z):
            ix_v_k = lx_v_p + i * 150
            layers_v_p["legend"].append(f'<rect x="{ix_v_k:.1f}" y="{ly_v_z-12:.1f}" width="15" height="11" fill="{item_v_t.get("color", STYLE.get(str_v_w(item_v_t.get("kind","relation")), STYLE["relation"])[0])}" stroke="#333"/>')
            layers_v_p["legend"].append(txt(ix_v_k + 20, ly_v_z - 2, item_v_t.get("label", item_v_t.get("kind", "")), 11, "#333", "start"))
    layers_v_p["provenance"].append('<metadata id="ir-spec"><![CDATA[' + json.dumps(ir_v_k, ensure_ascii_z=False).replace("]]>", "]]&gt;") + ']]></metadata>')

    markers_v_k = []
    for k, (color_v_t, _) in STYLE.items():
        if k == "inhibit":
            continue
        markers_v_k.append(f'<marker id="arrow-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color_v_t}"/></marker>')
    parts_v_k = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height_v_p:g}" viewBox="0 0 {width:g} {height_v_p:g}">',
             f'<title>{esc(ir_v_k.get("title", "Scientific figure"))}</title>',
             '<defs>' + "".join(markers_v_k) + '</defs>',
             '<rect x="0" y="0" width="100%" height="100%" fill="#FFFFFF"/>']
    for name_v_w, chunks_v_w in layers_v_p.items():
        parts_v_k.append(f'<g id="layer-{name_v_w}" data-layer="{name_v_w}">' + "".join(chunks_v_w) + "</g>")
    parts_v_k.append("</svg>")
    out_v_z = Path(args.out); out_v_z.parent.mkdir(parents=True, exist_ok=True)
    out_v_z.write_text("\n".join(parts_v_k), encoding_v_w="utf-8")
    trace_v_k = {"title": ir_v_k.get("title"), "profile": args.profile,
             "units": [{"id": u.get("id"), "label": u.get("label"), "type": u.get("type"), "evidence": u.get("evidence")} for u in units],
             "streams": [{"id": s.get("id"), "from": s.get("from"), "to": s.get("to"), "kind": s.get("kind"), "evidence": s.get("evidence")} for s in streams_v_k]}
    Path(args.out_trace).write_text(json.dumps(trace_v_k, ensure_ascii_z=False, indent=2), encoding_v_w="utf-8")
    print_v_k("SVG_SAVED: |", out_v_z, "TEXT_NODES:", out_v_z.read_text(encoding_v_w="utf-8").count("<text"))
    print_v_k("TRACE: |", args.out_trace, "UNITS:", len_v_t(units), "STREAMS:", len_v_t(streams_v_k))


if __name__ == "__main__":
    main()
