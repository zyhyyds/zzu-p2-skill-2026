#!/usr/bin/env python3
"""Render PDF pages to PNG so figure labels and arrows can be inspected visually.

Usage:
    python3 render_sources.py --input /input --work /app/work
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    indir, work = Path(args.input), Path(args.work)
    page_dir = work / "pages"
    page_dir.mkdir(parents=True, exist_ok=True)
    report = []
    for pdf in sorted(indir.rglob("*.pdf")):
        base = pdf.stem
        made = []
        if shutil.which("pdftoppm"):
            ok, err = False, ""
            cmd = ["pdftoppm", "-png", "-r", "150", str(pdf), str(page_dir / base)]
            try:
                p = subprocess.run(cmd, capture_output=True, timeout=180)
                ok = p.returncode == 0
                err = (p.stderr or b"").decode("utf-8", "replace")[-300:]
            except Exception as exc:
                err = str(exc)
            if ok:
                made = sorted(str(x) for x in page_dir.glob(base + "-*.png"))
            report.append({"file": str(pdf), "engine": "pdftoppm", "ok": ok, "error": err, "pages": made})
            continue
        try:
            import fitz
            doc = fitz.open(str(pdf))
            for i, page in enumerate(doc, 1):
                out = page_dir / f"{base}-{i:02d}.png"
                page.get_pixmap(matrix=fitz.Matrix(2, 2)).save(str(out))
                made.append(str(out))
            report.append({"file": str(pdf), "engine": "pymupdf", "ok": bool(made), "pages": made})
        except Exception as exc:
            report.append({"file": str(pdf), "ok": False, "error": str(exc)})
    (work / "page_render_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("PAGE_REPORT:", work / "page_render_report.json")
    for r in report:
        print(" -", r.get("file"), "ok=", r.get("ok"), "pages=", len(r.get("pages", [])))


if __name__ == "__main__":
    main()
