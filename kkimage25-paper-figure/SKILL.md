---
name: kkimage25-paper-figure
description: 从论文、代码或技术提示独立完成科研图全流程：参考内置/用户图片风格，先用用户指定的 Image2.5 图像工具生成并校正 4K 主图，再调用内置 kkimage-visio-ppt 重建配套的可编辑 PPTX 与原生 Visio VSDX，最后只交付一套 PNG+PPTX+VSDX ZIP。未指定范围默认 overall；支持 LoRA、解码头、局部模块、多图套装及 kk-paper-router 集成。用于“画论文图并给 PPT/Visio”“2.5 优化科研图”“整体架构图”“科研图全流程”。
---

# KK Image2.5 Paper Figure

> **属于 kk-paper-skills 系统**：被直接点名进入时，**先完整读一遍
> `kk-paper-router/SKILL.md` 的全局铁律再开跑**，这是闸门不是提醒。四条附加约束：
>
> 1. **画自己论文的图先查档案**：`paper_context/<稿件名>/` 里有方法模块、图注、
>    术语、数据流向时以档案和基准稿为准，不靠参考图或生成图猜技术。图中模块名
>    与正文不一致要报出来，禁止在图上擅自改名或补不存在的机制。
> 2. **产物落 `figures25_<venue或主题>_<YYYYMMDD-HHMM>/`**：工作根目录用这一套
>    命名，里面再跑 `init_job.py`。单张图外发 `*_Final_4K.png`、`*_Final.pptx`、
>    `*_Final.vsdx` 和 ZIP。多张图外发 N 张 PNG + **一个** N 页 PPTX + **一个**
>    N 画布 VSDX 和 ZIP，不要各交 N 个 Office 文件。PPTX/VSDX 交付前必须过包
>    结构终检。PPTX/VSDX/PNG/ZIP 是成品格式不转 PDF；
>    若另写了中文说明 md，落盘验收后立即转同名 PDF。
> 3. **画图类分工**：本 skill 做「从论文/代码/技术描述生成科研图 + 同版可编辑
>    PPTX/VSDX」。已有图片只转可编辑走 `kkimage-visio-ppt`；从数据画实验曲线与
>    消融图走 `scientific-visualization`；整篇论文做汇报片子走 `nature-paper2ppt`。
> 4. **转文件是子阶段，禁止回环**：P3 只执行内置 `vendor/kkimage-visio-ppt`，
>    传递 `parent_routed=true, caller=kkimage25-paper-figure, stage=convert-only`，
>    不要再经路由派一次「从零画图」或再进本 skill。
>
> 本仓库内部不许跳过路由；只有完全没装 `kk-paper-router` 的独立部署，才按本文件
> 自治执行。此段属本地增补，升级上游包后要加回。

**只维护一个最终图版：生成式视觉质量 + 已核实的技术内容 + 同版可编辑文件。**

本 skill 是主编排器，不只是提示词模板。收到任务后要实际调用图像生成工具、实际转换并检查文件；不能停在“可用于生图的英文 prompt”。独立运行无需旧对话、旧论文档案或外部路由；部署进 kk-paper-skills 后按 `integration/ROUTER_PATCH.md` 接入。

## 0. 默认契约

- 输入：论文/代码/技术描述/参考图片任一或组合。**未指明局部范围时画一张 overall 总图**；指定 LoRA/UPTR 等则只画指定局部，不擅自扩成全图或三图套装。
- 视觉：优先采用用户当前参考图；否则读取 `assets/style_refs/manifest.json` 并查看最相关的 1–2 张图。以 `references/STYLE_GUIDE_CN.md` 的低饱和、清晰主干、少量机制展开为默认。
- 图中文字和数学符号采用论文原语言（默认英文），沟通/审计/操作说明用简体中文。术语不得擅改。
- 主图先经图像生成工具完成并校正，再转换；不能先做工程流程图并把它冒充 Image2.5 结果。
- 目标为 **4K 像素尺寸**。横图默认 3840×2160；画面适合 3:2/4:3 时可等比选 3840×2560 / 3840×2880。不得靠改 DPI 或改文件名声称 4K，不得谎称增强图是原生 4K。
- 单张图外发 `*_Final_4K.png`、`*_Final.pptx`、`*_Final.vsdx` 和 ZIP。一次给了或多画了 N 张图，默认合成一份：N 张 PNG + 一个 N 页 PPTX + 一个 N 画布 VSDX，第 i 页/画布对应第 i 张图。不要各交 N 个单页 PPT/Visio。PPTX 必须经过最终兼容性重写，VSDX 必须带齐 `docProps`（core/app/custom）、`visio/windows.xml` 及对应 Relationships，缺一项不得交付。不再并列输出 concept、paper_ready、technical、raw、备选版本或单独 prompt/report。过程文件留内部。
- 编辑目标：核心文字、公式中可表示的符号、模块、张量示意、图例、箭头和连接关系可编辑；真实照片/复杂纹理局部保留为嵌入图。不能整张 PNG 塞进 PPT/Visio 冒充重建，SVG 不能冒充 VSDX。
- “顶刊顶会”是设计质量目标，不是录用、合规或模型身份的保证。

## 1. 开始执行前：只读必要材料

始终读 `references/WORKFLOW_CN.md`。按输入增读：

| 情况 | 必读 |
|---|---|
| 论文、代码、实验图、技术提示 | `references/SOURCE_GROUNDING_CN.md` |
| 首次选风格/改变视觉 | `references/STYLE_GUIDE_CN.md` 与实际参考图像 |
| 调用图像工具/处理尺寸 | `references/ENGINE_AND_4K_CN.md` |
| 主图准备转文件 | `references/CONVERSION_BRIDGE_CN.md` + `vendor/kkimage-visio-ppt/SKILL.md` |
| 转换后验收 | `references/QUALITY_GATES_CN.md` + `references/OUTPUT_CONTRACT_CN.md` |
| 从现有论文流程进入 | `integration/ROUTER_PATCH.md` |

运行 `python scripts/preflight.py` 检查可用 Python/Office 工具。图像工具的实际可用性由当前会话工具列表核实，不由 Python 猜测。所有相对路径以本 skill 目录为基准。

## 2. 固定执行顺序

### P0 输入与技术锁定（内部，不交付另一张图）

创建工作目录：`python scripts/init_job.py --name Figure01_Overall --root <工作根目录>`。
阅读论文/代码实际内容，将重要事实、来源位置、节点/边、公式、冻结状态、阶段数与禁止臆补内容写入 `internal/architecture_contract.json`。不得把参考图片里的技术当作用户方法。材料冲突影响拓扑时先问一个聚焦问题；资料不足只能做材料支持的高层抽象，不能补不存在的机制。

### P1 风格提炼与画面规划（内部）

查看参考图，把色板、线型、分区、图标语法、留白、字体层级写入 `internal/style_lock.json`。选一个主要视觉参考，不混杂多种冲突风格。总体图先清楚讲输入—核心机制—输出，再按需要展开 1–3 个机制小框，不画成实现清单。

### P2 Image2.5 生成与定向校正（**第一阶段产物**）

根据 `templates/GENERATION_PROMPT_EN.md` 编译英文生成指令，带上技术白名单/有向连接/原样标签/排除项/像素目标和参考图。**实际调用会话可用图像生成工具**；参数严格遵守当次工具 schema，不照抄失效 API。记录实际工具、返回模型（不知则 null）、返回路径、尺寸和生成证据。不能自行宣布后端叫 Image2.5。

逐项检查生成结果：错字、错公式、错箭头、重复/缺失阶段、训练/推理混淆、虚构实验图片。优先局部编辑，只改出错处；需要重生成时保留已通过部分的布局约束。必要时精确覆盖重排文字，但不另做一张全新工程图。完成整体、细节、论文缩印三轮视觉检查。

若原生尺寸不足，用 `scripts/prepare_4k.py` 显式选择增强交付并记录 provenance；不能默默拉伸/放大后标“原生”。用户要求原生而环境不支持时如实说明阻塞。

将唯一通过版本保存为 `delivery/<name>_Final_4K.png`。锁定 SHA256、宽高比、标签清单与模块坐标。**禁止将未校正概念图进入转换。**

### P3 调用图转 PPT / Visio（**第二阶段产物**）

读取并执行内置 `kkimage-visio-ppt` 的图像解析、element manifest、等比坐标、局部素材保留、骨架检查、样式重建及 render-verify 方法，具体适配见 `references/CONVERSION_BRIDGE_CN.md`。它是转换子流程，不重新路由到从零绘图。

从**同一张锁定 PNG**构建 `internal/reconstruction.json`；所有元素 bbox、原样文字、样式、z-order、连接端点都要有记录。禁止 PPT 一套版式、Visio 另一套版式。原转换 skill 的 `.bas`/报告等进入 internal，不作为额外外发成果。

支持 Office 时可用其原生 VBA 路线。无 Office 时可由同一清单调用本包补充的原生文件后端：

```bash
# 单张图
python scripts/rebuild_office.py \
  --manifest <job>/internal/reconstruction.json \
  --output-dir <job>/delivery --name Figure01_Overall

# 多张图：一次写入同一个 PPTX / VSDX
python scripts/rebuild_office.py \
  --manifest <job>/internal/reconstructions/fig1.json \
  --manifest <job>/internal/reconstructions/fig2.json \
  --output-dir <job>/delivery --name FigureSet

# 交付前终检（页数必须等于图数）
python scripts/office_package.py \
  <job>/delivery/FigureSet_Final.pptx \
  <job>/delivery/FigureSet_Final.vsdx \
  --expect-pages 2
```

该脚本实际写 PPTX 与 VSDX 基本图元，写出后会做兼容性重写并硬性检查包结构。它不是图像理解模型，也不包办复杂效果。未支持的效果不得悄悄丢掉：细化清单为可编辑基本形状，或使用可用的原生 Office 实现。照片/真实实验图只按最小 bbox 保留。

### P4 双向核验与返工

运行结构检查，并**实际渲染两个文件**回 PNG 与主图比较。检查所有文字、公式、节点/边和冻结标识；查看局部差异与论文缩印后的可读性。技术错误一票否决，SSIM 高也不能掩盖箭头或公式错误。

PPT/Visio 重建问题只回 P3；主图事实问题必须回 P2 修图并重新锁定、重转两个文件。不得只在 PPT 修正后保留旧 PNG。没跑过 Visio 客户端不能写“已在 Microsoft Visio 验证”；结构校验和第三方渲染应分别标注。

### P5 唯一版本打包

内部 `qa_report.json` 通过并记录三文件哈希后执行：

```bash
python scripts/bundle_delivery.py \
  --job <job> --name Figure01_Overall
```

只从白名单打包交付文件（N 张 PNG + 1 PPTX + 1 VSDX），不把旧版本/参考图库/审核笔记/用户源码/密钥混进去。最终回复用简体中文给 ZIP 和文件链接；需要说明真实保留的位图或模型/4K/应用验证限制时用一两句说明，不假装全部原生或全矢量。

## 3. 不得违背的约束

1. 不从文件名猜技术，不照抄旧架构或把生成图当证据；不编实验数字、GT 或模型预测。
2. 权重流、激活流、梯度/监督流分清；冻结权重不等于激活要 detach。共享调用次数与独立参数分清。
3. 只交一套优化图，不能“美术版不准，技术版很丑，让用户自己选”。美感和准确性必须在同一最终图同时满足。
4. 不把源图整图贴入文件，不把 SVG 改扩展名当 VSDX，不虚报 Office 运行、SSIM、4K、模型版本或子 agent。
5. 无阻塞则连续完成；有能力或材料阻塞则明确现状，不交伪成功 ZIP，不承诺未调用工具的后台工作。
6. 用户更新图或内容时，PNG/PPTX/VSDX 统一换版；保证同一最终视觉、同一技术含义。

## 4. 运行边界

这是可被具备文件/图像工具的助手加载的 skill，不是自带图像模型权重或 API 账号的独立桌面程序。内置模板、参考图、转换依赖、原生文件后端与检查脚本，无需再找原 ZIP。图像生成服务和运行时依赖必须真实可用。
