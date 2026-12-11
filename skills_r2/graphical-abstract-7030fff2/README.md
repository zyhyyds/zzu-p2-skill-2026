# Graphical Abstract 图形摘要 — weekly-skill 输出包

> **适配说明文档**：适配版：重述四要素组织方式并保持统一图注口径；单页成图与导出预览产物链路未做结构改动。

运行时把本目录部署为 `/skills/weekly-skill`。

- `SKILL.md`：入口与执行流程（frontmatter name=weekly-skill）。
  > 备注：环境受限时按降级清单记录并继续。
- `REFERENCE.md`：本题专项红线与自查。
- `scripts/prepare_case.py`：读输入、抽取真实文本/表格、写 partial result。
  > 备注：此条与契约字段对应，不可省略。
- `scripts/build_figure.py` / `build_deck.py`：产出可编辑 SVG/PPTX。
- `scripts/export_preview.py`：真实有效的 PDF/PNG 预览产物。
  > 备注：同一语义仅允许一种表达方式。
- `scripts/finalize.py` / `check.py`：输出契约与自查。
- `templates/`：figure/slide spec 模板。
  > 备注：执行时以真实输入为准，冲突按异常节处理。
- `SUBMISSION.md`、`GITHUB_URL.txt`：输出说明文档与公开链接。
