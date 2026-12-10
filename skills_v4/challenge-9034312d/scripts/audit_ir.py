#!/usr/bin/env python3
"""Hard semantic audit before rendering.

Usage:
    python3 audit_ir.py --ir /app/work/route_ir.json --profile apparatus --out /app/output/topology_audit.json

Profiles: apparatus | pathway | diagram
Exit code 1 when any error is found.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

APPARATUS_KINDS = {"material", "energy", "information", "recycle", "waste", "dependency", "uncertain"}
PATHWAY_KINDS = {"activate", "inhibit", "bind", "transform", "transport", "complex", "uncertain"}
DIAGRAM_KINDS = {"contain", "parallel", "upstream", "downstream", "causal", "temporal", "relation", "uncertain"}


def norm(s):
    return str(s or "").strip().lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ir", required=True)
    ap.add_argument("--profile", required=True, choices=["apparatus", "pathway", "diagram"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    ir = json.loads(Path(args.ir).read_text(encoding="utf-8"))
    units = ir.get("units") or ir.get("nodes") or []
    streams = ir.get("streams") or ir.get("edges") or []
    steps = ir.get("steps") or []
    findings = []

    def err(code, msg, target=""):
        findings.append({"severity": "error", "code": code, "message": msg, "target": target})

    def warn(code, msg, target=""):
        findings.append({"severity": "warning", "code": code, "message": msg, "target": target})

    ids = [str(u.get("id")) for u in units]
    for i, c in Counter(ids).items():
        if c > 1:
            err("DUPLICATE_UNIT_ID", f"unit id {i} appears {c} times", i)
    unit_ids = set(ids)
    if not units:
        err("NO_UNITS", "IR contains no units/nodes")
    if not streams:
        warn("NO_STREAMS", "IR contains no streams/edges")

    for u in units:
        if not u.get("evidence"):
            warn("UNIT_WITHOUT_EVIDENCE", f"unit {u.get('id')} has no source locator", str(u.get("id")))
    for s in streams:
        if str(s.get("from")) not in unit_ids:
            err("BROKEN_STREAM_SOURCE", f"stream {s.get('id')} source {s.get('from')} does not exist", str(s.get("id")))
        if str(s.get("to")) not in unit_ids:
            err("BROKEN_STREAM_TARGET", f"stream {s.get('id')} target {s.get('to')} does not exist", str(s.get("id")))
        if not s.get("evidence"):
            warn("STREAM_WITHOUT_EVIDENCE", f"stream {s.get('id')} has no source locator", str(s.get("id")))
    used_kinds = {norm(s.get("kind")) for s in streams if s.get("kind")}
    legend = {norm(x.get("kind") or x.get("label")) for x in (ir.get("legend") or []) if isinstance(x, dict)}
    for k in sorted(used_kinds - legend):
        warn("LEGEND_MISSING_KIND", f"legend does not cover stream/edge kind {k}", k)

    if args.profile == "apparatus":
        for k in used_kinds - APPARATUS_KINDS:
            err("UNKNOWN_STREAM_KIND", f"unknown apparatus stream kind {k}", k)
        type_groups = defaultdict(list)
        for u in units:
            type_groups[norm(u.get("type"))].append(u)
        for t, group in type_groups.items():
            if len(group) >= 2:
                tags = [norm(u.get("tag")) for u in group]
                if any(not x for x in tags) or len(set(tags)) != len(tags):
                    err("HOMOGENEOUS_UNIT_MISSING_TAG", f"{len(group)} units of type {t} need unique tags", t)
        nums = [s.get("number") for s in steps if isinstance(s.get("number"), int)]
        if steps and nums != list(range(1, len(nums) + 1)):
            err("STEP_NUMBER_GAP", f"step numbers are {nums}, expected 1..{len(nums)}")
        by_num = {s.get("number"): s for s in steps if isinstance(s.get("number"), int)}
        for s in steps:
            for dep in s.get("depends_on", []) or []:
                if dep not in by_num:
                    err("STEP_DEP_MISSING", f"step {s.get('number')} depends on missing step {dep}", str(s.get("number")))
                elif isinstance(s.get("number"), int) and dep >= s.get("number") and not s.get("is_recycle"):
                    err("REVERSED_STEP_FLOW", f"step {s.get('number')} depends on later step {dep}", str(s.get("number")))
        balance_types = {norm(x) for x in (ir.get("material_balance_types") or [])} or {"pump", "reactor", "valve", "column", "mixer", "heat exchanger"}
        for u in units:
            if norm(u.get("role")) in {"source", "sink", "waste", "terminal"} or u.get("terminal"):
                continue
            if norm(u.get("type")) not in balance_types:
                continue
            incoming = any(str(s.get("to")) == str(u.get("id")) and norm(s.get("kind")) in {"material", "recycle"} for s in streams)
            outgoing = any(str(s.get("from")) == str(u.get("id")) and norm(s.get("kind")) in {"material", "recycle", "waste"} for s in streams)
            if not incoming:
                err("MISSING_MATERIAL_INLET", f"unit {u.get('id')} has no material inlet", str(u.get("id")))
            if not outgoing:
                err("DEAD_END_MATERIAL_UNIT", f"unit {u.get('id')} has no material outlet/recycle/waste", str(u.get("id")))

    if args.profile == "pathway":
        for k in used_kinds - PATHWAY_KINDS:
            err("UNKNOWN_INTERACTION_KIND", f"unknown pathway interaction kind {k}", k)
        for u in units:
            if not u.get("entity_type"):
                warn("ENTITY_TYPE_MISSING", f"entity {u.get('id')} has no entity_type (gene/protein/complex/cell/compartment)", str(u.get("id")))
            if not u.get("compartment"):
                warn("COMPARTMENT_MISSING", f"entity {u.get('id')} has no compartment", str(u.get("id")))
        seen = defaultdict(set)
        for u in units:
            seen[norm(u.get("label"))].add(norm(u.get("entity_type")))
        for label, types in seen.items():
            if len(types) > 1:
                err("AMBIGUOUS_ENTITY_LABEL", f"label {label} used for multiple entity types {sorted(types)}", label)
        degree = Counter()
        for s in streams:
            degree[str(s.get("from"))] += 1
            degree[str(s.get("to"))] += 1
        for u in units:
            if degree[str(u.get("id"))] == 0:
                warn("ISOLATED_ENTITY", f"entity {u.get('id')} has no interaction", str(u.get("id")))

    if args.profile == "diagram":
        for k in used_kinds - DIAGRAM_KINDS:
            err("UNKNOWN_RELATION_KIND", f"unknown diagram relation kind {k}", k)
        # containment cycle check
        graph = defaultdict(list)
        for s in streams:
            if norm(s.get("kind")) == "contain":
                graph[str(s.get("from"))].append(str(s.get("to")))
        state = {}
        def dfs(n):
            state[n] = 1
            for m in graph.get(n, []):
                if state.get(m) == 1:
                    err("CONTAINMENT_CYCLE", f"containment cycle at {n} -> {m}", n)
                elif state.get(m, 0) == 0:
                    dfs(m)
            state[n] = 2
        for n in unit_ids:
            if state.get(n, 0) == 0:
                dfs(n)
        degree = Counter()
        for s in streams:
            degree[str(s.get("from"))] += 1
            degree[str(s.get("to"))] += 1
        for u in units:
            if degree[str(u.get("id"))] == 0:
                warn("ISOLATED_ENTITY", f"node {u.get('id')} has no relation", str(u.get("id")))

    passed = not any(f["severity"] == "error" for f in findings)
    report = {"profile": args.profile, "passed": passed, "errors": sum(1 for f in findings if f["severity"] == "error"),
              "warnings": sum(1 for f in findings if f["severity"] == "warning"), "findings": findings}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2)[:4000])
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
