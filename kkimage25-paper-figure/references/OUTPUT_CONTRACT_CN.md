# 唯一成果版与打包契约

## 默认每张图

```text
Figure01_Overall_Final_Package.zip
  Figure01_Overall_Final_4K.png
  Figure01_Overall_Final.pptx
  Figure01_Overall_Final.vsdx
```

PNG 是唯一 Image2.5 优化后主图。单张图时 PPTX 一页、VSDX 一个画布。多张图时见下一节。宽高比与对应主图一致。小局部照片/纹理直接嵌入 Office 文件，不要求用户再找外部路径。PPTX 必须经过兼容性重写，VSDX 必须带齐标准文档属性、窗口部件和 Relationships。

不要默认交付：concept.png、paper_ready.png、raw.png、technical.png、单独 SVG/PDF/英文 prompt/QA 报告/.bas、参考图库、测试文件、原论文/训练脚本。它们如需内部使用放 internal。用户明确索要时才能增加外发项目。

## 多张图（默认合成一份）

用户一次给了 N 张图，或一次要求画 N 张图，默认只交：

```text
FigureSet_Final_Package.zip
  Figure01_Overall_Final_4K.png
  Figure02_Module_Final_4K.png
  ...
  FigureSet_Final.pptx      # N 页，第 i 页对应第 i 张图
  FigureSet_Final.vsdx      # N 个画布，第 i 页对应第 i 张图
```

不要再各交 N 个单页 PPTX / 单画布 VSDX。PPT 与 Visio 必须由同一组清单一次写出，并经过 `office_package.py` 终检重写。禁止把 N 个文件塞进 ZIP 冒充合并，禁止只改扩展名或复制 XML 假装多页。

单张图仍是原来的三件套。无论单张还是多张，PPTX 必须带兼容性重写标记，VSDX 必须带齐标准文档属性、窗口部件和对应 Relationships。

## 用户回复

最短清晰回复：完成的范围 + ZIP 链接 + 三文件链接。仅在确实存在时，补充“局部照片为嵌入图”“4K 为增强交付”“未验证具体模型型号/原生客户端”的实际限制。不要把技术流程和调试报告一股脑贴给用户。所有下载路径必须真实存在。

## 失败时

任意一项没有完成就不要标“完整配套已完成”，不要用 SVG 顶替 `.vsdx`，也不要仅生成 VBA 留给用户运行后说已出 PPT。可以保留已完成文件并明确缺项，但默认不得生成名为 Final_Package 的假完整包。
