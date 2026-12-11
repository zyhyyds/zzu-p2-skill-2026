#!/usr/bin/env python3
"""Probe case metadata, contract, real source files and fonts.

Usage:
  python3 probe_env_and_case.py --case-json /input/case.json --out /app/work/env_probe.json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path


def probe_fonts():
    fonts = []
    try:
        out = subprocess.run(["fc-list", ":"], capture_output=True, text=True, timeout=10).stdout
        for line in out.splitlines():
            for name in ("Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei",
                         "PingFang SC", "WenQuanYi", "SimHei", "DejaVu Sans", "Arial"):
                if name.lower() in line.lower() and name not in fonts:
                    fonts.append(name)
    except Exception:
        pass
    return fonts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-json", default="/input/case.json")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    case = {}
    p = Path(args.case_json)
    if p.exists():
        try:
            case = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            case = {}

    info = {
        "case_id": case.get("case_id") or case.get("id") or "",
        "output_contract": case.get("output_contract", {}),
        "case_keys": list(case.keys()),
        "input_files": [],
        "fonts": probe_fonts(),
        "cwd": os.getcwd(),
    }
    inp = Path("/input")
    if inp.exists():
        info["input_files"] = [str(f.relative_to(inp)) for f in inp.rglob("*") if f.is_file()][:200]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ENV_PROBE_WRITTEN", out, "case_id=", info["case_id"], "fonts=", len(info["fonts"]))


if __name__ == "__main__":
    main()
