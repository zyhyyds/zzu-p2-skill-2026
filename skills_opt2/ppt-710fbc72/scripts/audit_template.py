#!/usr/bin/env python3
"""Audit real template inheritance in a PPTX: master/layout/placeholder/theme.

Core rubric for 'template adaptation': master/layout/placeholder inheritance
must be inspectable, theme fonts/colors preserved, every slide traceable.
Works with python-pptx when present, otherwise degrades to raw OOXML reading.

Usage:
  python3 audit_template.py --pptx /app/output/deck.pptx \
      --spec /app/work/slide_spec.json --out /app/output/template_audit.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pptx", required=True)
    ap.add_argument("--spec", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    errors, warnings, checks = [], [], {}
    p = Path(args.pptx)
    if not p.exists():
        result = {"passed": False, "errors": ["PPTX_MISSING"], "warnings": [], "checks": {}}
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print("TEMPLATE_AUDIT passed=False PPTX_MISSING")
        sys.exit(1)

    spec = {}
    if args.spec and Path(args.spec).exists():
        try:
            spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        except Exception:
            pass

    # --- 首选 python-pptx ---
    prs = None
    try:
        from pptx import Presentation
        prs = Presentation(str(p))
        checks["engine"] = "python-pptx"
    except Exception:
        checks["engine"] = "ooxml-zip"

    if prs is not None:
        slides = list(prs.slides)
        checks["slide_count"] = len(slides)
        checks["layout_count"] = len(prs.slide_layouts)
        checks["master_count"] = len(prs.slide_masters)
        layout_names, placeholder_slides, inherited = set(), 0, 0
        for slide in slides:
            try:
                lay = slide.slide_layout
                if lay is not None:
                    layout_names.add(str(lay.name)); inherited += 1
            except Exception:
                pass
            if any(getattr(sh, "is_placeholder", False) for sh in slide.shapes):
                placeholder_slides += 1
        checks["distinct_layouts_used"] = sorted(layout_names)
        checks["slides_with_layout"] = inherited
        checks["slides_with_placeholders"] = placeholder_slides
    else:
        try:
            with zipfile.ZipFile(p) as zf:
                names = zf.namelist()
            slide_xmls = [n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)]
            layout_xmls = [n for n in names if re.match(r"ppt/slideLayouts/slideLayout\d+\.xml$", n)]
            master_xmls = [n for n in names if re.match(r"ppt/slideMasters/slideMaster\d+\.xml$", n)]
            notes_xmls = [n for n in names if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", n)]
            checks["slide_count"] = len(slide_xmls)
            checks["layout_count"] = len(layout_xmls)
            checks["master_count"] = len(master_xmls)
            checks["notes_count"] = len(notes_xmls)
            # 每页是否引用了 layout（通过 slide rels）
            inherited = 0
            ph_slides = 0
            for n in slide_xmls:
                idx = re.search(r"slide(\d+)\.xml", n).group(1)
                rel = f"ppt/slides/_rels/slide{idx}.xml.rels"
                with zipfile.ZipFile(p) as zf:
                    reltxt = zf.read(rel).decode("utf-8", "replace") if rel in names else ""
                    slidetxt = zf.read(n).decode("utf-8", "replace")
                if "slideLayout" in reltxt:
                    inherited += 1
                if "<p:ph" in slidetxt:
                    ph_slides += 1
            checks["slides_with_layout"] = inherited
            checks["slides_with_placeholders"] = ph_slides
            checks["distinct_layouts_used"] = ["(ooxml)"]
        except Exception as e:
            result = {"passed": False, "errors": ["OOXML_READ_ERROR:" + str(e)[:80]],
                      "warnings": [], "checks": {}}
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print("TEMPLATE_AUDIT passed=False OOXML_READ_ERROR")
            sys.exit(1)

    if not checks.get("slide_count"):
        errors.append("NO_SLIDES")
    if checks["slide_count"] and checks.get("slides_with_layout", 0) < checks["slide_count"]:
        errors.append("LAYOUT_NOT_INHERITED")
    if checks["slide_count"] and checks.get("slides_with_placeholders", 0) == 0:
        warnings.append("NO_PLACEHOLDERS_FOUND")

    # 主题字体/主题色
    try:
        with zipfile.ZipFile(p) as zf:
            themes = [n for n in zf.namelist() if n.startswith("ppt/theme/theme") and n.endswith(".xml")]
            checks["theme_parts"] = themes
            if not themes:
                errors.append("NO_THEME_PART")
            else:
                tx = zf.read(themes[0]).decode("utf-8", "replace")
                checks["theme_has_cjk_font"] = any(
                    f in tx for f in ("Microsoft YaHei", "Noto Sans CJK", "Source Han Sans",
                                      "SimSun", "SimHei", "微软雅黑", "PingFang"))
                checks["theme_has_color_scheme"] = "clrScheme" in tx
                if not checks["theme_has_color_scheme"]:
                    warnings.append("NO_THEME_COLOR_SCHEME")
    except Exception as e:
        warnings.append("THEME_READ_ERROR:" + str(e)[:60])

    tmpl = spec.get("template") or spec.get("starting_deck")
    checks["spec_template"] = bool(tmpl)

    expected = len(spec.get("slides", [])) if isinstance(spec, dict) else 0
    if expected and checks["slide_count"] != expected:
        warnings.append(f"SLIDE_COUNT_MISMATCH:built={checks['slide_count']},spec={expected}")

    result = {"passed": not errors, "errors": errors, "warnings": warnings, "checks": checks}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TEMPLATE_AUDIT passed=", result["passed"], "errors=", len(errors), "warnings=", len(warnings))


if __name__ == "__main__":
    main()
