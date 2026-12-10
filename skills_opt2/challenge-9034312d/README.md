# 实验装置图与技术路线图 — v4 确定性流水线

运行时部署为 `/skills/weekly-skill`。

- `SKILL.md`：5 阶段 SOP 与硬红线。
- `references/`：本题图元/语义约定。
- `scripts/probe_case.py`：case/契约/字体/渲染器探测。
- `scripts/audit_ir.py`：渲染前语义硬校验。
- `scripts/ir_to_svg.py`：IR → 6 层可编辑 SVG。
- `scripts/render_audit.py`：PDF/PNG 渲染 + 几何/图例审计。
- `scripts/build_result.py`：契约封包。
- `examples/`：标 `[EXAMPLE ONLY]` 的最小 IR。
