# 跨技能产物规范（Artifact Schema）

本文件定义 `./skills` 内各技能之间交换的标准产物格式，便于 `scientific-orchestrator` 检测状态、路由下一阶段，并兼容外部可视化/数据分析/插图技能集合。

---

## Markdown 产物 Frontmatter 规范

所有由技能生成的 `.md` 产物建议在文件顶部包含 YAML frontmatter：

```yaml
---
title: "研究标题"
research_question: "核心研究问题"
target_journal: "Nature Nanotechnology"
target_conference: ""
stage: "ideation"          # ideation / literature / design / analysis / manuscript / review / communication / grant
agent_skills_used:
  - "scientific-ideation"
generated_by: "scientific-ideation"
date: "2026-07-02"
version: "1.0"
status: "draft"            # draft / in_review / final
---
```

- `stage` 必须与 orchestrator 的 `VALID_STAGES` 一致。
- `generated_by` 应填写生成该产物的技能名称，便于溯源。
- `agent_skills_used` 记录本文件生成过程中调用的其他技能（如外部可视化技能）。

---

## 各阶段标准产物

| 阶段 | 技能 | 标准产物 | 说明 |
|---|---|---|---|
| ideation | `scientific-ideation` | `research_question.md`, `risk_assessment.md`, `decision_tree.md` | 研究问题、风险评估、决策树 |
| literature | `scientific-literature-review` | `literature_review.md`, `knowledge_gaps.md`, `evidence_table.md`, `search_strategy.md` | 综述、知识空白、证据表、检索策略 |
| design | `scientific-research-design` | `experimental_design.md`, `hypothesis_framework.md`, `statistical_plan.md`, `preregistration.md`, `data_management_plan.md` | 实验设计、假设框架、统计计划、预注册、DMP |
| analysis | 外部数据分析技能 | `analysis_manifest.json`, `results/*.csv`, `analysis_log.md` | 由外部技能集合产出 |
| manuscript | `scientific-manuscript` | `manuscript.md`, `references.bib`, `cover_letter.md`, `highlights.md`, `response_letter.md` | 论文主文件、引用、投稿信、亮点、回复信 |
| review | `scientific-peer-review` | `review_report.md`, `revision_checklist.md` | 评审报告、修改清单 |
| communication | `scientific-communication` | `slides.pptx`, `poster.pdf`, `presentation_plan.md`, `video_abstract_script.md` | 幻灯片、海报、演讲计划、视频脚本 |
| grant | `scientific-grant-writing` | `grant_proposal.md`, `budget_justification.md`, `specific_aims.md`, `resubmission_strategy.md` | 基金提案、预算、Specific Aims、重投策略 |
| ethics | `scientific-publishing-ethics` | `ai_disclosure_statement.md`, `reporting_guideline_checklist.md`, `citation_integrity_report.md` | AI 披露、报告规范、引用完整性 |

---

## 外部技能产物入口

外部可视化/插图/数据分析技能集合应将产物存放在以下约定路径，并在项目根目录生成清单文件：

- 数据图：`figures/` 目录 + `figure_manifest.json`
- 机制图：`schematics/` 目录 + `schematic_manifest.json`
- 分析结果：`results/` 目录 + `analysis_manifest.json`

`scientific-orchestrator` 通过检测这些清单文件判断外部阶段是否完成。

---

## 状态文件中的产物字段

`.scientific-project.json` 的 `artifacts` 字段应记录上述相对路径字符串数组。新增技能产物请及时通过 `state_manager.py --add-artifact <path>` 注册。
