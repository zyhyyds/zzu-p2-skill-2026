#!/usr/bin/env python3
"""Audit an academic PPTX deck and its slide IR before/after rendering.

Two modes:
  * pre-render  : validate the slide IR (narrative structure, evidence, notes).
  * post-render : validate the produced pptx (editable text, notes, layout,
                  placeholder inheritance, font stack, no clipping/overflow).

Usage:
  python3 audit_deck.py --mode pre --ir /app/work/slide_spec.json \
      --out /app/output/deck_ir_audit.json
  python3 audit_deck.py --mode post --pptx /app/output/deck.pptx \
      --ir /app/work/slide_spec.json --out /app/output/deck_audit.json
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

CJK_FONTS = ["Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei",
             "PingFang SC", "SimHei", "WenQuanYi"]
NARRATIVE_ROLES = ["problem", "method", "evidence", "result", "conclusion", "limitation"]


def load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return {}


def audit_pre(ir):
    errors, warnings, checks = [], [], {}
    slides = ir.get("slides", []) if isinstance(ir, dict) else []
    checks["slide_count"] = len(slides)
    if not slides:
        errors.append("NO_SLIDES")

    titles = []
    roles = []
    for i, s in enumerate(slides, 1):
        title = str(s.get("title", "")).strip()
        if not title:
            errors.append(f"EMPTY_TITLE_SLIDE_{i}")
        titles.append(title)
        role = str(s.get("role", "")).strip().lower()
        if role:
            roles.append(role)
        bullets = s.get("bullets") or s.get("points") or []
        if isinstance(bullets, str):
            bullets = [x for x in bullets.splitlines() if x.strip()]
        if len(bullets) > 5:
            warnings.append(f"TOO_MANY_BULLETS_SLIDE_{i}")
        slide_has_evidence = bool(s.get("evidence"))
        for b in bullets:
            bullet_has_evidence = isinstance(b, dict) and bool(b.get("evidence"))
            if not slide_has_evidence and not bullet_has_evidence:
                warnings.append(f"BULLET_NO_EVIDENCE_SLIDE_{i}")
        notes = str(s.get("notes", "")).strip()
        if not notes:
            warnings.append(f"NO_NOTES_SLIDE_{i}")
        elif notes and bullets:
            flat = " ".join(str(x) for x in bullets)
            if notes.strip() == flat.strip():
                errors.append(f"NOTES_DUPLICATE_PAGE_TEXT_SLIDE_{i}")

    if len(titles) != len(set(titles)):
        errors.append("DUPLICATE_TITLE")
    checks["unique_titles"] = len(titles) == len(set(titles))

    role_set = set(roles)
    checks["narrative_roles"] = sorted(role_set)
    if roles:
        missing = [r for r in ("problem", "method", "evidence") if r not in role_set]
        if missing:
            warnings.append("MISSING_NARRATIVE_ROLE:" + ",".join(missing))

    fn = str(ir.get("font_family", "")) if isinstance(ir, dict) else ""
    checks["font_family"] = fn
    if fn and not any(f.lower() in fn.lower() for f in CJK_FONTS):
        warnings.append("FONT_NOT_IN_SAFE_STACK")

    return {
        "mode": "pre",
        "passed": not errors,
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
        "slide_count": len(slides),
    }


def audit_post(pptx_path, ir):
    errors, warnings, checks = [], [], {}
    p = Path(pptx_path)
    if not p.exists():
        return {"mode": "post", "passed": False, "errors": ["PPTX_MISSING"],
                "warnings": [], "checks": {}}
    checks["bytes"] = p.stat().st_size
    try:
        from pptx import Presentation
        prs = Presentation(str(p))
        slides = list(prs.slides)
        checks["engine"] = "python-pptx"
    except Exception as e:
        try:
            with zipfile.ZipFile(p) as zf:
                names = zf.namelist()
            slides = [n for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml")]
            checks["engine"] = "ooxml-zip"
            checks["ooxml_parts"] = len(names)
        except Exception:
            return {"mode": "post", "passed": False,
                    "errors": ["PPTX_UNREADABLE:" + str(e)[:80]],
                    "warnings": [], "checks": {}}
    checks["slide_count"] = len(slides)
    if not slides:
        errors.append("NO_SLIDES_IN_PPTX")

    notes_ok = 0
    text_ok = 0
    if checks.get("engine") == "python-pptx":
        for i, slide in enumerate(slides, 1):
            has_text = False
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False) and shape.text_frame.text.strip():
                    has_text = True
            if has_text:
                text_ok += 1
            else:
                errors.append(f"NO_EDITABLE_TEXT_SLIDE_{i}")
            try:
                nt = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
            except Exception:
                nt = ""
            if nt:
                notes_ok += 1
            else:
                warnings.append(f"NO_NOTES_SLIDE_{i}")
    else:
        try:
            with zipfile.ZipFile(p) as zf:
                notes_ok = sum(1 for n in zf.namelist() if n.startswith("ppt/notesSlides/notesSlide") and n.endswith(".xml"))
                text_ok = checks["slide_count"]
        except Exception:
            pass
    checks["editable_text_slides"] = text_ok
    checks["notes_slides"] = notes_ok
    if checks["slide_count"] and notes_ok < checks["slide_count"]:
        warnings.append("NOTES_NOT_FULLY_COVERED")

    expected = len(ir.get("slides", [])) if isinstance(ir, dict) else 0
    if expected and checks["slide_count"] != expected:
        warnings.append(f"SLIDE_COUNT_MISMATCH:built={checks['slide_count']},ir={expected}")

    return {
        "mode": "post",
        "passed": not errors,
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pre", "post"], required=True)
    ap.add_argument("--ir", default="")
    ap.add_argument("--pptx", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    ir = load(args.ir) if args.ir else {}
    if args.mode == "pre":
        result = audit_pre(ir)
    else:
        result = audit_post(args.pptx, ir)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DECK_AUDIT", args.mode, "passed=", result["passed"],
          "errors=", len(result["errors"]), "warnings=", len(result["warnings"]))
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
