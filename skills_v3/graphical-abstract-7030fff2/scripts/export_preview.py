#!/usr/bin/env python3
"""Render real PDF/PNG previews; record honest failures when no renderer exists.

Usage:
    python3 export_preview.py --output /app/output --work /app/work
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def run(cmd, timeout=180):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout)
        return p.returncode == 0, (p.stderr or p.stdout).decode("utf-8", "replace")[-500:]
    except Exception as exc:
        return False, str(exc)


def svg_png(svg, png, report):
    try:
        import cairosvg
        cairosvg.svg2png(url=str(svg), write_to=str(png), output_width=1800)
        report.append({"source": svg.name, "target": png.name, "format": "png", "engine": "cairosvg", "ok": png.exists()})
        return
    except Exception:
        pass
    for exe, cmd in (("inkscape", ["--export-type=png", "--export-width=1800", "--export-filename"]),
                     ("rsvg-convert", ["-w", "1800", "-o"])):
        if shutil.which(exe):
            ok, err = run([exe, *cmd, str(png), str(svg)])
            if ok and png.exists():
                report.append({"source": svg.name, "target": png.name, "format": "png", "engine": exe, "ok": True})
                return
            report.append({"source": svg.name, "engine": exe, "ok": False, "error": err})
    report.append({"source": svg.name, "target": png.name, "format": "png", "ok": False, "error": "no SVG rasterizer"})


def svg_pdf(svg, pdf, report):
    try:
        import cairosvg
        cairosvg.svg2pdf(url=str(svg), write_to=str(pdf))
        report.append({"source": svg.name, "target": pdf.name, "format": "pdf", "engine": "cairosvg", "ok": pdf.exists()})
        return
    except Exception:
        pass
    for exe in ("inkscape", "rsvg-convert"):
        if shutil.which(exe):
            cmd = [exe, f"--export-filename={pdf}", str(svg)] if exe == "inkscape" else [exe, "-o", str(pdf), str(svg)]
            ok, err = run(cmd)
            if ok and pdf.exists():
                report.append({"source": svg.name, "target": pdf.name, "format": "pdf", "engine": exe, "ok": True})
                return
            report.append({"source": svg.name, "engine": exe, "ok": False, "error": err})
    report.append({"source": svg.name, "target": pdf.name, "format": "pdf", "ok": False, "error": "no SVG-to-PDF renderer"})


def deck_pdf(pptx, outdir, report):
    for exe in ("soffice", "libreoffice"):
        if shutil.which(exe):
            ok, err = run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(pptx)], 300)
            pdf = outdir / (pptx.stem + ".pdf")
            if ok and pdf.exists():
                report.append({"source": pptx.name, "target": pdf.name, "format": "pdf", "engine": exe, "ok": True})
                return
            report.append({"source": pptx.name, "engine": exe, "ok": False, "error": err})
    report.append({"source": pptx.name, "format": "pdf", "ok": False, "error": "no LibreOffice/soffice"})


def pdf_png(pdf, png, report):
    if shutil.which("pdftoppm"):
        ok, err = run(["pdftoppm", "-png", "-r", "150", "-f", "1", "-l", "1", "-singlefile", str(pdf), str(png.with_suffix(""))])
        if ok and png.exists():
            report.append({"source": pdf.name, "target": png.name, "format": "png", "engine": "pdftoppm", "ok": True})
            return
    try:
        import fitz
        doc = fitz.open(str(pdf))
        if doc.page_count:
            doc[0].get_pixmap(matrix=fitz.Matrix(2, 2)).save(str(png))
            report.append({"source": pdf.name, "target": png.name, "format": "png", "engine": "pymupdf", "ok": png.exists()})
            return
    except Exception:
        pass
    report.append({"source": pdf.name, "target": png.name, "format": "png", "ok": False, "error": "no PDF rasterizer"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default="/app/output")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    outdir, work = Path(args.output), Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    report = []
    for svg in sorted(outdir.glob("*.svg")):
        svg_png(svg, svg.with_suffix(".png"), report)
        svg_pdf(svg, svg.with_suffix(".pdf"), report)
    for pptx in sorted(outdir.glob("*.pptx")):
        deck_pdf(pptx, outdir, report)
    for pdf in sorted(outdir.glob("*.pdf")):
        if not pdf.with_suffix(".png").exists():
            pdf_png(pdf, pdf.with_suffix(".png"), report)
    path = work / "export_report.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("EXPORT_REPORT:", path)
    for x in report:
        print(" -", x.get("source"), "->", x.get("target"), x.get("engine", "-"), "ok=", x.get("ok"))


if __name__ == "__main__":
    main()
