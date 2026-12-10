#!/usr/bin/env python3
"""Check real deliverables and print a pass/fail report.

Usage:
    python3 check.py --input /input --output /app/output --work /app/work
"""
from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--output", default="/app/output")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    indir, outdir, work = Path(args.input), Path(args.output), Path(args.work)
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})

    case = {}
    if (indir / "case.json").exists():
        try:
            case = json.loads((indir / "case.json").read_text(encoding="utf-8"))
        except Exception:
            pass
    result = {}
    if (outdir / "result.json").exists():
        try:
            result = json.loads((outdir / "result.json").read_text(encoding="utf-8"))
            check("result_json_valid", True)
        except Exception as exc:
            check("result_json_valid", False, exc)
    else:
        check("result_json_valid", False, "missing result.json")

    cid = case.get("case_id") or case.get("id")
    check("case_id", bool(cid and result.get("case_id") == cid), f"case={cid} result={result.get('case_id')}")
    contract = case.get("output_contract") or case.get("required_outputs") or case.get("expected_outputs") or {}
    if isinstance(contract, dict):
        missing = [k for k in contract if k not in result]
        check("contract_fields", not missing, f"missing={missing}")

    svgs, pptxs = sorted(outdir.glob("*.svg")), sorted(outdir.glob("*.pptx"))
    pngs, pdfs = sorted(outdir.glob("*.png")), sorted(outdir.glob("*.pdf"))
    check("editable_source", bool(svgs or pptxs), f"svg={len(svgs)} pptx={len(pptxs)}")
    check("preview", bool(pngs or pdfs), f"png={len(pngs)} pdf={len(pdfs)}")

    for svg in svgs:
        text = svg.read_text(encoding="utf-8", errors="replace")
        check(f"editable_text:{svg.name}", "<text" in text)
        check(f"named_layers:{svg.name}", 'data-layer=' in text)
        check(f"png_preview:{svg.stem}", svg.with_suffix(".png").exists())
    for pptx in pptxs:
        try:
            with zipfile.ZipFile(pptx) as zf:
                names = zf.namelist()
            check(f"pptx_valid:{pptx.name}", "ppt/presentation.xml" in names)
            check(f"pptx_notes:{pptx.name}", any(n.startswith("ppt/notesSlides/notesSlide") for n in names))
        except Exception as exc:
            check(f"pptx_valid:{pptx.name}", False, exc)
        check(f"pdf_preview:{pptx.stem}", pptx.with_suffix(".pdf").exists())

    for key in ("sources", "evidence_map", "change_log", "uncertainty", "status"):
        check(f"result_key:{key}", key in result)
    check("source_index", (work / "source_index.json").exists())

    report = {"all_pass": all(x["ok"] for x in checks), "checks": checks}
    (work / "check_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
