#!/usr/bin/env python3
"""Render SVG to PDF/PNG and audit geometry, labels, legend and text editability.

Usage:
    python3 render_audit.py --svg /app/output/figure.svg --ir /app/work/route_ir.json \
        --out-pdf /app/output/figure.pdf --out-png /app/output/figure.png \
        --out-audit /app/output/svg_audit.json --dpi 300
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path


def run(cmd, timeout=240):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout)
        return p.returncode == 0, (p.stderr or p.stdout).decode("utf-8", "replace")[-400:]
    except Exception as exc:
        return False, str(exc)


def render(svg, pdf, png):
    attempts = []
    try:
        import cairosvg
        cairosvg.svg2pdf(url=str(svg), write_to=str(pdf))
        cairosvg.svg2png(url=str(svg), write_to=str(png), output_width=2400)
        attempts.append({"engine": "cairosvg", "ok": pdf.exists() and png.exists()})
        if pdf.exists() and png.exists():
            return attempts
    except Exception as exc:
        attempts.append({"engine": "cairosvg", "ok": False, "error": str(exc)})
    if shutil.which("inkscape"):
        ok, err = run(["inkscape", f"--export-filename={pdf}", str(svg)])
        ok2, err2 = run(["inkscape", "--export-type=png", "--export-width=2400", "--export-filename", str(png), str(svg)])
        attempts.append({"engine": "inkscape", "ok": ok and ok2 and pdf.exists() and png.exists(), "error": (err + err2)[-400:]})
        if pdf.exists() and png.exists():
            return attempts
    if shutil.which("rsvg-convert"):
        ok, err = run(["rsvg-convert", "-f", "pdf", "-o", str(pdf), str(svg)])
        ok2, err2 = run(["rsvg-convert", "-w", "2400", "-o", str(png), str(svg)])
        attempts.append({"engine": "rsvg-convert", "ok": ok and ok2 and pdf.exists() and png.exists(), "error": (err + err2)[-400:]})
    return attempts


def bbox(u):
    return float(u.get("x", 0)), float(u.get("y", 0)), float(u.get("w", 190)), float(u.get("h", 86))


def overlap(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    return ix * iy


def seg_hits_rect(p1, p2, rect):
    x, y, w, h = rect
    # Liang-Barsky clipping
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, p1[0] - x), (dx, x + w - p1[0]), (-dy, p1[1] - y), (dy, y + h - p1[1])):
        if abs(p) < 1e-9:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--svg", required=True)
    ap.add_argument("--ir", required=True)
    ap.add_argument("--out-pdf", required=True)
    ap.add_argument("--out-png", required=True)
    ap.add_argument("--out-audit", required=True)
    ap.add_argument("--dpi", type=int, default=300)
    args = ap.parse_args()
    svg, ir_path = Path(args.svg), Path(args.ir)
    ir = json.loads(ir_path.read_text(encoding="utf-8"))
    units = ir.get("units") or ir.get("nodes") or []
    streams = ir.get("streams") or ir.get("edges") or []
    by_id = {str(u.get("id")): u for u in units}
    width = float(ir.get("width", 1200)); height = float(ir.get("height", 800))
    text = svg.read_text(encoding="utf-8", errors="replace")

    findings = []
    def add(code, msg, target=""):
        findings.append({"code": code, "message": msg, "target": target})

    # DOM checks
    if "<text" not in text:
        add("TEXT_NOT_EDITABLE", "SVG has no real <text> nodes")
    for name in ("background", "streams", "units", "legend", "provenance"):
        if f'id="layer-{name}"' not in text:
            add("MISSING_LAYER", f"layer {name} missing")
    ids = [u.get("id") for u in units]
    if len(ids) != len(set(ids)):
        add("DUPLICATE_UNIT_ID", "duplicate unit ids")

    # canvas clipping
    for u in units:
        x, y, w, h = bbox(u)
        if x < 0 or y < 0 or x + w > width or y + h > height:
            add("CANVAS_CLIPPING", f"unit {u.get('id')} outside canvas", str(u.get("id")))

    # overlaps
    overlaps = 0
    for i in range(len(units)):
        for j in range(i + 1, len(units)):
            area = overlap(bbox(units[i]), bbox(units[j]))
            if area > 0.12 * min(bbox(units[i])[2] * bbox(units[i])[3], bbox(units[j])[2] * bbox(units[j])[3]):
                overlaps += 1
                add("UNIT_OVERLAP", f"{units[i].get('id')} overlaps {units[j].get('id')}", str(units[i].get("id")))
    # streams through third unit
    crossing = 0
    for s in streams:
        a, b = by_id.get(str(s.get("from"))), by_id.get(str(s.get("to")))
        if not a or not b:
            continue
        ax, ay, aw, ah = bbox(a); bx, by, bw, bh = bbox(b)
        p1 = (ax + aw / 2, ay + ah / 2); p2 = (bx + bw / 2, by + bh / 2)
        for u in units:
            if u is a or u is b:
                continue
            if seg_hits_rect(p1, p2, bbox(u)):
                crossing += 1
                add("STREAM_THROUGH_UNIT", f"stream {s.get('id')} crosses {u.get('id')}", str(s.get("id")))
    # legend coverage
    used = {str(s.get("kind")) for s in streams if s.get("kind")}
    legend = {str(x.get("kind") or x.get("label")) for x in (ir.get("legend") or []) if isinstance(x, dict)}
    for k in sorted(used - legend):
        add("LEGEND_MISSING_KIND", f"legend missing {k}", k)

    pdf, png = Path(args.out_pdf), Path(args.out_png)
    attempts = render(svg, pdf, png)
    if not png.exists():
        add("PNG_MISSING", "PNG preview was not rendered")
    else:
        try:
            from PIL import Image
            import numpy as np
            arr = np.asarray(Image.open(png).convert("L"))
            if float(arr.std()) < 3.0:
                add("PNG_BLANK", "PNG appears blank")
        except Exception:
            if png.stat().st_size < 8000:
                add("PNG_SMALL", f"PNG only {png.stat().st_size} bytes; check non-blank manually")
    if not pdf.exists():
        add("PDF_MISSING", "PDF preview was not rendered")

    fatal = [f for f in findings if f["code"] in {"UNIT_OVERLAP", "STREAM_THROUGH_UNIT", "CANVAS_CLIPPING", "TEXT_NOT_EDITABLE", "PNG_MISSING", "PDF_MISSING", "PNG_BLANK"}]
    report = {"passed": not fatal, "errors": len(fatal), "warnings": len(findings) - len(fatal),
              "unit_overlap_count": overlaps, "stream_crossing_count": crossing,
              "dpi": args.dpi, "render_attempts": attempts, "findings": findings,
              "png_bytes": png.stat().st_size if png.exists() else 0, "pdf_bytes": pdf.stat().st_size if pdf.exists() else 0}
    Path(args.out_audit).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2)[:4000])
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
