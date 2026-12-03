# V2 文件/文档服务接口契约

## 请求

`POST /v1/documents/render`

```json
{
  "taskReady": true,
  "mode": "modify_or_rebuild",
  "sourceFiles": [
    {
      "filename": "source.pdf",
      "url": "https://...",
      "text": "已解析源正文",
      "extension": "pdf",
      "mediaType": "application/pdf",
      "parsedTextBytes": 1234,
      "parsedTextHash": "fnv1a32:...",
      "sourceSizeBytes": null,
      "sourceModifiedTime": null,
      "sourceBinarySha256": null
    }
  ],
  "taskSpec": {
    "operationMode": "targeted_replace",
    "changes": [{ "target": "旧名称", "replacement": "新名称" }],
    "preserveLayout": "preferred"
  },
  "finalContent": "终审后的完整正文",
  "output": {
    "filename": "source_modified.pdf",
    "format": "pdf",
    "preserveLayout": "preferred"
  },
  "fallbackPolicy": {
    "onExactModificationFailure": "create_new_file_with_final_content",
    "onRevisionFailure": "create_new_file_with_source_content_and_failure_note",
    "onNoSourceContent": "stop_and_request_ocr_or_readable_source"
  }
}
```

参考服务支持 `pdf/docx/md/txt/csv/tsv/json/html/xml/yaml/yml/js/ts/py/sql/log`。XLSX 精确修改和图片像素编辑应由专用扩展服务实现。

## 成功响应

```json
{
  "success": true,
  "status": "rebuilt_new_file",
  "filename": "source_modified.pdf",
  "downloadUrl": "https://documents.example.com/files/abc_source_modified.pdf",
  "note": "已生成新文件；源文件未被覆盖。",
  "bytes": 34567,
  "metadata": {
    "name": "source_modified.pdf",
    "storedName": "abc_source_modified.pdf",
    "format": "pdf",
    "extension": ".pdf",
    "mimeType": "application/pdf",
    "sizeBytes": 34567,
    "createdTime": "2026-07-22T12:00:00Z",
    "modifiedTime": "2026-07-22T12:00:00Z",
    "sha256": "64位十六进制摘要",
    "hashScope": "generated_file_binary"
  },
  "sourceMetadata": [
    {
      "name": "source.pdf",
      "parsedTextChars": 1000,
      "parsedTextBytes": 1234,
      "parsedTextSha256": "64位十六进制摘要",
      "hashScope": "parsed_text_utf8",
      "originalBinarySizeBytes": null,
      "originalBinaryModifiedTime": null,
      "originalBinarySha256": null,
      "originalBinaryMetadataStatus": "unavailable_from_fastgpt_readFiles"
    }
  ]
}
```

## 元数据真实性要求

- `generated_file_binary` 必须针对服务实际生成并供下载的二进制文件计算。
- `parsed_text_utf8` 仅代表 FastGPT 提取正文的 UTF-8 字节，不得称为原文件哈希。
- 未取得源二进制时，源大小、修改时间和 SHA-256 必须为 `null` 并说明不可用。

## 状态

- `modified_original_layout`：确实在原结构上完成局部修改并保留主要排版。
- `rebuilt_new_file`：依据最终正文重建新文件，可能改变原排版。
- `source_text_fallback_new_file`：修订不可用，创建新文件写入可提取源正文并标记失败。
- `needs_ocr`：扫描、加密、损坏或无法提取正文，不能可信修改。

服务不得覆盖源文件，也不得在没有可靠正文/OCR/视觉证据时编造内容、元数据或下载链接。
