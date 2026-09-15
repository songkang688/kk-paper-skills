# 审修、前后比较与可验证记录

在第 6 步合稿审修、第 7 步前后比较及续跑验收时读取。保留原七步编号，新增文献阶段为 0，但真实执行依赖是：`1 提取/输入冻结 → 2 meta → 0 文献 → 3 A/B 意见 → 4 故事线 ToDo → 5 逐句 → 6 合稿与审修 → 7 成稿、比较与 ZIP`。先冻结用户的材料和授权边界，再开展文献工作；数字 0 不是最先执行的含义。不要求用户先定 venue；未指定时记录通用质量范围。用户的输入边界、原生格式和实验排除要求优先于被调用技能的旧默认值。

## 两至三轮审修和独立终审

至少完成两轮父节点/子 agent 审查。每轮从 `reviewforge-openreview`、`aaai-review-simulator`、`academic-paper-reviewer`、`scholar-evaluation`、`peer-review` 五种方式中选择最适合本稿的三种不同方式，由三个非作者直接子审稿分别完整执行所选技能的全部适用内部流程，包括其内部审稿团、独立意见和内部汇总。说明选择理由，合计覆盖科学机制与证据、故事线与跨章节一致性；不以单人清单替代内部团队。按可用空位排队：总容量为四时，通常由父节点加一个外层审稿负责人，其余空位滚动执行内部任务，完成一套后再执行下一套，避免三个外层负责人占满空位。三套意见锁定前不互看，最终由总父节点对照原文与实际产物汇总复审、去重裁决，再按问题位置派回章节作者。不可调用某方式时从剩余候选补足三种并说明原因；无法完成三套时报告未完成，不能静默减少。

第二轮回查全部问题并检查回归；仍存在可修复问题时执行第三轮。阶段数量只是工作预算，不能作为通过依据。第 3 步原有 A/B 两份修改意见保持不变，本节是第 6 步审修门，不把 A/B 改成三份。各方式的内部工作不增加本节外层轮数；末尾独立终审仍按下文单独执行。

作者与评审者隔离：记录所有实际改写者的 agent ID；父节点若实质改写，也列入作者。作者只能提交 `FIXED_PENDING_REVIEW`，独立评审者核查关闭条件后才能关闭。跨章节问题指定一个主责任作者并列受影响章节，修复后检查上下游主张、术语、公式、图表和引用。

最后另建无作者结论的隔离上下文，使用当前确实可调用的最强适用模型与推理配置，并记录实际配置。终审先读最终稿、获准原材料、范围和固定量表，自行判断后再看问题账本；不得预先告诉它“已通过”或“改后应更好”。终审者不能是作者或前两三轮评审者。审稿意见不直接修改正文，修复仍回派责任作者。

终审发现新问题时，尚有第三轮额度就修复并复核；额度耗尽仍有阻断项，交付当前稿和未解决项，标 `NOT_READY/PARTIAL`，不能清空账本、降低严重度或重置轮数换取 PASS。新材料或新授权下的后续工作继续保留旧问题历史。任何终审后的实质修改都使对应验收失效，必须针对新哈希复核。

终审发现的问题按真实发现点记录，不能伪装成第二轮早已发现。每次终审有 `review_id`，新问题使用 `opened_round="terminal:T1"`，事件 `round` 使用相同标识。若第二轮后 T1 判 NOT_READY，再进行第三轮修复，保留 T1 在 `terminal_history`；修复事件记 round=3，新建 T2 绑定第三轮新稿并成为 `terminal_review`。第三轮后的终审仍可新增问题并实报 NOT_READY，无需虚构第四轮。

通过门包括：原文和改后内容覆盖齐全；事实、数字、公式、引用可定位且未越过证据；跨章节一致；范围内没有未关闭 major/blocking；原生格式可打开且修改实际进入成稿；PDF/图表的内容和版面已检查；审查与评分均绑定最终文件。高平均分和非空文件不代替这些条件。禁止“无敌”“绝对零问题”“保证录用”。

## 问题与状态

每项 issue 使用稳定 ID，并在实际评审报告内保存：具体位置、原文证据、严重度理由、影响、可观察关闭条件、责任章节、前后差异、证据定位和裁决理由。JSON 保存可核验的流程索引，不重复整份评审正文。

生命周期：`OPEN → ASSIGNED → FIXED_PENDING_REVIEW → VERIFIED_CLOSED`；复核失败为 `REOPENED`。缺外部数据用 `NEEDS_AUTHOR_INPUT`，不是关闭。误报用 `DISMISSED`；重复用 `DUPLICATE` 并指向一个非重复主问题。关闭事件必须由独立评审者记录、附核验证据；不得通过指向仍未解决的问题掩盖 blocker。保留完整事件顺序。

状态分三条，不生成“科学 PASS”：

| 字段 | 可用值 | 含义 |
|---|---|---|
| revision | PASS_IN_SCOPE / PARTIAL / NOT_READY | 只对声明的修改范围给结论 |
| evidence | UNASSESSED / INCOMPLETE / REVIEWED_WITH_LIMITATIONS / REVIEWED | 证据审查状态；REVIEWED 不代表证据充分 |
| delivery | COMPLETE / PARTIAL / STALE | 交付完整性和版本有效性 |

全文范围存在未解决 major/blocking，不能 `PASS_IN_SCOPE`。若用户明确排除实验等维度，该维度问题仍保留并披露；可完成有限范围修改，但不得声称论文整体可投稿。保留 `XX/AUTHOR_INPUT_NEEDED`，新实验方案不是已完成实验，代码存在也不等于已运行证据。

例如 `scope.excluded_dimensions=["experiments"]` 时，实验 major 可保持 `NEEDS_AUTHOR_INPUT`，修改结论仅为该范围下通过；方法、引用或覆盖缺陷不随之豁免。`NEEDS_AUTHOR_INPUT` 不允许直接转 `VERIFIED_CLOSED`，必须有真实材料或可核验的主张收缩，再经分派、修复、独立复核；问题没有解决时保持原状态。

## 文献阅读状态与缺额

每篇按实际已读内容记录四种状态：full（完整阅读全文）、partial（只读正文一部分）、abstract（只读摘要）、inaccessible（只获取题名/DOI等元数据，未读内容）。下载状态另记 `download_status`，不能以下载成功代替阅读全文；在线读完但未下载可为 full，下载了打不开的文件仍可为 inaccessible。`full_text_available` 表示可访问可读全文，不表示已有本地 PDF。

默认精读目标为 10 篇去重论文。manifest 保留 `target_full_count=10`、按四种状态核出的实际数量及 `shortfall_reason`。不足 10 篇时明确“目标 10，实际 full=N，缺额 10−N，原因……”，不能把 abstract/partial/inaccessible 凑进精读数。用户明确改变目标才填写 `target_override_reason`；不能为通过检查自行降低目标。结构校验的 `valid=true` 不代表精读目标已达成，输出的 `literature_summary.target_met` 单独说明。

## paper-version-compare 与评分图

冻结不可变原稿和最终候选稿，实际调用可用的 `paper-version-compare` 并记录依据。调用时传入相同输入边界、通用/指定 venue、固定量表及实验排除范围；旧技能的 venue 前置问询不应阻塞本技能。其领域外任务应说明适用限制，不套用无关分割指标。

两稿使用中性 A/B 标识，随机顺序；独立评分者先逐稿评估，再成对比较，冻结结果后揭示版本。文本可能透露修改方向，因此称减少版本标签偏差，不声称完全盲评。不得提供作者预设排名。

固定维度及原权重：任务清晰度 10%、创新 20%、方法合理性 15%、技术深度 15%、实验完整性 15%、指标 5%、复现 10%、写作 10%。保留八维原始分；另列科学实质轨（创新、方法、深度、实验、指标、复现）与表达轨（任务表述、写作）。每轨分数 `Σ(可评共同维度权重×分数)/Σ可评共同维度权重`，明确覆盖维度。若无可评维度，整轨 N/A。短板效应必须公开依据和限制，两稿使用同一规则；子集分不能标全文综合分。

未提供或明确排除的信息用 `null/N/A`，不能当零，也不能补造；仅比较两稿共同可评维度。缺失的范围内必要证据仍影响就绪结论。每个得分及变化都有原文或证据定位。

冻结原稿与成稿的事实证据账本。证据未变时，创新和实验分不得悄然上升；若只是纠正原先误读，记录 `assessment_correction`、解释旧判断哪里错误，并附独立评审证据，不能称新增科研贡献。科学维度不能用 `writing` 归因涨分。真正新增有效证据须核验后更新账本；账本哈希变了只是必要条件，不能证明科学证据确实变强。允许改后持平或退步。

输出比较报告 MD/PDF、评分 JSON、评分图 PNG/PDF。配对点图或柱图采用同一 0–10 刻度，标出 N/A、分歧和变化归因，避免雷达面积夸大变化。实际打开图/PDF，检查数值、中文字体、图表和分页。报告包含未解决问题和有限范围结论。ZIP 收录用户要求产物，验证归档可读性及成员；不要为了把包含自身哈希的最终 manifest 放入 ZIP 而制造循环哈希，封存 manifest/校验报告可作为 ZIP 同级文件。

## 只读 manifest 校验器

运行：

```sh
python3 /absolute/path/kkstoryline-v2/scripts/validate_run.py /absolute/run/run_manifest.json
```

退出码 0 表示结构记录一致；退出码 1 表示失败，标准输出 JSON 含 `valid/errors/stale_stages/literature_summary/limits`。literature_summary 明列目标 full 数、实际 full 数、四类计数、缺额、缺额原因和 target_met。真实不足但如实披露的记录可以 valid，不能据此宣称完成精读 10 篇。不写状态、不修改论文、不自行修复或把文件改为 PASS。缺字段拒绝通过。它适用于完成两至三轮后的最终/带问题交付检查；不是前期尚无成稿时的检查器。

这是结构证据与记录漂移检查：它能发现哈希不符、清单内遗漏、统计失实、流程矛盾，以及内嵌文献/句卡记录变了却复用旧审查的情况；不能证明句卡 after 真的出现在 Final、提取清单忠实覆盖原稿，不能仅凭 `fresh_context=true` 证明实际隔离，不能验证论文结论或图片内所有数值。父节点必须对照实际工具调用、原稿、评审内容和渲染结果做语义与出处核查，不把 `valid=true` 当作科学或投稿认证。本 schema 面向完成两至三轮后的整次交付，不用于前期或仅改局部段落请求的完成判定。

现有 Schema v1 校验器仅检查每轮至少两名非作者 ID 等基础结构，尚不能自动证明三种方式及其内部流程执行完整。新运行的 `rounds[].reviewer_ids` 应登记三个外层审稿 ID；每轮报告另列三种技能、全部内部角色/实际任务 ID、步骤产物、排队记录和父节点逐项核验结果，并把这些文件登记到第 6 步输出。必须对照实际执行记录人工核验“三套完整流程”，不能以脚本接受两名 ID 当作满足新默认，也不把字段齐全当作真正执行。

### Schema v1 与例子

全部 artifact 使用 `{ "path": "run 内相对路径", "sha256": "64 位小写 SHA-256" }`，路径必须位于 manifest 所在目录内；原稿复制件也放入本次 run。校验器会读实际非空文件并重算哈希。`source/final` 另有非空且不同的 `version_id`。下例中的 `S/F/H` 和 `ARTIFACT` 是说明符，实际运行须填写真值；完整可执行小样由 `tests/test_validate_run.py` 的 `fixture()` 定义。

```json
{
  "schema_version": 1,
  "run_id": "manuscript-20260905-01",
  "source": {"version_id": "original", "path": "source/paper.docx", "sha256": "S"},
  "final": {"version_id": "revision-final", "path": "final/paper.docx", "sha256": "F"},
  "scope": {
    "author_ids": ["author-abstract", "author-method"],
    "parent_id": "coordinator",
    "excluded_dimensions": ["experiments"],
    "user_constraints": "保留 Word 格式；实验不评价；只读提供的材料。"
  },
  "literature": {"target_full_count": 10, "target_override_reason": null, "shortfall_reason": "用户限制本轮只读提供材料，未新增全文。", "records": [], "stats": {"unique_total": 0, "full": 0, "partial": 0, "abstract": 0, "inaccessible": 0}},
  "story_contract": {"path": "story_contract.json", "sha256": "H", "version_id": "contract-1", "source_sha256": "S"},
  "format_baseline": {"path": "format_baseline.md", "sha256": "H", "source_sha256": "S"},
  "format_check": {"path": "format_check.md", "sha256": "H", "baseline_sha256": "H", "final_sha256": "F", "result": "PASS", "reviewer_id": "format-reviewer"},
  "coverage": {
    "source_sha256": "S", "final_sha256": "F",
    "original_sentence_ids": ["intro.p1.s1"], "final_unit_ids": ["intro.final.1"],
    "inventory_evidence": "ARTIFACT",
    "acceptance_map": "ARTIFACT", "added_cards": [],
    "cards": [{"source_id": "intro.p1.s1", "route_id": "R1", "before": "Original sentence.", "after": "Revised sentence.", "before_zh": "原句译文。", "after_zh": "改句译文。", "why": "更准确的表述。"}],
    "routes": [{"id": "R1", "action": "rewrite", "source_ids": ["intro.p1.s1"], "final_ids": ["intro.final.1"], "reason": "明确指代。", "evidence_refs": []}]
  },
  "rounds": [
    {"number": 1, "candidate": "ARTIFACT", "reviewed_candidate_sha256": "H", "reviewer_ids": ["reviewer-method-a", "reviewer-method-b", "reviewer-method-c"], "report": "ARTIFACT", "parent_check": "ARTIFACT", "issue_ids": ["I1"], "verified_issue_ids": []},
    {"number": 2, "candidate": "ARTIFACT", "reviewed_candidate_sha256": "F", "reviewer_ids": ["reviewer-method-a", "reviewer-method-b", "reviewer-method-c"], "report": "ARTIFACT", "parent_check": "ARTIFACT", "issue_ids": ["I1"], "verified_issue_ids": ["I1"]}
  ],
  "terminal_history": [],
  "terminal_review": {"review_id": "T1", "reviewer_id": "fresh-terminal", "fresh_context": true, "after_round": 2, "reviewed_candidate_sha256": "F", "checked_issue_ids": ["I1"], "report": "ARTIFACT", "verdict": "PASS_IN_SCOPE", "evidence_status": "REVIEWED_WITH_LIMITATIONS"},
  "issues": [],
  "comparison": {
    "skill": "paper-version-compare", "reviewer_id": "independent-scorer",
    "source_sha256": "S", "final_sha256": "F",
    "original_evidence": "ARTIFACT", "final_evidence": "ARTIFACT",
    "dimensions": [], "report": "ARTIFACT", "score_data": "ARTIFACT",
    "score_figure": "ARTIFACT", "score_pdf": "ARTIFACT", "figure_data_sha256": "H"
  },
  "stages": [],
  "status": {"revision": "PASS_IN_SCOPE", "evidence": "REVIEWED_WITH_LIMITATIONS", "delivery": "COMPLETE"}
}
```

补齐以下列表后才是有效 manifest，不可复制上述说明符后声称已验收：

- `literature.records`：每篇含 `identity/title/year/read_level/download_status/full_text_available/sections_available/sections_read/evidence`。identity 用 DOI URL、`doi:...` 或去版本号的 `arxiv:...`；同时按规范化标题+年份去重。`read_level` 为 full/partial/abstract/inaccessible。full 要求可得可读全文且已读全部章节；partial 要如实记录可得/已读范围；abstract 只能读了 abstract；inaccessible 要求 full_text_available=false、两个 sections 数组为空。download_status 为 downloaded/not_downloaded/not_attempted/failed，与阅读状态独立。evidence 链接实际读文笔记和原文出处；inaccessible 则记录获取失败及元数据出处，不伪造读文笔记。stats 必含 unique_total/full/partial/abstract/inaccessible 且等于去重后的分类总数。target_full_count 为正整数，默认 10；非默认值必须有用户目标调整的 target_override_reason，默认值时该字段为 null。未达目标须有非空 shortfall_reason，达标时为 null。
- `story_contract`：必填 artifact，另有 `version_id/source_sha256`，绑定冻结原稿；实际契约正文应记录已核事实/文献库与主张边界。stage 4 的 outputs 必须登记该文件且携带相同 version_id，不能用普通评审报告替代。
- `format_baseline`：必填 artifact，另有 source_sha256，在 stage 1 冻结原稿保护对象和原生格式基线。`format_check` 为实际核验报告 artifact，必填 baseline_sha256/final_sha256/result/reviewer_id；result 为 PASS/PARTIAL/FAIL，核验者不能是作者。PASS_IN_SCOPE 或 COMPLETE 需要格式核验 PASS；实际未核验或保真不足则写明限制、PARTIAL/FAIL，并保持相应交付状态。脚本只核查记录和版本，文档、公式、域及版面保真仍须实际检查。
- `coverage`：每个原句恰好有一张五字段卡和一个 route；每个 final unit 恰好出现在一个 route。keep/rewrite/move 为 1→1，split 为 1→多，merge 为多→1，delete 有原句无成稿单元且说明理由，add 无原句、有新单元且需 evidence_refs。删除卡仍有五字段，after 可明确写 `[DELETED]`；合并不通过重复定义成稿单元实现。inventory_evidence 保存对照原稿/成稿的清单及检查结果；父节点独立核对该清单，防止把遗漏同时从清单删除。
- `coverage.acceptance_map`：必填 JSON artifact，文件内容至少有 `source_sha256/final_sha256/story_contract_sha256/story_contract_version/accepted_route_ids/approved_by`。四个版本字段必须与冻结原稿、最终稿及当前契约一致；accepted_route_ids 恰好覆盖所有实际应用 route。该记录在 stage 5 产出，stage 6/7 应用后再核对，不把计划中的修改当已接受成果。
- `coverage.added_cards`：必填数组，未新增句时为 []。每个 add 的 final_id 必须恰好有一项记录，含 `final_id/route_id/after/after_zh/why/accepted/approved_by/evidence`。三项文本须完整非空，accepted=true，approved_by 与 acceptance_map 一致；不伪造 before 原句。evidence 为非空数组，每项是附 `id` 的真实 artifact；同一路由各新增卡的证据 ID 并集必须恰好等于 route.evidence_refs，不接受悬空证据 ID。正文存在、接受状态和证据文件可核验，新增句是否忠实进入成稿仍需对照实际全文。
- `issues`：每项含 `id/severity/dimension/owner/opened_round/status/history/duplicate_of`；非 duplicate 时 duplicate_of 为 null。severity 为 blocking/major/minor/suggestion。dimension 为八维之一或 delivery/citations/coverage。每个 history 事件含 `state/actor/round/candidate_sha256/evidence/reason`，首次为 OPEN；未关闭时 evidence 可为 null，关闭时必须是实际核验证据 artifact。opened_round 和事件 round 支持整数 1–3 或 `terminal:<review_id>`。状态等于末条事件；时间顺序为 round 2 < terminal T1(after 2) < round 3 < terminal T2(after 3)，不允许倒退。事件哈希绑定实际所在轮次/终审的候选稿。终审不能凭空记录 FIXED_PENDING_REVIEW，修复放在真实返修轮次。问题从发现点开始出现在后续 round.issue_ids，不能回填到发现前的轮次；该轮关闭 ID 列入 verified_issue_ids。
- `terminal_history`：必填数组，无旧终审时为 []。旧终审和当前 terminal_review 具有相同字段，均含唯一 review_id；所有终审 reviewer_id 必须不同且非作者/常规轮次评审者，fresh_context=true。快照只允许按 after_round=2、3 顺序，最多保留两次；当前终审 after_round 等于已完成轮数，绑定 final 哈希。旧终审绑定所处轮次的不可变候选稿，保留当时真实结论和报告；各快照 checked_issue_ids 覆盖截至当时已发现的问题，当前终审覆盖所有问题。不得把旧 NOT_READY 改为 PASS。该最小 schema 不承载同一轮之后反复多次实质改稿的隐形循环；需要额外返修时继续保留问题并按新的明确工作范围处理。
- `comparison.dimensions`：恰好八项，name 为 `task_clarity/novelty/soundness/depth/experiments/metrics/reproducibility/writing`。每项必填 `before/after/change_kind/change_reason/evidence_refs/correction_review`。分数 0–10 或两者同时 null；change_kind 为 unchanged/writing/new_evidence/assessment_correction/regression/not_assessed。correction_review 平时为 null，评估纠正时附独立评审 artifact。score_data 文件须实际包含且仅包含 `{source_sha256, final_sha256, dimensions}`，数值与 manifest 完全一致；figure_data_sha256 绑定其文件哈希。图/PDF与数据一致仍须视觉检查。
- `stages`：恰好八项，按执行依赖顺序 `[1,2,0,3,4,5,6,7]` 保存，不能按编号大小排序。每项必填 `id/status/input_fingerprint/outputs/skip_reason`。status 为 DONE/SKIPPED/PENDING/STALE；DONE 必须有实际 outputs 且 skip_reason=null；只有 0 可因用户范围限制而 SKIPPED，须非空理由、无 outputs 且 literature.records=[]（目标缺额仍要说明）。DONE 的 1 必须列格式基线；0 列读文/不可得证据；4 列带 version_id 的契约；5 列 acceptance_map；6 列 format_check、覆盖清单及每轮/父节点/全部新旧终审报告；7 列 final 和比较 report/score_data/score_figure/score_pdf。ZIP 等额外交付也加入 7 的 outputs 并另做归档检查。

### Stage 指纹与续跑

全链绑定 source 实际内容哈希及完整 scope；每步绑定真实执行顺序中所有上游输出签名。stage 0 还绑定完整 `manifest.literature`（记录、阅读/下载状态、统计、目标、缺额原因及证据引用），stage 5 绑定完整 `manifest.coverage`（原句/成稿清单、全部五字段卡、新增卡、路由和接受映射引用）。即使所有文件字节未变，修改这些内嵌记录也会使该阶段及下游 STALE，不能静默沿用旧审稿。

`validate_run.py` 导出 `STAGE_ORDER=(1,2,0,3,4,5,6,7)` 和两个纯函数。统一调用 `stage_input_fingerprint(manifest, stage_id, upstream, *, source_sha256=None)`，由 helper 选择阶段内嵌数据，调用方不要自己筛字段或拼公式。默认使用 manifest.source.sha256；校验器通过 source_sha256 传入源文件实际哈希。函数不写文件、不修改 manifest。父节点只有完成真实执行/复核后才能保存新快照：

```python
upstream = {}
for stage in manifest["stages"]:  # 必须为 STAGE_ORDER，不按 id 排序。
    expected = stage_input_fingerprint(manifest, stage["id"], upstream, source_sha256=source_sha256)
    # 仅在实际执行/复核此阶段后，由父节点记录该快照；不是修错误的快捷方式。
    stage["input_fingerprint"] = expected
    outputs = [{"path": a["path"], "sha256": a["sha256"],
                **({"version_id": a["version_id"]} if "version_id" in a else {})}
               for a in stage["outputs"]]
    upstream[str(stage["id"])] = stage_output_fingerprint(expected, stage["status"], outputs, stage["skip_reason"])
```

JSON 哈希采用 UTF-8、`ensure_ascii=False, sort_keys=True, separators=(",", ":")`。输入指纹中的 `inline_records` 由 helper 自动加入：stage 0 为 `{"literature": manifest["literature"]}`，stage 5 为 `{"coverage": manifest["coverage"]}`，其余阶段为 {}；不增加 manifest 字段。outputs 至少保留 path+sha256；若条目携带 version_id，也必须纳入签名，stage 4 的契约条目强制携带 version_id。不要把 source_sha256 等其他描述字段混入输出签名。校验器使用实际文件哈希重算：当前步输入签名不符、必需产物缺失、内嵌记录或输出内容/契约版本变了、上游已经失效时，报告该步及下游 STALE；无论 manifest 自称 DONE 与否，都不允许 PASS/COMPLETE。旧公式的快照也须复核后更新，不要批量重封指纹消除错误。该指纹仅检测记录漂移，重新生成指纹本身不能证明句卡、文献或 Final 的语义真实性。

### 测试

```sh
python3 -m unittest discover -s /absolute/path/kkstoryline-v2/tests -p 'test_validate_run.py' -v
```

测试仅在临时目录生成隔离小样，覆盖有效闭环、诚实带问题交付、缺字段、文献重复与全文阅读虚报、inaccessible 与独立下载状态、目标 10 篇与缺额、句卡缺漏/合并/重复、作者自关问题、三轮仍有 blocker、终审新增问题/第三轮修复/新终审绑定新稿、证据未变涨分、实验排除但其他待作者问题不豁免、真实阶段顺序、评分数据不一致、上游改动失效、内嵌句卡 after 变化/文献阅读状态与统计一起变化仍须重新审查，以及 CLI 和 helper 只读性。测试夹具的假论文和假 PDF 只用于结构反例，不作为真实阅读、科学审稿或渲染质量证明。
