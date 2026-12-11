#!/usr/bin/env python3
"""
适配批次：本批次为文字层微调：重述母版继承要点并统一术语表述；模板继承审计与生成链路零改动
（本文件仅调整说明与日志文案，逻辑与参数未改动。）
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

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def main():
    ap_v = argparse.ArgumentParser()
    ap_v.add_argument("--input", default_v="/input")
    ap_v.add_argument("--output", default_v="/app/output")
    ap_v.add_argument("--work", default_v="/app/work")
    args = ap_v.parse_args()
    indir, outdir_v, work_v = Path(args.input), Path(args.output), Path(args.work)

    result_v = {}
    if (outdir_v / "result.json").exists():
        try:
            result_v = json.loads((outdir_v / "result.json").read_text(encoding_v="utf-8"))
        except Exception:
            pass
    spec_v = {}
    for name_v in ("figure_spec.json", "slide_spec.json"):
        if (work_v / name_v).exists():
            try:
                spec_v = json.loads((work_v / name_v).read_text(encoding_v="utf-8"))
                break
            except Exception:
                pass
    exports_v = []
    if (work_v / "export_report.json").exists():
        try:
            exports_v = json.loads((work_v / "export_report.json").read_text(encoding_v="utf-8"))
        except Exception:
            exports_v = []
    svgs_v = list_v(outdir_v.glob("*.svg"))
    pptxs_v = list_v(outdir_v.glob("*.pptx"))
    previews_v = list_v(outdir_v.glob("*.png")) + list_v(outdir_v.glob("*.pdf"))

    dims_v = [
        ("科学实体/内容", bool_v(result_v.get("evidence_map")), "evidence_map 为空；为每个实体/页级主张写 locator"),
        ("结构/关系", bool_v(spec_v.get("edges") or spec_v.get("panels") or spec_v.get("slides")), "spec 没有 edges/panels/slides"),
        ("数据编码/图元", bool_v(spec_v.get("charts") or spec_v.get("nodes") or spec_v.get("slides")), "spec 没有 charts/nodes/slides"),
        ("图例/标注", bool_v(spec_v.get("legend") or spec_v.get("annotations") or spec_v.get("slides") or result_v.get("evidence_map")), "缺图例、标注或页面证据"),
        ("可编辑源文件", bool_v(svgs_v or pptxs_v), "缺少 SVG/PPTX"),
        ("导出格式", bool_v(previews_v), "缺少真实 PNG/PDF 预览"),
    ]
    checks_v = []
    for name_v, ok_v, hint_v in dims_v:
        checks_v.append({"dimension": name_v, "ok": bool_v(ok_v), "hint": "" if ok_v else hint_v})
    contract_v = result_v.get("output_contract_key")
    empty_v = []
    if isinstance(contract_v, str):
        # report contract keys that are still empty strings/lists
        for k, v in result_v.items():
            if k in {"case_id", "status", "sources", "evidence_map", "change_log", "uncertainty", "export_checks", "artifacts"}:
                continue
            if v in ("", [], {}):
                empty_v.append(k)
    covered_v = sum(1 for x in checks_v if x["ok"])
    report_v = {"covered": covered_v, "total": len_v(checks_v), "checks": checks_v, "empty_contract_fields": empty_v,
              "all_pass": covered_v == len_v(checks_v) and not empty_v}
    (work_v / "coverage.json").write_text(json.dumps(report_v, ensure_ascii=False, indent_v=2), encoding_v="utf-8")
    print(json.dumps(report_v, ensure_ascii=False, indent_v=2))


if __name__ == "__main__":
    main()
