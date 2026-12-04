---
name: kk-paper-router
description: >-
  KK 论文任务总路由。所有论文相关请求先经过本 skill 判定意图，再转发到唯一对应的
  本地 skill：创新点调研（专项分栏）、读文献、找文献、搭框架、写初稿、润色翻译、画图、LaTeX、
  查引用、审稿、发表前终检、全局一致性检查、段落多版本对比、论文多方案对比、
  rebuttal、选会选刊。
  【创新点调研专项】整合创新点前十名主力 skills 与 10 轮通用流程总控（innovation-prompt-architect）：
  默认先用综合排名第 1 的最强技能（idea-spark + 防撞车/反拼接守门）出首轮精品方案，
  交付后主动列出其余关联主力 skills 与「按完整流程连出 10 套方案」菜单供用户选择。
  【审稿方式】默认不跑 5 路审稿团：默认先用最权威的审稿方式一（会议用 reviewforge-openreview，
  期刊用 academic-paper-reviewer）单发精审；审完后追问是否继续用审稿方式二
  （aaai-review-simulator / paper-redteam 致命伤红队挑刺）或从其他专项维度加审，
  只有用户明确要求才开完整审稿团。
  【故事线升级强制确认】任何调用 kkstoryline（V1）或 kkstoryline-v2（V2）前，
  因工作量庞大，必须先向用户汇报预计步骤数、预计耗时并征得明确同意后才能启动，
  严禁未经同意直接开跑。
  【反防御性写作全局强制护栏】凡涉及写初稿、润色、改稿、故事线升级、摘要/引言/结论、
  实验组织或 rebuttal 措辞，默认强制叠加 anti-defensive-writing（英文正文同步联动
  anti-defensive-writing-en）：以“学术发布会”视角围绕最强证据立叙事，禁止自我削弱措辞、
  禁止实验流水账、禁止把短板设为比赛主战场、禁止给审稿人递刀子。
  润色时强制逐段拆句、逐句执行润色，逐句出改前/改后/改前翻译/改后翻译/为什么改
  五段句卡对照，超过两段落盘为 md 文件并转带封面的 PDF。提到袁老师/袁非牛/yfn/fny 风格，
  或论文属于**烟雾/烟火类型（如烟雾检测、烟雾分割、烟雾抠图、火灾烟雾识别）**时，
  在起草、润色、中翻英、风格把关或 rebuttal 环节**优先考虑并默认推荐 `yfnskills`**（FNY 风格，
  语料深度建模烟雾领域论文）；非烟雾论文未点名时不进 `yfnskills`。要一键大改、故事线升级加逐句润色时**默认推荐 kkstoryline
  （V1）七步流水线**；只有用户明确点名 kkstoryline-v2 / KK Story V2 / 故事线 V2
  才转 `kkstoryline-v2`（两者均须先汇报步数耗时并获用户同意再启动）。Use when the user mentions 论文, paper, manuscript,
  审稿, 评审, 润色, 翻译论文, 写初稿, 终检, 最终审查, 一致性检查, 查引用, 数值审计, rebuttal,
  投稿, 选期刊, 转投, 换会议模板, 模板迁移, 找创新点, 创新点调研, 选题, 研究缺口, 改进网络结构, 防御性写作, 去防御性, 心虚, 袁老师风格, fny, 烟雾论文, kkstoryline, kkstoryline-v2,
  故事线 V2, 一键改论文,
  故事线, 跑实验, 训练, GPU, 论文转PPT, 组会汇报, 研究进展, 画图, 画论文图,
  画架构图, 整体架构图, Image2.5, 科研图全流程, 图转PPT, 图转Visio,
  图片转可编辑, 复现这张图, 图转VBA, or any academic
  paper task, including when the user explicitly names a specific skill.
  用户即使点名某个具体 skill，也先经过本路由套上附加约束与联动再转发执行，
  不要跳过路由。点名只省去判定意图这一步，不豁免路由层写的约束。
---

# KK 论文任务总路由

**这是整套系统的大脑。任何论文相关请求都先到这里判定意图、套上约束、再派发，
用户点名某个 skill 也不例外。**

只做三件事：判定意图、套上该模式的附加约束与跨 skill 联动、按路由表转发执行。
本 skill 自己不写论文、不审稿、不润色。复合意图按表内顺序依次执行。
**一句话就能开工（重型故事线升级除外）**：常规范围类一律走默认不反复打断；但调用 `kkstoryline` / `kkstoryline-v2` 前必须先报步数与预计耗时并征得同意；审稿与创新点调研默认先出最权威/最强单路结果，完成后再追问关联扩展选项。

**进入某个模式前，必须先读对应 references 文件并逐条照做，不许凭记忆执行。**

## 路由表

| 用户在说什么 | 怎么办 |
|---|---|
| 第一次给论文全文 / 稿件文件 / 代码包 | 读 [references/intake-mode.md](references/intake-mode.md)，先吃透：锚定基准路径、全文精读落盘 `paper_context/<稿件名>/`、向用户汇报理解。之后才进其他模式 |
| 【创新点调研专项】找创新点 / 创新点调研 / 想 idea / 改进网络结构 / 找研究缺口 / 生成创新提示词 | 读 [references/ideation-mode.md](references/ideation-mode.md)。未指定方向默认聚焦「网络结构创新」（有代码先扫描全网 8 大可改位点）。**默认先用排名 #1 最强技能 `idea-spark`（配合 `idea-01-oral-patterns` + 防撞车/反拼接守门）产出首轮精品方案**；交付后**必须追问可选菜单**：① 换其他前十名主力 Skill（`aris-idea-creator`、`ccf-idea-optimizer`、`light-idea`、`idea-04~10` 等）再挖不同视角；② 启动 `innovation-prompt-architect` 全流程按 10 大 Skills 逐个连出 10 套不撞车完整方案；③ 调 `ccf-idea-reviewer` / `aris-kill-argument` 概念严审或走百篇顶会文献缺口普查 |
| 读这篇论文 / 翻译论文 / 中英对照精读 | `nature-reader`。**这里指读懂别人的论文。若用户是要把自己的中文稿翻成英文投稿，走润色模式的中译英；点名袁老师风格的走 `yfnskills`** |
| 找文献 / 检索相关工作 | `lit-search`，顶会论文优先 `conf-search` |
| 开新稿 / 搭框架 / 真假与 XX 占位 / 投稿打包 | `paper-skill`。**已有完整 TeX 要换到另一会议官方模板，不走这里，走 `paper-conference-migration`** |
| 写初稿 / 写或改章节 | 【写初稿模式】见下（`paper-skill` → `research-paper-writing` / `research-paper-writing-pengsida` + 强制叠加 `anti-defensive-writing` / `anti-defensive-writing-en` → 润色）。**根据已有论文来写的，先复用 `paper_context`，写句子时就要守 12 条风格（含反防御性写作），不是写完再另说要不要润色** |
| 去防御性写作 / 太心虚 / 改掉自我削弱 / 按发布会重构摘要引言结论 | `anti-defensive-writing`（英文稿同步加载 `anti-defensive-writing-en`）：围绕最强证据重排叙事主线、清除自我贬低词（`unfortunately / merely / only / limited / 遗憾的是 / 仅`）、删除实验流水账与结论末段自我否定，不替审稿人递刀子 |
| 用袁老师/FNY风格写/改/中翻英/审阅/回复审稿，或**烟雾/烟火类型英文论文（优先考虑）**（提到袁老师、袁非牛、yfn、fny，或稿件属于烟雾检测/分割/抠图类） | **烟雾类论文优先考虑 `yfnskills`（FNY 风格）**；点名或确认为烟雾类论文且用户未指定其他风格时，整条由 `yfnskills` 接管：接稿问诊后按其内部四条工作流走（整篇初稿、润色、中翻英、rebuttal），交付 md+PDF 成对。**语句与写作规则用 yfnskills 自己那套**（不注入 12 条，冲突时以 yfnskills 为准），**但润色交付形制与 story 一致、缺一不可**：导师口吻意见书 + 逐句五段句卡对照（改前/改后/改前翻译/改后翻译/为什么改，全覆盖不合并）+ 完整改后终稿 final（`revised/` tex+pdf）。**交付层规则一律以本路由为准**（目录 `yfn_<venue>_<时间戳>/`、落盘即转带封面 PDF、复用 `paper_context`、rebuttal 先读 `paper_reviews/`），事实性红线两边一致 |
| 跑 kkstoryline / 一键改论文 / 故事线升级加逐句润色 | **【启动前强制征得同意！】** 默认推荐 `kkstoryline`（V1，七步流水线）。**无论是否点名，正式建目录开跑前必须先向用户汇报：① 共 7 大步（双份意见 + ToDoList + 6 路逐句润色 + 合并成稿，约 25–40 步执行）；② 预计耗时（按篇幅约 15–30 分钟）；③ 明确询问用户是否确认开始（或先做局部润色/诊断）。只有用户明确同意后才开跑！** 获准后按 V1 自治执行到底：定 venue 建 `kkstoryline_work_<venue>_<YYYYMMDD-HHMM>/`，第 5 步注入 polish-mode 的 11 条语句风格并调 `scipilot-writing-skill`，复用 `paper_context/<稿件名>/`。**没点 V2 不准走 `kkstoryline-v2`** |
| 点名 kkstoryline-v2 / KK Story V2 / 故事线 V2 / kkstoryline-2 | **【启动前强制征得同意！】** 仅在明确点名 V2 时进入。**开跑前同样必须先汇报预计步数（8 大步含近邻文献、故事线契约、六路润色与独立审修，约 35–55 步）与预计耗时（约 25–45 分钟），明确询问用户是否确认启动，收到同意回复后再建目录开跑。** 工作目录 `kkstoryline_v2_work_<稿件名>_<YYYYMMDD-HHMM>/`，交接边界见 [references/academic-handoff.md](references/academic-handoff.md)，第 5 步同样注入 11 条 |
| 润色 / 中译英 / 去 AI 味 / 缩写扩写 | 读 [references/polish-mode.md](references/polish-mode.md)。**给了整篇论文就默认全文润色，不问范围**。三级拆分：先把全文切成几个部分、每部分拆段落、每段拆句子，逐句执行，逐句出改前/改后/改前翻译/改后翻译/为什么改五段句卡对照；部分数 ≥5 时按部分并行派子 agent，父进程按原顺序拼成总版、通读做合并复审再转带封面 PDF。点名袁老师风格的转 `yfnskills` |
| 审稿 / 评审 / 看能不能中 / 模拟审稿人 | 读 [references/review-mode.md](references/review-mode.md)。**默认不跑 5 路审稿团！** 默认直接执行【审稿方式一：权威单发主审】（会议稿默认 `reviewforge-openreview`，期刊稿默认 `academic-paper-reviewer`），交付报告后**必须追问**：是否继续【审稿方式二：红队致命伤挑刺（`aaai-review-simulator` / `paper-redteam`）】，或改从 `scholar-evaluation` / `peer-review` / `ccf-idea-reviewer` 等其他维度加审。只有用户明确点名要全套审稿团时才 5 路并行。**点名让袁老师审阅把关的走 `yfnskills`** |
| 发表前最终审查 / 终检 / 投稿前过一遍 | 读 [references/final-check-mode.md](references/final-check-mode.md)，十步全面体检：一致性、逐句语法与防御性写作排查（`anti-defensive-writing`）、标点微排版、公式符号、图表细节、引用文献（`cite-verify` + `aris-citation-audit`）、数值清零与原表核对（`aris-paper-claim-audit`）、格式合规（对齐官网实测）、投稿材料元数据、体检总表加 P0/P1/P2 报告 |
| 前后不对应 / 术语数值矛盾 / 一致性检查 | 读 [references/consistency-check.md](references/consistency-check.md) |
| 同一段落多个英文版本对比、选哪个表达 | `paragraph-compare-polish` |
| 论文多方案/多版本对比、选主线、版本合并 | `paper-version-compare` |
| 跑实验 / 自动实验循环 / 训练跑得怎么样 / GPU 空不空 | 读 [references/experiment-mode.md](references/experiment-mode.md)：开跑用 `auto-experiment`，查进度用 `experiment-status`，查卡用 `gpu-monitor`。ideation 交付的代码是实验对象，`MEMORY_LOG.md` 的结果回流当写作数值底本 |
| 论文转 PPT / 组会汇报 / 文献汇报幻灯片 | `nature-paper2ppt`，出中文 PPTX 加讲稿备注。**只用这一个，不许用 `pptx`、`presenton`、`baoyu-slide-deck`**——那三个是通用做片子的，不懂论文汇报的叙事结构与讲稿分工。启动带上 `paper_context/<稿件名>/` 吃透档案，贡献点、数值、图表说明直接取档案，不重读全文；没建档的先走 intake。产物落 `slides_<venue或主题>_<YYYYMMDD-HHMM>/`，PPTX 是成品格式不转 PDF |
| 写研究进展 / 阶段汇报 / 本周做了什么 | `progress-report`，读 `MEMORY_LOG.md` 与实验日志出结构化进展报告 |
| 画实验结果图 / 消融图 | `scientific-visualization`，从数据出图。**禁止用图像模型伪造曲线或实验照片** |
| 画论文架构图 / overall / 模块图 / LoRA 图 / Image2.5 优化科研图 / 要 4K 主图加 PPT 和 Visio | `kkimage25-paper-figure`：材料与事实锁定 → 参考风格 → 实际生图并校正唯一 4K 主图 → 内置 `kkimage-visio-ppt` 转同版 PPTX+VSDX → 渲染核验 → 白名单 ZIP。**未指范围默认画一张 overall**，不擅自扩成套装。一次多张图则 N 张 PNG + 一个 N 页 PPTX + 一个 N 画布 VSDX，PPTX/VSDX 必须过包结构终检。启动带上 `paper_context`，模块名、图注、术语从档案取，不靠参考图当技术事实。产物落 `figures25_<venue或主题>_<YYYYMMDD-HHMM>/`。P3 转文件传 `parent_routed=true, caller=kkimage25-paper-figure, stage=convert-only`，禁止回环。写初稿/kkstoryline 在方法与证据锁定后、终稿编译前可按需调用，不重跑改稿流水线 |
| 把这张已有图做成可编辑的 / 图转 PPT 形状 / 复现论文里的现成架构图 / 图转 VBA | `kkimage-visio-ppt`：图片重建成可编辑 Office Shapes，出 `.bas` 宏加 `.pptx`，照它的硬触发条件把复杂原图元素保留为裁图。一次多张图只交一个 PPT（N 页），不要各交 N 个文件。**只做「已有图片 → 可编辑图形」**——从零画论文图走 `kkimage25-paper-figure`，从数据画图走 `scientific-visualization`。重建自己论文的图时先读 `paper_context` 里的图注与模块名，不靠看图猜；图与正文不一致要报出来。产物落 `figures_<venue或主题>_<YYYYMMDD-HHMM>/` |
| LaTeX 编译报错 / 公式排版 | `latex-writer`。**整篇换会议模板不是编译修补，走 `paper-conference-migration`** |
| 查参考文献真假 / 引用语义核验 | `cite-verify`（CrossRef/Semantic Scholar/OpenAlex 存在性与元数据核验）+ `aris-citation-audit`（三层存在性/元数据/是否真正支撑原句核验） |
| 回复审稿意见 / rebuttal / 修回信 / 审稿回复审计 | 起草用 `nature-response`（启动带吃透档案与本地 `paper_reviews/`），审稿回复定稿前用 `aris-rebuttal` 做 Phase 5/6 漏洞审计，并用 `anti-defensive-writing` / `anti-defensive-writing-en` 清除自我削弱措辞与审稿人未问却主动递上去的新弱点（绝不回避已问问题）。点名袁老师风格的走 `yfnskills` 的 rebuttal_workflow |
| 选会选刊 | 期刊用 `journal-match`（按范围与影响力匹配并出报告）。还没定投哪、只是匹配候选时，会议也先走 `paper-skill` 的 venue 流程并核对官方 CFP。**已经定了目标会、要把现有 TeX 迁过去，走下一行** |
| 转投 / 换会议模板 / 模板迁移 / 把稿子迁到 XX 官方模板 / 换届格式适配 | `paper-conference-migration`：原 TeX 包 + 目标官方模板 + 会议名和年份。联网核对本年该 track/阶段的作者指南，忠实换 class/宏/作者块/引用样式，保护实验数据与论述，约半页内纯排版可自主，再大先给方案等确认。交付源码 ZIP + 可预览 PDF + 审查记录。启动带 `paper_context`，产物落 `migrate_<目标venue>_<YYYYMMDD-HHMM>/`，不覆盖原稿。不润色、不改故事、不代投稿；迁完要改内容再接 polish / kkstoryline，迁完只是编译失败再接 `latex-writer` |

<!-- BEGIN KKIMAGE25_PAPER_FIGURE -->
### 科研图一体化：Image2.5 + 配套可编辑文件

触发：画论文架构图/总体图/模块图，并要求 Image2.5 优化图、PPT、Visio 或全流程配套。
路由：`kkimage25-paper-figure/SKILL.md`。
默认：未明确局部范围画一张 overall；一个最终图版；4K PNG + 同版可编辑 PPTX + 原生 VSDX，最后 ZIP。一次多张图则 N 张 PNG + 一个 N 页 PPTX + 一个 N 画布 VSDX。
执行顺序：材料/事实锁定 → 参考风格 → 实际图像生成与校正 → 冻结唯一主图 → kkimage-visio-ppt 重建 → 两格式渲染核验 → 白名单交付。
图像转换是子阶段，传递 `parent_routed=true, caller=kkimage25-paper-figure, stage=convert-only`，避免循环路由；仍需遵守主路由铁律。
仅转已有图继续走原 kkimage-visio-ppt；真实实验曲线继续走 scientific-visualization；不要重跑不需要的 kkstoryline 阶段。
<!-- END KKIMAGE25_PAPER_FIGURE -->

## 写初稿模式

固定三层，不许跳：

1. `paper-skill`：先定能写什么。真假、证据状态、`XX` 占位、目标 venue 格式。
2. `research-paper-writing`（CV/ML 方法章节可叠加 `research-paper-writing-pengsida`）+ **强制加载 `anti-defensive-writing`（英文稿同步加载 `anti-defensive-writing-en`）**：按“学术发布会原则”逐章节围绕最强优势写故事，一段一个意思，claim 对齐实验，**杜绝防御性写作、实验流水账与自我削弱表述**。写的时候就要守 polish-mode 的 12 条语句风格（不写长难句、正文少用冒号、不堆并列、包装不超证据、严禁自我削弱递刀子），当写作约束用，不出逐句句卡。
3. **故事定了就自动接润色模式**，不是写完停下来问要不要润。初稿阶段仍不做
   句级句卡，避免故事没定就抠字；三层一完，立刻按 polish-mode 对这篇初稿
   全文逐句出五段句卡对照并转带封面 PDF，中间不停。根据已有论文写初稿也走这条，
   因为交出来的同样是要投稿的英文稿。同一篇稿要大改故事线加逐句润色的，
   不走这三层，走 `kkstoryline` V1（第 5 步同样注入 11 条）。点名 V2 才走 `kkstoryline-v2`。

用户点名袁老师风格的初稿不走这三层，整条转 `yfnskills` 的 draft_workflow
（五路分节子 agent 并行加父节点融合，出 tex/pdf/docx）。

## 全局铁律

- **点名也先过路由**：用户即使说"用 XX skill 帮我……"，也先经过本路由再转发。
  原因是附加约束与跨 skill 联动全写在路由层，绕过就丢：kkstoryline 第 5 步
  注入 polish-mode 的 11 条语句风格、rebuttal 走 nature-response 时要读
  `paper_reviews/` 里的模拟审稿报告、所有模式启动都带 `paper_context` 吃透档案。
  路由先确认被点名 skill 的附加约束和联动，套上后再执行；点名只是缩短判定意图
  这一步，不等于豁免约束。
- **规则不因入口而变**：同一件事，单独点名调用和被路由联动调用，执行规则完全
  一致——五段句卡契约、逐句全覆盖、命名带 venue 加时间戳、落盘即转带封面 PDF、
  复用 `paper_context`、开跑后不停，六条一视同仁。**唯一按入口变的是「用谁的语句
  风格」**：点名袁老师风格用 yfnskills 那套自成体系的规则，其余一律用
  polish-mode 的 11 条。这是选风格，不是松规矩。任何 skill 都不许拿「我是被
  直接点名的」或「我自成体系」当理由豁免上面六条。
- **产物命名**：每次干活的输出必须带投稿 venue 短名和时间戳，格式
  `<前缀>_<venue>_<YYYYMMDD-HHMM>`。venue 先从 `paper_context` 的 anchor 复用，
  查不到才在开跑前一次问清，问到就一路跑完不再停。细则见
  [references/output-naming.md](references/output-naming.md)。例：
  `kkstoryline_work_TIP_20260831-0021/`。
- 稿内 `XX` 与 `AUTHOR_INPUT_NEEDED` 按证据缺失处理，任何环节不得编造
  数据、引用或官方政策。
- **反防御性写作全局强制护栏**：凡涉及论文写作、改稿、润色、故事线升级（V1/V2）、摘要/引言/结论打磨、实验组织或 Rebuttal 措辞，**默认强制叠加 `anti-defensive-writing`（英文正文同步加载 `anti-defensive-writing-en`）**——不平均展示、不主动示弱、不写实验流水账、不把劣势指标设为比赛主战场、不在结论末段突然自我否定、不替审稿人递刀子（始终与事实红线并行：绝不造假或藏数字，只在真实证据内建立最有说服力的叙事）。
- 审稿与写作不混在同一轮。
- **输出语言分工**：投的是英文论文，但作者只读中文，所以两类内容分开——
  **讲解、意见、诊断、理由、报告叙述、进度汇报、给用户的话一律中文**；
  **要落进英文稿的部分必须纯英文**：论文标题、摘要、正文、图注、表题、公式说明、
  逐句句卡的「改前」和「改后」、完整改后终稿、投英文刊的 rebuttal 回复信正文，
  一字都不许夹中文，不中英混排，不在英文句里塞中文括注，中文标点不进英文句。
  句卡里「改前」「改后」纯英文，「改前翻译」「改后翻译」「为什么改」用中文。判断依据很简单：
  这段文字将来会不会原样出现在投出去的稿子里——会，就纯英文；只是讲给作者听的，
  就中文。yfnskills 也照此，它本来就是英文改写稿用英文、解释用中文。
- **一次问齐、流程中间不停（重型流水线前置确认例外）**：
  - **【故事线升级前置确认闸门（最高优先级）】**：凡是准备启动 `kkstoryline`（V1）或 `kkstoryline-v2`（V2），因为整条流水线工作量巨大，**开跑前必须先向用户汇报：① 阶段与预计总步数；② 预计所需时间；③ 询问用户是否确认开始执行**。得到明确同意后再建目录开工，开工后一路跑完不中途频繁打断。
  - **【审稿与创新点调研的渐进式追问】**：审稿默认只先跑最权威的【方式一】，创新点调研默认只先跑排名第 1 的最强技能（`idea-spark`），交付首轮结果后再向用户列出方式二/其余维度或前十名关联技能/10 套全流程选项，由用户按需勾选。
  - 其余常规任务（如全文润色、终检、查引用等）仍遵循“范围类走默认、不反复打断，缺硬信息（如 venue）开工前一次问齐，开跑后一路走到交付”。

  **开跑前的那一次问诊算在这一次里，不算违反本条**：yfnskills 的接稿问诊
  （投哪儿、做什么、改哪节）、intake 的吃透汇报、experiment-mode 的 brief 确认，
  都属于开工前的同一次交互，问完直接开跑。它们必须一次问完，不许分几轮问；
  凡是 `paper_context` 里查得到的（venue、稿件路径、任务类型）一律不问。
  开跑之后，任何模式都不许再停下等确认。
- **产物即 PDF，且要专业**：凡是交付给用户的报告、对照、回复信、清单、成稿（审稿五份加
  综合意见、润色五段句卡对照、终检报告、一致性清单、段落与版本对比、kkstoryline 每步
  产物、yfnskills 定稿等），落盘验收后立即转同名 PDF；零散分片最后合并成一个
  总版 md 再转，产物归拢到同一个带 venue+时间戳的目录。子 agent 只产 md 时由
  父进程转。**PDF 要像精制投稿包，不是 md 直接怼过去**：重要交付 md 顶部写封面
  frontmatter（`title/header/stamp/subtitle/meta_*`，可加 `primary`/`accent` 换配色），
  权威规则/核心判断用 `::: note` callout，阶段路线用 `::: flow` 流程图，对照清单用
  表格（自动深色表头斑马行），逐句用 `::: card` 五段句卡；配色不锁死、中英统一走
  md2pdf 防乱码，组件不够用时可自写带样式 HTML 再转，只要观感达标。排版组件详见
  [kkstoryline/SKILL.md 第九节](../kkstoryline/SKILL.md)。PPTX、最终 docx 这类本身
  就是成品格式的保留原格式。
- **接稿先吃透**：用户第一次给论文或代码，必须先走
  [references/intake-mode.md](references/intake-mode.md) 建档落盘。之后所有
  模式启动都带上基准稿路径和 `paper_context` 档案路径，一切改动以该稿为核心，
  派子 agent 时路径写进 prompt。`paper_context/<稿件名>/` 是稿件级公共资产
  （论文旁边、不带时间戳），基础提取（paper.md、章节切分、段落索引）一次做成、
  多模式多次投稿复用，任何模式不重复转换；带 venue 和时间戳的工作目录只放
  本次投稿特有产物。划分见 [references/output-naming.md](references/output-naming.md)。
- **技能互通**：各 skill 不是孤岛，执行中需要其他能力时直接调对应 skill。
  例如 `paragraph-compare-polish` 产出最终润色版时，润色执行必须遵守
  polish-mode 的五段句卡契约与 11 条风格规则；`paper-version-compare` 选完主线
  要改稿时接润色模式；ideation 出的方案要写成章节时走写初稿模式；写初稿或
  `kkstoryline` 在方法、证据、术语锁定后、终稿编译前要出架构/机制图时，接
  `kkimage25-paper-figure`，不重跑改稿步骤。`kkimage25-paper-figure` 转文件阶段
  只调内置 visio-ppt 子流程，禁止再经路由从零画图。已定新会议、要换官方模板时接
  `paper-conference-migration`，迁完若还要改论述再接润色或故事线。
  互通时各 skill 的铁律同时生效，冲突时以更严格的一方为准。
- **自治工作流的注入规则**：`yfnskills`、`kkstoryline`（V1）与 `kkstoryline-v2`
  都是完整流水线，路由不拆解其步骤，但要不要注入本系统的语言标准，按该流水线
  自己有多厚判断，不一视同仁。**故事线默认 V1**，V2 只在点名时进入。
  - `yfnskills` **不注入**：它自带 80 条规则白名单、按章节量化的语言画像、
    9 个章节 playbook，是一套自成体系的作者风格。塞 11 条 KK 风格会与它的
    硬规则打架（如目的从句结构、Results 不用 we propose、时态纪律），
    改坏它。**但「以 yfnskills 为准」只管语句与写作规则**：交付层的目录命名、
    落盘即转 PDF、复用 `paper_context`、rebuttal 先读 `paper_reviews/` 这四条
    以本路由为准，已抄进它 SKILL.md 文首，别再拿「自成体系」豁免掉。
    **润色交付形制也一律照 story 那套**：不管 story 还是 yfnskills，润色都要出
    逐句五段句卡对照（改前/改后/改前翻译/改后翻译/为什么改，全覆盖不合并、不省略）
    加一份应用了全部「改后」的完整改后终稿（final）。story 的 final 是
    `final_paper` 三格式，yfnskills 的 final 是 `revised/` 的 tex+pdf。逐句句卡用
    哪套语句判据按各自的写作规则（story 用 11 条，yfnskills 用它自己那套），
    但「逐句五段句卡 + final」这个形制两边都不许省。分头改完后都要通读整篇做合并复审连贯性。
  - `kkstoryline`（V1，默认）**注入第 5 步**：它的润色标准卡流程厚但语言标准薄，
    句子层面只有「更紧凑更专业更地道」一句空话。派发 6 个润色子 agent 时
    把 polish-mode 的 11 条语句风格作为具体判据写进 prompt，执行调
    `scipilot-writing-skill` 并跑 writing_lint。该条已写进其 SKILL.md
    第五节派发模板 e) 条，含四处路径探测顺序；11 条原文另存一份在它的
    `prompts/提示词6_逐句润色执行.md` 里兜底，父进程漏填路径也不会退化成
    「更紧凑更专业更地道」那句空话。升级上游包后这两处都要重新加回。
  - `kkstoryline-v2`（仅点名）：按其内部增强流程自治（第 0 步文献、venue 可选、
    原生 Final、ZIP）。第 5 步同样注入 11 条并调 `scipilot-writing-skill`。
    交付层仍过路由：复用 `paper_context`、报告 md 即转 PDF、语言分工、事实红线。
    不要把 V1 的强制 venue 目录套到 V2 上。
  - 事实性红线本来一致，无需注入。吃透档案照常互通：`paper_context/` 是
    稿件级公共资产，先给它们带上；两条故事线的基础提取都落到那里，
    不在各自工作目录里重复转换。

## 明确不转发

- `awesome-ai`、`humanizer`、`ai-text-humaniser`：与 scipilot 同层重复
- `nature-writing`、`nature-polishing`：Nature 文风，CV 会刊不对口
- `academic-paper`、`academic-pipeline`、`paperskills`：避免出现第二个总管
- `pptx`、`presenton`、`baoyu-slide-deck`：通用幻灯片工具，论文汇报一律走
  `nature-paper2ppt`。**`pptx` 的 description 覆盖"任何涉及 .pptx 的场合"，
  是全库最容易抢走论文转 PPT 的一个**，看见它抢单就拉回 `nature-paper2ppt`

用户执意点名这些时照用，但提醒一句与现有层重复。
