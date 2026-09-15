# 唯一成果版与打包契约

## 默认每张图

```text
Figure01_Overall_Final_Package.zip
  Figure01_Overall_Final_4K.png
  Figure01_Overall_Final.pptx
  Figure01_Overall_Final.vsdx
```

PNG 是唯一 Image2.5 优化后主图；PPTX 单页；VSDX 单画布；宽高比一致。小局部照片/纹理直接嵌入 Office 文件，不要求用户再找外部路径。

不要默认交付：concept.png、paper_ready.png、raw.png、technical.png、单独 SVG/PDF/英文 prompt/QA 报告/.bas、参考图库、测试文件、原论文/训练脚本。它们如需内部使用放 internal。用户明确索要时才能增加外发项目。

## 多张图

每张各自一组三文件，放同一个总 ZIP，风格统一。若用户明确要合并 PPT/Visio，则用一个 N 页 PPTX 与一个 N 画布 VSDX，加 N 张独立 PNG，不额外再给 N 个单页文件；渲染/标签/哈希检查逐页执行。基本后端 v1 支持单页，合并必须使用可用、已验证的多页实现，不能拼 ZIP 包或复制 XML 假装合并完成。

## 用户回复

最短清晰回复：完成的范围 + ZIP 链接 + 三文件链接。仅在确实存在时，补充“局部照片为嵌入图”“4K 为增强交付”“未验证具体模型型号/原生客户端”的实际限制。不要把技术流程和调试报告一股脑贴给用户。所有下载路径必须真实存在。

## 失败时

任意一项没有完成就不要标“完整配套已完成”，不要用 SVG 顶替 `.vsdx`，也不要仅生成 VBA 留给用户运行后说已出 PPT。可以保留已完成文件并明确缺项，但默认不得生成名为 Final_Package 的假完整包。
