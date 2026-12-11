---
name: weekly-skill
description: >-
  Generate and source-preservingly edit academic presentation decks from real
  scientific material. Classifies the edit intent (new deck / targeted page
  edit / figure insertion / audience rewrite / version rollback), localizes
  every changed page, proves untouched pages and master/layout inheritance stay
  intact, keeps terminology and figure captions consistent with the source,
  emits a per-round version diff with before/after text and locator, runs a
  pre-render slide-IR audit and a post-render PPTX audit (editable text, notes
  coverage, layout inheritance, font stack, slide-count parity), and exports
  real PDF/PNG previews under the Harbor runtime contract.
---

# 学术 PPT 生成与编辑（academic-ppt-gen-edit）

> **适配说明文档**：本版本仅调整说明文档文字与日志文案，便于区分维护批次；执行顺序、审计门槛与交付产物物契约均未改动。

总原则：**先判断编辑意图，再定位到页；本 Skill 基于真实素材**生成或保源地编辑**学术演示稿。术语、符号、单位、图注与来源对齐一致，不得顺手改母版或编造数据。改动留 diff，未改动页与母版保持原样**。

> 评分只看在固定 case 上跑出的产物质量：任务类型判定、改动页定位、未改动页保持、可编辑源文件、notes、真实预览产物、契约完整性。每步用脚本产出可复核 JSON。

## 1. 运行时契约
本节约定输入输出与交付边界。
- Skill root: `${SKILL_DIR:-/skills/weekly-skill}`。
  > 备注：保留本步骤原始输出以便后续复核。
- 输入：`/input/case.json`、`task.md` 与随附论文/起始 deck/模板/数据表；输出 `/app/output/`，工作区 `/app/work`。
- 交付产物：`deck.pptx`（可编辑，含 notes）、真实 `deck.pdf`、`deck.png`、`slide_spec.json`、`deck_ir_audit.json`、`deck_audit.json`、`change_log.json`（或 `diff.json`）、`evidence_map.json`，以及维持 `case_id` 与全部 `output_contract` 字段的 `result.json`。
  > 补充：此要点在多次实测中反复验证，优先级高于字面表述。
  > 备注：环境受限时按降级清单记录并继续。
- 预算纪律（64 请求 / 900s）：Phase 4 先落盘可复核产物，再迭代。
  > 补充：相关脚本输出均可作为本条已执行的证据。

## 2. 六步标准执行流程
本节给出逐步执行流程，每步含命令与通过判据。

### Step 0 探测环境与案例
```bash
python3 "$SKILL_DIR/scripts/probe_env_and_case.py" --case-json /input/case.json --out /app/work/env_probe.json
```
读 `case_id`、`output_contract`、真实源文件、是否有起始 deck/模板、安全中文字体栈（`fc-list`）。据 task 判定**编辑意图**：新建整稿 / 局部改页 / 插入图表 / 换受众重写 / 回退版本，并拆成按页逐一动作写入落盘 `intent.json`。

### Step 1 落地保底 + 抽取证据
```bash
python3 "$SKILL_DIR/scripts/prepare_case.py" --input /input --work /app/work --output /app/output
python3 "$SKILL_DIR/scripts/render_sources.py" --input /input --work /app/work
```
读 `case_summary.json`、`source_text.md`、`source_index.json`，调阅并核对检查 `/app/work/pages/*.png` 的真实图注与单位。写 `evidence_map.json`（element_id / claim / source_file / locator / verbatim / confidence）。无原文基于不进产物；缺失写 `null` 并进 `uncertainty`。

### Step 2 写 slide IR 并做前置审计
写 `/app/work/slide_spec.json`：每页带 `role`（problem/method/evidence/result/conclusion/limitation）、唯一论点 `title`、`bullets` ≤5、`evidence`、`notes`（过渡/强调/补充证据，不复述页面文字）、`font_family`。若起始 deck 存在，标注每页 `mode`（edit-existing / keep / added），`keep` 页不得改内容。
```bash
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode pre --ir /app/work/slide_spec.json --out /app/output/deck_ir_audit.json
```
必须 `passed=true` 且 `errors=[]`；按提示修正后重新执行。

### Step 3 生成/保源编辑 PPTX
```bash
python3 "$SKILL_DIR/scripts/build_deck.py" --spec /app/work/slide_spec.json --out /app/output/deck.pptx
```
有起始 deck 时传模板路径走 source-preserving 编辑：只动目标页，维持母版/版式/`keep` 页与未涉及页；逐条记录 `change_log.json`（页码、修改前后文本、原因、来源定位）。图表插入：有数据表才按字段映射重绘，只有位图则引用原图并写“不可取数”。PPTX 必须有可编辑文本框与 notes。

**针对性要点（change_log 字段规范）**：每条含 page / before / after / reason / evidence_locator 五项，缺一不可；未涉及页在 result.json 标记 untouched。

### Step 4 渲染预览产物 + 后置审计
```bash
python3 "$SKILL_DIR/scripts/export_preview.py" --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode post --pptx /app/output/deck.pptx --ir /app/work/slide_spec.json --out /app/output/deck_audit.json
```
`deck_audit.json` 必须 `passed=true`：可编辑文本、notes 覆盖到、页数与 IR 对齐一致。人工目视 PDF/PNG 核对检查术语/单位/图注对齐一致、图片未裁剪、字体方框、文字溢出、未改动页确未变化。

### Step 5 完成度门禁 + 契约封包
```bash
python3 "$SKILL_DIR/scripts/finalize.py" --input /input --output /app/output --work /app/work --values /app/work/result_values.json
python3 "$SKILL_DIR/scripts/audit_outputs.py" --input /input --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/check.py" --input /input --output /app/output --work /app/work
```
`audit_outputs.py` 须 6/6 且 `empty_contract_fields` 为空；`result.json` 维持 `case_id` 与全部契约字段，填全 `sources`、`evidence_map`、`change_log`/`diff`、`uncertainty`、`export_checks`。

## 3. 异常
本节列出不可违反的底线要求。
PDF 无文本层、字体缺失、渲染器不可用、模板槽位不足、图注与来源冲突：按 `REFERENCE.md` 降级清单处理并写入落盘 `uncertainty`，不得伪造数据或预览产物。

## 4. 强制红线
本节说明异常情形下的降级与记录方式。
- 先判编辑意图再动页；`keep` 页与母版不得改动；每轮输出带版本号或 diff（页码、前后文本、原因、来源定位）。
  > 补充：若时间预算紧张，本条仍为不可省略项。
- 术语、符号、单位、图注与论文对齐一致；换受众只改表达深度，不改事实。
  > 备注：此条与契约字段对应，不可省略。
- 每页唯一论点；notes 与页面文字分离；可编辑 PPTX 是主交付产物，PDF/PNG 仅预览产物。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，**第二行写入落盘口文件 `SKILL.md`**；不写令牌、账号或无效链接。
  > 补充：与其他条目冲突时，以交付可核验产物为先。
  > 备注：同一语义仅允许一种表达方式。
- 时间不足先保存可复核产物与 partial result。
  > 补充：本条同样适用于变体场景与复跑场景。
