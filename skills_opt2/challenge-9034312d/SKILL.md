---
name: weekly-skill
description: "用于实验装置图与技术路线图：依据真实方法材料生成装置/流程图，校验同类部件位号、步骤连续、物料流无死端，交付分层可编辑SVG、真实PDF/PNG与拓扑审计。"
---

# 实验装置图与技术路线图

判断做对只看三件事：**图上每个实体能追溯到输入材料**、**实体间的连接与先后顺序成立**、**交付物能被别人打开/修改并复跑出同一张图**。不看图多漂亮。核心原则：**先建 IR，再做语义硬校验，最后才渲染**。一根反向箭头、一个漏标位号、一条凭常识补出的连接，都会改变科学含义。

## 0. 先保底 + 环境与契约探测
**立刻执行保底**（读取真实输入，写 partial `result.json` 骨架；超时/失败时至少保留这份诚实结果）：
```bash
python3 /skills/weekly-skill/scripts/prepare_case.py --input /input --work /app/work --output /app/output
python3 /skills/weekly-skill/scripts/probe_case.py --input /input --work /app/work
```
读 `/app/work/env_probe.json`：`case_id`、`output_contract`、真实源文件、是否有起始 SVG、可用字体与渲染器。

## 1. 真实材料抽取
读 `/input` 下的 PDF/表格/文本/起始 SVG，以及本题专项约定：
`/skills/weekly-skill/references/apparatus_symbols.json + references/flow_conventions.md`

抽取四张清单：
1. **实体/部件**：id、label、type、tag（同类 ≥2 时必须唯一）、specs、evidence。
2. **步骤/阶段**：number 从 1 连续、depends_on、phase。
3. **连接/流向**：from、to、kind、label、evidence、uncertain。
4. **数据编码**（若有）：颜色/线宽/大小编码的字段、单位、来源。

没有来源依据的内容不进 IR；缺失写 `null` 并进 `uncertainty`。图形题先运行：
```bash
python3 /skills/weekly-skill/scripts/render_sources.py --input /input --work /app/work
```
查看 `/app/work/pages/*.png` 的真实图注/标签/箭头；读不到图就用图注文本并写明限制。

## 2. 写 IR 并做渲染前硬校验
用 `/skills/weekly-skill/examples/minimal_apparatus_ir.json` 的 schema，写 `/app/work/route_ir.json`。先跑：
```bash
python3 /skills/weekly-skill/scripts/audit_ir.py --ir /app/work/route_ir.json --profile apparatus --out /app/output/topology_audit.json
```
**任何 error 都必须修掉再渲染**。本题重点错误包括：同类部件缺位号、步骤缺号/倒流、物料断头/缺入口、断链、未知关系类型、孤立实体、图例缺 kind、包含环。

## 3. 编译 6 层可编辑 SVG
```bash
python3 /skills/weekly-skill/scripts/ir_to_svg.py --ir /app/work/route_ir.json --out /app/output/figure.svg --out-trace /app/output/traceability_map.json --profile apparatus
```
图层：background / stages / streams / units / labels / legend / provenance。文字必须是真实 `<text>`；每个 unit/stream 带 `data-evidence`；不确定连接画灰虚线并标 `?`。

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
- 可编辑 SVG 是主交付（命名图层、真实 `<text>`、可复跑），PDF/PNG 只是预览。
- 同类部件唯一位号、步骤编号连续、物料流无死端；主序列/并行支路/回流/终止条件明确，图例与线型一致。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，**第二行写入口文件 `SKILL.md`**；不写令牌、密码、个人路径。
- 预算 900s/64 请求：先保存可审计基线，再迭代；部分完成要写 `status=partial` 与缺口。

## 异常
材料缺失/无文本层/字体缺失/渲染器不可用/模板槽位冲突：保留可编辑 SVG，记录真实失败原因到 `svg_audit.json` 与 `result.json` 的 `uncertainty`，不伪造预览。
