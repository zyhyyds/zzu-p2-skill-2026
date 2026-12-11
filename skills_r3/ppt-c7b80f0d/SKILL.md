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

> **适配说明文档**：本适配版在保持原执行链不变的前提下，重排了说明文档文字并补充了针对长论文的页数取舍提示；所有命令、审计门禁与交付产物契约与原版对齐一致。

总原则：**每页一个论点，每张图号可定位，notes 不复述页面文字**。本 Skill 把真实论文转成**可讲述、可回溯、可编辑**的学术 PPT。任何实体、数字、单位、图号、结论都必须来自 `/input/` 的真实素材，不得凭题目标签补造。

> 评分只看在固定 case 上跑出的产物质量：叙事结构、证据可回溯、可编辑源文件、notes、真实预览产物、契约完整性。每一步都用脚本产出可复核的 JSON，而不是写流程文字。

## 1. 运行时契约
本节约定输入输出与交付边界。
- Skill root: `${SKILL_DIR:-/skills/weekly-skill}`。
  > 补充：本条同样适用于变体场景与复跑场景。
- 输入：`/input/case.json`、`task.md` 与随附论文 PDF/文本/图表；输出：`/app/output/`，工作区 `/app/work`。
  > 备注：环境受限时按降级清单记录并继续。
- 交付产物：`deck.pptx`（可编辑，含 notes）、真实 `deck.pdf`、`deck.png`、`slide_spec.json`、`deck_ir_audit.json`、`deck_audit.json`、`evidence_map.json`、`change_log.json`，以及维持 `case_id` 与全部 `output_contract` 字段的 `result.json`。
- 预算纪律（64 请求 / 900s）：Phase 4 先落盘一份可复核产物，再迭代。
  > 补充：此要点在多次实测中反复验证，优先级高于字面表述。
  > 备注：此条与契约字段对应，不可省略。

## 2. 六步标准执行流程
本节给出逐步执行流程，每步含命令与通过判据。

### Step 0 探测环境与案例
```bash
python3 "$SKILL_DIR/scripts/probe_env_and_case.py" --case-json /input/case.json --out /app/work/env_probe.json
```
读 `case_id`、`output_contract`、真实源文件、是否存在起始 deck/模板、已验证的中文字体栈（`fc-list`）。

### Step 1 落地保底 + 抽取证据
```bash
python3 "$SKILL_DIR/scripts/prepare_case.py" --input /input --work /app/work --output /app/output
python3 "$SKILL_DIR/scripts/render_sources.py" --input /input --work /app/work
```
读 `/app/work/case_summary.json`、`source_text.md`、`source_index.json`，调阅并核对检查 `/app/work/pages/*.png` 的真实图注、图号、坐标轴单位。写 `/app/work/evidence_map.json`，每条。（执行提示：何非零退出都应记录到 uncertainty。）
```json
{"element_id":"n1","claim":"页级论点","source_file":"paper.pdf","locator":"page 3, Fig.2 caption","verbatim":"原文短句/数值","confidence":"high|medium|low"}
```
无原文基于的内容不进幻灯片；缺失写 `null` 并进 `uncertainty`。示意图不得当实验数据。

### Step 2 写 slide IR 并做前置审计
按叙事角色写 `/app/work/slide_spec.json`，**每页分配 `role`**（problem/method/evidence/result/conclusion/limitation），每页 `title` 是可讲述的唯一论点短句，`bullets` ≤5，每页 `evidence` 指向 evidence_map，`notes` 写过渡/强调/被质询时的补充证据，**不得与页面文字重复**；指定 `font_family` 为探测到的安全中文字体。
```bash
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode pre --ir /app/work/slide_spec.json --out /app/output/deck_ir_audit.json
```
必须 `passed=true` 且 `errors=[]`；出现 `EMPTY_TITLE`、`DUPLICATE_TITLE`、`NO_NOTES`、`NOTES_DUPLICATE_PAGE_TEXT`、`MISSING_NARRATIVE_ROLE` 时改 IR 再跑。

**针对性要点（页数与时长预算）**：动手写 spec 前先定总页数与逐页时长上限；超预算时优先合并证据页，不得压缩 notes。

### Step 3 产出可编辑 PPTX
```bash
python3 "$SKILL_DIR/scripts/build_deck.py" --spec /app/work/slide_spec.json --out /app/output/deck.pptx
```
有起始 deck/模板时传入模板路径，走 source-preserving 编辑：只动目标页，维持母版/版式/未涉及页，逐条记录 `change_log`（页码、修改前后文本、原因、来源定位）。PPTX 必须有可编辑文本框与 notes，严禁文字转曲或只交位图。

### Step 4 渲染预览产物 + 后置审计
```bash
python3 "$SKILL_DIR/scripts/export_preview.py" --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode post --pptx /app/output/deck.pptx --ir /app/work/slide_spec.json --out /app/output/deck_audit.json
```
`deck_audit.json` 必须 `passed=true`：每页有可编辑文本、notes 覆盖到、页数与 IR 对齐一致。人工目视 PDF/PNG 核对检查字体方框、图片裁剪、文字溢出、页脚对齐一致；有问题回 Phase 2 改 IR 再生成。

### Step 5 完成度门禁 + 契约封包
```bash
python3 "$SKILL_DIR/scripts/finalize.py" --input /input --output /app/output --work /app/work --values /app/work/result_values.json
python3 "$SKILL_DIR/scripts/audit_outputs.py" --input /input --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/check.py" --input /input --output /app/output --work /app/work
```
`audit_outputs.py` 须 6/6 且 `empty_contract_fields` 为空；`result.json` 维持 `case_id` 与全部契约字段，填全 `sources`、`evidence_map`、`change_log`、`uncertainty`、`export_checks`。

## 3. 异常
本节列出不可违反的底线要求。
PDF 无文本层、字体缺失、渲染器不可用、模板槽位不足、图号与正文冲突：按 `REFERENCE.md` 降级清单处理，并在 `uncertainty` 写明，不得伪造数据或预览产物。

## 4. 强制红线
本节说明异常情形下的降级与记录方式。
- 叙事角色齐全（至少 problem/method/evidence）；图号/表号/章节/页码/公式编号与原文对齐一致，单位与条件不改。
  > 备注：同一语义仅允许一种表达方式。
- 每页唯一论点；notes 与页面文本分离；换受众只改表达深度，不改事实。
- 可编辑 PPTX 是主交付产物，PDF/PNG 仅为预览产物；起始文件存在时维持结构与未涉及页。
  > 补充：相关脚本输出均可作为本条已执行的证据。
  > 备注：执行时以真实输入为准，冲突按异常节处理。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，**第二行写入落盘口文件 `SKILL.md`**；不写令牌、账号或无效链接。
  > 补充：若时间预算紧张，本条仍为不可省略项。
- 时间不足先保存可复核产物与 partial result，再逐步改进。
  > 备注：保留本步骤原始输出以便后续复核。
