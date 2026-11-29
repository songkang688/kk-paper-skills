# 质量验收与失败标准

## 必须分别通过的门

G0 来源：关键机制有证据，冲突已解决。生成样本/GT/预测不混淆。
G1 科学含义：节点、连边方向、参数共享、冻结、公式、阶段数、监督/推理全正确。**任意关键错误直接失败。**
G2 视觉：整体有主次；无糊字/遮挡/掉字；原样标签/公式一致；缩到目标论文宽度仍可读。
G3 主图：实际发生图像生成；模型 provenance 真实；像素尺寸达目标；只冻结一版。
G4 可编辑：PPT/VSDX 核心文字与结构不是整页位图；局部真实图片允许嵌入并注明；页数/画布数等于图数；端点对应真实节点。
G5 同版：两格式分别渲染后与主图核对，所有 label 与 node/edge ID 可回溯；每张 PNG 的 hash 都写进 Office 包。
G6 交付：N 张 PNG + 1 个 N 页 PPTX + 1 个 N 画布 VSDX；ZIP 完整无坏包，无旧版本/密钥/原论文/报告混入。
G7 包结构（硬门，缺一项即失败）：
- PPTX 必须经过最终兼容性重写：存在 `docProps/core.xml`、`app.xml`、`custom.xml`；根 Relationships 含 officeDocument / core-properties / extended-properties / custom-properties；`custom.xml` 含 `KK25CompatibilityRewrite`。
- VSDX 必须是完整 OPC：`visio/document.xml`、`pages/pages.xml`、`pages/pageN.xml`、`windows.xml`；`docProps/core.xml`、`app.xml`、`custom.xml`；根关系含 document / core / app / custom；document 关系含 pages 与 windows；pages 关系指向每一个 `pageN.xml`；`[Content_Types].xml` 覆盖上述部件。打开时若提示修复，一律视为失败。

## 量化辅助阈值（内部目标，不是会议标准）

默认两格式全图 SSIM ≥ 0.90。图中非白底内容区域也要检查，避免大面积白背景拉高得分。核查差异热图、重点文字、箭头端点；最大严重局部差异连通区域建议不超过画布面积 5%。保留局部图片的宽高比误差 < 2%，默认不旋转翻转。阈值通过仍必须做 G1/G2 语义与可读性检查。

默认最多 6 轮重建精修；连续两轮无改善则停止盲修，定位具体元素和实现限制；有明确改进依据可再 3 轮。到上限未通过不能标 final passed。用户明确同意当前程度时，记录例外并说明，不擅自把不足藏起来。

## 真正可编辑的检查

交付前必须跑 `python scripts/office_package.py FILE --expect-pages N`。解压 PPTX 还要检查文本、shape、cxnSp 与局部图片；解压 VSDX 还要检查 VisioDocument、Pages、page shapes、Connects、windows 和媒体 relationships。该检查可排除“整图嵌入”和残包，但不能代替客户端视觉/交互检查。打开 VSDX 发生修复提示、形状缺失/移位或图片丢失都必须修正。

对原生 Office 的验证状态只能是：tested_native / tested_third_party / structure_only / failed。没有本机 Visio 不等于文件不原生，但也不能写“Visio 已测试”。验证报告应保留实际渲染路径、软件命令、结果和 SHA256，而不是空写 passed。

## 自动检查与人工检查分工

`scripts/validate_delivery.py` 检查交付文件集合、PNG 尺寸、Office ZIP/XML 结构、页数与画布数、标准部件与 Relationships、兼容性重写标记、核心对象、文本清单、源图哈希以及 QA 记录。它无法证明真实科学正确或美感；相应项必须由助手在读材料/看图后真实审阅。

任何脚本都不能自动把 missing/not_run 改成 passed。脚本输出通过不代表模型生成或客户端验证已发生；需要实际过程证据。
