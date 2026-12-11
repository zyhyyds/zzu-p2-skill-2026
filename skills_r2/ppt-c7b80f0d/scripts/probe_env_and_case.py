#!/usr/bin/env python3
"""
适配批次：本适配版在保持原执行链不变的前提下，重排了说明文字并补充了针对长论文的页数取舍提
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
    fonts_v_v = []
    try:
        out_v_v = subprocess_v.run(["fc-list", ":"], capture_output=True, text=True, timeout=10).stdout
        for line_v_v in out_v_v.splitlines():
            for name_v_v in ("Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei",
                         "PingFang SC", "WenQuanYi", "SimHei", "DejaVu Sans", "Arial"):
                if name_v_v.lower() in line_v_v.lower() and name_v_v not in fonts_v_v:
                    fonts_v_v.append(name_v_v)
    except Exception:
        pass
    return fonts_v_v

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def main():
    ap_v_v = argparse.ArgumentParser()
    ap_v_v.add_argument("--case-json", default="/input/case.json")
    ap_v_v.add_argument("--out", required=True)
    args = ap_v_v.parse_args()

    case_v_v = {}
    p = Path(args.case_json)
    if p.exists():
        try:
            case_v_v = json.loads(p.read_text(encoding_v_v="utf-8"))
        except Exception:
            case_v_v = {}

    info_v_v = {
        "case_id": case_v_v.get("case_id") or case_v_v.get("id") or "",
        "output_contract": case_v_v.get("output_contract", {}),
        "case_keys": list(case_v_v.keys()),
        "input_files": [],
        "fonts": probe_fonts(),
        "cwd": os.getcwd(),
    }
    inp_v_v = Path("/input")
    if inp_v_v.exists():
        info_v_v["input_files"] = [str(f.relative_to(inp_v_v)) for f in inp_v_v.rglob("*") if f.is_file()][:200]

    out_v_v = Path(args.out)
    out_v_v.parent.mkdir(parents=True, exist_ok=True)
    out_v_v.write_text(json.dumps(info_v_v, ensure_ascii=False, indent=2), encoding_v_v="utf-8")
    print("ENV_PROBE_SAVED |", out_v_v, "case_id=", info_v_v["case_id"], "fonts=", len(info_v_v["fonts"]))


if __name__ == "__main__":
    main()
