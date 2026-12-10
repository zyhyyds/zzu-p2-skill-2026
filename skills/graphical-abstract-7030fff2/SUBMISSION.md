# 提交说明：Graphical Abstract 图形摘要

## 好任务
科研人员需要把固定材料转成可投稿或可汇报的成果，难点不是“生成一张图/一份幻灯片”，而是让每个实体、关系、数值与引用都能回到来源，并且交付物还能继续编辑。Graphical Abstract 图形摘要正是这个高频、可复核、容易被现有 Agent 做错的任务。

## 好作品
本作品是一个可被 Agent 加载的 Skill，不提交预制答案，而是固定一条可复跑链路：

1. `prepare_case.py` 读取真实 `case.json`/`task.md` 与材料，抽取带页码/表行/图号的证据，并先落 partial `result.json`；
2. Agent 用 `figure_spec.json` / `slide_spec.json` 显式表达实体、关系、数据到图元、页级主张与证据映射；
3. `build_figure.py` 生成带真实 `<text>` 和命名图层的 SVG；`build_deck.py` 生成保留模板/起始稿的可编辑 PPTX，并写入 notes；
4. `export_preview.py` 用真实渲染器导出 PDF/PNG，失败时如实记录；
5. `finalize.py` 写入输出契约全部字段，`check.py` 核对文本可编辑性、图层、备注、预览与证据映射。

适用：题面提供真实材料与输出契约，允许在工作目录运行 Python。不适用：要求凭空补造数据、只收二进制成品、或禁止读取输入。

## 好效果
平台会做基础 Agent / Skill Agent 对照，本作品不宣称未经实测的分数。可验证的增益点是：来源定位减少实体错画与引用错位；结构化 spec 让改数据后能同步重绘；保留模板/图层让交付物可继续编辑；缺字体/缺渲染器/缺数据时走明确降级而不是伪造。

真实运行记录与评分由平台生成；本提交不预填任何 benchmark 成绩。
