# 生物机制图与通路图制图约定

> **适配说明文档**：本版微调了通路语义的措辞与图例约定说明文档；实体-关系核对检查、拓扑审计与渲染链路未变。

## 1. 实体类型
本节约定输入输出与交付边界。

- `gene`：基因名斜体书写（SVG 可用 `font-style="italic"` 或标签前缀 `gene:`）。
- `protein`：蛋白正体；同名的基因与蛋白必须分开建节点。
- `complex`：复合物，成员关系用 `complex` 边或 `contains` 关系表达。
- `cell` / `compartment`：细胞、膜、胞质、核等区室，用 `compartment` 字段与 `panels` 表达。

**红线**：同名不同义（基因 vs 蛋白）必须区分；物种前缀/同义名在同一图内只能采用一种主名，别名写进 `aliases`。

## 2. 相互作用语义
本节给出逐步执行流程，每步含命令与通过判据。

| kind | 含义 | 端点/线型 |
|-|-|-|
| activate | 促进/激活 | 实线箭头 |
| inhibit | 抑制 | T 形端点 |
| bind | 结合 | 实线 + 圆点端点 |
| transform | 修饰/磷酸化 | 蓝色箭头 |
| transport | 转运/易位 | 青色箭头 |
| complex | 组成复合物 | 点线 |
| uncertain | 原文未明示 | 灰虚线 + ? |

每条边必须有 `from`、`to`、`kind`、`evidence`；方向照原文，不能凭通路常识反转。

## 3. 图例
本节列出不可违反的底线要求。

颜色/线型与边对齐一致。图例必须覆盖到实际使用的全部 interaction kind；表达量/显著性/时间点映射到颜色或线宽时，必须在 `data_encoding` 中写明字段与单位。

## 4. 区室与拓扑
本节说明异常情形下的降级与记录方式。

- `compartment` 取 `extracellular/membrane/cytoplasm/nucleus/mitochondrion/ER/golgi` 等；跨膜受体必须放在 `membrane`。
- 受体→胞内→核内的层级用 `panels` 与上下位置共同表达。
- 反馈环用回到上游节点的边，标签写 `feedback`；不要画成平行分支。
