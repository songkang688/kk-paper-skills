# 与 kkimage-visio-ppt 的转换桥接

## 内置版本与实际能力

`vendor/kkimage-visio-ppt/` 是用户提供的 `kkimage-visio-ppt-20260915.zip` 解包副本，保留原始文件，不需要另行寻找。其主能力是已有图片→Office VBA/Shapes、局部素材保留、坐标清单和渲染比对。原包没有原生 VSDX 生成脚本，故本 skill 额外提供 `scripts/rebuild_office.py` 的 VSDX 写入后端。

不把“执行了一个脚本”当作完成原 skill；必须实际应用它的解析/清单/骨架/重建/回比方法。无需真的自动调用不存在的“skill 工具”：当前助手读取并执行子 skill 即完成技能编排。

## 冲突处理：只影响本编排上下文

| 原 skill 默认 | 本次采用 |
|---|---|
| 首先读 kk-paper-router | 有安装时只读一次铁律；`parent_routed=true` 不重复任务路由，避免循环；独立部署直接自治 |
| 从零示意图路由 baoyu-diagram | P2 已完成图像生成；现在仅 existing-image conversion，不重新进入从零绘图 |
| `.bas`/运行报告/报告 PDF 为交付 | 全部留 internal；外发严格三文件 ZIP |
| 默认仅 PowerPoint | 必须同时完成 PPTX 和 VSDX |
| 无 Office 时提供源码等待用户运行 | 本包增加清单式原生文件后端，尽量当前环境实际产出；仍不得虚报 Office 执行 |
| 报告中文、图中文字按原图 | 报告中文；论文图标签/公式保持已锁定语言（默认英文） |
| 可以返回多个候选或建议 | 不另给技术版/概念版；一张主图对应两个可编辑文件 |

系统/用户约束高于本地 skill。此适配不篡改原子 skill 对其他任务的既有行为。

## 统一清单与双后端

原 skill 的 element manifest 必须映射到 `templates/reconstruction.example.json` 的可执行格式：

- `bbox_px=[x,y,w,h]` 使用唯一主图像素坐标，画布与原图同比。
- `points_px` 列出连接的首尾及所有转折点；`start/end` 明确元素 ID 和 left/right/top/bottom/center。
- `bucket` 只允许 editable/preserved/background。核心文字/箭头/模块不可放进 preserved；一块复杂照片可以。
- `z_order` 表示创建顺序；`semantic_role` 表示模块/标签/装饰/真实样本等，用于核验。
- `text` 为原样字符串；脚本支持基本 Unicode 与多行文本；复杂公式可用 `runs` 指定字号/上下标。字体不随包分发。
- 图片 `crop_path` 指向最小局部 PNG；其宽高比必须与 bbox 一致，不能包含整页结构。

`source_sha256` 必须等于最终 PNG。原 skill 保留端点字符串时，内部同时保存机器可用 start/end/points_px，不能只写“指向某模块附近”。

## 原生文件后端范围

本包基本后端支持：矩形/圆角矩形、椭圆、文本、折线连接、polygon/freeform、局部栅格嵌入；统一填色/线宽/虚实线/字体/对齐。对复杂渐变、曲线或特殊形状，可把它分解为更多简单原生图元，或使用原生 Office 高级 API。不要把不支持的效果静默扁平化为整张图。

PPTX 的核心结构由 shape/text/connector 对象构成。写出后必须再跑 `finalize_pptx`：补齐 `docProps/app.xml`、`custom.xml` 与根 Relationships，并写入 `KK25CompatibilityRewrite`。没有这一步的 PPTX 不得交付。

VSDX 是带 page/shape/relationship 数据的原生 OPC 包，不是 SVG 改名。除 `document.xml` / `pages.xml` / `pageN.xml` 外，还必须有 `visio/windows.xml`、`docProps/app.xml`、`docProps/custom.xml`，以及根关系（document/core/app/custom）和 document 关系（pages/windows）。写出后必须再跑 `finalize_vsdx` 并 `inspect_vsdx`，缺部件或关系一律失败。

多张图用同一组清单一次写出：一个 PPTX 的 N 页，一个 VSDX 的 N 个画布，页序与图序一致。连接端点应与实际节点绑定；检查节点移动时端点是否保持连接，复杂手工转折在不同编辑器中可能需要再调整，不承诺自动路由完全一致。

## 骨架与精修

先用清单生成内部骨架检查位置和端点；再上颜色、字、线和局部素材。内部骨架不是外发第二版。可用 `--skeleton` 生成诊断文件，不能把它放 delivery。两个后端使用同一清单，不重新猜两遍布局。

## 渲染验证

优先实际 PowerPoint/Visio 导出；无原生应用可用第三方转换器渲染，但不得称原生客户端已验证。可用 LibreOffice 在隔离 profile 中将两文件导为内部 PDF，再渲染 PNG；Office/PDF 相关任务须遵循宿主可用技能。将结果与同一主图等比对齐，不做配准扭曲来人为提高分数。

`compare_fidelity.py` 使用局部窗口 SSIM 和差异区域输出。原包 compare_images.py 也可辅助，但其分数不等于精确排版或科学正确性。两种格式都要单独通过。没有实际渲染时不能把结构检查冒充视觉检查。
