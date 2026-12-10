#!/usr/bin/env python3
"""Audit a scientific figure spec (pre-render) and its SVG (post-render).

Pre mode  : validate node/edge/step/legend/evidence structure before drawing.
Post mode : validate the SVG has editable text, named layers, data-evidence,
            and that real PDF/PNG previews exist and are non-trivial.

Usage:
  python3 audit_figure.py --mode pre --spec /app/work/figure_spec.json \
      --out /app/output/figure_ir_audit.json
  python3 audit_figure.py --mode post --svg /app/output/figure.svg \
      --output /app/output --out /app/output/svg_audit.json
"""
from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

REQUIRED_LAYERS = ["layer-background", "layer-units", "layer-labels"]
CJK_FONTS = ["Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei", "PingFang SC"]


def load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return {}


def audit_pre(spec):
    errors, warnings, checks = [], [], {}
    nodes = spec.get("nodes", []) if isinstance(spec, dict) else []
    edges = (spec.get("edges", []) or spec.get("streams", [])) if isinstance(spec, dict) else []
    steps = spec.get("steps", []) if isinstance(spec, dict) else []
    legend = spec.get("legend", []) if isinstance(spec, dict) else []
    checks["nodes"] = len(nodes)
    checks["edges"] = len(edges)
    checks["steps"] = len(steps)

    ids = []
    kinds = set()
    for i, n in enumerate(nodes):
        if not isinstance(n, dict):
            continue
        nid = str(n.get("id", "")).strip()
        if not nid:
            errors.append(f"EMPTY_NODE_ID_{i}")
        ids.append(nid)
        kinds.add(str(n.get("kind", n.get("type", ""))))
        if not n.get("evidence"):
            warnings.append(f"NODE_NO_EVIDENCE_{nid or i}")
    if len(ids) != len(set(ids)):
        errors.append("DUPLICATE_NODE_ID")
    idset = set(ids)

    for i, e in enumerate(edges):
        if not isinstance(e, dict):
            continue
        s, t = str(e.get("source", e.get("from", ""))), str(e.get("target", e.get("to", "")))
        if idset and ((s and s not in idset) or (t and t not in idset)):
            errors.append(f"BROKEN_EDGE_ENDPOINT_{i}")
        if not e.get("evidence"):
            warnings.append(f"EDGE_NO_EVIDENCE_{i}")

    if steps:
        nums = []
        for s in steps:
            if not isinstance(s, dict):
                continue
            v = s.get("step_number", s.get("n", s.get("step")))
            try:
                nums.append(int(v))
            except (TypeError, ValueError):
                warnings.append("STEP_NUMBER_INVALID")
        if nums:
            expected = list(range(min(nums), min(nums) + len(nums)))
            if sorted(nums) != expected:
                errors.append("STEP_NUMBER_GAP")

    lkinds = set()
    for l in legend:
        if isinstance(l, dict):
            lkinds.add(str(l.get("kind", l.get("type", ""))))
        else:
            lkinds.add(str(l))
    checks["kinds"] = sorted(k for k in kinds if k)
    checks["legend_kinds"] = sorted(lkinds)
    if kinds and lkinds:
        missing = [k for k in kinds if k and k not in lkinds]
        if missing:
            errors.append("LEGEND_MISSING_KIND:" + ",".join(sorted(missing)))

    fn = str(spec.get("font_family", "")) if isinstance(spec, dict) else ""
    checks["font_family"] = fn
    if fn and not any(f.lower() in fn.lower() for f in CJK_FONTS):
        warnings.append("FONT_NOT_IN_SAFE_STACK")

    return {"mode": "pre", "passed": not errors, "errors": errors,
            "warnings": warnings, "checks": checks}


def audit_post(svg_path, output_dir):
    errors, warnings, checks = [], [], {}
    p = Path(svg_path)
    if not p.exists():
        return {"mode": "post", "passed": False, "errors": ["SVG_MISSING"],
                "warnings": [], "checks": {}}
    raw = p.read_text(encoding="utf-8", errors="replace")
    try:
        root = ET.fromstring(raw)
    except Exception as e:
        return {"mode": "post", "passed": False,
                "errors": ["SVG_PARSE_ERROR:" + str(e)[:80]],
                "warnings": [], "checks": {}}

    texts = [el for el in root.iter() if el.tag.endswith("}text") or el.tag == "text"]
    checks["text_nodes"] = len(texts)
    if not texts:
        errors.append("TEXT_NOT_EDITABLE")

    ids = [el.attrib.get("id", "") for el in root.iter() if el.attrib.get("id")]
    layers = [i for i in ids if str(i).startswith("layer-")]
    checks["named_layers"] = sorted(layers)
    for need in REQUIRED_LAYERS:
        if not any(need in l for l in layers):
            warnings.append("MISSING_LAYER:" + need)

    evidence_count = len(re.findall(r"data-evidence", raw))
    checks["data_evidence_count"] = evidence_count
    if evidence_count == 0:
        warnings.append("NO_DATA_EVIDENCE")

    outdir = Path(output_dir) if output_dir else p.parent
    for ext in ("pdf", "png"):
        candidates = list(outdir.glob(f"*.{ext}"))
        checks[f"{ext}_files"] = [c.name for c in candidates]
        if not candidates:
            errors.append(f"{ext.upper()}_MISSING")
        else:
            for c in candidates:
                if c.stat().st_size < 1024:
                    warnings.append(f"{ext.upper()}_TOO_SMALL:" + c.name)

    return {"mode": "post", "passed": not errors, "errors": errors,
            "warnings": warnings, "checks": checks}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pre", "post"], required=True)
    ap.add_argument("--spec", default="")
    ap.add_argument("--svg", default="")
    ap.add_argument("--output", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    result = audit_pre(load(args.spec)) if args.mode == "pre" else audit_post(args.svg, args.output)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("FIGURE_AUDIT", args.mode, "passed=", result["passed"],
          "errors=", len(result["errors"]), "warnings=", len(result["warnings"]))


if __name__ == "__main__":
    main()
