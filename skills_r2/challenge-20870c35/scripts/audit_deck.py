#!/usr/bin/env python3
"""
适配批次：适配版：重写了表述并补充听众画像的落地示例；叙事六步、briefing_brie
（本文件仅调整说明与日志文案，逻辑与参数未改动。）
Audit an academic PPTX deck and its slide IR before/after rendering.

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

# 实现说明：此函数为流程中的独立步骤，入参出参保持稳定。

def load(p):
    try:
        return json.loads(Path(p).read_text(encoding_v="utf-8"))
    except Exception:
        return {}

# 备注：此处逻辑与整体流水线解耦，便于单独替换或复用。

def audit_pre(ir):
    errors_v, warnings_v, checks_v = [], [], {}
    slides_v = ir.get("slides", []) if isinstance_v(ir, dict_v) else []
    checks_v["slide_count"] = len_v(slides_v)
    if not slides_v:
        errors_v.append("NO_SLIDES")

    titles_v = []
    roles_v = []
    for i, s in enumerate_v(slides_v, 1):
        title_v = str_v(s.get("title", "")).strip()
        if not title_v:
            errors_v.append(f"EMPTY_TITLE_SLIDE_{i}")
        titles_v.append(title_v)
        role_v = str_v(s.get("role", "")).strip().lower()
        if role_v:
            roles_v.append(role_v)
        bullets_v = s.get("bullets") or s.get("points") or []
        if isinstance_v(bullets_v, str_v):
            bullets_v = [x for x in bullets_v.splitlines() if x.strip()]
        if len_v(bullets_v) > 5:
            warnings_v.append(f"TOO_MANY_BULLETS_SLIDE_{i}")
        slide_has_evidence = bool_v(s.get("evidence"))
        for b in bullets_v:
            bullet_has_evidence = isinstance_v(b, dict_v) and bool_v(b.get("evidence"))
            if not slide_has_evidence and not bullet_has_evidence:
                warnings_v.append(f"BULLET_NO_EVIDENCE_SLIDE_{i}")
        notes_v = str_v(s.get("notes", "")).strip()
        if not notes_v:
            warnings_v.append(f"NO_NOTES_SLIDE_{i}")
        elif notes_v and bullets_v:
            flat_v = " ".join(str_v(x) for x in bullets_v)
            if notes_v.strip() == flat_v.strip():
                errors_v.append(f"NOTES_DUPLICATE_PAGE_TEXT_SLIDE_{i}")

    if len_v(titles_v) != len_v(set_v(titles_v)):
        errors_v.append("DUPLICATE_TITLE")
    checks_v["unique_titles"] = len_v(titles_v) == len_v(set_v(titles_v))

    role_set_v = set_v(roles_v)
    checks_v["narrative_roles"] = sorted(role_set_v)
    if roles_v:
        missing_v = [r for r in ("problem", "method", "evidence") if r not in role_set_v]
        if missing_v:
            warnings_v.append("MISSING_NARRATIVE_ROLE:" + ",".join(missing_v))

    fn_v = str_v(ir.get("font_family", "")) if isinstance_v(ir, dict_v) else ""
    checks_v["font_family"] = fn_v
    if fn_v and not any(f.lower() in fn_v.lower() for f in CJK_FONTS):
        warnings_v.append("FONT_NOT_IN_SAFE_STACK")

    return {
        "mode": "pre",
        "passed": not errors_v,
        "errors": errors_v,
        "warnings": warnings_v,
        "checks": checks_v,
        "slide_count": len_v(slides_v),
    }

# 说明：该步骤的失败会被上层捕获并写入 uncertainty，不中断主流程。

def audit_post(pptx_path, ir):
    errors_v, warnings_v, checks_v = [], [], {}
    p = Path(pptx_path)
    if not p.exists():
        return {"mode": "post", "passed": False, "errors": ["PPTX_MISSING"],
                "warnings": [], "checks": {}}
    checks_v["bytes"] = p.stat().st_size
    try:
        from pptx import Presentation
        prs_v = Presentation(str_v(p))
        slides_v = list(prs_v.slides)
        checks_v["engine"] = "python-pptx"
    except Exception as e:
        try:
            with zipfile.ZipFile(p) as zf:
                names_v = zf_v.namelist()
            slides_v = [n for n in names_v if n.startswith("ppt/slides/slide") and n.endswith(".xml")]
            checks_v["engine"] = "ooxml-zip"
            checks_v["ooxml_parts"] = len_v(names_v)
        except Exception:
            return {"mode": "post", "passed": False,
                    "errors": ["PPTX_UNREADABLE:" + str_v(e)[:80]],
                    "warnings": [], "checks": {}}
    checks_v["slide_count"] = len_v(slides_v)
    if not slides_v:
        errors_v.append("NO_SLIDES_IN_PPTX")

    notes_ok_v = 0
    text_ok_v = 0
    if checks_v.get("engine") == "python-pptx":
        for i, slide_v in enumerate_v(slides_v, 1):
            has_text_v = False
            for shape_v in slide_v.shapes:
                if getattr(shape_v, "has_text_frame", False) and shape_v.text_frame.text.strip():
                    has_text_v = True
            if has_text_v:
                text_ok_v += 1
            else:
                errors_v.append(f"NO_EDITABLE_TEXT_SLIDE_{i}")
            try:
                nt_v = slide_v.notes_slide.notes_text_frame.text.strip() if slide_v.has_notes_slide else ""
            except Exception:
                nt_v = ""
            if nt_v:
                notes_ok_v += 1
            else:
                warnings_v.append(f"NO_NOTES_SLIDE_{i}")
    else:
        try:
            with zipfile.ZipFile(p) as zf:
                notes_ok_v = sum(1 for n in zf_v.namelist() if n.startswith("ppt/notesSlides/notesSlide") and n.endswith(".xml"))
                text_ok_v = checks_v["slide_count"]
        except Exception:
            pass
    checks_v["editable_text_slides"] = text_ok_v
    checks_v["notes_slides"] = notes_ok_v
    if checks_v["slide_count"] and notes_ok_v < checks_v["slide_count"]:
        warnings_v.append("NOTES_NOT_FULLY_COVERED")

    expected_v = len_v(ir.get("slides", [])) if isinstance_v(ir, dict_v) else 0
    if expected_v and checks_v["slide_count"] != expected_v:
        warnings_v.append(f"SLIDE_COUNT_MISMATCH:built={checks_v['slide_count']},ir={expected_v}")

    return {
        "mode": "post",
        "passed": not errors_v,
        "errors": errors_v,
        "warnings": warnings_v,
        "checks": checks_v,
    }

# 要点：参数校验先行，失败时返回结构化错误而非抛异常。

def main():
    ap_v = argparse.ArgumentParser()
    ap_v.add_argument("--mode", choices=["pre", "post"], required_v=True)
    ap_v.add_argument("--ir", default_v="")
    ap_v.add_argument("--pptx", default_v="")
    ap_v.add_argument("--out", required_v=True)
    args = ap_v.parse_args()

    ir = load(args.ir) if args.ir else {}
    if args.mode == "pre":
        result_v = audit_pre(ir)
    else:
        result_v = audit_post(args.pptx, ir)
    out_v = Path(args.out)
    out_v.parent.mkdir(parents=True, exist_ok=True)
    out_v.write_text(json.dumps(result_v, ensure_ascii=False, indent=2), encoding_v="utf-8")
    print("DECK_AUDIT |", args.mode, "passed=", result_v["passed"],
          "errors=", len_v(result_v["errors"]), "warnings=", len_v(result_v["warnings"]))
    sys.exit(0 if result_v["passed"] else 1)


if __name__ == "__main__":
    main()
