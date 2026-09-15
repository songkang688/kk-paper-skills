# 来源与适用范围

本包由用户本对话的全流程要求构建；版本 1.0.0，2026-09-15。

## 用户提供依赖

原始归档：`kkimage-visio-ppt-20260915.zip`。`vendor/kkimage-visio-ppt/` 完整保留其 14 个文件；来源 hash 见 `vendor/UPSTREAM_PROVENANCE.json`。原包未附授权文件；不对其附加未经确认的开源许可证，也不把其原作者代码宣称为本次新作。

`assets/style_refs/manifest.json` 记录每张视觉参考的来源与 SHA256。原始截图保留来源标识。用户要求将其用于个人工作流参考，不代表获得对第三方参考作品任意再发布的许可。本包不含字体文件、不含用户论文/训练源码、不含模型权重或 API 密钥。

## 实现所据技术文档（2026-09-15 核对）

- Microsoft Learn: Introduction to the Visio file format (.vsdx)
  https://learn.microsoft.com/en-us/office/client-developer/visio/introduction-to-the-visio-file-formatvsdx
- Microsoft Learn: Connect element (Connects_Type complexType)
  https://learn.microsoft.com/en-us/office/client-developer/visio/connect-element-connects_type-complextypevisio-xml
- Microsoft Learn: Connect.FromCell property
  https://learn.microsoft.com/en-us/office/vba/api/visio.connect.fromcell
- python-pptx 官方文档：Shapes / Connectors
  https://python-pptx.readthedocs.io/en/latest/api/shapes.html

这些文档支持原生对象/文件结构实现，不构成对本包全部应用兼容性的认证。脚本运行证据与未测试项见 TEST_REPORT_CN.md。
