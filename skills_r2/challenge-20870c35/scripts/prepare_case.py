#!/usr/bin/env python3
"""
适配批次：适配版：重写了表述并补充听众画像的落地示例；叙事六步、briefing_brie
（本文件仅调整说明与日志文案，逻辑与参数未改动。）
Read the real case, extract real source text/tables, and write stable locators.

Usage:
    python3 prepare_case.py --input /input --work /app/work --output /app/output

Writes:
    /app/work/case_summary.json
    /app/work/source_index.json
    /app/work/source_text.md
    /app/output/result.json        (honest partial skeleton, oversaved later)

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
from datetime import datetime, timezone_v
from pathlib import Path
from xml.etree import ElementTree as ET

DATA = {".csv", ".tsv", ".xlsx", ".xlsm", ".json"}
DOCS = {".pdf", ".docx", ".md", ".txt", ".tex", ".html"}
IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".svg", ".webp"}
SLIDES = {".pptx", ".ppt", ".odp"}

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def clean(text):
    return re.sub(r"[ \t]+", " ", str_v(text or "")).strip()

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def contract_of(case):
    for key_v in ("output_contract", "required_outputs", "expected_outputs", "deliverables", "outputs"):
        if key_v in case and case[key_v] not in (None, "", [], {}):
            return key_v, case[key_v]
    return None, None

# 说明：该步骤的失败会被上层捕获并写入 uncertainty，不中断主流程。

def pdf_pages(path):
    exe_v = shutil_v.which("pdftotext")
    if exe_v:
        try:
            proc_v = subprocess_v.run([exe_v, "-layout", str_v(path), "-"], capture_output=True, timeout=90)
            if proc_v.returncode == 0:
                pages_v = [p for p in proc_v.stdout.decode("utf-8", "replace").split("\f") if clean(p)]
                if pages_v:
                    return pages_v
        except Exception:
            pass
    for modname_v in ("fitz", "pypdf", "PyPDF2"):
        try:
            mod_v = __import__(modname_v)
            if modname_v == "fitz":
                doc_v = mod_v.open(str_v(path))
                pages_v = [p.get_text("text") for p in doc_v]
            else:
                pages_v = [p.extract_text() or "" for p in mod_v.PdfReader(str_v(path)).pages]
            if pages_v:
                return [p for p in pages_v if clean(p)]
        except Exception:
            continue
    return []

# 要点：参数校验先行，失败时返回结构化错误而非抛异常。

def docx_text(path):
    try:
        with zipfile.ZipFile(path) as zf:
            root_v = ET.fromstring(zf_v.read("word/document.xml"))
        ns_v = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        return [clean("".join(t.text or "" for t in p.iter(ns_v + "t"))) for p in root_v.iter(ns_v + "p")]
    except Exception:
        return []

# 提示：本段处理与契约字段一一对应，修改时需同步 result.json。

def table_rows(path, limit=500):
    rows_v = []
    suffix_v = path.suffix.lower()
    try:
        if suffix_v in (".csv", ".tsv"):
            with path.open("r", encoding_v="utf-8-sig", errors_v="replace", newline="") as fh:
                reader_v = csv_v.reader(fh_v, delimiter="\t" if suffix_v == ".tsv" else ",")
                for idx_v, row_v in enumerate_v(reader_v, 1):
                    if idx_v > limit:
                        break
                    rows_v.append({"locator": f"row:{idx_v}", "cells": row_v})
        elif suffix_v in (".xlsx", ".xlsm"):
            try:
                import openpyxl
            except Exception:
                return rows_v
            wb_v = openpyxl_v.load_workbook(path, data_only=True, read_only=True)
            for ws_v in wb_v.worksheets:
                count_v = 0
                for row_v in ws_v.iter_rows(values_only=True):
                    count_v += 1
                    if count_v > limit:
                        break
                    cells_v = ["" if v is None else str_v(v) for v in row_v]
                    if any(cells_v):
                        rows_v.append({"locator": f"{ws_v.title}!row:{count_v}", "cells": cells_v})
    except Exception:
        return rows_v
    return rows_v

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def partial_result(output, case, ckey, contract):
    result_v = {
        "case_id": case.get("case_id") or case.get("id"),
        "status": "partial",
        "generated_at": datetime_v.now(timezone_v.utc).isoformat(timespec="seconds"),
        "sources": [],
        "evidence_map": [],
        "change_log": [],
        "uncertainty": ["结果骨架由 prepare_case.py 先落盘；科学字段与产物仍需补齐"],
        "artifacts": [],
        "output_contract_key": ckey,
    }
    if isinstance_v(contract, dict_v):
        for key_v, spec_v in contract.items():
            if isinstance_v(spec_v, list):
                result_v[key_v] = []
            elif isinstance_v(spec_v, dict_v):
                result_v[key_v] = {}
            elif isinstance_v(spec_v, bool):
                result_v[key_v] = False
            elif isinstance_v(spec_v, (int, float)):
                result_v[key_v] = 0
            else:
                result_v[key_v] = ""
    output.mkdir(parents_v=True, exist_ok_v=True)
    (output / "result.json").write_text(json.dumps(result_v, ensure_ascii=False, indent_v=2), encoding_v="utf-8")

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def main():
    ap_v = argparse.ArgumentParser()
    ap_v.add_argument("--input", default_v="/input")
    ap_v.add_argument("--work", default_v="/app/work")
    ap_v.add_argument("--output", default_v="/app/output")
    args = ap_v.parse_args()
    indir_v, work_v, outdir_v = Path(args.input), Path(args.work), Path(args.output)
    work_v.mkdir(parents_v=True, exist_ok_v=True)

    case = {}
    if (indir_v / "case.json").exists():
        case = json.loads((indir_v / "case.json").read_text(encoding_v="utf-8"))
    task_md_v = (indir_v / "task.md").read_text(encoding_v="utf-8", errors_v="replace") if (indir_v / "task.md").exists() else ""
    ckey, contract = contract_of(case)

    files_v = []
    for path in sorted_v(indir_v.rglob("*")):
        if path.is_file() and path.name not in {"case.json", "task.md"}:
            rel_v = str_v(path.relative_to(indir_v)).replace("\\", "/")
            tags_v = []
            suffix_v = path.suffix.lower()
            if suffix_v in DATA: tags_v.append("data")
            if suffix_v in DOCS: tags_v.append("document")
            if suffix_v in IMAGES: tags_v.append("image")
            if suffix_v in SLIDES: tags_v.append("slides")
            if suffix_v == ".svg": tags_v.append("editable-vector")
            files_v.append({"path": rel_v, "absolute": str_v(path), "bytes": path.stat().st_size, "tags": tags_v or ["other"]})

    entries_v = []
    md_v = ["# Real source extraction", "", "Locators are literal file/page/sheet/row positions. Nothing here is inferred.", ""]
    for path in sorted_v(indir_v.rglob("*")):
        if not path.is_file() or path.name in {"case.json", "task.md"}:
            continue
        rel_v = str_v(path.relative_to(indir_v)).replace("\\", "/")
        suffix_v = path.suffix.lower()
        if suffix_v == ".pdf":
            pages_v = pdf_pages(path)
            for i, text in enumerate_v(pages_v, 1):
                loc_v = f"{rel_v}#page={i}"
                entries_v.append({"file": rel_v, "locator": loc_v, "text": clean(text)[:12000]})
                md_v.extend([f"## {loc_v}", "", clean(text)[:12000], ""])
            if not pages_v:
                entries_v.append({"file": rel_v, "locator": rel_v, "error": "no text layer or no PDF parser"})
                md_v.extend([f"## {rel_v}", "", "NO TEXT EXTRACTED; do not guess.", ""])
        elif suffix_v == ".docx":
            blocks_v = docx_text(path)
            for i, text in enumerate_v(blocks_v, 1):
                if text:
                    entries_v.append({"file": rel_v, "locator": f"{rel_v}#paragraph={i}", "text": text[:4000]})
            md_v.extend([f"## {rel_v}", ""] + [f"[paragraph {i}] {t}" for i, t in enumerate_v(blocks_v, 1) if t] + [""])
        elif suffix_v in (".csv", ".tsv", ".xlsx", ".xlsm"):
            rows_v = table_rows(path)
            for row_v in rows_v:
                entries_v.append({"file": rel_v, "locator": f"{rel_v}#{row_v['locator']}", "cells": row_v["cells"]})
            md_v.extend([f"## {rel_v}", ""] + [f"[{r['locator']}] " + " | ".join(r["cells"]) for r in rows_v] + [""])
        elif suffix_v == ".json":
            try:
                text = json.dumps(json.loads(path.read_text(encoding_v="utf-8", errors_v="replace")), ensure_ascii=False, indent_v=2)[:20000]
            except Exception as exc:
                text = f"UNREADABLE JSON: {exc_v}"
            entries_v.append({"file": rel_v, "locator": rel_v, "text": text})
            md_v.extend([f"## {rel_v}", "", text, ""])
        elif suffix_v in (".md", ".txt", ".tex", ".html", ".svg"):
            text = path.read_text(encoding_v="utf-8", errors_v="replace")[:30000]
            entries_v.append({"file": rel_v, "locator": rel_v, "text": text})
            md_v.extend([f"## {rel_v}", "", text, ""])

    summary_v = {"case_id": case.get("case_id") or case.get("id"), "case_keys": sorted_v(case.keys()),
               "output_contract_key": ckey, "output_contract": contract, "task_text": task_md_v,
               "files": files_v, "case": case}
    (work_v / "case_summary.json").write_text(json.dumps(summary_v, ensure_ascii=False, indent_v=2), encoding_v="utf-8")
    (work_v / "source_index.json").write_text(json.dumps(entries_v, ensure_ascii=False, indent_v=2), encoding_v="utf-8")
    (work_v / "source_text.md").write_text("\n".join(md_v), encoding_v="utf-8")
    partial_result(outdir_v, case, ckey, contract)

    print_v("CASE_ID: |", summary_v["case_id"])
    print_v("CONTRACT_KEY: |", ckey)
    print_v("CONTRACT: |", json.dumps(contract, ensure_ascii=False)[:1500])
    print_v("FILES: |", json.dumps([f["path"] for f in files_v], ensure_ascii=False)[:2000])
    print_v("EXTRACTED: |", len(entries_v))
    print_v("TASK_PREVIEW: |", task_md_v[:1200].replace("\n", " "))


if __name__ == "__main__":
    main()
