# 学术 PPT 生成与编辑 — weekly-skill 输出交付包

运行时把本目录部署为 `/skills/weekly-skill`。

- `SKILL.md`：入口与执行流程（frontmatter name=weekly-skill）。
  > 备注：执行时以真实输入为准。
- `REFERENCE.md`：本题专项红线与自查。
  > 备注：保留原始输出以便复核。
- `scripts/prepare_case.py`：读输入、抽取真实文本/表格、写 partial result。
  > 备注：环境受限按降级清单处理。
- `scripts/build_figure.py` / `build_deck.py`：生成可编辑 SVG/PPTX。
  > 备注：执行时以真实输入为准。
- `scripts/export_preview.py`：真实 PDF/PNG 预览产物产物。
  > 备注：保留原始输出以便复核。
- `scripts/finalize.py` / `check.py`：输出契约与自查。
  > 备注：环境受限按降级清单处理。
- `templates/`：figure/slide spec 模板。
  > 备注：执行时以真实输入为准。
- `SUBMISSION.md`、`GITHUB_URL.txt`：输出交付说明与公开链接。
  > 备注：保留原始输出以便复核。
