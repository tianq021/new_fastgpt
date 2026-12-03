# 通用文档审校与改写工作流

## 用途

该工作流用于检查和修改上传文档的正文内容。根据当前本地 FastGPT 源码，普通文档解析类型包括 PDF、DOCX、TXT、Markdown、CSV、XLSX、HTML 和 PPTX。

工作流不会覆盖原始文件，也不会直接生成保留原排版的 PDF/DOCX。它输出可复制使用的完整修订文本、修改清单和复检报告。

## 流程

```text
上传文件并输入修改要求
→ 解析上传文档
→ 文档预检与归一化
→ AI 首轮审校与修改
→ AI 独立复检与自动回修
→ 打包完整修订稿与检查报告
```

预检会统计内容规模，并检测基础提示注入和疑似凭证字样。两个 AI 节点都被明确要求把文档内容视为不可信数据。

## 导入后必须设置

1. 在“AI 首轮审校与修改”和“AI 独立复检与回修”节点中选择可用模型。
2. 长文档应选择上下文窗口较大的模型，并确认单次输出上限足以容纳完整修订稿。
3. 如果 PDF 是扫描件或解析正文为空，请在 FastGPT 文件设置中启用适合当前部署的 PDF/OCR 解析方式，或先进行 OCR。

模型 ID、知识库 ID、Token 和密钥均未预填。

## 推荐输入示例

```text
请逐份检查并修改：
1. 修正错别字、标点和病句；
2. 统一为正式、简洁的商务语气；
3. 保留标题层级、编号和表格语义；
4. 不确定的日期、金额和专有名词不要猜测，标记为待确认；
5. 输出完整修订稿。
```

## 文件

- `document_review_revision_workflow.json`：可导入 FastGPT 的工作流。
- `build_document_review_revision_workflow.py`：重新生成工作流 JSON 的构建脚本。

构建命令：

```powershell
python new_test_json\build_document_review_revision_workflow.py
```
