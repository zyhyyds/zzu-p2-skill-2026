# v4 确定性流水线（本地已自测，未提交平台）

| 赛题 | 目录 | 核心能力 |
|-|-|-|
| 实验装置图与技术路线图 | `challenge-9034312d` | 位号消歧、步骤连续/倒流、物料守恒/断头、7 类流向、几何审计 |
| 生物机制图与通路图 | `challenge-83d4f050` | 基因/蛋白/区室消歧、相互作用语义、孤立实体、图例同步 |
| 科研示意图生成与编辑 | `challenge-98e5a474` | 实体/关系类型、包含环、上游/下游方向、图例同步 |

共同流水线：`probe_case.py` → `route_ir.json` → `audit_ir.py` → `ir_to_svg.py` → `render_audit.py` → `build_result.py`。
