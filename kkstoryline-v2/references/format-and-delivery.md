# 原生格式、内容同步与精简交付

在接稿时读格式部分，在收尾和打包前读交付部分。这里的规则适用于 kkstoryline-v2；不要据此改动原 kkstoryline。

## 原生格式是保真基线

原生论文工程是正文与排版的权威来源，句卡记录已接受的修改，MD 是分析和报告载体。建立 `format_baseline.json`，记录输入路径/SHA256、主入口、模板和依赖、页面尺寸、基线渲染、格式保护对象。`paper_context` 必须与当前输入哈希和范围匹配，不能凭文件非空直接复用。

- DOCX：直接修改原 DOCX 的副本。登记 `sectPr`、页边距、纸张/方向/分栏、页眉页脚关系、样式、编号、表格网格/宽度、图像、OMML、书签、脚注尾注、REF/CITATION 字段。只改定位到的文本节点并保留 run 属性；含保护对象的段落不能用 `paragraph.text` 整段写回。严禁 DOCX → MD → Pandoc 重建后声称保留原格式，`reference-doc` 不证明保真。
- TeX：登记 `documentclass`、选项、`.cls/.sty` 哈希、前导区宏包/几何/字号/栏数、宏定义、`input/include` 与参考文献/图片依赖。默认仅修改正文；不得为排版或编译方便默换模板、单栏化、改页边距或全稿字号。新增引用可以更新相应 `.bib`，须记录真实来源。
- 文字增减引起换行或分页是允许的；表格、模板、分节等受保护结构变化必须逐项说明授权依据。宽表不自动转横向、拆表、缩全稿字号；先尝试原模板内最小修复，无可靠保真解则保留并登记问题。
- 主要 PDF 从原生格式导出：TeX 编译，DOCX 用兼容办公渲染器导出。尽量交齐 TeX/DOCX/PDF；辅助格式是交换版，另行注明来源、保真限制及验证范围。PDF/MD 输入缺少原工程时属于重建，不能声称保留原版。缺少转换工具不能伪造完成状态。

DOCX 验收需重新提取正文，检查 OMML/字段/书签/关系目标和基线保护对象，审看公式密集页、最宽表、参考文献及末页。TeX 在原模板下编译，确认无缺失引用和资源。包脚本只做结构检查，不替代这些验收。

## 句卡与 Final 同步

每个来源单元有稳定 `source_id`、原文哈希、五段卡片、`todo_id`、接受状态和 `final_locator`。移动保留 ID；拆句、合句保存一对多/多对一映射；新增、删除保留理由和证据。原文全覆盖与 Final 新增可追溯需要双向验证，段落数相同不能证明无漏句。

仅 accepted 版本进入 Final。跨节复审统一术语后同时修改句卡与正文，再从最终原生稿提取核对；公式和引用按对象/标识核对。未应用、重复应用、过期定位必须修复。正式全文逐句合订本只保留一个 MD/PDF 对，分节卡片留在本地。

## PDF 隔离

报告 PDF 与论文 PDF 使用不同目录/角色。禁止对含 Final 的目录批量运行 MD → PDF。最终论文 PDF 的登记 producer 必须是 `native_pdf_build`；报告转换不能覆盖其路径。编译后、报告渲染后、打包前核对 Final PDF 哈希保持一致。本版 md2pdf 先临时渲染，再独占创建新报告路径；一律拒绝覆盖已有 PDF。报告重渲染用新版本名，验收后更新唯一正式产物的 manifest 指针，旧报告保留本地不打入包。

`producer` 是声明，不是密码学证明。父进程仍须保留原生导出记录，核对 hash，确认论文 PDF 确实来自原生工程。

## ZIP 合同

使用 `scripts/package_delivery.py` 按显式 JSON 清单构建新 ZIP，不扫描整个工作目录收件。默认根目录为 `论文修改交付`。本地 JSON 报告和 manifest 默认不入 ZIP。

完整交付必须各有一项：

| role | 压缩包内容 | 格式 |
|---|---|---|
| literature_pdf | 10 篇相近高质量参考学习清单；MD/阅读笔记本地保留 | PDF |
| review_a_pdf | A 审稿，合并其完整意见及故事线比较 | PDF |
| review_b_pdf | B 审稿，合并其完整意见及故事线比较 | PDF |
| storyline_pdf | 一份统一故事线 todo，可内嵌结构图 | PDF |
| revision_pdf | 单一全文逐句合订本 | PDF |
| revision_md | 上述合订本对应 MD | MD |
| final_tex | Final TeX 主入口 | TeX |
| final_docx | Final Word | DOCX |
| final_pdf | 原生工程导出的 Final 阅读版 | PDF |
| comparison_pdf | 前后评分及图，同一量表、依据与未验证项 | PDF |

`final_asset` 可重复，用于实际必要的 TeX 输入、BibTeX、模板、字体、数据和图片依赖；必要 `.bbl` 可收。`important_figure` 可重复，仅收有独立阅读用途的图。父进程应从构建依赖和人工核对确定这些项；脚本不会推断依赖闭包。

禁止独立分节 PDF、重复总册、日志、缓存和分析报告 MD 进入清单。每个来源文件及压缩包路径只允许登记一次；必须是 `run_root` 内的普通文件，相对路径不能有 `..`、绝对路径、反斜杠、控制字符或符号链接。文件名按 UTF-8 保存，同时拒绝大小写/Unicode 规范化后重名。`final_asset` 的扩展名白名单由脚本中的 `ASSET_EXTENSIONS` 定义；必要的新类型应先审查再修改白名单。

## Manifest schema v1

顶层只允许 `schema_version: 1`、可选单层 `archive_root` 和 `artifacts` 数组。每项必须且只能有五个字段：

```json
{
  "schema_version": 1,
  "archive_root": "论文修改交付",
  "artifacts": [
    {
      "role": "final_pdf",
      "path": "04_final/final_paper.pdf",
      "archive_path": "Final/final_paper.pdf",
      "source_sha256": "将此处替换为该源文件当前字节的64位SHA256十六进制值",
      "producer": "native_pdf_build"
    }
  ]
}
```

这是 schema 说明片段，不是完整可执行清单。`path` 相对 `--run-root`，`archive_path` 相对 ZIP 中文根目录；`source_sha256` 必须来自最终验收后的源文件字节，不能靠改哈希掩盖未接受改动。其他角色 producer 用实际生成任务名称，如 `report_pdf_build`、`native_docx_edit`、`tex_exchange_conversion`。

```sh
python scripts/package_delivery.py /绝对路径/delivery_manifest.json \
  --run-root /绝对路径/本次工作目录 \
  --output /绝对路径/本次工作目录/论文修改交付.zip
```

默认缺必需角色或已登记源文件缺失就拒绝出包；只有显式 `--allow-partial` 才出 `*_不完整.zip`，报告 `PARTIAL`，退出码 2。完整结构合同通过是 `COMPLETE`、退出码 0；拒绝是 `REJECTED`、退出码 1。损坏文件、哈希错误、不安全路径、错误角色、非原生 Final PDF 声明不能用 partial 绕过。没有任何有效文件时不出空包。已有 ZIP 或报告不覆盖，改用新输出名。

报告留在 ZIP 旁的 `.validation.json`，或通过 `--report` 指定新本地路径。脚本校验 SHA256、PDF 头/尾和 xref 位置、DOCX CRC/XML/关系目标、TeX 基本文本结构，重新打开 ZIP 校验成员集合/CRC，隔离解包再次比较成员集合和 SHA256。它没有 PDF 完整解析/视觉渲染、原生编译、语义核验、十篇阅读真实性或评分有效性检查；不得把 `COMPLETE` 解读成论文可投稿。父进程须另从解包工程实际编译并做格式与内容验收。

回归验证：`python -m unittest discover -s tests -p 'test_package_delivery.py' -v`。测试全部在临时目录运行，不读取论文或安装依赖。
