# kk-paper-skills

写 AI/CV 与深度学习论文的整套全链路 Agent Skills 工作台（共 **71 个技能**，含唯一总路由 `kk-paper-router`）。覆盖**创新点调研专项（Top-10 顶会立意引擎 + 10 轮通用流程总控）、文献精读、初稿写作、反防御性写作全局护栏、故事线升级、分层权威审稿、科研画图、LaTeX 模板迁移、实验监控与 Rebuttal**。

---

## 安装与使用（支持一键全局 / 项目局部双模式）

### 方式 A：一键装到本机全局（推荐，所有项目直接通用）

```bash
git clone https://github.com/songkang688/kk-paper-skills.git
cd kk-paper-skills
bash install.sh --global
```

装完会自动同步到本机全部主流 AI 客户端的全局技能目录：
- `~/.agents/skills/`（通用 Agent / Cursor / Codex）
- `~/.cursor/skills/`（Cursor）
- `~/.codex/skills/`（Codex）
- `~/.claude/skills/`（Claude Code）
- `~/.gemini/config/skills/`（Antigravity）

### 方式 B：装到某个具体论文项目内部（局部安装，方便随仓库分享）

在论文项目根目录执行：

```bash
curl -fsSL https://raw.githubusercontent.com/songkang688/kk-paper-skills/main/install.sh | bash
```

或在论文项目里对 Agent 说：`去远程 github 帮我拉取 kk-paper-skills 到本地并安装局部 skills https://github.com/songkang688/kk-paper-skills`。项目局部和本机全局可以并存。

---

## 核心升级亮点（最新四大交互准则）

1. **故事线升级启动前强制征求同意**：调用 `kkstoryline`（V1）或 `kkstoryline-v2`（V2）前，因全流程工作量庞大，Agent **必须先向用户汇报需要多少步、预计耗时多久，并明确询问是否继续**，只有获得同意后才建目录开跑。
2. **审稿方式默认单发最权威主审（取消默认 5 路审稿团轰炸）**：一说审稿，默认直接执行 **【审稿方式一】**（会议稿用 `reviewforge-openreview` OpenReview 官方口径精审；期刊稿用 `academic-paper-reviewer` 主编+同行精审）；审完后主动追问是否继续 **【审稿方式二】**（`aaai-review-simulator` / `paper-redteam` 红队致命伤挑刺）或从其他专项维度加审。只有明确要求时才开五路审稿团。
3. **新增独立分栏「创新点调研」专项**：内置全网精选前十名顶会立意 Skills + `innovation-prompt-architect` 10 轮通用全流程总控 + 三道防撞车/反拼接守门。默认先用排名 **#1 最强王牌 `idea-spark`** 出首轮精品方案，做完后主动列出其余关联主力 Skills 与「按完整流程连出 10 套不撞车方案」菜单供自由勾选。
4. **反防御性写作全局强制护栏（中英双版联动）**：凡涉及写初稿、润色（升级为 12 条语句风格）、故事线升级、终检与 Rebuttal 措辞，路由器默认强制加载 `anti-defensive-writing` + `anti-defensive-writing-en`，拦截自我削弱词、实验流水账与主动递刀子句式。

---

## 技能一览

![KK Paper Skills 技能一览](docs/skill-overview.png)

### 一、创新点调研专项（独立分栏 · 默认最强单点先行 + 关联菜单 / 10 套全流程）

| 角色 / 排位 | 技能名 | 核心破局视角 / 作用 |
|---|---|---|
| **总路由** | `kk-paper-router` | 唯一入口，自动识别意图并套用全部铁律与交互门禁 |
| **10轮全流程总控** | `innovation-prompt-architect` | 先扫描全网 8 大可改结构位点（默认网络结构创新），生成项目专属提示词并调度 10 大 Skills 连出 10 套完整代码方案 |
| **#1 默认最强首选** | `idea-spark` / `idea-01-oral-patterns` | 微软 ResearchStudio：1,947 篇顶会 Oral 提炼 15 大母模式 + 31 张子模式卡 + 反模式防火墙 |
| **#2 单核极简扇出** | `aris-idea-creator` / `idea-02-aris-lens` | 上交 ARIS：五维分析透镜并行扇出 + 单核极简铁律（严禁加补丁凑新意） |
| **#3 四缺口严密链** | `ccf-idea-optimizer` / `idea-03-ccfa-gap-chain` | CCFA-Skills：四大根本能力缺口诊断 + `Problem→Gap→Insight→Method→Evidence` 救活想法 |
| **#4 错例剥洋葱** | `idea-04-failure-peeling` | 从具体失效错例连剥三层直达源码崩溃算子 + 顶会方法三要素 + 受控张量单测 |
| **#5 隐性约束松弛** | `idea-05-constraint-relax` | DeepScientist 思路：把基线算子写成受约束数学特例，精准松弛最伤任务的 1 条假设 |
| **#6 TRIZ 矛盾消解** | `idea-06-triz-contradiction` | 用尺度/轴向/统计分离结构性消解「高精度 vs 低耗时显存」工程矛盾 |
| **#7 谱系分层推演** | `light-idea` / `idea-07-genealogy-delta` | Light-Science：方法谱系树 + Moonshot 冲刺 / Solid 稳妥 / Safe 保底三档分层 |
| **#8 跨表征域变换** | `creative-thinking-for-research` / `idea-08-domain-transform` | 8 大创造力框架 + 频域相幅/正交补空间/图谱扩散/微分不变量坐标变换 |
| **#9 跨学科算子碰撞** | `hypothesis-generation` / `scientific-brainstorming` / `idea-09-science-collider` | 科学假设证伪 + 除法增益/卡尔曼共轭精度/最优传输/近端展开等第一性原理算子 |
| **#10 顶会基因重组** | `paper-insight` / `idea-mining` / `idea-10-gene-recombine` | 拆解近两年顶会论文「核心算子+成立前提+崩溃边界」基因，内生重推导单算子 |
| **概念严审与防撞车** | `scoop-check`、`aris-novelty-check`、`gate-anti-collision`、`gate-reframing-story`、`ccf-idea-reviewer`、`idea-quality`、`aris-kill-argument`、`gate-reviewer2-check`、`aris-research-refine`、`brainstorming-research-ideas`、`research-gap`、`topic-framing` | 本地+顶会双层查重、反 A+B 缝合怪、纯概念期打分（不扣实验分）、200 字致命拒稿自辩、等参数退化核验与宏观缺口收敛 |

### 二、文献检索、写作、改稿、审稿、画图与投稿收尾

| 分栏 | 技能名 | 干什么 |
|---|---|---|
| **文献检索与精读** | `conf-search`、`lit-search`、`nature-reader` | 顶会顶刊检索、中英对照精读翻译 |
| **写作与排版** | `paper-skill`、`research-paper-writing`、`research-paper-writing-pengsida`、`anti-defensive-writing`、`anti-defensive-writing-en`、`scipilot-writing-skill`、`latex-writer` | 框架与防造假占位、CV/ML 叙事、彭思达方法论、**中英双版反防御性写作全局护栏**、逐句五段句卡润色、LaTeX 排版 |
| **故事线与版本改稿** | `kkstoryline`（V1，**启动前先报步数耗时并征得同意**）、`kkstoryline-v2`（V2，点名+同意）、`yfnskills`（**烟雾/烟火类论文优先考虑 FNY 风格**）、`paragraph-compare-polish`、`paper-version-compare` | 故事线升级与全篇逐句精修、袁非牛（FNY）风格工作流、同段多版对比、多方案主线 PK |
| **分层权威审稿** | **方式一（默认）**：`reviewforge-openreview`（会议）/ `academic-paper-reviewer`（期刊）<br>**方式二（追问）**：`aaai-review-simulator`、`paper-redteam`<br>**专项加审**：`scholar-evaluation`、`peer-review` | 默认单发权威主审不繁琐；审完追问是否进入方式二红队致命挑刺或其他维度加审，按需才开五路审稿团 |
| **科研画图与转图形** | `kkimage25-paper-figure`、`kkimage-visio-ppt`、`scientific-visualization` | 4K 科研架构图 + 同版 PPTX/VSDX、已有图转可编辑 Office 形状、实验数据曲线图 |
| **实验闭环** | `auto-experiment`、`experiment-status`、`gpu-monitor` | 自动实验循环、训练进度追踪与 GPU 空闲监控 |
| **投稿审计与收尾** | `cite-verify`、`aris-citation-audit`、`aris-paper-claim-audit`、`aris-rebuttal`、`nature-response`、`journal-match`、`paper-conference-migration`、`nature-paper2ppt`、`progress-report` | 三层引用核验、数值对齐审计、Rebuttal 撰写与审计、选刊、官方模板迁移、组会 PPT 与进展汇报 |

---

## 常用工作模式简述

- **接稿吃透模式**：首次给出论文或代码包时，先全量建档落盘至 `paper_context/<稿件名>/`（结构树、数值表、术语表、代码地图与禁改组件清单），后续所有模式跨轮复用不重复解析。
- **创新点调研模式**：默认先用 #1 `idea-spark` + 守门三件套交付首轮最强方案，随后给出其余前十名关联技能与 `innovation-prompt-architect` 10 套全流程菜单供勾选；涉及代码只跑后台快速自检，不替你跑耗时全量训练。
- **审稿模式**：默认跑方式一权威单发精审（MD + 带封面 PDF），完成后主动询问是否追跑方式二红队致命挑刺或其他专项维度。
- **故事线升级模式**：调用 `kkstoryline` / `kkstoryline-v2` 前强制先报步骤数与预计耗时并征得用户同意，同意后全自动推进至多格式终稿。
- **终检与润色模式**：润色强制逐句输出五段句卡对照（改前/改后纯英文 + 改前翻译/改后翻译/为什么改中文）并转精美 PDF；发表前终检覆盖十步全面体检与 P0/P1/P2 清单。

## 说明

- 各技能保留原作者的 LICENSE 与出处，详见对应子目录。
- 所有审稿输出均为非官方模拟自检，不代表任何会议或期刊官方意见。
