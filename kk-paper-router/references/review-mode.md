# 审稿模式（默认权威单发精审 → 完后追问方式二或专项维度）

> **核心变更原则**：默认**不启动 5 路审稿团并行轰炸**（繁琐、耗时长、报告过多）。一说审稿，先用**最权威的单一主审方法（审稿方式一）**快准狠给出一份高质量精审报告；审完后**主动追问**是否继续用**审稿方式二**或从其他专项维度加审。只有用户明确点名“跑五路审稿团 / 全套审稿团会诊”时，才并行派发全部 5 路。

---

## 一、开审前准备
1. 确认基准稿件路径与目标 venue（优先从 `paper_context/<稿件名>/` 复用；尚未建吃透档案的先快速走接稿吃透）。
2. 报告落盘目录：`paper_reviews/<venue>_<YYYYMMDD-HHMM>/`，交付的 `.md` 报告同步转出带封面的同名 PDF。
3. 稿内 `XX` 与 `AUTHOR_INPUT_NEEDED` 按证据缺失处理，严禁编造数据、引用或官方政策。

---

## 二、默认立即执行：【审稿方式一 · 顶会/顶刊权威主审】

根据目标投稿类型自动择一（未指定 venue 时，默认按 AI/CV 顶会标准执行）：

- **会议稿（默认推荐）→ `reviewforge-openreview`**：
  - 严格对齐 OpenReview 官方审稿框架（`Summary / Soundness / Presentation / Contribution / Strengths / Weaknesses / Questions / Rating / Confidence + Meta-Review + Decision Tendency + P0/P1/P2 优先级修改清单`），兼顾严谨度与可执行修改建议，是综合最权威、信息密度最高的单路审稿方式。
  - 报告落盘：`01-reviewforge.md`（+ 同名 PDF）。
- **明确期刊稿（如 IEEE TIP / TPAMI / TMI / PR / MedIA 等）→ `academic-paper-reviewer`**：
  - 按国际顶级期刊标准（主编 + 同行审稿人视角）聚焦方法深度、实验完备度、长篇叙事与审稿意见逐条拆解。
  - 报告落盘：`01-journal-review.md`（+ 同名 PDF）。

---

## 三、审完方式一后，强制追问【下一步可选维度】

交付【审稿方式一】报告与核心结论后，**必须用简洁清单追问用户是否继续**，严禁自作主张继续刷出其余四路：

1. **继续【审稿方式二 · 红队魔鬼审稿与致命伤挑刺】**（最推荐二轮交叉验证）：
   - 调用 **`aaai-review-simulator`**（严格证据绑定，把问题冷酷分级为 `Fatal / Major / Minor`）或 **`paper-redteam`**（R1/R2/AC 三角色拒稿边缘压力测试，可叠加 `aris-kill-argument` 200 字一剑封喉拒稿备忘录），专挖最容易导致直接 Reject 的硬伤。
2. **从其他专项维度补充审稿**（按需点选）：
   - **量化逐维评分**：`scholar-evaluation`（ScholarEval 体系定量评分，看各项短板分布）
   - **8 维均衡度 + 缺失引用排查**：`peer-review`（8 维评分雷达图 + 自动查漏引相关工作）
   - **纯概念/早期立项严审**（只看创新思路够不够顶会，不因实验未补齐扣分）：`ccf-idea-reviewer`
   - **数值与引用真实性专项审计**：`aris-paper-claim-audit` + `aris-citation-audit`
   - **袁非牛老师风格把关审阅**：`yfnskills`
3. **升级为完整五路审稿团并行会诊**（仅在用户明确要求时开启）：
   - 并行补跑剩余审稿子 agent（`reviewforge-openreview`、`aaai-review-simulator`、`academic-paper-reviewer`、`scholar-evaluation`、`peer-review`），全部落盘后由父进程综合输出 `00-final-verdict.md/.pdf`（共识问题、分歧裁决、均分方差、P0/P1/P2 总清单）。
