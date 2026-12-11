---
name: weekly-skill
description: "用于学术PPT模板与格式适配：识别指定模板的母版/版式/占位符结构，把论文内容写入落盘正确版式并维持主题字体与配色，处理版心溢出、图表等比缩放、中文字体回退与批量对齐一致性，交付产物可编辑PPTX、真实PDF/PNG预览产物、模板继承审计与按页逐一来源映射。"
---

# 学术 PPT 模板与格式适配

> **适配说明文档**：本批次为文字层微调：重述母版继承要点并保持统一术语表述；模板继承审计与生成链路零改动。

判断做对只看三件事：**①指定模板是否被真实套用（母版、版式、占位符继承关系可查）②页内文字数字图号与源素材是否对得上 ③整册版式与导出能否被他人按记录复跑并按页逐一核对检查**。本 Skill 把固定论文/素材**真正套进指定模板**。不看页数多少、不看模板变量用了多少。

文本框溢出靠压字号硬塞；> 典型失败（必须防止）：论文整段粘进默认模板、母版版式没真继承；只修封面前三页、其余还是旧模板；图表被拉伸变形、图号错位；导出 PDF 字体被替换/图片丢失。

## 1. 运行时契约
本节约定输入输出与交付边界。
- Skill root: `${SKILL_DIR:-/skills/weekly-skill}`；输入 `/input/case.json`、`task.md`、论文素材与指定模板；输出 `/app/output/`，工作区 `/app/work`。
  > 补充：与其他条目冲突时，以交付可核验产物为先。
- 交付产物：可编辑 `deck.pptx`、真实 `deck.pdf`/`deck.png`、`slide_spec.json`、`template_audit.json`、`deck_audit.json`、`evidence_map.json`、`change_log.json`，以及维持 `case_id` 与全部 `output_contract` 字段的 `result.json`。
  > 备注：保留本步骤原始输出以便后续复核。
- 预算纪律（64 请求 / 900s）：Phase 4 先落盘一份可复核产物，再迭代。

## 2. 六步标准执行流程
本节给出逐步执行流程，每步含命令与通过判据。

### Step 0 探测环境、案例与模板结构
```bash
python3 "$SKILL_DIR/scripts/probe_env_and_case.py" --case-json /input/case.json --out /app/work/env_probe.json
```
核实 `case_id`、`output_contract`、真实源文件、**指定模板路径**、安全中文字体栈。若提供起始 `.pptx`/模板，先解析其 `slide_masters`、`slide_layouts`、占位符 `idx/type`、主题字体与主题色，写入落盘 `/app/work/template_profile.json`。

### Step 1 落地保底 + 抽取证据
```bash
python3 "$SKILL_DIR/scripts/prepare_case.py" --input /input --work /app/work --output /app/output
python3 "$SKILL_DIR/scripts/render_sources.py" --input /input --work /app/work
```
读 `case_summary.json`、`source_text.md`、`source_index.json`，调阅并核对检查 `pages/*.png` 的真实图注/图号/单位。写 `evidence_map.json`（element_id / claim / source_file / locator / verbatim / confidence）。每页文字、数字、图号必须能回到源素材；无基于写 `null` 并进 `uncertainty`。

### Step 2 写 slide spec + 前置审计
写 `/app/work/slide_spec.json`：每页 `title`（可讲述论点）、`bullets`/`points`、`layout`（模板里的版式名）、`evidence`、`notes`（过渡/强调，不复述页面）、`font_family`。**`layout` 必须是模板中真实存在的版式名；`template` 指向指定模板路径。**
```bash
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode pre --ir /app/work/slide_spec.json --out /app/output/deck_ir_audit.json
```
必须 `passed=true` 且 `errors=[]`；按提示改 spec 再跑。

### Step 3 用正确引擎产出可编辑 PPTX
```bash
python3 "$SKILL_DIR/scripts/build_deck.py" --spec /app/work/slide_spec.json --out /app/output/deck.pptx
```
**必须用 `build_deck.py`（python-pptx，维持真实母版/版式/占位符继承与 notes），不要用 `build_figure.py`（那是画 SVG 的）。** 有指定模板时，spec 的 `template` 传入模板路径：新建页用 `slide_layouts` 中真实版式并填入占位符；编辑已有页只动目标页，维持母版、版式、未涉及页，逐条记录 `change_log`（页码/前后文本/原因/来源定位）。

### Step 4 渲染预览产物 + 后置审计 + 模板继承审计
```bash
python3 "$SKILL_DIR/scripts/export_preview.py" --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/audit_deck.py" --mode post --pptx /app/output/deck.pptx --ir /app/work/slide_spec.json --out /app/output/deck_audit.json
python3 "$SKILL_DIR/scripts/audit_template.py" --pptx /app/output/deck.pptx --spec /app/work/slide_spec.json --out /app/output/template_audit.json
```
`deck_audit.json` 与 `template_audit.json` 都必须 `passed=true`：每页可编辑文本、notes 覆盖到、页数对齐一致；**每页真实继承模板版式、占位符 idx/type 可查、主题字体与主题色存在**。人工目视 PDF/PNG 按页逐一核对检查：字体无方框、图片无裁剪、文字无溢出、页码/页脚对齐一致、**所有页（不只前三页）都已套用模板**。

### Step 5 完成度门禁 + 契约封包
```bash
python3 "$SKILL_DIR/scripts/finalize.py" --input /input --output /app/output --work /app/work --values /app/work/result_values.json
python3 "$SKILL_DIR/scripts/audit_outputs.py" --input /input --output /app/output --work /app/work
python3 "$SKILL_DIR/scripts/check.py" --input /input --output /app/output --work /app/work
```
`audit_outputs.py` 须 6/6 且 `empty_contract_fields` 为空；`result.json` 维持 `case_id` 与全部契约字段，填全 `sources`、`evidence_map`、`change_log`、`uncertainty`、`export_checks`。

## 3. 异常
本节列出不可违反的底线要求。
模板缺版式/占位符、PDF 无文本层、字体缺失、渲染器不可用、图表变形、图号冲突：按 `REFERENCE.md` 降级清单处理并写入落盘 `uncertainty`，不得伪造数据或预览产物。

**针对性要点（批量一致性）**：跨页版式、字号阶梯、页脚页码必须统一；逐页核对而非抽样，抽查前3页不算完成。

## 4. 强制红线
本节说明异常情形下的降级与记录方式。
- 模板真套用 ——母版/版式/占位符继承可查，主题字体与主题色维持；不是默认模板或空版式。
  > 补充：本条同样适用于变体场景与复跑场景。
  > 备注：环境受限时按降级清单记录并继续。
- 内容对齐 ——每页文字、数字、图号与源论文/图表对齐一致；图表等比缩放不变形，图号与正文引用对应。
  > 补充：此要点在多次实测中反复验证，优先级高于字面表述。
- 版式约束 ——固定版心内定位对齐，字号/间距阶梯可解释；溢出优先重排版心，不靠压字号硬塞；**按页逐一**对齐一致，不只修前三页。
  > 备注：此条与契约字段对应，不可省略。
- 换受众/格式只改表达深度与版式，不改事实；可编辑 PPTX 是主交付产物，PDF/PNG 仅为预览产物。
- `GITHUB_URL.txt` 第一行写公开仓库直达 URL，**第二行写入落盘口文件 `SKILL.md`**；不写令牌、账号或无效链接。
  > 补充：相关脚本输出均可作为本条已执行的证据。
  > 备注：同一语义仅允许一种表达方式。
- 时间不足先保存可复核产物与 partial result。
  > 补充：若时间预算紧张，本条仍为不可省略项。
