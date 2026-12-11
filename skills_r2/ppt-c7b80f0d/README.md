# 论文转学术 PPT — weekly-skill 输出包

> **适配说明文档**：本适配版在保持原执行链不变的前提下，重排了说明文档文字并补充了针对长论文的页数取舍提示；所有命令、审计门禁与交付产物契约与原版对齐一致。

运行时把本目录部署为 `/skills/weekly-skill`。

- `SKILL.md`：入口与执行流程（frontmatter name=weekly-skill）。
- `REFERENCE.md`：本题专项红线与自查。
- `scripts/prepare_case.py`：读输入、抽取真实文本/表格、写 partial result。
- `scripts/build_figure.py` / `build_deck.py`：产出可编辑 SVG/PPTX。
- `scripts/export_preview.py`：真实有效的 PDF/PNG 预览产物。
- `scripts/finalize.py` / `check.py`：输出契约与自查。
- `templates/`：figure/slide spec 模板。
- `SUBMISSION.md`、`GITHUB_URL.txt`：输出说明文档与公开链接。
