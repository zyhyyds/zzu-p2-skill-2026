---
name: weekly-skill
description: "用于Graphical Abstract 图形摘要：当任务要求依据固定科研材料完成图形摘要，并交付可编辑源文件、真实 PDF/PNG 预览、来源映射与异常记录时使用。输入是 /input/case.json、/input/task.md 与随附材料，产物写入 /app/output。"
---

# Graphical Abstract 图形摘要

> **适配说明文档**：适配版：重述四要素组织方式并保持统一图注口径；单页成图与导出预览产物链路未做结构改动。

先读同目录 `REFERENCE.md` 的本题专项红线，再依序执行以下步骤。不要输出预制答案，不要编造论文中不存在的数据、实体、图号或结论。

## 0. 先保底
首先执行：
```bash
python3 /skills/weekly-skill/scripts/prepare_case.py --input /input --work /app/work --output /app/output
```
它会读取真实 `case.json`/`task.md`、抽取 PDF/表格/文本并写入落盘 `/app/output/result.json` 的 partial 骨架。超出时限或后续失败时，至少维持这份如实的部分结果。

## 1. 建证据索引
本节约定输入输出与交付边界。
读 `/app/work/case_summary.json`、`source_text.md`、`source_index.json`。写 `/app/work/evidence_map.json`，每条至少：
```json
{"element_id":"n1","claim":"实体/关系/数值/页级论点","source_file":"paper.pdf","locator":"page 3, Fig.2 caption","verbatim":"原文短句或数值","confidence":"high|medium|low"}
```
没有原文基于的内容不进入正式图稿或幻灯片；缺失写 `null` 并记入 uncertainty。

### 1b. 渲染来源页（图形/装置/机制/摘要题必做）
```bash
python3 /skills/weekly-skill/scripts/render_sources.py --input /input --work /app/work
```
调阅并核对检查 `/app/work/pages/*.png` 中真实的图注、标签和箭头；若无法读图，只使用 `source_text.md` 中的图注，并在 uncertainty 写明“未读图”。不要凭题目标签补造实体或关系。

## 2. 写结构化 spec
本节给出逐步执行流程，每步含命令与通过判据。
图形类用 `/skills/weekly-skill/templates/figure_spec.template.json`，演示类用 `slide_spec.template.json`。每个 node/edge/chart/slide 都要带 `evidence`。数据图表先用真实表格取值，维持行级 locator；不要目测重画。

**针对性要点（单页四要素）**：问题→方法→核心结果→结论，每面板一个叙事角色；build_figure 的 panels 支持固定坐标，保证同输入复现。

## 3. 真实导出
本节列出不可违反的底线要求。
```bash
python3 /skills/weekly-skill/scripts/export_preview.py --output /app/output --work /app/work
```
没有就记录真实失败原因，绝不用空白文件冒充。有渲染器就产出真实有效的 PDF/PNG；有问题回到 spec 改后重生成。核查文字溢出、遮挡、箭头反向、图例错配、字体方框、页面裁切；

## 4. 产出可编辑源文件
本节说明异常情形下的降级与记录方式。
```bash
python3 /skills/weekly-skill/scripts/build_figure.py --spec /app/work/figure_spec.json --out /app/output/figure.svg
python3 /skills/weekly-skill/scripts/build_deck.py --spec /app/work/slide_spec.json --out /app/output/deck.pptx
```
- 有起始 SVG/PPTX/模板时，先复制或打开起点再局部修改，维持图层、母版、版式与未涉及的页；在 change_log 逐条记录 before → after → evidence。
- SVG 必须有真实 `<text>` 与命名 `<g id="layer-...">`；PPTX 必须有可编辑文本框与 notes。
- 字体回退链：Noto Sans CJK SC / Source Han Sans SC / Microsoft YaHei / PingFang SC。
## 5. 汇总、完成度门禁与自检
```bash
python3 /skills/weekly-skill/scripts/finalize.py --input /input --output /app/output --work /app/work --values /app/work/result_values.json
python3 /skills/weekly-skill/scripts/audit_outputs.py --input /input --output /app/output --work /app/work
python3 /skills/weekly-skill/scripts/check.py --input /input --output /app/output --work /app/work
```
`finalize.py` 会从真实产物自动填 `artifacts`/`sources`/`evidence_map`/`export_checks` 和输出契约字段；不能映射的字段会进 uncertainty，需按真实产物填全。

**完成度门禁**：`audit_outputs.py` 必须达到 6/6，且 `empty_contract_fields` 为空；未通过时按 hint 补证据、图例、预览产物或契约字段后再跑，不能直接把半成品当完成品。

**两轮策略**：先做基线（source → spec → SVG/PPTX），再填齐（证据、图例、预览产物、契约字段）；每轮结束都保存，防止超出时限丢产物。

## 强制红线
- 实体、关系方向、层级、数值、单位、图号、页码必须可回溯；抑制不能画成激活，上下游不能颠倒。
- 图例、颜色、线宽、节点大小/面积与数据表逐项对齐一致；同一语义只用一种明确的箭头类型。
- PDF/PNG 只是预览产物，不能替代可编辑 SVG/PPTX；严禁把文字转曲或只交位图。
- 不写未实测的分数、对照结论或无效 GitHub 链接；`GITHUB_URL.txt` 第一行必须维持公开直达链接；不写账号、令牌、密码。
- 时间不足时先保存已有真实产物与 partial result，再逐步改进。

## 异常
素材缺失、PDF 无文本层、字体缺失、导出器不可用、模板槽位不足、数值冲突：按 `REFERENCE.md` 的降级清单处理，并写入落盘 `result.json` 的 `uncertainty` 与 `export_checks`。
