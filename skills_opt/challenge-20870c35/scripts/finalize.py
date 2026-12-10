#!/usr/bin/env python3
"""Write a complete result.json from real artifacts, evidence, and export reports.

Usage:
    python3 finalize.py --input /input --output /app/output --work /app/work --values /app/work/result_values.json

It fills every output_contract key it can justify from real files. Unresolved keys
stay empty and are listed in uncertainty; no scientific value is invented.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def contract_of(case):
    for key in ("output_contract", "required_outputs", "expected_outputs", "deliverables", "outputs"):
        if key in case and case[key] not in (None, "", [], {}):
            return key, case[key]
    return None, None


def default(spec):
    if isinstance(spec, dict):
        return {k: default(v) for k, v in spec.items()}
    if isinstance(spec, list):
        return []
    if isinstance(spec, bool):
        return False
    if isinstance(spec, (int, float)):
        return 0
    return ""


def read_json(path, fallback):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return fallback


def artifact_index(outdir):
    items = []
    for p in sorted(outdir.rglob("*")):
        if p.is_file() and p.name != "result.json":
            items.append({"path": str(p.relative_to(outdir)).replace("\\", "/"), "bytes": p.stat().st_size})
    return items


def source_rows(work):
    idx = read_json(work / "source_index.json", [])
    rows, seen = [], set()
    for item in idx:
        if not isinstance(item, dict):
            continue
        key = (item.get("file"), item.get("locator"))
        if key in seen:
            continue
        seen.add(key)
        rows.append({k: item.get(k) for k in ("file", "locator", "text", "cells", "error") if item.get(k) is not None})
        if len(rows) >= 40:
            break
    return rows


def evidence_rows(work):
    rows = []
    for name in ("figure_spec.json", "slide_spec.json"):
        spec = read_json(work / name, None)
        if not isinstance(spec, dict):
            continue
        for node in spec.get("nodes", []) or []:
            if isinstance(node, dict):
                rows.append({"element_id": node.get("id"), "claim": node.get("label", ""),
                             "locator": node.get("evidence", ""), "confidence": node.get("confidence", "medium")})
        for edge in spec.get("edges", []) or []:
            if isinstance(edge, dict):
                rows.append({"element_id": f"{edge.get('from')}->{edge.get('to')}",
                             "claim": f"{edge.get('kind', 'relation')} {edge.get('label', '')}".strip(),
                             "locator": edge.get("evidence", ""), "confidence": edge.get("confidence", "medium")})
        for chart in spec.get("charts", []) or []:
            if isinstance(chart, dict):
                rows.append({"element_id": chart.get("id"), "claim": chart.get("title", "chart"),
                             "locator": chart.get("evidence", ""), "confidence": chart.get("confidence", "medium")})
        for slide in spec.get("slides", []) or []:
            if isinstance(slide, dict):
                rows.append({"element_id": slide.get("title", ""), "claim": slide.get("title", ""),
                             "locator": slide.get("evidence", ""), "confidence": slide.get("confidence", "medium")})
    return rows


def export_rows(work):
    report = read_json(work / "export_report.json", [])
    return report if isinstance(report, list) else []


def change_rows(outdir):
    rows = []
    for p in sorted(outdir.glob("*_edit_log.json")):
        log = read_json(p, None)
        if isinstance(log, dict):
            for edit in log.get("edits", []) or []:
                rows.append({"file": p.name, **edit})
    return rows


def fill_contract(result, contract, outdir, sources, evidence, changes, exports):
    files = {p.name: p for p in outdir.rglob("*") if p.is_file()}
    svg = next((p for p in files.values() if p.suffix.lower() == ".svg"), None)
    pptx = next((p for p in files.values() if p.suffix.lower() == ".pptx"), None)
    previews = [str(p.relative_to(outdir)).replace("\\", "/") for p in files.values() if p.suffix.lower() in (".png", ".pdf")]
    missing = []
    if isinstance(contract, dict):
        items = list(contract.items())
    elif isinstance(contract, list):
        items = [(str(i), "string") for i in range(len(contract))]
    else:
        return []
    for key, spec in items:
        low = key.lower()
        if "svg" in low and svg:
            result[key] = str(svg.relative_to(outdir)).replace("\\", "/")
        elif ("pptx" in low or "deck" in low or "slide" in low) and pptx:
            result[key] = str(pptx.relative_to(outdir)).replace("\\", "/")
        elif ("png" in low or "pdf" in low or "export" in low or "preview" in low) and previews:
            result[key] = previews
        elif "result" in low:
            result[key] = {"status": result.get("status"), "summary": "见 artifacts / evidence_map / sources"}
        elif "source" in low:
            result[key] = sources
        elif "evidence" in low or "mapping" in low:
            result[key] = evidence
        elif "change" in low or "log" in low:
            result[key] = changes
        elif "uncertain" in low or "limitation" in low:
            result[key] = result.get("uncertainty", [])
        else:
            result[key] = default(spec)
            missing.append(key)
    return missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--output", default="/app/output")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--values", default="")
    args = ap.parse_args()
    indir, outdir, work = Path(args.input), Path(args.output), Path(args.work)
    case = read_json(indir / "case.json", {})
    ckey, contract = contract_of(case)
    values = read_json(args.values, {}) if args.values else {}
    outdir.mkdir(parents=True, exist_ok=True)

    sources = source_rows(work)
    evidence = evidence_rows(work)
    exports = export_rows(work)
    changes = change_rows(outdir)
    uncertainty = list(values.get("uncertainty", []))
    failed = [x for x in exports if isinstance(x, dict) and not x.get("ok")]
    if failed:
        uncertainty.append(f"导出降级：{len(failed)} 项未生成预览，原因见 export_checks")

    result = {
        "case_id": case.get("case_id") or case.get("id"),
        "status": "partial" if values.get("_incomplete", False) else "completed",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "artifacts": artifact_index(outdir),
        "sources": sources,
        "evidence_map": evidence,
        "change_log": changes,
        "uncertainty": uncertainty,
        "export_checks": exports,
    }
    if contract is not None:
        result["output_contract_key"] = ckey
        missing = fill_contract(result, contract, outdir, sources, evidence, changes, exports)
        if missing:
            uncertainty.append(f"输出契约中未能自动映射的字段：{missing}；需按真实产物补齐")
        result["uncertainty"] = uncertainty
    for key, value in values.items():
        if key not in {"_incomplete", "output_contract"} and key not in result:
            result[key] = value
    (outdir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("RESULT_WRITTEN:", outdir / "result.json")
    print("SOURCES:", len(sources), "EVIDENCE:", len(evidence), "ARTIFACTS:", len(result["artifacts"]))


if __name__ == "__main__":
    main()
