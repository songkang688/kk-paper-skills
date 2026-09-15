# 学术流程交接

从 `kk-paper-router` 转入子 skill，或子 skill 再调其他学术 skill 时用这份边界，避免重复吃透、重复问诊、抢默认入口。

## 谁先谁后

- 任何论文任务先过路由，再进具体 skill。点名只省判定，不豁免铁律。
- **故事线默认 `kkstoryline`（V1）**。只有用户明确说 kkstoryline-v2 / KK Story V2 / 故事线 V2 才进 `kkstoryline-v2`。
- 子 skill 做完本职后把产物绝对路径交回父节点，不要再把整单重新丢回路由。

## 接稿

- `paper_context/<稿件名>/` 已在就复用，不重转 PDF、不重问 venue（V1 仍要求开跑前有 venue；V2 没给就记 `unspecified`）。
- 已核验的 intake 问诊不重做。档案与当前稿哈希对不上时更新档案，旧版作废。

## 仍要遵守的路由铁律

语言分工、事实红线、五段句卡形制、复用 `paper_context`、开跑后不停。V1 产物目录带 venue 加时间戳；V2 用它自己的 `kkstoryline_v2_work_<稿件名>_<时间戳>/`。报告 md 落盘即转 PDF；V2 的 Final PDF 从其原生工程导出，不拿 md 渲染冒充终稿。
