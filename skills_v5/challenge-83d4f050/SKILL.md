---
name: weekly-skill
description: "用于生物机制图与通路图：依据真实科研材料生成可追溯、可编辑、带语义硬校验的机制/通路图。输入 /input/case.json、/input/task.md 与材料，输出 /app/output 的分层 SVG、真实 PDF/PNG、拓扑/渲染审计、图例与数据编码映射及 result.json。"
---

# 生物机制图与通路图 — 机制/通路图确定性流水线

核心原则：**先建 IR，再做语义硬校验，最后才渲染**。一根反向箭头、一个漏标位号、一条凭常识补出的连接，都会改变科学含义。所有实体、连接、步骤、数值必须从真实输入文件逐条抽取，并在 `evidence` 写明定位。

## 0. 环境与契约探测 + 契约保底
```bash
python3 /skills/weekly-skill/scripts/probe_case.py --input /input --work /app/work
python3 /skills/weekly-skill/scripts/build_result.py --partial --case-json /input/case.json --out /app/output/result.json
```
读 `/app/work/env_probe.json`：`case_id`、`output_contract`、真实源文件、是否有起始 SVG、可用字体与渲染器。`--partial` 会立即生成含全部契约字段的骨架 `result.json`（status=partial），保证任何后续失败都有可交付契约；全部产物完成后用完整模式重跑覆盖。

## 1. 真实材料抽取
读 `/input` 下的 PDF/表格/文本/起始 SVG，以及本题专项约定：
`/skills/weekly-skill/references/pathway_conventions.md`

抽取四张清单：
1. **实体/部件**：id、label、type、entity_type、compartment、tag（同类 ≥2 时必须唯一）、specs、evidence。
2. **步骤/阶段**（材料有分阶段过程时）：steps 数组，number 从 1 连续、label、depends_on、可选 x/y。
3. **连接/流向**：from、to、kind、label、evidence、uncertain（原文未明示的连接必须标 `uncertain: true`）。
4. **数据编码**（若有数值映射）：data_encoding 数组，channel（color/width/size）、field、unit、mapping。

没有来源依据的内容不进 IR；缺失写 `null` 并进 `uncertainty`。图形题先运行：
```bash
python3 /skills/weekly-skill/scripts/render_sources.py --input /input --work /app/work
```
查看 `/app/work/pages/*.png` 的真实图注/标签/箭头；读不到图就用图注文本并写明限制。

## 2. 写 IR 并做渲染前硬校验
用 `/skills/weekly-skill/examples/minimal_pathway_ir.json` 的 schema，写 `/app/work/route_ir.json`。该示例展示全部结构要素：**panels（受体膜/胞质/核三级区室自上而下）、units（含 gene 与 protein 同名分立）、streams（含 uncertain 灰虚线）、steps、legend（覆盖全部 kind）、data_encoding**。先跑：
```bash
python3 /skills/weekly-skill/scripts/audit_ir.py --ir /app/work/route_ir.json --profile pathway --out /app/output/topology_audit.json
```
**任何 error 都必须修掉再渲染**。本题重点错误包括：同类部件缺位号、断链、未知关系类型、孤立实体、**图例缺 kind（error 级，必须补全）**、实体 label 与 entity_type 歧义。区室层级用 `panels` 表达（膜→胞质→核自上而下）；材料有数值编码必须写 `data_encoding`（渲染进图例层并进 traceability_map）。

## 3. 编译 7 层可编辑 SVG
```bash
python3 /skills/weekly-skill/scripts/ir_to_svg.py --ir /app/work/route_ir.json --out /app/output/figure.svg --out-trace /app/output/traceability_map.json --profile pathway
```
图层：background / stages(panels) / streams / units / labels / legend(含数据编码说明) / provenance。文字必须是真实 `<text>`；每个 unit/stream 带 `data-evidence`；不确定连接画灰虚线并标 `?`；`traceability_map.json` 记录 units/streams/legend/data_encoding/steps/panels 的完整追溯。

## 4. 渲染与几何审计
```bash
python3 /skills/weekly-skill/scripts/render_audit.py --svg /app/output/figure.svg --ir /app/work/route_ir.json --out-pdf /app/output/figure.pdf --out-png /app/output/figure.png --out-audit /app/output/svg_audit.json --dpi 300
```
必须 `passed=true`：无单元重叠、无管路穿箱、无画布越界、字体可编辑、图例与线型同步、PNG 非空白。失败就改 IR/SVG 后重跑；禁止只改预览图。

## 5. 契约封包与自查
```bash
python3 /skills/weekly-skill/scripts/build_result.py --case-json /input/case.json --ir /app/work/route_ir.json --svg /app/output/figure.svg --pdf /app/output/figure.pdf --png /app/output/figure.png --topo-audit /app/output/topology_audit.json --svg-audit /app/output/svg_audit.json --trace /app/output/traceability_map.json --out /app/output/result.json
```
检查：`case_id` 正确；`output_contract` 所有字段都在且非空；`topology_audit.passed` 与 `svg_audit.passed` 均为 true；证据映射覆盖全部实体/连接；不确定项写清。禁止编造数据或未实测分数。

## 硬红线
- 方向/层级/位号/步骤顺序必须与来源一致；不确定连接不得补成实线。
- 同类实体 ≥2 必须唯一 tag；基因/蛋白/复合物/区室不得混用。
- 图例必须覆盖全部使用的 kind；有数值编码必须写 `data_encoding` 并保证图例-图面-数据三者一致。
- 可编辑 SVG 是主交付，PDF/PNG 只是预览。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，第二行写入口文件 `SKILL.md`；不写令牌、账号或无效链接。
- 预算 900s/64 请求：Phase 0 先落契约保底，IR 一次写对、报错只修 error 不重写全图；部分完成要写 `status=partial` 与缺口。

## 异常
材料缺失/无文本层/字体缺失/渲染器不可用/模板槽位冲突：保留可编辑 SVG 与 Phase 0 骨架 result.json，记录真实失败原因到 `svg_audit.json` 与 `result.json` 的 `uncertainty`，不伪造预览。
