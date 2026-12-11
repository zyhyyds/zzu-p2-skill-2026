---
name: weekly-skill
description: "用于 Graphical Abstract 图形摘要：按研究问题-方法-核心结果-结论四面板组织单页图稿，固定面板坐标保证同输入结构可复现，逐实体/数值绑定源材料定位，映射颜色长度面积等视觉通道并配图例，交付命名图层可编辑SVG、真实PDF/PNG预览与来源映射。"
---

# Graphical Abstract 图形摘要

本 Skill 从真实材料生成**单页四面板**图形摘要。判断做对不看图多精美，只看三件事：**①图中每个实体、关系、数值能追溯到来源材料 ②同样输入能稳定复现出结构一致的图稿 ③交付的是可继续编辑的源文件（SVG），不是位图**。不负责论文写作、统计分析、实验设计。

## 1. Runtime Contract
- Skill root: `${SKILL_DIR:-/skills/weekly-skill}`；输入 `/input/case.json`、`task.md` 与源材料；输出 `/app/output/`，工作区 `/app/work`。
- 交付：命名图层可编辑 `figure.svg`、真实 `figure.pdf`/`figure.png`、`figure_spec.json`、`figure_ir_audit.json`、`svg_audit.json`、`evidence_map.json`，以及保留 `case_id` 与全部契约字段的 `result.json`。
- 预算纪律（64 请求 / 900s）：Phase 4 先落一份可核验产物，再迭代。

## 2. 六阶段确定性 SOP

### Phase 0 探测环境与案例
```bash
python3 "$SKILL_DIR/scripts/probe_env_and_case.py" --case-json /input/case.json --out /app/work/env_probe.json
```
确认 `case_id`、`output_contract`、源材料、安全中文字体栈、渲染器可用性。

### Phase 1 落地保底 + 抽取证据
```bash
python3 "$SKILL_DIR/scripts/prepare_case.py" --input /input --work /app/work --output /app/output
python3 "$SKILL_DIR/scripts/render_sources.py" --input /input --work /app/work
```
读 `case_summary.json`、`source_text.md`、`source_index.json`，查看 `pages/*.png`。写 `evidence_map.json`（element_id / claim / source_file / locator / verbatim / confidence）。**每个实体、关系、数值都要有源定位**；无依据不进正式图，写进 `uncertainty`。

### Phase 2 写四面板 spec + 前置审计
写 `/app/work/figure_spec.json`，**严格四面板结构**（顺序固定，不随机布局）：
- `panels`: 四个面板 `problem`（研究问题）、`method`（方法路线）、`results`（核心结果）、`conclusion`（结论），各有**固定坐标** `x/y/w/h` 与 `role`；同输入两次运行坐标必须一致。
- `nodes`/`entities`: 每个带 `panel`、`kind`（分子/细胞/组织/材料/器件/样本）、`label`、`evidence`（源定位）、`x/y/w/h`。层级、位置、相互作用方向、尺度关系要显式。
- `edges`/`streams`: 每个带 `source`、`target`、`kind`（激活/抑制/结合/修饰/转运/流向，语义不混用）、`evidence`。
- `encoding`: 核心结果 → 颜色/长度/面积/亮度的映射；比例尺、单位、条件标签、**图例**都要有来源。
- `font_family`: 安全中文字体栈。
```bash
python3 "$SKILL_DIR/scripts/audit_figure.py" --mode pre --spec /app/work/figure_spec.json --out /app/output/figure_ir_audit.json
```
必须 `passed=true` 且 `errors=[]`（四面板齐全、边端点有效、图例覆盖所有 kind、步骤连续）；按提示改 spec 再跑。**前置审计不过不许画图。**

### Phase 3 生成可编辑 SVG
```bash
python3 "$SKILL_DIR/scripts/build_figure.py" --spec /app/work/figure_spec.json --out /app/output/figure.svg
```
**图形摘要只出 SVG（可编辑矢量），不要生成 deck.pptx。** SVG 必须有真实 `<text>`（禁止文字转曲）与命名图层 `layer-*`；`build_figure.py` 用 spec 的 `panels` 生成四面板，坐标固定保证复现。有起始 SVG 时做保源编辑，保留图层、逐条写 change_log。

### Phase 4 渲染预览 + 后置审计
```bash
python3 "$SKILL_DIR/scripts/export_preview.py" --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/audit_figure.py" --mode post --svg /app/output/figure.svg --output /app/output --out /app/output/svg_audit.json
```
`svg_audit.json` 必须 `passed=true`：可编辑文本、命名图层、data-evidence、真实 PDF/PNG 存在且非空。目视 PNG 核对：四面板顺序与完整性、中文无方框、文字无溢出、图例与编码一致、灰度可读性、无画布超限；有问题回 Phase 2。**同输入再跑一次，确认结构一致（复现性）。**

### Phase 5 完成度门禁 + 契约封包
```bash
python3 "$SKILL_DIR/scripts/finalize.py" --input /input --output /app/output --work /app/work --values /app/work/result_values.json
python3 "$SKILL_DIR/scripts/audit_outputs.py" --input /input --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/check.py" --input /input --output /app/output --work /app/work
```
`audit_outputs.py` 须 6/6 且 `empty_contract_fields` 为空；`result.json` 保留 `case_id` 与全部契约字段，补齐 `sources`、`evidence_map`、`change_log`、`uncertainty`、`export_checks`。

## 3. 硬约束
- **四面板**：问题→方法→核心结果→结论，顺序固定、坐标固定、每面板一个叙事角色，不随机布局。
- **可溯源**：每个实体/关系/数值有源定位；图例、单位、比例尺与编码一致。
- **可编辑**：SVG 是主交付，命名图层、真实文本；PDF/PNG 仅预览，禁止位图/文字转曲。
- **可复现**：同输入两次运行结构一致；记录 DPI、字体嵌入、灰度可读性。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，**第二行写入口文件 `SKILL.md`**；不写令牌、账号或无效链接。
- 时间不足先保存可核验产物与 partial result。

## 4. 异常
材料缺关键数值、实体歧义、文字溢出、字体缺失、画布超限、渲染失败：按 `REFERENCE.md` 降级清单处理并写入 `uncertainty`，不得伪造数据或预览。
