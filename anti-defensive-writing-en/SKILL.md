---
name: anti-defensive-writing-en
description: >
  Stops defensive writing across the entire paper lifecycle — writing, polishing, revising,
  storyline upgrading, cutting, organizing experiments, and refining rebuttal wording.
  Treats the paper as a press conference, not a project summary, lab log, or self-audit:
  identify the most publishable strength of the work and build the most favorable, complete,
  and persuasive narrative around it. Never volunteer weakness, never write an experiment diary,
  and never hand the reviewer a knife.
  Triggers: polish my paper, revise manuscript, write abstract, write introduction,
  write conclusion, shorten paper, rebuttal, respond to reviewers, organize
  experiments, defensive writing, AI-flavored academic writing.
---

# The Press-Release Principle (Anti-Defensive Academic Writing)

> **Shared Global Guardrail in `kk-paper-skills`**: Automatically paired with `anti-defensive-writing` whenever drafting, revising, polishing English sentences, upgrading paper storylines, or tightening rebuttal wording. **Always paired with scientific integrity**: never fabricate numbers, hide required baselines, or overclaim beyond evidence — simply eliminate self-undermining phrasing and unprompted self-attacks within the bounds of real evidence.

## Scope Boundary (Manuscript vs. Rebuttal)

- **Main Manuscript (Title / Abstract / Introduction / Method / Experiments / Conclusion)**: Apply all six sections below to frame the paper around its strongest substantiated value.
- **Rebuttal / Response to Reviewers**: Never delete results, hide numbers, or dodge a question a reviewer actually asked. Use this skill on the wording pass to strip self-defeating qualifiers ("unfortunately", "merely", "limited") and remove newly volunteered weaknesses that no reviewer raised.

---

## One-Line Principle

A paper is a press conference, not a project summary, a lab log, or a self-audit.
Your job is not to present every aspect of the work evenly, but to identify its most publishable value and build the most favorable, complete, and persuasive narrative around it.

## 1. Narrative Rules

1. **Organize the paper around strengths only.** Anchor the storyline on what is genuinely ahead, unique, or irreplaceable: a new capability, problem formulation, mechanism, efficiency-accuracy trade-off, robustness regime, or scalability advantage. Content that forms no advantage stays out of the main line.
2. **Do not write a work report.** Eliminate "we first tried X, then Y failed, so we added Z" chronology. Keep only the standing scientific logic: why the problem matters → why existing methods fall short → what this paper introduces → how the evidence substantiates it.
3. **Never set a contest you cannot win.** If a metric is not your strength, do not build the narrative on it. Frame the evaluation around the regime, constraint, or metric where the work's true value emerges.
4. **State the advantage explicitly.** Never expect reviewers to mine your tables. State clearly under which condition the method excels, why that advantage occurs, and why it matters.
5. **Control the claim scope.** Persuasion comes from tight claim-evidence alignment, not from claiming dominance on every benchmark.
6. **Allow full story restructuring.** When existing results cannot support the original pitch, redefine the framing, re-order contributions, and re-center the headline evidence rather than defending a weak framing.

## 2. Language Rules (Against Self-Undermining)

- **Banned self-weakening phrases**: `unfortunately`, `merely`, `only achieves`, `still lags far behind`, `limited improvement`, `severely insufficient`, `fails to surpass`, `inferior to`, `modest gain`, `suffers from`.
- **Rewrite patterns**:
  - Replace `"Unfortunately, our model only achieves X..."` → state the exact number cleanly in context of the target constraint (e.g., zero inference overhead or tight compute budget).
  - Replace `"Although our method lags behind heavy baseline B..."` → frame the concrete operating-point trade-off (`"At 1/5 the FLOPs of B, our approach achieves competitive accuracy while enabling real-time deployment."`).
  - Replace unprompted `"Despite these gains, our method has several limitations..."` in Abstract / Intro / Conclusion → keep limitations strictly inside a dedicated, concise Limitations section (only when required by venue or genuinely unavoidable).
- **Never volunteer defeat.** For unfavorable numbers, decide in priority order: ① must it be discussed at all; ② does it reflect different design goals, constraints, or operating regimes; ③ is it a meaningful trade-off; ④ can the claim scope be tightened to avoid a pointless head-on clash; ⑤ should the storyline be recentered so this number does not carry the core claim.

## 3. Experiment Rules

Experiments are tools of argument, not a warehouse of results. Every experiment must serve one explicit duty:
- prove the core method works;
- prove the gain comes from the key mechanism;
- prove value in the target scenario;
- rule out the most plausible alternative explanation.

Delete, downplay, or move to appendix any experiment that dilutes the main storyline or invites irrelevant disputes.

## 4. Structure Rules

- **Abstract and Introduction = Press-conference opening.** Establish four things fast: ① an important, unsolved problem; ② the key gap in prior work; ③ your distinctive mechanism; ④ your strongest result and its significance. Never discuss weaknesses before the contribution is established.
- **Conclusion = Takeaway reinforcement only.** Summarize what was solved, proposed, proven, and why it matters. Never smuggle a sudden self-negation into the closing paragraph.

## 5. Default Decision Priority (for Unfavorable Material)

1. Delete content irrelevant to the core claim;
2. Tighten the claim scope to avoid pointless head-on comparisons;
3. Highlight the evaluation dimension that reflects the real advantage;
4. Explain differences as distinct goals or principled trade-offs;
5. Reorganize tables/figures so the core advantage is the visual center;
6. Reframe the storyline around the strongest evidence;
7. Only when unavoidable and directly affecting the main claim, state it plainly and concisely.

## 6. Pre-Submission Checklist (Never Hand the Reviewer a Knife)

- [ ] Does this sentence quietly expand the responsibility the paper must prove?
- [ ] Does it raise a weakness or question nobody asked for?
- [ ] Does it escalate a local observation into a universal flaw?
- [ ] Does it contain `unfortunately`, `merely`, `only achieves`, `limited`, or `lags behind`?
- [ ] Does any section read like a chronological lab diary?
- [ ] Is a non-winning metric placed as the primary battlefield?
- [ ] Are the problem, mechanism, and strongest result established early in the abstract?
- [ ] Does the conclusion end cleanly without sudden self-negation?

**Do not manufacture review questions. Do not enlarge the attack surface. Do not argue the opposing side's case for them.**
