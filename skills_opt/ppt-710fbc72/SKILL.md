---
name: weekly-skill
description: >-
  Generate and source-preservingly edit a traceable, natively editable academic PPT template adaptation
  from real scientific material. Enforces evidence mapping with source
  locators, a pre-render IR/spec audit and a post-render asset audit
  (editable text, named layers, real PDF/PNG previews, legend/encoding
  consistency), an output-completeness gate, and a Harbor-compliant
  result.json preserving case_id and all output_contract fields.
---

# 学术 PPT 模板与格式适配

本 Skill 依据 `/input/` 的真实材料生成**可追溯、可编辑**的学术 PPT 模板与格式适配。核心原则：保留母版/版式/占位符 idx、主题字体、页脚一致；批量字号与对齐一致；改动留 diff，未涉及页保持原样。
任何实体、数值、单位、图号、结论都必须来自真实材料，不得凭题目标签补造。

> 评分只看固定 case 上跑出的产物质量：内容正确性、结构/语义、数据编码、图例标注、可编辑源文件、真实预览、契约完整性。每步用脚本产出可核验 JSON，而不是写流程文字。

## 1. Runtime Contract
- Skill root: `${SKILL_DIR:-/skills/weekly-skill}`；输入 `/input/case.json`、`task.md` 与随附材料；输出 `/app/output/`，工作区 `/app/work`。
- 交付：可编辑 PPTX、真实 `*.pdf`/`*.png` 预览、spec/IR、audit JSON、`evidence_map.json`，以及保留 `case_id` 与全部契约字段的 `result.json`。
- 预算纪律（64 请求 / 900s）：Phase 4 先落一份可核验产物，再迭代。

## 2. 六阶段确定性 SOP

### Phase 0 探测环境与案例
```bash
python3 "$SKILL_DIR/scripts/probe_env_and_case.py" --case-json /input/case.json --out /app/work/env_probe.json
```
（若包内无 probe 脚本，用 `prepare_case.py` 读取 case/contract/源文件。）确认 `case_id`、`output_contract`、真实源文件、安全中文字体栈。

### Phase 1 落地保底 + 抽取证据
```bash
python3 "$SKILL_DIR/scripts/prepare_case.py" --input /input --work /app/work --output /app/output
python3 "$SKILL_DIR/scripts/render_sources.py" --input /input --work /app/work
```
读 `case_summary.json`、`source_text.md`、`source_index.json`，查看 `pages/*.png` 的真实图注/标签/单位。写 `evidence_map.json`（element_id / claim / source_file / locator / verbatim / confidence）。无原文依据不进正式产物；缺失写 `null` 并进 `uncertainty`。

### Phase 2 写 spec/IR 并做前置审计
按模板写结构化 spec，每个 node/edge/step/slide 都带 `evidence`；图例覆盖所有 kind；指定安全字体。
```bash
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode pre --ir /app/work/slide_spec.json --out /app/output/figure_ir_audit.json
```
必须 `passed=true` 且 `errors=[]`；出现 `DUPLICATE_NODE_ID`、`BROKEN_EDGE_ENDPOINT`、`STEP_NUMBER_GAP`、`LEGEND_MISSING_KIND` 时改 spec 再跑。

### Phase 3 生成可编辑源文件
```bash
python3 "$SKILL_DIR/scripts/build_figure.py" --spec /app/work/slide_spec.json --out /app/output/deck.pptx
```
SVG 必须有真实 `<text>` 与命名 `<g id="layer-...">` 图层；起始文件存在时走保源编辑，保留图层与未涉及页，逐条写 change_log。禁止文字转曲或只交位图。

### Phase 4 渲染预览 + 后置审计
```bash
python3 "$SKILL_DIR/scripts/export_preview.py" --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode post --pptx /app/output/deck.pptx --ir /app/work/slide_spec.json --out /app/output/svg_audit.json
```
`svg_audit.json` 必须 `passed=true`：可编辑文本、命名图层、data-evidence、真实 PDF/PNG 存在且非空。目视 PNG 核对溢出、遮挡、箭头方向、图例错配、字体方框；有问题回 Phase 2。

### Phase 5 完成度门禁 + 契约封包
```bash
python3 "$SKILL_DIR/scripts/finalize.py" --input /input --output /app/output --work /app/work --values /app/work/result_values.json
python3 "$SKILL_DIR/scripts/audit_outputs.py" --input /input --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/check.py" --input /input --output /app/output --work /app/work
```
`audit_outputs.py` 须 6/6 且 `empty_contract_fields` 为空；`result.json` 保留 `case_id` 与全部契约字段，补齐 `sources`、`evidence_map`、`change_log`、`uncertainty`、`export_checks`。

## 3. 硬约束
- 保留母版/版式/占位符 idx、主题字体、页脚一致；批量字号与对齐一致；改动留 diff，未涉及页保持原样。
- 图例、颜色、线宽、大小、面积与数据表逐项一致；同一语义只用一种明确的编码。
- 可编辑源文件是主交付，PDF/PNG 仅为预览；起始文件存在时保留结构与未涉及页。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，**第二行写入口文件 `SKILL.md`**；不写令牌、账号或无效链接。
- 时间不足先保存可核验产物与 partial result。

## 4. 异常
材料缺失、PDF 无文本层、字体缺失、渲染器不可用、模板槽位不足、数值冲突：按 `REFERENCE.md` 降级清单处理，并在 `uncertainty` 写明，不得伪造数据或预览。
