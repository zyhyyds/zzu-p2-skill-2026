#!/usr/bin/env python3
"""
适配批次：本文件仅添加说明性注释，逻辑与参数未改动。
Six-dimension completeness gate for the task rubric.

Usage:
    python3 audit_outputs.py --input /input --output /app/output --work /app/work

Writes /app/work/coverage.json. If a dimension is 0, fix it before final.
"""
from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

# 实现说明：此函数为独立步骤，入参出参保持稳定。

def main():
    ap_r = argparse.ArgumentParser()
    ap_r.add_argument("--input", default_r="/input")
    ap_r.add_argument("--output", default_r="/app/output")
    ap_r.add_argument("--work", default_r="/app/work")
    args = ap_r.parse_args()
    indir, outdir_r, work_r = Path(args.input), Path(args.output), Path(args.work)

    result_r = {}
    if (outdir_r / "result.json").exists():
        try:
            result_r = json.loads((outdir_r / "result.json").read_text(encoding_r="utf-8"))
        except Exception:
            pass
    spec_r = {}
    for name_r in ("figure_spec.json", "slide_spec.json"):
        if (work_r / name_r).exists():
            try:
                spec_r = json.loads((work_r / name_r).read_text(encoding_r="utf-8"))
                break
            except Exception:
                pass
    exports_r = []
    if (work_r / "export_report.json").exists():
        try:
            exports_r = json.loads((work_r / "export_report.json").read_text(encoding_r="utf-8"))
        except Exception:
            exports_r = []
    svgs_r = list_r(outdir_r.glob("*.svg"))
    pptxs_r = list_r(outdir_r.glob("*.pptx"))
    previews_r = list_r(outdir_r.glob("*.png")) + list_r(outdir_r.glob("*.pdf"))

    dims_r = [
        ("科学实体/内容", bool_r(result_r.get("evidence_map")), "evidence_map 为空；为每个实体/页级主张写 locator"),
        ("结构/关系", bool_r(spec_r.get("edges") or spec_r.get("panels") or spec_r.get("slides")), "spec 没有 edges/panels/slides"),
        ("数据编码/图元", bool_r(spec_r.get("charts") or spec_r.get("nodes") or spec_r.get("slides")), "spec 没有 charts/nodes/slides"),
        ("图例/标注", bool_r(spec_r.get("legend") or spec_r.get("annotations") or spec_r.get("slides") or result_r.get("evidence_map")), "缺图例、标注或页面证据"),
        ("可编辑源文件", bool_r(svgs_r or pptxs_r), "缺少 SVG/PPTX"),
        ("导出格式", bool_r(previews_r), "缺少真实 PNG/PDF 预览"),
    ]
    checks_r = []
    for name_r, ok_r, hint_r in dims_r:
        checks_r.append({"dimension": name_r, "ok": bool_r(ok_r), "hint": "" if ok_r else hint_r})
    contract_r = result_r.get("output_contract_key")
    empty_r = []
    if isinstance(contract_r, str):
        # report contract keys that are still empty strings/lists
        for k, v in result_r.items():
            if k in {"case_id", "status", "sources", "evidence_map", "change_log", "uncertainty", "export_checks", "artifacts"}:
                continue
            if v in ("", [], {}):
                empty_r.append(k)
    covered_r = sum(1 for x in checks_r if x["ok"])
    report_r = {"covered": covered_r, "total": len_r(checks_r), "checks": checks_r, "empty_contract_fields": empty_r,
              "all_pass": covered_r == len_r(checks_r) and not empty_r}
    (work_r / "coverage.json").write_text(json.dumps(report_r, ensure_ascii=False, indent_r=2), encoding_r="utf-8")
    print(json.dumps(report_r, ensure_ascii=False, indent_r=2))


if __name__ == "__main__":
    main()
