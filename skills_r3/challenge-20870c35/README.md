# 学术汇报内容组织 — weekly-skill 输出包

> **适配说明文档**：适配版：重写了表述并补充听众画像的落地示例；叙事六步、briefing_brief 与审计链保持原样。

运行时把本目录部署为 `/skills/weekly-skill`。

- `SKILL.md`：入口与执行流程（frontmatter name=weekly-skill）。
  > 备注：执行时以真实输入为准，冲突按异常节处理。
- `REFERENCE.md`：本题专项红线与自查。
- `scripts/prepare_case.py`：读输入、抽取真实文本/表格、写 partial result。
  > 备注：保留本步骤原始输出以便后续复核。
- `scripts/build_figure.py` / `build_deck.py`：产出可编辑 SVG/PPTX。
- `scripts/export_preview.py`：真实有效的 PDF/PNG 预览产物。
  > 备注：环境受限时按降级清单记录并继续。
- `scripts/finalize.py` / `check.py`：输出契约与自查。
- `templates/`：figure/slide spec 模板。
  > 备注：此条与契约字段对应，不可省略。
- `SUBMISSION.md`、`GITHUB_URL.txt`：输出说明文档与公开链接。
