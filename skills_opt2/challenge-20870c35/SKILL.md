---
name: weekly-skill
description: "用于学术汇报内容组织：把源材料转成可直接上台的汇报——先定报告目标与听众画像，按问题-方法-结果-结论骨架规划页级主张与时长预算，逐页绑定源材料定位，notes写过渡与问答预案，交付可编辑PPTX、真实PDF/PNG预览与可复核的取舍记录。"
---

# 学术汇报内容组织

本 Skill 把已有内容材料组织成**可直接上台、可复核**的汇报。判断做对只看三件事：**①页面每个论断能在源材料找到对应位置 ②叙事顺序服务指定听众与时长 ③从材料到成稿的取舍过程可被他人复核**。不看页数多少、套了多少模板。本课题只负责"从内容到可讲页面"的组织与交付，不做论文精读、学术写作或科研绘图本身。

## 1. Runtime Contract
- Skill root: `${SKILL_DIR:-/skills/weekly-skill}`；输入 `/input/case.json`、`task.md` 与源材料；输出 `/app/output/`，工作区 `/app/work`。
- 交付：可编辑 `deck.pptx`、真实 `deck.pdf`/`deck.png`、`slide_spec.json`、`deck_audit.json`、`evidence_map.json`、`change_log.json`，以及保留 `case_id` 与全部契约字段的 `result.json`。
- 预算纪律（64 请求 / 900s）：Phase 4 先落一份可核验产物，再迭代。

## 2. 六阶段确定性 SOP

### Phase 0 探测环境与案例
```bash
python3 "$SKILL_DIR/scripts/probe_env_and_case.py" --case-json /input/case.json --out /app/work/env_probe.json
```
确认 `case_id`、`output_contract`、源材料、目标听众/时长/页数约束（若 task 指定）、安全中文字体栈。

### Phase 1 落地保底 + 抽取证据
```bash
python3 "$SKILL_DIR/scripts/prepare_case.py" --input /input --work /app/work --output /app/output
python3 "$SKILL_DIR/scripts/render_sources.py" --input /input --work /app/work
```
读 `case_summary.json`、`source_text.md`、`source_index.json`，查看 `pages/*.png`。写 `evidence_map.json`（element_id / claim / source_file / locator / verbatim / confidence）。**每一条拟上页的论断都必须有源定位**；无依据的不进正式页，写进 `uncertainty`。

### Phase 2 定目标/听众 + 叙事 spec + 前置审计
先写 `/app/work/briefing_brief.json`（三件事，可核验）：
- **报告目标**：这次汇报要让听众认可/理解什么（可检查的表述），据此定结论强度与页数。
- **听众画像**：先验知识、关注点、可能质疑 → 决定背景铺垫比例、术语解释范围、证据深度。
- **时长/页数预算**：总时长与页数，逐页时间分配（含问答预留）。

再写 `/app/work/slide_spec.json`：
- 主骨架用 **问题—方法—结果—结论**；每页一个 `claim`（可讲述主张）、`role`（problem/method/evidence/result/conclusion/limitation）、`evidence`（源定位）、`bullets`（要点，不复述 notes）、`notes`（过渡句 + 听众可能质疑的回答预案）、`time_budget`。
- 结论强度与证据强度对应；有限制就单列 limitation 页，不硬凑结论。
```bash
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode pre --ir /app/work/slide_spec.json --out /app/output/deck_ir_audit.json
```
必须 `passed=true` 且 `errors=[]`；按提示改 spec。

### Phase 3 用正确引擎生成可编辑 PPTX
```bash
python3 "$SKILL_DIR/scripts/build_deck.py" --spec /app/work/slide_spec.json --out /app/output/deck.pptx
```
**必须用 `build_deck.py`（python-pptx，真实版式与 notes），不要用 `build_figure.py`（那是画 SVG 的）。** 有起始模板/演示稿时走保源编辑：只改目标页，保留母版、版式、未涉及页，逐条写 `change_log`（页码/前后文本/原因/源定位）。每页 notes 写入 PPT 备注，与页面结论对应。

### Phase 4 渲染预览 + 后置审计
```bash
python3 "$SKILL_DIR/scripts/export_preview.py" --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode post --pptx /app/output/deck.pptx --ir /app/work/slide_spec.json --out /app/output/deck_audit.json
```
`deck_audit.json` 必须 `passed=true`：每页可编辑文本、notes 覆盖、页数一致、真实 PDF/PNG 存在且非空。目视 PNG 核对文字溢出、遮挡、字体方框、图表引用错位。逐页对照 evidence_map 确认"论断→源定位"成立；时长预算与页数匹配；有问题回 Phase 2。

### Phase 5 完成度门禁 + 契约封包
```bash
python3 "$SKILL_DIR/scripts/finalize.py" --input /input --output /app/output --work /app/work --values /app/work/result_values.json
python3 "$SKILL_DIR/scripts/audit_outputs.py" --input /input --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/check.py" --input /input --output /app/output --work /app/work
```
`audit_outputs.py` 须 6/6 且 `empty_contract_fields` 为空；`result.json` 保留 `case_id` 与全部契约字段，补齐 `briefing_brief`、`sources`、`evidence_map`、`change_log`、`uncertainty`、`export_checks`。

## 3. 硬约束
- **论断可溯源**：每页每个主张都能在源材料定位；数字、图号、结论强度与证据一致。
- **叙事服务听众**：顺序与详略按听众与时长决定，不是材料顺序搬运；每页 notes 有过渡与问答预案。
- **取舍可复核**：briefing_brief + evidence_map + change_log 让他人能重走"材料→成稿"的决策。
- 换听众/时长只改组织与详略，不改事实；可编辑 PPTX 是主交付，PDF/PNG 仅为预览。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，**第二行写入口文件 `SKILL.md`**；不写令牌、账号或无效链接。
- 时间不足先保存可核验产物与 partial result。

## 4. 异常
源材料缺图/缺数据、PDF 无文本层、字体缺失、渲染器不可用、模板槽位不足、时长页数冲突：按 `REFERENCE.md` 降级清单处理并写入 `uncertainty`，不得伪造数据或预览。
