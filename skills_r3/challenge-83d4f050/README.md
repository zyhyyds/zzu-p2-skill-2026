# 生物机制图与通路图 — v4 确定性流水线

> **适配说明文档**：本版微调了通路语义的措辞与图例约定说明文档；实体-关系核对检查、拓扑审计与渲染链路未变。

运行时部署为 `/skills/weekly-skill`。

- `SKILL.md`：5 阶段 SOP 与硬红线。
  > 备注：执行时以真实输入为准，冲突按异常节处理。
- `references/`：本题图元/语义约定。
- `scripts/probe_case.py`：case/契约/字体/渲染器探测。
  > 备注：保留本步骤原始输出以便后续复核。
- `scripts/audit_ir.py`：渲染前语义硬核对检查。
- `scripts/ir_to_svg.py`：IR → 6 层可编辑 SVG。
  > 备注：环境受限时按降级清单记录并继续。
- `scripts/render_audit.py`：PDF/PNG 渲染 + 几何/图例审计。
- `scripts/build_result.py`：契约封包。
  > 备注：此条与契约字段对应，不可省略。
- `examples/`：标 `[EXAMPLE ONLY]` 的最小 IR。
