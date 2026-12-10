---
name: weekly-skill
description: >-
  Convert a real research paper into an evidence-traceable, natively editable
  academic slide deck. Enforces a narrative-role contract (problem / method /
  evidence / result / conclusion / limitation), one claim per slide, figure/
  table-number-to-source localization, notes separated from slide text,
  source-preserving template editing with change records, a pre-render slide-IR
  audit and a post-render PPTX audit (editable text, notes coverage, layout
  inheritance, font stack, slide-count parity), and real PDF/PNG previews under
  the Harbor runtime contract.
---

# 论文转学术 PPT（paper-to-academic-ppt）

本 Skill 把真实论文转成**可讲述、可回溯、可编辑**的学术 PPT。核心原则：**每页一个主张，每张图号可定位，notes 不复述页面文字**。任何实体、数字、单位、图号、结论都必须来自 `/input/` 的真实材料，不得凭题目标签补造。

> 评分只看在固定 case 上跑出的产物质量：叙事结构、证据可回溯、可编辑源文件、notes、真实预览、契约完整性。每一步都用脚本产出可核验的 JSON，而不是写流程文字。

## 1. Runtime Contract
- Skill root: `${SKILL_DIR:-/skills/weekly-skill}`。
- 输入：`/input/case.json`、`task.md` 与随附论文 PDF/文本/图表；输出：`/app/output/`，工作区 `/app/work`。
- 交付：`deck.pptx`（可编辑，含 notes）、真实 `deck.pdf`、`deck.png`、`slide_spec.json`、`deck_ir_audit.json`、`deck_audit.json`、`evidence_map.json`、`change_log.json`，以及保留 `case_id` 与全部 `output_contract` 字段的 `result.json`。
- 预算纪律（64 请求 / 900s）：Phase 4 先落一份可核验产物，再迭代。

## 2. 六阶段确定性 SOP

### Phase 0 探测环境与案例
```bash
python3 "$SKILL_DIR/scripts/probe_env_and_case.py" --case-json /input/case.json --out /app/work/env_probe.json
```
读 `case_id`、`output_contract`、真实源文件、是否存在起始 deck/模板、已验证的中文字体栈（`fc-list`）。

### Phase 1 落地保底 + 抽取证据
```bash
python3 "$SKILL_DIR/scripts/prepare_case.py" --input /input --work /app/work --output /app/output
python3 "$SKILL_DIR/scripts/render_sources.py" --input /input --work /app/work
```
读 `/app/work/case_summary.json`、`source_text.md`、`source_index.json`，查看 `/app/work/pages/*.png` 的真实图注、图号、坐标轴单位。写 `/app/work/evidence_map.json`，每条：
```json
{"element_id":"n1","claim":"页级主张","source_file":"paper.pdf","locator":"page 3, Fig.2 caption","verbatim":"原文短句/数值","confidence":"high|medium|low"}
```
无原文依据的内容不进幻灯片；缺失写 `null` 并进 `uncertainty`。示意图不得当实验数据。

### Phase 2 写 slide IR 并做前置审计
按叙事角色写 `/app/work/slide_spec.json`，**每页分配 `role`**（problem/method/evidence/result/conclusion/limitation），每页 `title` 是可讲述的唯一主张短句，`bullets` ≤5，每页 `evidence` 指向 evidence_map，`notes` 写过渡/强调/被追问时的补充证据，**不得与页面文字重复**；指定 `font_family` 为探测到的安全中文字体。
```bash
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode pre --ir /app/work/slide_spec.json --out /app/output/deck_ir_audit.json
```
必须 `passed=true` 且 `errors=[]`；出现 `EMPTY_TITLE`、`DUPLICATE_TITLE`、`NO_NOTES`、`NOTES_DUPLICATE_PAGE_TEXT`、`MISSING_NARRATIVE_ROLE` 时改 IR 再跑。

### Phase 3 生成可编辑 PPTX
```bash
python3 "$SKILL_DIR/scripts/build_deck.py" --spec /app/work/slide_spec.json --out /app/output/deck.pptx
```
有起始 deck/模板时传入模板路径，走 source-preserving 编辑：只动目标页，保留母版/版式/未涉及页，逐条写 `change_log`（页码、修改前后文本、原因、来源定位）。PPTX 必须有可编辑文本框与 notes，禁止文字转曲或只交位图。

### Phase 4 渲染预览 + 后置审计
```bash
python3 "$SKILL_DIR/scripts/export_preview.py" --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode post --pptx /app/output/deck.pptx --ir /app/work/slide_spec.json --out /app/output/deck_audit.json
```
`deck_audit.json` 必须 `passed=true`：每页有可编辑文本、notes 覆盖、页数与 IR 一致。目视 PDF/PNG 核对字体方框、图片裁剪、文字溢出、页脚一致；有问题回 Phase 2 改 IR 再生成。

### Phase 5 完成度门禁 + 契约封包
```bash
python3 "$SKILL_DIR/scripts/finalize.py" --input /input --output /app/output --work /app/work --values /app/work/result_values.json
python3 "$SKILL_DIR/scripts/audit_outputs.py" --input /input --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/check.py" --input /input --output /app/output --work /app/work
```
`audit_outputs.py` 须 6/6 且 `empty_contract_fields` 为空；`result.json` 保留 `case_id` 与全部契约字段，补齐 `sources`、`evidence_map`、`change_log`、`uncertainty`、`export_checks`。

## 3. 硬约束
- 叙事角色齐全（至少 problem/method/evidence）；图号/表号/章节/页码/公式编号与原文一致，单位与条件不改。
- 每页唯一主张；notes 与页面文本分离；换受众只改表达深度，不改事实。
- 可编辑 PPTX 是主交付，PDF/PNG 仅为预览；起始文件存在时保留结构与未涉及页。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，**第二行写入口文件 `SKILL.md`**；不写令牌、账号或无效链接。
- 时间不足先保存可核验产物与 partial result，再逐步改进。

## 4. 异常
PDF 无文本层、字体缺失、渲染器不可用、模板槽位不足、图号与正文冲突：按 `REFERENCE.md` 降级清单处理，并在 `uncertainty` 写明，不得伪造数据或预览。
