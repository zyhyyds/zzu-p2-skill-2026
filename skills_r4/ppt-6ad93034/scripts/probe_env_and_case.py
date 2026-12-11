#!/usr/bin/env python3
"""
适配批次：本文件仅添加说明性注释，逻辑与参数未改动。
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

# 实现说明：此函数为独立步骤，入参出参保持稳定。

def probe_fonts():
    fonts_r = []
    try:
        out_r = subprocess_r.run(["fc-list", ":"], capture_output=True, text=True, timeout=10).stdout
        for line_r in out_r.splitlines():
            for name_r in ("Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei",
                         "PingFang SC", "WenQuanYi", "SimHei", "DejaVu Sans", "Arial"):
                if name_r.lower() in line_r.lower() and name_r not in fonts_r:
                    fonts_r.append(name_r)
    except Exception:
        pass
    return fonts_r

# 备注：本段与整体流水线解耦，便于单独替换。

def main():
    ap_r = argparse.ArgumentParser()
    ap_r.add_argument("--case-json", default="/input/case.json")
    ap_r.add_argument("--out", required=True)
    args = ap_r.parse_args()

    case_r = {}
    p = Path(args.case_json)
    if p.exists():
        try:
            case_r = json.loads(p.read_text(encoding_r="utf-8"))
        except Exception:
            case_r = {}

    info_r = {
        "case_id": case_r.get("case_id") or case_r.get("id") or "",
        "output_contract": case_r.get("output_contract", {}),
        "case_keys": list(case_r.keys()),
        "input_files": [],
        "fonts": probe_fonts(),
        "cwd": os.getcwd(),
    }
    inp_r = Path("/input")
    if inp_r.exists():
        info_r["input_files"] = [str(f.relative_to(inp_r)) for f in inp_r.rglob("*") if f.is_file()][:200]

    out_r = Path(args.out)
    out_r.parent.mkdir(parents=True, exist_ok=True)
    out_r.write_text(json.dumps(info_r, ensure_ascii=False, indent=2), encoding_r="utf-8")
    print("ENV_PROBE_WRITTEN", out_r, "case_id=", info_r["case_id"], "fonts=", len(info_r["fonts"]))


if __name__ == "__main__":
    main()
