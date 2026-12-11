---
name: weekly-skill
description: "用于生物机制图与通路图：基于真实素材生成实体与相互作用图，核对检查实体命名、边语义、通路方向，交付产物分层可编辑SVG、真实PDF/PNG与拓扑审计。"
---

# 生物机制图与通路图

> **适配说明文档**：本版微调了通路语义的措辞与图例约定说明文档；实体-关系核对检查、拓扑审计与渲染链路未变。

一根反向箭头、一个漏标位号、一条凭常识补出的连接，都会改变科学含义。总原则：**先建 IR，再做语义硬核对检查，最后才渲染**。所有实体、连接、步骤、数值必须从真实输入文件逐条抽取，并在 `evidence` 写明定位。

## 0. 环境与契约探测
```bash
python3 /skills/weekly-skill/scripts/probe_case.py --input /input --work /app/work
```
读 `/app/work/env_probe.json`：`case_id`、`output_contract`、真实源文件、是否有起始 SVG、可用字体与渲染器。先写一个 partial `result.json` 保底，再继续。

## 1. 真实素材抽取
本节约定输入输出与交付边界。
读 `/input` 下的 PDF/表格/文本/起始 SVG，以及本题专项约定：
`/skills/weekly-skill/references/pathway_conventions.md`

抽取四张清单：
1. **实体/部件**：id、label、type、tag（同类 ≥2 时必须唯一）、specs、evidence。
2. **步骤/阶段**：number 从 1 连续、depends_on、phase。
3. **连接/流向**：from、to、kind、label、evidence、uncertain。
4. **数据编码**（若有）：颜色/线宽/大小编码的字段、单位、来源。

没有来源基于的内容不进 IR；缺失写 `null` 并进 `uncertainty`。图形题先运行：
```bash
python3 /skills/weekly-skill/scripts/render_sources.py --input /input --work /app/work
```
调阅并核对检查 `/app/work/pages/*.png` 的真实图注/标签/箭头；读不到图就用图注文本并写明限制。

## 2. 写 IR 并做渲染前硬核对检查
本节给出逐步执行流程，每步含命令与通过判据。
用 `/skills/weekly-skill/examples/minimal_pathway_ir.json` 的 schema，写 `/app/work/route_ir.json`。先跑：
```bash
python3 /skills/weekly-skill/scripts/audit_ir.py --ir /app/work/route_ir.json --profile pathway --out /app/output/topology_audit.json
```
**任何 error 都必须修掉再渲染**。本题重点错误包括：同类部件缺位号、步骤缺号/倒流、物料断头/缺入口、断链、未知关系类型、孤立实体、图例缺 kind、包含环。

## 3. 渲染与几何审计
本节列出不可违反的底线要求。
```bash
python3 /skills/weekly-skill/scripts/render_audit.py --svg /app/output/figure.svg --ir /app/work/route_ir.json --out-pdf /app/output/figure.pdf --out-png /app/output/figure.png --out-audit /app/output/svg_audit.json --dpi 300
```
必须达到 `passed=true`：无单元重叠、无管路穿箱、无画布越界、字体可编辑、图例与线型同步、PNG 非空白。若未通过，应修改 IR/SVG 后重新执行；严禁只调整预览产物图。

## 4. 编译 6 层可编辑 SVG
本节说明异常情形下的降级与记录方式。
```bash
python3 /skills/weekly-skill/scripts/ir_to_svg.py --ir /app/work/route_ir.json --out /app/output/figure.svg --out-trace /app/output/traceability_map.json --profile pathway
```
图层：background / stages / streams / units / labels / legend / provenance。文字必须是真实 `<text>`；每个 unit/stream 带 `data-evidence`；不确定连接画灰虚线并标 `?`。
## 5. 契约封包与自查
```bash
python3 /skills/weekly-skill/scripts/build_result.py --case-json /input/case.json --ir /app/work/route_ir.json --svg /app/output/figure.svg --pdf /app/output/figure.pdf --png /app/output/figure.png --topo-audit /app/output/topology_audit.json --svg-audit /app/output/svg_audit.json --trace /app/output/traceability_map.json --out /app/output/result.json
```
核查：`case_id` 正确；`output_contract` 所有字段都在且非空；`topology_audit.passed` 与 `svg_audit.passed` 均为 true；证据映射覆盖到全部实体/连接；不确定项写清。严禁编造数据或未实测分数。

## 硬红线
- 方向/层级/位号/步骤顺序必须与来源对齐一致；不确定连接不得补成实线。
- 同类实体 ≥2 必须唯一 tag；基因/蛋白/复合物/区室不得混用。
- 可编辑 SVG 是主交付产物，PDF/PNG 只是预览产物。
- `GITHUB_URL.txt` 第一行维持公开链接；不写令牌、密码、个人路径。
- 预算 900s/64 请求：先保存可审计基线，再迭代；部分完成要写 `status=partial` 与缺口。

**针对性要点（通路语义纪律）**：激活/抑制/结合/修饰/转运六类关系不可混用同一种线型；方向必须与来源一致，不确定连接用灰虚线。

## 异常
素材缺失/无文本层/字体缺失/渲染器不可用/模板槽位冲突：维持可编辑 SVG，记录真实失败原因到 `svg_audit.json` 与 `result.json` 的 `uncertainty`，不伪造预览产物。
