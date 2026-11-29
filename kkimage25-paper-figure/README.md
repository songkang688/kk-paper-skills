# KKImage2.5 科研图全流程 · v1.1.0

你以后只需要提供论文、代码或技术描述，再说明画什么。未指定范围，就画 overall。每张图只交付一张优化后的 4K 主图，以及与这张主图对应的 PPTX、原生 VSDX，最后一个 ZIP。不会再附另一张“工程版/技术版”。

## 最简单的用法

把整个 `kkimage25-paper-figure/` 文件夹交给支持读取技能文件、图像生成和文件工具的助手，要求读取 `SKILL.md`。不是只上传里面一个 Markdown；参考图、转换技能和脚本都要保留。

直接这样说：

> 调用 kkimage25-paper-figure。根据我上传的论文和代码画科研图，参考内置风格，默认画 overall。只交付优化后 4K PNG、同版可编辑 PPTX 和原生 Visio VSDX，最后 ZIP。

局部图：

> 调用 kkimage25-paper-figure，只画解码头，其他网络不要画。参考我这次给的图片配色和布局。其余按 skill 全流程执行。

多图：

> 调用 kkimage25-paper-figure，绘制 Overall、LoRA、UPTR 三张，统一风格。三张 PNG，一个三页 PPTX，一个三画布 VSDX，总 ZIP。

多图默认合成一份：N 张 PNG + 一个 N 页 PPTX + 一个 N 画布 VSDX，页序与图序一致。不要再各交 N 个单页 Office 文件。PPTX 必须经过兼容性重写，VSDX 必须带齐标准文档属性、窗口部件和 Relationships。

## 接入原有 kk 流程

推荐并联进入路由，而不是强迫每次画图先重跑 kkstoryline：

```text
kk-paper-router
  ├─ 论文改写/审稿：原来的 kkstoryline 路线不变
  ├─ 已有图转可编辑：原来的 kkimage-visio-ppt 路线不变
  └─ 论文科研图 + 配套 PPT/Visio：kkimage25-paper-figure
        ├─ 核实论文/代码 + 参考风格
        ├─ Image2.5 生成与校正唯一 4K 图版
        └─ kkimage-visio-ppt + 原生文件后端 → PPTX / VSDX → 核验 → ZIP
```

全文流程中，在方法/证据/术语锁定后调用；排版和最终编译前完成；不修改原有正文流程。本包附 `integration/ROUTER_PATCH.md` 和 `scripts/integrate.py`，先 dry-run 再 apply，保留备份；不会自动改你其他 skill。

## 这次包里包含什么

主 SKILL、详细执行规范、英文生图模板、5 张内置视觉参考、你原来的完整 `kkimage-visio-ppt`、原生 PPTX/VSDX 清单后端、尺寸处理、检查/打包/接入脚本和回归测试。参考图只传递风格，不能作为新方法的技术事实。

## 安装与检查

推荐 Python 3.10+。依赖见 `requirements.txt`。图像生成由助手当前真实可用工具完成，脚本不内置任何账号或密钥。

```bash
cd kkimage25-paper-figure
python -m pip install -r requirements.txt
python scripts/preflight.py
python -m unittest discover -s tests -v
python scripts/integrate.py --skills-root /你的/skills目录
# 上一行仅预览；确认后加 --apply
```

可读取的文件不等于已经安装到你本地助手。本包交付不代表修改了外部系统或路由。

## 输出边界

4K 指真实像素目标，默认非强制原生；若使用尺寸增强，应明确是增强交付，不能声称原生。Image2.5 是用户指定的优先生图入口；当前工具不暴露型号时记录未核验，不能谎称已切换模型。原生 VSDX 输出与 Microsoft Visio 客户端验证是两件事，分别记录。

`TEST_REPORT_CN.md` 说明本包本次真正测试的范围。能力不可用时必须说清，不能把缺少 Visio 的两文件包说成三文件完成。
