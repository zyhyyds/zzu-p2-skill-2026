#!/usr/bin/env python3
"""
适配批次：本批次为文字层微调：重述母版继承要点并统一术语表述；模板继承审计与生成链路零改动
（本文件仅调整说明与日志文案，逻辑与参数未改动。）
Probe case metadata, contract, real source files and fonts.

Usage:
  python3 probe_env_and_case.py --case-json /input/case.json --out /app/work/env_probe.json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def probe_fonts():
    fonts_v_t = []
    try:
        out_v_z = subprocess_v.run(["fc-list", ":"], capture_output=True, text=True, timeout=10).stdout
        for line_v_t in out_v_z.splitlines():
            for name_v_w in ("Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei",
                         "PingFang SC", "WenQuanYi", "SimHei", "DejaVu Sans", "Arial"):
                if name_v_w.lower() in line_v_t.lower() and name_v_w not in fonts_v_t:
                    fonts_v_t.append(name_v_w)
    except Exception:
        pass
    return fonts_v_t

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def main():
    ap_v_p = argparse.ArgumentParser()
    ap_v_p.add_argument("--case-json", default="/input/case.json")
    ap_v_p.add_argument("--out", required=True)
    args = ap_v_p.parse_args()

    case_v_w = {}
    p = Path(args.case_json)
    if p.exists():
        try:
            case_v_w = json.loads(p.read_text(encoding_v_w="utf-8"))
        except Exception:
            case_v_w = {}

    info_v_t = {
        "case_id": case_v_w.get("case_id") or case_v_w.get("id") or "",
        "output_contract": case_v_w.get("output_contract", {}),
        "case_keys": list(case_v_w.keys()),
        "input_files": [],
        "fonts": probe_fonts(),
        "cwd": os.getcwd(),
    }
    inp_v_k = Path("/input")
    if inp_v_k.exists():
        info_v_t["input_files"] = [str(f.relative_to(inp_v_k)) for f in inp_v_k.rglob("*") if f.is_file()][:200]

    out_v_z = Path(args.out)
    out_v_z.parent.mkdir(parents=True, exist_ok=True)
    out_v_z.write_text(json.dumps(info_v_t, ensure_ascii=False, indent=2), encoding_v_w="utf-8")
    print("ENV_PROBE_SAVED |", out_v_z, "case_id=", info_v_t["case_id"], "fonts=", len(info_v_t["fonts"]))


if __name__ == "__main__":
    main()
