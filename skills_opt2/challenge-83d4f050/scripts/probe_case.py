#!/usr/bin/env python3
"""Probe the real case, output contract, source files, fonts and renderers.

Usage:
    python3 probe_case.py --input /input --work /app/work
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

DATA = {".csv", ".tsv", ".xlsx", ".xlsm", ".json"}
DOCS = {".pdf", ".docx", ".md", ".txt", ".tex", ".html"}
IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".svg"}
SLIDES = {".pptx", ".ppt", ".odp"}


def contract(case):
    for key in ("output_contract", "required_outputs", "expected_outputs", "deliverables", "outputs"):
        if key in case and case[key] not in (None, "", [], {}):
            return key, case[key]
    return None, None


def fonts():
    exe = shutil.which("fc-list")
    if not exe:
        return []
    try:
        p = subprocess.run([exe, ":lang=zh", "family"], capture_output=True, timeout=20)
        return sorted({x.strip() for x in p.stdout.decode("utf-8", "replace").splitlines() if x.strip()})[:20]
    except Exception:
        return []


def renderers():
    names = ["cairosvg", "inkscape", "rsvg-convert", "soffice", "libreoffice", "pdftoppm", "chromium", "google-chrome"]
    out = {}
    for n in names:
        out[n] = bool(shutil.which(n))
    try:
        import cairosvg  # noqa
        out["python:cairosvg"] = True
    except Exception:
        out["python:cairosvg"] = False
    try:
        import fitz  # noqa
        out["python:pymupdf"] = True
    except Exception:
        out["python:pymupdf"] = False
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    indir, work = Path(args.input), Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    case = json.loads((indir / "case.json").read_text(encoding="utf-8")) if (indir / "case.json").exists() else {}
    task = (indir / "task.md").read_text(encoding="utf-8", errors="replace") if (indir / "task.md").exists() else ""
    files = []
    for p in sorted(indir.rglob("*")):
        if p.is_file() and p.name not in {"case.json", "task.md"}:
            s = p.suffix.lower()
            tags = []
            if s in DATA: tags.append("data")
            if s in DOCS: tags.append("document")
            if s in IMAGES: tags.append("image")
            if s in SLIDES: tags.append("slides")
            if s == ".svg": tags.append("editable-vector")
            files.append({"path": str(p.relative_to(indir)).replace("\\", "/"), "bytes": p.stat().st_size, "tags": tags or ["other"]})
    ck, cv = contract(case)
    probe = {
        "case_id": case.get("case_id") or case.get("id"),
        "contract_key": ck,
        "contract": cv,
        "task_preview": task[:4000],
        "files": files,
        "fonts_zh": fonts(),
        "renderers": renderers(),
        "edit_mode": any(f["tags"].count("editable-vector") for f in files),
    }
    (work / "env_probe.json").write_text(json.dumps(probe, ensure_ascii=False, indent=2), encoding="utf-8")
    print("CASE_ID:", probe["case_id"])
    print("CONTRACT:", json.dumps(cv, ensure_ascii=False)[:1200])
    print("FILES:", json.dumps([f["path"] for f in files], ensure_ascii=False)[:1500])
    print("FONTS_ZH:", probe["fonts_zh"][:8])
    print("RENDERERS:", json.dumps(probe["renderers"], ensure_ascii=False))


if __name__ == "__main__":
    main()
