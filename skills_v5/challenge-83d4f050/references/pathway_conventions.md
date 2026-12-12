# 生物机制图与通路图制图约定

## 1. 实体类型

- `gene`：基因名斜体书写（SVG 可用 `font-style="italic"` 或标签前缀 `gene:`）。
- `protein`：蛋白正体；同名的基因与蛋白必须分开建节点。
- `complex`：复合物，成员关系用 `complex` 边或 `contains` 关系表达。
- `cell` / `compartment`：细胞、膜、胞质、核等区室，用 `compartment` 字段与 `panels` 表达。

**红线**：同名不同义（基因 vs 蛋白）必须区分；物种前缀/同义名在同一图内只能采用一种主名，别名写进 `aliases`。

## 2. 相互作用语义

| kind | 含义 | 端点/线型（与 ir_to_svg.py 渲染一致） |
|-|-|-|
| activate | 促进/激活 | 绿色实线箭头 |
| inhibit | 抑制 | 红色实线 + T 形端点 |
| bind | 结合 | 紫色点线箭头 |
| transform | 修饰/磷酸化 | 蓝色实线箭头 |
| transport | 转运/易位 | 青色实线箭头 |
| complex | 组成复合物 | 点线 |
| uncertain | 原文未明示 | 灰虚线 + ?（IR 里同时写 `uncertain: true`） |

每条边必须有 `from`、`to`、`kind`、`evidence`；方向照原文，不能凭通路常识反转。

## 3. 区室与拓扑

- `compartment` 取 `extracellular/membrane/cytoplasm/nucleus/mitochondrion/ER/golgi` 等；跨膜受体必须放在 `membrane`。
- 受体→胞内→核内的层级必须用 `panels`（区室面板，自上而下排列）与上下位置共同表达：`panels` 是 `ir_to_svg.py` 的 `stages` 图层，每个面板有 `id/title/x/y/w/h`。
- 反馈环用回到上游节点的边，标签写 `feedback`；不要画成平行分支。

## 4. 图例与数据编码

图例必须覆盖实际使用的全部 interaction kind（`audit_ir.py` 将缺 kind 判为 **error**，必须补全才能过审计）；颜色/线型与边一致。

材料中存在数值编码（表达量/显著性/置信度/时间点映射到颜色、线宽、节点大小）时，IR 必须写 `data_encoding` 数组，每条含 `channel`（color/width/size）、`field`、`unit`、`mapping`；`ir_to_svg.py` 会把编码说明渲染进图例层并写入 `traceability_map.json`，保证图例、图面与数据三者可核对。

## 5. 步骤/阶段（steps）

材料描述分阶段过程时，IR 写 `steps` 数组：`number` 从 1 连续、`label`、可选 `depends_on`（引用更早的 step 编号）、可选 `x/y`（渲染为 "Step N: label" 文本）。不确定是否有阶段时宁缺勿编，缺失写进 `uncertainty`。
