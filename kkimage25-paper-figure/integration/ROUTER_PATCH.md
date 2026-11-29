# kk-paper-router 最小增量接入

适用：用户现有 skills 根目录实际存在 `kk-paper-router/SKILL.md`。没有该文件时不创造一个假路由；独立调用本 skill 即可。

本仓库（kk-paper-skills）已按路由表 + 下方有界块接入，勿再对同一份 `kk-paper-router/SKILL.md` 盲目 `--apply` 追加第二份。升级本 skill 后若标记还在，`integrate.py` 只替换有界块，保持幂等。

## 推荐接入位置

科研图从零设计且需要 Image2.5+可编辑配套：新路由优先于一般 architecture diagram 路由。
已有图片只转 PPT/Visio：保留原 `kkimage-visio-ppt` 路由。
从数据画实验曲线：保留 scientific-visualization，不让图像模型伪造曲线。
整篇论文改写/审稿：保留 kkstoryline。全文任务在事实与方法叙述锁定后、最后编译前按需调用本 skill。

## 可以加入主路由的区块

<!-- BEGIN KKIMAGE25_PAPER_FIGURE -->
### 科研图一体化：Image2.5 + 配套可编辑文件

触发：画论文架构图/总体图/模块图，并要求 Image2.5 优化图、PPT、Visio 或全流程配套。
路由：`kkimage25-paper-figure/SKILL.md`。
默认：未明确局部范围画一张 overall；一个最终图版；4K PNG + 同版可编辑 PPTX + 原生 VSDX，最后 ZIP。一次多张图则 N 张 PNG + 一个 N 页 PPTX + 一个 N 画布 VSDX。
执行顺序：材料/事实锁定 → 参考风格 → 实际图像生成与校正 → 冻结唯一主图 → kkimage-visio-ppt 重建 → 两格式渲染核验 → 白名单交付。
图像转换是子阶段，传递 `parent_routed=true, caller=kkimage25-paper-figure, stage=convert-only`，避免循环路由；仍需遵守主路由铁律。
仅转已有图继续走原 kkimage-visio-ppt；真实实验曲线继续走 scientific-visualization；不要重跑不需要的 kkstoryline 阶段。
<!-- END KKIMAGE25_PAPER_FIGURE -->

## 自动接入助手

```bash
python scripts/integrate.py --skills-root /实际/skills/root
python scripts/integrate.py --skills-root /实际/skills/root --apply
```

默认 dry-run。apply 复制当前 skill 文件夹，并在存在的路由文件追加上述有界块；再次运行检测幂等。已有同名 skill 内容不同则拒绝覆盖，只有用户明确给 `--replace` 才替换并备份。主路由修改前保留时间戳备份。不改其他 skill，不安装账号/插件，不写 API 密钥。

未执行 apply 就不能向用户声称“已经接入本地工作流”。实际宿主是否自动发现技能取决于其配置；不能从文件复制成功推断已在所有客户端启用。
