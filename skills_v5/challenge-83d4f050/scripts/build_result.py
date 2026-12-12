#!/usr/bin/env python3
"""Package result.json with case_id, ALL output_contract fields and audit evidence.

Full mode (after all artifacts exist):
    python3 build_result.py --case-json /input/case.json --ir /app/work/route_ir.json \
        --svg /app/output/figure.svg --pdf /app/output/figure.pdf --png /app/output/figure.png \
        --topo-audit /app/output/topology_audit.json --svg-audit /app/output/svg_audit.json \
        --trace /app/output/traceability_map.json --out /app/output/result.json

Partial skeleton mode (Phase 0 baseline, runnable before any artifact exists):
    python3 build_result.py --partial --case-json /input/case.json --out /app/output/result.json
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def read(path, fallback=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return fallback


def contract_of(case):
    for key in ("output_contract", "required_outputs", "expected_outputs", "deliverables", "outputs"):
        if key in case and case[key] not in (None, "", [], {}):
            return key, case[key]
    return None, None


def default(v):
    if isinstance(v, dict):
        return {k: default(x) for k, x in v.items()}
    if isinstance(v, list):
        return []
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return 0
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-json", required=True)
    ap.add_argument("--partial", action="store_true",
                    help="write a skeleton result.json contract baseline without any artifacts")
    ap.add_argument("--ir", default="")
    ap.add_argument("--svg", default="")
    ap.add_argument("--pdf", default="")
    ap.add_argument("--png", default="")
    ap.add_argument("--topo-audit", default="")
    ap.add_argument("--svg-audit", default="")
    ap.add_argument("--trace", default="")
    ap.add_argument("--changes", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    case = read(args.case_json, {})
    ckey, contract = contract_of(case)

    if args.partial or not any([args.ir, args.svg, args.pdf, args.png, args.topo_audit, args.svg_audit, args.trace]):
        skeleton = {
            "case_id": case.get("case_id") or case.get("id"),
            "status": "partial",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "artifacts": [],
            "sources": [],
            "evidence_map": {},
            "change_log": [],
            "uncertainty": ["骨架 result.json：Phase 0 保底；执行完成后用完整模式重跑 build_result.py 覆盖"],
            "output_contract_key": ckey,
        }
        if isinstance(contract, dict):
            for key, spec in contract.items():
                skeleton[key] = default(spec)
        elif isinstance(contract, list):
            for i, spec in enumerate(contract):
                skeleton[str(i)] = default(spec)
        Path(args.out).write_text(json.dumps(skeleton, ensure_ascii=False, indent=2), encoding="utf-8")
        print("RESULT:", args.out)
        print("STATUS: partial (skeleton baseline)")
        return

    ir = read(args.ir, {})
    topo = read(args.topo_audit, {})
    svga = read(args.svg_audit, {})
    trace = read(args.trace, {})
    changes = read(args.changes, []) if args.changes else []
    units = ir.get("units") or ir.get("nodes") or []
    streams = ir.get("streams") or ir.get("edges") or []

    artifacts = []
    for p in [args.svg, args.pdf, args.png, args.trace, args.topo_audit, args.svg_audit] + ([args.changes] if args.changes else []):
        path = Path(p)
        if path.exists():
            artifacts.append({"path": path.name, "bytes": path.stat().st_size})
    uncertainty = []
    if not topo.get("passed"):
        uncertainty.append("拓扑审计未通过：见 topology_audit.json 的 findings")
    if not svga.get("passed"):
        uncertainty.append("渲染审计未通过：见 svg_audit.json 的 findings")

    result = {
        "case_id": case.get("case_id") or case.get("id"),
        "status": "partial" if (not topo.get("passed") or not svga.get("passed")) else "completed",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "artifacts": artifacts,
        "sources": [{"element_id": u.get("id"), "label": u.get("label"), "locator": u.get("evidence")} for u in units]
                   + [{"element_id": s.get("id"), "label": s.get("label"), "locator": s.get("evidence")} for s in streams],
        "evidence_map": trace,
        "topology_audit": topo,
        "svg_audit": svga,
        "change_log": changes,
        "uncertainty": uncertainty,
        "output_contract_key": ckey,
    }
    if isinstance(contract, dict):
        items = list(contract.items())
    elif isinstance(contract, list):
        items = [(str(i), "string") for i in range(len(contract))]
    else:
        items = []
    missing = []
    for key, spec in items:
        low = key.lower()
        if "svg" in low:
            result[key] = Path(args.svg).name
        elif "pdf" in low:
            result[key] = Path(args.pdf).name
        elif "png" in low or "preview" in low or "export" in low:
            result[key] = [Path(args.png).name, Path(args.pdf).name]
        elif "result" in low:
            result[key] = {"status": result["status"], "audits": ["topology_audit.json", "svg_audit.json"]}
        elif "source" in low:
            result[key] = result["sources"]
        elif "evidence" in low or "mapping" in low or "trace" in low:
            result[key] = trace
        elif "audit" in low:
            result[key] = {"topology": topo, "svg": svga}
        elif "change" in low or "log" in low:
            result[key] = changes
        elif "uncertain" in low or "limitation" in low:
            result[key] = uncertainty
        else:
            result[key] = default(spec)
            missing.append(key)
    if missing:
        uncertainty.append(f"输出契约未映射字段：{missing}；需按真实产物补齐")
        result["uncertainty"] = uncertainty
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("RESULT:", args.out)
    print("STATUS:", result["status"], "TOPOLOGY:", topo.get("passed"), "SVG_AUDIT:", svga.get("passed"))
    if missing:
        print("UNMAPPED_CONTRACT:", missing)


if __name__ == "__main__":
    main()
