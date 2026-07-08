# 科研论文写作 Agent 技能集合

> **核心原则：你说，Agent 做。**
>
> 这是一个面向科研论文全生命周期的 Agent 技能集合。你只需用自然语言描述科研需求，Agent 会自主判断调用哪些技能、运行哪些脚本、生成哪些文件，完成从选题到成果传播的完整工作流。

---

## 目录

- [项目简介](#项目简介)
- [内部技能一览](#内部技能一览)
- [外部技能注册](#外部技能注册)
- [工作流编排](#工作流编排)
- [快速开始](#快速开始)
- [项目结构](#项目结构)
- [文档与参考](#文档与参考)

---

## 项目简介

本仓库包含 **9 个内部科研写作技能** 和 **1 个顶层编排技能（scientific-orchestrator）**，覆盖从研究选题、文献综述、研究设计、论文撰写、同行评审、出版合规、基金申请到成果传播的完整科研生命周期。

技能通过自然语言交互驱动：用户描述科研目标，Agent 自动检测项目状态、推荐工作流、调用对应技能并生成标准化 Markdown 工件（artifacts）。每个工件都带有 YAML 前置元数据，便于编排器在不同阶段之间自动传递上下文。

### 适用场景

- 从零开始规划并撰写一篇学术论文
- 已有数据，需要快速整理成稿并投稿
- 准备会议报告、海报或视频摘要
- 将研究成果转化为 NIH / NSF / 国自然等基金提案
- 投稿前进行 AI 披露、报告规范与引用完整性检查
- 以审稿人视角预审稿件并生成修改清单

---

## 内部技能一览

| 技能目录 | 名称 | 主要职责 | 典型产物 |
|---|---|---|---|
| `skills/scientific-ideation` | 选题构思 | 研究问题形式化、头脑风暴、风险评审、逆向规划 | `research_question.md`, `risk_assessment.md`, `panel_review.md`, `red_team_review.md` |
| `skills/scientific-literature-review` | 文献综述 | 多数据库并行检索、证据表提取、知识综合、引文网络扩展 | `literature_synthesis.md`, `knowledge_gaps.md`, `evidence_table.md` |
| `skills/scientific-research-design` | 研究设计 | 竞争性假设、因果 DAG、预注册、统计计划、数据管理计划 | `hypothesis_framework.md`, `experimental_design.md`, `statistical_plan.md` |
| `skills/scientific-manuscript` | 论文撰写 | IMRAD 结构写作、引用管理、期刊格式、投稿附件 | `manuscript.md`, `cover_letter.md`, `response_letter.md` |
| `skills/scientific-publishing-ethics` | 出版合规 | AI 披露、报告规范选择、引用真实性核查 | `ai_disclosure_statement.md`, `reporting_guideline_checklist.md`, `citation_integrity_report.md` |
| `skills/scientific-peer-review` | 同行评审 | 结构化审稿、方法/统计/图表质量评估、修订清单 | `review_report.md`, `revision_checklist.md` |
| `skills/scientific-grant-writing` | 基金写作 | 美/中各机构提案模板、Specific Aims、预算说明 | `specific_aims.md`, `grant_proposal.md`, `budget_justification.md` |
| `skills/scientific-communication` | 成果传播 | 会议幻灯片、学术海报、演讲备注、视频摘要脚本 | `presentation.pdf`, `poster.pdf`, `speaker_notes.md` |
| `skills/scientific-orchestrator` | 工作流编排 | 状态检测、技能路由、工作流管理、外部技能交接 | `.scientific-project.json`, `stage_plan.md` |

每个技能的详细用法、脚本命令和提示词模板，请参见对应目录下的 `SKILL.md`。

---

## 外部技能注册

本技能集合**不内置**数据可视化、科学插图和数据分析能力。这些能力由外部专门技能集合提供，并通过编排器中的注册表进行管理：

- `scientific-visualization` → 生成出版级数据图，输出 `figure_manifest.json`
- `scientific-illustration` → 生成机制图、流程图、图形摘要，输出 `schematic_manifest.json`
- `scientific-data-analysis` → 执行统计分析与可重复计算流程，输出 `analysis_manifest.json`

注册表文件：`skills/scientific-orchestrator/references/external_skill_registry.json`

当工作流需要绘图、制图或计算分析时，编排器会自动识别并建议交接给对应的外部技能。

---

## 工作流编排

`scientific-orchestrator` 是协调中枢。它不负责具体科研内容，而是根据项目当前状态和用户需求，决定调用哪个技能、何时调用、以何种顺序调用。

### 常用工作流模板

| 模板 | 阶段序列 | 适用场景 | 预计周期 |
|---|---|---|---|
| `paper_pipeline` | 选题 → 文献 → 设计 → [外部执行] → 写作 → [合规] → 评审 → 传播 | 从零开始发表完整论文 | 6-18 个月 |
| `data_to_paper` | [外部分析] → 写作 → [合规] → 评审 → 传播 | 已有数据，需撰写发表 | 2-6 个月 |
| `paper_to_presentation` | 传播 | 论文已接受，需准备报告 | 1-2 周 |
| `grant_pipeline` | 选题 → 文献 → 设计 → [合规] → 基金写作 | 申请研究经费 | 1-3 个月 |
| `quick_poster` | 选题 → 传播（海报） | 初步结果，快速海报 | 2-4 周 |
| `review_and_revise` | 评审 → 修改 → [合规] → 传播 | 应对审稿意见 | 2-4 周 |

### 状态追踪

编排器在工作目录中维护 `.scientific-project.json`，用于记录当前阶段、已完成阶段、活动工作流和已生成工件。常用脚本位于 `skills/scientific-orchestrator/scripts/`：

- `detect_state.py` — 推断项目当前阶段
- `state_manager.py` — 初始化/更新项目状态
- `workflow_runner.py` — 验证工作流进度并建议外部交接
- `stage_action_planner.py` — 为当前阶段输出可执行脚本计划

---

## 快速开始

### 1. 启动新项目

> “我想发表一篇关于 [主题] 的论文，目标是 [目标期刊]。请帮我规划完整工作流。”

Agent 会调用 `scientific-orchestrator`：

1. 检测或初始化 `.scientific-project.json`
2. 推荐工作流模板（通常为 `paper_pipeline`）
3. 识别当前阶段并给出下一步行动建议
4. 在需要时生成工件并更新进度

### 2. 按阶段自然语言指令示例

| 你的指令 | 调用的技能 | 典型产物 |
|---|---|---|
| “评估这个选题的可行性和创新性” | `scientific-ideation` | `research_question.md`, `panel_review.md` |
| “检索近三年核心文献并整理成综述” | `scientific-literature-review` | `literature_synthesis.md`, `knowledge_gaps.md` |
| “设计完整实验方案和统计计划” | `scientific-research-design` | `experimental_design.md`, `statistical_plan.md` |
| “按 Nature 风格写 Results 段落” | `scientific-manuscript` | `manuscript.md` 片段 |
| “以审稿人角度审阅我的论文” | `scientific-peer-review` | `review_report.md`, `revision_checklist.md` |
| “生成 Nature 投稿所需的 AI 披露声明” | `scientific-publishing-ethics` | `ai_disclosure_statement.md` |
| “基于成果写 NIH R01 Specific Aims” | `scientific-grant-writing` | `specific_aims.md` |
| “生成 15 分钟会议报告幻灯片” | `scientific-communication` | `presentation.pdf` |

### 3. 继续已有项目

> “继续我的项目。”

Agent 会读取 `.scientific-project.json`，检测当前阶段并推荐下一步技能。

---

## 项目结构

```text
.
├── skills/                          # 核心技能集合
│   ├── scientific-orchestrator/     # 工作流编排中枢
│   │   ├── SKILL.md                 # 编排器使用说明
│   │   ├── scripts/                 # detect_state.py, state_manager.py, workflow_runner.py 等
│   │   └── references/              # 工作流模板、状态模型、外部技能注册表
│   ├── scientific-ideation/         # 选题构思
│   ├── scientific-literature-review/# 文献综述
│   ├── scientific-research-design/  # 研究设计
│   ├── scientific-manuscript/       # 论文撰写
│   ├── scientific-publishing-ethics/# 出版合规
│   ├── scientific-peer-review/      # 同行评审
│   ├── scientific-grant-writing/    # 基金写作
│   └── scientific-communication/    # 成果传播
├── doc/                             # 项目评估报告、重构计划、库存清单等文档
├── bak/                             # 备份与历史资料
├── 辅助科研论文写作全流程指南.md    # 面向用户的完整自然语言交互指南
└── README.md                        # 本文件
```

---

## 文档与参考

- **各技能详细说明**：`skills/<skill-name>/SKILL.md`
- **工作流模板定义**：`skills/scientific-orchestrator/references/workflow_templates.md`
- **外部技能注册表**：`skills/scientific-orchestrator/references/external_skill_registry.json`
- **工件元数据规范**：`skills/scientific-orchestrator/references/artifact_schema.md`

---

