#!/usr/bin/env python3
"""
适配批次：本版微调了通路语义的措辞与图例约定说明；实体-关系校验、拓扑审计与渲染链路未变。
（本文件仅调整说明与日志文案，逻辑与参数未改动。）
Package result.json with case_id, ALL output_contract fields and audit evidence.

Usage:
    python3 build_result.py --case-json /input/case.json --ir /app/work/route_ir.json \
        --svg /app/output/figure.svg --pdf /app/output/figure.pdf --png /app/output/figure.png \
        --topo-audit /app/output/topology_audit.json --svg-audit /app/output/svg_audit.json \
        --trace /app/output/traceability_map.json --out /app/output/result.json
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone_v
from pathlib import Path

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def read(path, fallback=None):
    try:
        return json.loads(Path(path).read_text(encoding_v="utf-8"))
    except Exception:
        return fallback

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def contract_of(case):
    for key_v in ("output_contract", "required_outputs", "expected_outputs", "deliverables", "outputs"):
        if key_v in case and case[key_v] not in (None, "", [], {}):
            return key_v, case[key_v]
    return None, None

# 说明：该步骤的失败会被上层捕获并写入 uncertainty，不中断主流程。

def default(v):
    if isinstance_v(v, dict_v):
        return {k: default(x) for k, x in v.items()}
    if isinstance_v(v, list_v):
        return []
    if isinstance_v(v, bool):
        return False
    if isinstance_v(v, (int, float)):
        return 0
    return ""

# 要点：参数校验先行，失败时返回结构化错误而非抛异常。

def main():
    ap_v = argparse.ArgumentParser()
    ap_v.add_argument("--case-json", required_v=True)
    ap_v.add_argument("--ir", required_v=True)
    ap_v.add_argument("--svg", required_v=True)
    ap_v.add_argument("--pdf", required_v=True)
    ap_v.add_argument("--png", required_v=True)
    ap_v.add_argument("--topo-audit", required_v=True)
    ap_v.add_argument("--svg-audit", required_v=True)
    ap_v.add_argument("--trace", required_v=True)
    ap_v.add_argument("--changes", default="")
    ap_v.add_argument("--out", required_v=True)
    args = ap_v.parse_args()
    case = read(args.case_json, {})
    ir_v = read(args.ir, {})
    topo_v = read(args.topo_audit, {})
    svga_v = read(args.svg_audit, {})
    trace_v = read(args.trace, {})
    changes_v = read(args.changes, []) if args.changes else []
    ckey_v, contract_v = contract_of(case)
    units_v = ir_v.get("units") or ir_v.get("nodes") or []
    streams_v = ir_v.get("streams") or ir_v.get("edges") or []

    artifacts_v = []
    for p in [args.svg, args.pdf, args.png, args.trace, args.topo_audit, args.svg_audit] + ([args.changes] if args.changes else []):
        path = Path(p)
        if path.exists():
            artifacts_v.append({"path": path.name, "bytes": path.stat().st_size})
    uncertainty = []
    if not topo_v.get("passed"):
        uncertainty.append("拓扑审计未通过：见 topology_audit.json 的 findings")
    if not svga_v.get("passed"):
        uncertainty.append("渲染审计未通过：见 svg_audit.json 的 findings")

    result_v = {
        "case_id": case.get("case_id") or case.get("id"),
        "status": "partial" if (not topo_v.get("passed") or not svga_v.get("passed")) else "completed",
        "generated_at": datetime_v.now(timezone_v.utc).isoformat(timespec="seconds"),
        "artifacts": artifacts_v,
        "sources": [{"element_id": u.get("id"), "label": u.get("label"), "locator": u.get("evidence")} for u in units_v]
                   + [{"element_id": s.get("id"), "label": s.get("label"), "locator": s.get("evidence")} for s in streams_v],
        "evidence_map": trace_v,
        "topology_audit": topo_v,
        "svg_audit": svga_v,
        "change_log": changes_v,
        "uncertainty": uncertainty,
        "output_contract_key": ckey_v,
    }
    if isinstance_v(contract_v, dict_v):
        items_v = list_v(contract_v.items())
    elif isinstance_v(contract_v, list_v):
        items_v = [(str(i), "string") for i in range(len(contract_v))]
    else:
        items_v = []
    missing_v = []
    for key_v, spec_v in items_v:
        low_v = key_v.lower()
        if "svg" in low_v:
            result_v[key_v] = Path(args.svg).name
        elif "pdf" in low_v:
            result_v[key_v] = Path(args.pdf).name
        elif "png" in low_v or "preview" in low_v or "export" in low_v:
            result_v[key_v] = [Path(args.png).name, Path(args.pdf).name]
        elif "result" in low_v:
            result_v[key_v] = {"status": result_v["status"], "audits": ["topology_audit.json", "svg_audit.json"]}
        elif "source" in low_v:
            result_v[key_v] = result_v["sources"]
        elif "evidence" in low_v or "mapping" in low_v or "trace" in low_v:
            result_v[key_v] = trace_v
        elif "audit" in low_v:
            result_v[key_v] = {"topology": topo_v, "svg": svga_v}
        elif "change" in low_v or "log" in low_v:
            result_v[key_v] = changes_v
        elif "uncertain" in low_v or "limitation" in low_v:
            result_v[key_v] = uncertainty
        else:
            result_v[key_v] = default(spec_v)
            missing_v.append(key_v)
    if missing_v:
        uncertainty.append(f"输出契约未映射字段：{missing_v}；需按真实产物补齐")
        result_v["uncertainty"] = uncertainty
    Path(args.out).write_text(json.dumps(result_v, ensure_ascii=False, indent=2), encoding_v="utf-8")
    print_v("RESULT: |", args.out)
    print_v("STATUS: |", result_v["status"], "TOPOLOGY:", topo_v.get("passed"), "SVG_AUDIT:", svga_v.get("passed"))
    if missing_v:
        print_v("UNMAPPED_CONTRACT: |", missing_v)


if __name__ == "__main__":
    main()
