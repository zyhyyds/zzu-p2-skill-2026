#!/usr/bin/env python3
"""Merge real artifact/evidence values into result.json without fabricating fields.

Usage:
    python3 finalize.py --input /input --output /app/output --values /app/work/result_values.json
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--output", default="/app/output")
    ap.add_argument("--values", default="")
    args = ap.parse_args()
    indir, outdir = Path(args.input), Path(args.output)
    case = json.loads((indir / "case.json").read_text(encoding="utf-8")) if (indir / "case.json").exists() else {}
    ckey, contract = contract_of(case)
    values = {}
    if args.values and Path(args.values).exists():
        values = json.loads(Path(args.values).read_text(encoding="utf-8"))

    artifacts = []
    for path in sorted(outdir.rglob("*")):
        if path.is_file() and path.name != "result.json":
            artifacts.append({"path": str(path.relative_to(outdir)).replace("\\", "/"), "bytes": path.stat().st_size})

    result = {
        "case_id": case.get("case_id") or case.get("id"),
        "status": "partial" if values.get("_incomplete", False) else "completed",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "artifacts": artifacts,
        "sources": values.get("sources", []),
        "evidence_map": values.get("evidence_map", []),
        "change_log": values.get("change_log", []),
        "uncertainty": values.get("uncertainty", []),
        "export_checks": values.get("export_checks", []),
    }
    if contract is not None:
        result["output_contract_key"] = ckey
        filled = values.get("output_contract", {})
        items = contract.items() if isinstance(contract, dict) else [(str(i), "string") for i in range(len(contract))]
        for key, spec in items:
            result[key] = filled.get(key, default(spec))
    for key, value in values.items():
        if key not in {"_incomplete", "output_contract"} and key not in result:
            result[key] = value
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / "result.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("RESULT_WRITTEN:", path)
    print("CONTRACT_KEY:", ckey)
    print("ARTIFACTS:", len(artifacts))
    print("REMANDS: fill every scientific field with real evidence; empty is better than invented.")


if __name__ == "__main__":
    main()
