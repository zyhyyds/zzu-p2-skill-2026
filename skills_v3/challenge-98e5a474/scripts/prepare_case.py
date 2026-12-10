#!/usr/bin/env python3
"""Read the real case, extract real source text/tables, and write stable locators.

Usage:
    python3 prepare_case.py --input /input --work /app/work --output /app/output

Writes:
    /app/work/case_summary.json
    /app/work/source_index.json
    /app/work/source_text.md
    /app/output/result.json        (honest partial skeleton, overwritten later)

This script never invents scientific content. A missing parser is recorded as a
limitation, not filled with guessed text.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

DATA = {".csv", ".tsv", ".xlsx", ".xlsm", ".json"}
DOCS = {".pdf", ".docx", ".md", ".txt", ".tex", ".html"}
IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".svg", ".webp"}
SLIDES = {".pptx", ".ppt", ".odp"}


def clean(text):
    return re.sub(r"[ \t]+", " ", str(text or "")).strip()


def contract_of(case):
    for key in ("output_contract", "required_outputs", "expected_outputs", "deliverables", "outputs"):
        if key in case and case[key] not in (None, "", [], {}):
            return key, case[key]
    return None, None


def pdf_pages(path):
    exe = shutil.which("pdftotext")
    if exe:
        try:
            proc = subprocess.run([exe, "-layout", str(path), "-"], capture_output=True, timeout=90)
            if proc.returncode == 0:
                pages = [p for p in proc.stdout.decode("utf-8", "replace").split("\f") if clean(p)]
                if pages:
                    return pages
        except Exception:
            pass
    for modname in ("fitz", "pypdf", "PyPDF2"):
        try:
            mod = __import__(modname)
            if modname == "fitz":
                doc = mod.open(str(path))
                pages = [p.get_text("text") for p in doc]
            else:
                pages = [p.extract_text() or "" for p in mod.PdfReader(str(path)).pages]
            if pages:
                return [p for p in pages if clean(p)]
        except Exception:
            continue
    return []


def docx_text(path):
    try:
        with zipfile.ZipFile(path) as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        return [clean("".join(t.text or "" for t in p.iter(ns + "t"))) for p in root.iter(ns + "p")]
    except Exception:
        return []


def table_rows(path, limit=500):
    rows = []
    suffix = path.suffix.lower()
    try:
        if suffix in (".csv", ".tsv"):
            with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as fh:
                reader = csv.reader(fh, delimiter="\t" if suffix == ".tsv" else ",")
                for idx, row in enumerate(reader, 1):
                    if idx > limit:
                        break
                    rows.append({"locator": f"row:{idx}", "cells": row})
        elif suffix in (".xlsx", ".xlsm"):
            try:
                import openpyxl
            except Exception:
                return rows
            wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
            for ws in wb.worksheets:
                count = 0
                for row in ws.iter_rows(values_only=True):
                    count += 1
                    if count > limit:
                        break
                    cells = ["" if v is None else str(v) for v in row]
                    if any(cells):
                        rows.append({"locator": f"{ws.title}!row:{count}", "cells": cells})
    except Exception:
        return rows
    return rows


def partial_result(output, case, ckey, contract):
    result = {
        "case_id": case.get("case_id") or case.get("id"),
        "status": "partial",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": [],
        "evidence_map": [],
        "change_log": [],
        "uncertainty": ["结果骨架由 prepare_case.py 先落盘；科学字段与产物仍需补齐"],
        "artifacts": [],
        "output_contract_key": ckey,
    }
    if isinstance(contract, dict):
        for key, spec in contract.items():
            if isinstance(spec, list):
                result[key] = []
            elif isinstance(spec, dict):
                result[key] = {}
            elif isinstance(spec, bool):
                result[key] = False
            elif isinstance(spec, (int, float)):
                result[key] = 0
            else:
                result[key] = ""
    output.mkdir(parents=True, exist_ok=True)
    (output / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--output", default="/app/output")
    args = ap.parse_args()
    indir, work, outdir = Path(args.input), Path(args.work), Path(args.output)
    work.mkdir(parents=True, exist_ok=True)

    case = {}
    if (indir / "case.json").exists():
        case = json.loads((indir / "case.json").read_text(encoding="utf-8"))
    task_md = (indir / "task.md").read_text(encoding="utf-8", errors="replace") if (indir / "task.md").exists() else ""
    ckey, contract = contract_of(case)

    files = []
    for path in sorted(indir.rglob("*")):
        if path.is_file() and path.name not in {"case.json", "task.md"}:
            rel = str(path.relative_to(indir)).replace("\\", "/")
            tags = []
            suffix = path.suffix.lower()
            if suffix in DATA: tags.append("data")
            if suffix in DOCS: tags.append("document")
            if suffix in IMAGES: tags.append("image")
            if suffix in SLIDES: tags.append("slides")
            if suffix == ".svg": tags.append("editable-vector")
            files.append({"path": rel, "absolute": str(path), "bytes": path.stat().st_size, "tags": tags or ["other"]})

    entries = []
    md = ["# Real source extraction", "", "Locators are literal file/page/sheet/row positions. Nothing here is inferred.", ""]
    for path in sorted(indir.rglob("*")):
        if not path.is_file() or path.name in {"case.json", "task.md"}:
            continue
        rel = str(path.relative_to(indir)).replace("\\", "/")
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            pages = pdf_pages(path)
            for i, text in enumerate(pages, 1):
                loc = f"{rel}#page={i}"
                entries.append({"file": rel, "locator": loc, "text": clean(text)[:12000]})
                md.extend([f"## {loc}", "", clean(text)[:12000], ""])
            if not pages:
                entries.append({"file": rel, "locator": rel, "error": "no text layer or no PDF parser"})
                md.extend([f"## {rel}", "", "NO TEXT EXTRACTED; do not guess.", ""])
        elif suffix == ".docx":
            blocks = docx_text(path)
            for i, text in enumerate(blocks, 1):
                if text:
                    entries.append({"file": rel, "locator": f"{rel}#paragraph={i}", "text": text[:4000]})
            md.extend([f"## {rel}", ""] + [f"[paragraph {i}] {t}" for i, t in enumerate(blocks, 1) if t] + [""])
        elif suffix in (".csv", ".tsv", ".xlsx", ".xlsm"):
            rows = table_rows(path)
            for row in rows:
                entries.append({"file": rel, "locator": f"{rel}#{row['locator']}", "cells": row["cells"]})
            md.extend([f"## {rel}", ""] + [f"[{r['locator']}] " + " | ".join(r["cells"]) for r in rows] + [""])
        elif suffix == ".json":
            try:
                text = json.dumps(json.loads(path.read_text(encoding="utf-8", errors="replace")), ensure_ascii=False, indent=2)[:20000]
            except Exception as exc:
                text = f"UNREADABLE JSON: {exc}"
            entries.append({"file": rel, "locator": rel, "text": text})
            md.extend([f"## {rel}", "", text, ""])
        elif suffix in (".md", ".txt", ".tex", ".html", ".svg"):
            text = path.read_text(encoding="utf-8", errors="replace")[:30000]
            entries.append({"file": rel, "locator": rel, "text": text})
            md.extend([f"## {rel}", "", text, ""])

    summary = {"case_id": case.get("case_id") or case.get("id"), "case_keys": sorted(case.keys()),
               "output_contract_key": ckey, "output_contract": contract, "task_text": task_md,
               "files": files, "case": case}
    (work / "case_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (work / "source_index.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    (work / "source_text.md").write_text("\n".join(md), encoding="utf-8")
    partial_result(outdir, case, ckey, contract)

    print("CASE_ID:", summary["case_id"])
    print("CONTRACT_KEY:", ckey)
    print("CONTRACT:", json.dumps(contract, ensure_ascii=False)[:1500])
    print("FILES:", json.dumps([f["path"] for f in files], ensure_ascii=False)[:2000])
    print("EXTRACTED:", len(entries))
    print("TASK_PREVIEW:", task_md[:1200].replace("\n", " "))


if __name__ == "__main__":
    main()
