#!/usr/bin/env python3
"""Compile the audited IR into a 6-layer editable SVG.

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


def esc(v):
    return escape(str(v if v is not None else ""))


def txt(x, y, s, size=15, fill="#222222", anchor="middle", weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{esc(s)}</text>')


def auto_layout(units, width):
    n = len(units)
    cols = max(1, min(4, math.ceil(math.sqrt(n))))
    for i, u in enumerate(units):
        u.setdefault("w", 190)
        u.setdefault("h", 86)
        u.setdefault("x", 60 + (i % cols) * 235)
        u.setdefault("y", 120 + (i // cols) * 145)


def bbox(u):
    return float(u.get("x", 0)), float(u.get("y", 0)), float(u.get("w", 190)), float(u.get("h", 86))


def edge_points(a, b):
    ax, ay, aw, ah = bbox(a); bx, by, bw, bh = bbox(b)
    acx, acy = ax + aw / 2, ay + ah / 2; bcx, bcy = bx + bw / 2, by + bh / 2
    if abs(bcx - acx) * ah > abs(bcy - acy) * aw:
        return (ax + aw if bcx > acx else ax, acy), (bx if bcx > acx else bx + bw, bcy)
    return (acx, ay + ah if bcy > acy else ay), (bcx, by if bcy > acy else by + bh)


def unit_svg(u, profile):
    x, y, w, h = bbox(u)
    typ = str(u.get("type", "unit")).lower()
    fill = u.get("fill") or ("#F2F5F8" if profile == "apparatus" else "#FFFFFF")
    stroke = u.get("stroke") or "#1F4E79"
    if typ in {"pump", "valve"}:
        body = f'<ellipse cx="{x+w/2:.1f}" cy="{y+h/2:.1f}" rx="{w*0.28:.1f}" ry="{h*0.32:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    elif typ in {"reactor", "column", "tank"}:
        body = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="18" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        body += f'<line x1="{x:.1f}" y1="{y+h*0.28:.1f}" x2="{x+w:.1f}" y2="{y+h*0.28:.1f}" stroke="{stroke}" stroke-width="1"/>'
    elif typ in {"gene", "protein", "complex"}:
        body = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    elif typ in {"compartment", "cell"}:
        body = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="26" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.6" stroke-dasharray="6 4"/>'
    else:
        body = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    body = f'<g class="unit" id="unit-{esc(u.get("id"))}" data-unit-id="{esc(u.get("id"))}" data-evidence="{esc(u.get("evidence",""))}" data-type="{esc(typ)}">{body}'
    label = str(u.get("label", u.get("id", "")))
    tag = str(u.get("tag", "")).strip()
    if tag and tag not in label:
        label = f"{label} [{tag}]"
    lines = label.split("\n")
    start = y + h / 2 - (len(lines) - 1) * 8
    for i, line in enumerate(lines):
        body += txt(x + w / 2, start + i * 16, line, float(u.get("font_size", 14)))
    if u.get("specs"):
        body += txt(x + w / 2, y + h - 8, str(u.get("specs"))[:40], 10, "#555555")
    return body + "</g>"


def stream_svg(s, by_id):
    a, b = by_id.get(str(s.get("from"))), by_id.get(str(s.get("to")))
    if not a or not b:
        return ""
    (x1, y1), (x2, y2) = edge_points(a, b)
    kind = str(s.get("kind", "relation")).lower()
    color, dashkey = STYLE.get(kind, STYLE["relation"])
    if s.get("uncertain") or kind == "uncertain":
        color, dashkey = "#888888", "dash"
    dash = f' stroke-dasharray="{DASH[dashkey]}"' if DASH.get(dashkey) else ""
    if STYLE.get(kind, ("", ""))[1] == "bar" or kind == "inhibit":
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        line = (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="4" {dash} '
                f'data-stream-kind="{esc(kind)}" data-evidence="{esc(s.get("evidence",""))}"/>'
                f'<line x1="{mx:.1f}" y1="{my-10:.1f}" x2="{mx:.1f}" y2="{my+10:.1f}" stroke="{color}" stroke-width="5"/>')
    else:
        line = (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="2.2" '
                f'marker-end="url(#arrow-{esc(kind) if kind in STYLE else "relation"})" {dash} '
                f'data-stream-kind="{esc(kind)}" data-evidence="{esc(s.get("evidence",""))}"/>')
    if s.get("label"):
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        line += (f'<rect x="{mx-52:.1f}" y="{my-15:.1f}" width="104" height="20" fill="#FFFFFF" opacity="0.9"/>'
                 + txt(mx, my, str(s["label"])[:24], 11, color))
    return f'<g class="stream" id="stream-{esc(s.get("id"))}">{line}</g>'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--out-trace", required=True)
    ap.add_argument("--profile", default="diagram")
    args = ap.parse_args()
    ir = json.loads(Path(args.ir).read_text(encoding="utf-8"))
    units = ir.get("units") or ir.get("nodes") or []
    streams = ir.get("streams") or ir.get("edges") or []
    width = float(ir.get("width", 1200)); height = float(ir.get("height", 800))
    if ir.get("auto_layout", True) and units and all("x" not in u for u in units):
        auto_layout(units, width)
    by_id = {str(u.get("id")): u for u in units}

    layers = {"background": [], "stages": [], "streams": [], "units": [], "labels": [], "legend": [], "provenance": []}
    for p in ir.get("panels", []) or []:
        x, y, w, h = float(p.get("x", 20)), float(p.get("y", 20)), float(p.get("w", width-40)), float(p.get("h", height-40))
        layers["stages"].append(f'<g id="panel-{esc(p.get("id","p"))}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{p.get("fill","none")}" stroke="{p.get("stroke","#CBD5E1")}" stroke-dasharray="6 4"/>'
                                + (txt(x + 16, y + 26, p.get("title", ""), 16, "#1F4E79", "start", "bold") if p.get("title") else "") + "</g>")
    for s in streams:
        layers["streams"].append(stream_svg(s, by_id))
    for u in units:
        layers["units"].append(unit_svg(u, args.profile))
    for st in ir.get("steps", []) or []:
        if st.get("x") is None:
            continue
        layers["labels"].append(txt(float(st["x"]), float(st["y"]), f"Step {st.get('number')}: {st.get('label','')}", 12, "#1F4E79", "start"))
    for ann in ir.get("annotations", []) or []:
        layers["labels"].append(txt(float(ann.get("x", 20)), float(ann.get("y", 20)), ann.get("text", ""), float(ann.get("size", 12)), "#555555", "start"))
    legend = ir.get("legend") or []
    data_encoding = ir.get("data_encoding") or []
    if legend:
        lx, ly = float(ir.get("legend_x", 30)), float(ir.get("legend_y", height - 45))
        for i, item in enumerate(legend):
            ix = lx + i * 150
            layers["legend"].append(f'<rect x="{ix:.1f}" y="{ly-12:.1f}" width="15" height="11" fill="{item.get("color", STYLE.get(str(item.get("kind","relation")), STYLE["relation"])[0])}" stroke="#333"/>')
            layers["legend"].append(txt(ix + 20, ly - 2, item.get("label", item.get("kind", "")), 11, "#333", "start"))
        for j, enc in enumerate(data_encoding):
            if not isinstance(enc, dict):
                continue
            msg = str(enc.get("channel", "color")) + "=" + str(enc.get("field", "")) + \
                  ((" (" + str(enc.get("unit")) + ")") if enc.get("unit") else "")
            layers["legend"].append(txt(lx, ly + 18 + j * 16, "编码: " + msg[:80], 11, "#555555", "start"))
    layers["provenance"].append('<metadata id="ir-spec"><![CDATA[' + json.dumps(ir, ensure_ascii=False).replace("]]>", "]]&gt;") + ']]></metadata>')

    markers = []
    for k, (color, _) in STYLE.items():
        if k == "inhibit":
            continue
        markers.append(f'<marker id="arrow-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>')
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" viewBox="0 0 {width:g} {height:g}">',
             f'<title>{esc(ir.get("title", "Scientific figure"))}</title>',
             '<defs>' + "".join(markers) + '</defs>',
             '<rect x="0" y="0" width="100%" height="100%" fill="#FFFFFF"/>']
    for name, chunks in layers.items():
        parts.append(f'<g id="layer-{name}" data-layer="{name}">' + "".join(chunks) + "</g>")
    parts.append("</svg>")
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    trace = {"title": ir.get("title"), "profile": args.profile,
             "units": [{"id": u.get("id"), "label": u.get("label"), "type": u.get("type"), "evidence": u.get("evidence")} for u in units],
             "streams": [{"id": s.get("id"), "from": s.get("from"), "to": s.get("to"), "kind": s.get("kind"), "evidence": s.get("evidence")} for s in streams],
             "legend": [{"kind": x.get("kind"), "label": x.get("label"), "color": x.get("color")}
                        for x in (ir.get("legend") or []) if isinstance(x, dict)],
             "data_encoding": [x for x in (ir.get("data_encoding") or []) if isinstance(x, dict)],
             "steps": [{"number": s.get("number"), "label": s.get("label")} for s in (ir.get("steps") or [])],
             "panels": [{"id": p.get("id"), "title": p.get("title")} for p in (ir.get("panels") or [])]}
    Path(args.out_trace).write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SVG_WRITTEN:", out, "TEXT_NODES:", out.read_text(encoding="utf-8").count("<text"))
    print("TRACE:", args.out_trace, "UNITS:", len(units), "STREAMS:", len(streams))


if __name__ == "__main__":
    main()
