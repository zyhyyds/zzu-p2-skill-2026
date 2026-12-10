#!/usr/bin/env python3
"""Six-dimension completeness gate for the task rubric.

Usage:
    python3 audit_outputs.py --input /input --output /app/output --work /app/work

Writes /app/work/coverage.json. If a dimension is 0, fix it before final.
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

    result = {}
    if (outdir / "result.json").exists():
        try:
            result = json.loads((outdir / "result.json").read_text(encoding="utf-8"))
        except Exception:
            pass
    spec = {}
    for name in ("figure_spec.json", "slide_spec.json"):
        if (work / name).exists():
            try:
                spec = json.loads((work / name).read_text(encoding="utf-8"))
                break
            except Exception:
                pass
    exports = []
    if (work / "export_report.json").exists():
        try:
            exports = json.loads((work / "export_report.json").read_text(encoding="utf-8"))
        except Exception:
            exports = []
    svgs = list(outdir.glob("*.svg"))
    pptxs = list(outdir.glob("*.pptx"))
    previews = list(outdir.glob("*.png")) + list(outdir.glob("*.pdf"))

    dims = [
        ("科学实体/内容", bool(result.get("evidence_map")), "evidence_map 为空；为每个实体/页级主张写 locator"),
        ("结构/关系", bool(spec.get("edges") or spec.get("panels") or spec.get("slides")), "spec 没有 edges/panels/slides"),
        ("数据编码/图元", bool(spec.get("charts") or spec.get("nodes") or spec.get("slides")), "spec 没有 charts/nodes/slides"),
        ("图例/标注", bool(spec.get("legend") or spec.get("annotations") or spec.get("slides") or result.get("evidence_map")), "缺图例、标注或页面证据"),
        ("可编辑源文件", bool(svgs or pptxs), "缺少 SVG/PPTX"),
        ("导出格式", bool(previews), "缺少真实 PNG/PDF 预览"),
    ]
    checks = []
    for name, ok, hint in dims:
        checks.append({"dimension": name, "ok": bool(ok), "hint": "" if ok else hint})
    contract = result.get("output_contract_key")
    empty = []
    if isinstance(contract, str):
        # report contract keys that are still empty strings/lists
        for k, v in result.items():
            if k in {"case_id", "status", "sources", "evidence_map", "change_log", "uncertainty", "export_checks", "artifacts"}:
                continue
            if v in ("", [], {}):
                empty.append(k)
    covered = sum(1 for x in checks if x["ok"])
    report = {"covered": covered, "total": len(checks), "checks": checks, "empty_contract_fields": empty,
              "all_pass": covered == len(checks) and not empty}
    (work / "coverage.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
