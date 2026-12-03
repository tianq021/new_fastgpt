# FastGPT V2 参考文件/文档生成服务

该服务独立于 `FastGPT-main`，不修改平台源码，也不覆盖用户源文件。它接收 V2 工作流的终审正文，创建新文件并返回下载链接和可验证元数据。

## 能力

- PDF：重建新的文字型 PDF，不做原位对象编辑。
- DOCX：重建新的 Word 文件，不保证保留复杂排版、批注、修订、宏、签名或表单。
- 文本/数据/代码：创建 UTF-8 的 MD、TXT、CSV、TSV、JSON、HTML、XML、YAML、JS、TS、PY、SQL 或 LOG 文件。
- 扫描 PDF：服务本身不含 OCR；没有可靠正文时拒绝生成。
- 降级：终审正文为空但有已解析源正文时，创建带“修改未完成”说明的新文件。
- 元数据：返回生成文件的名称、MIME、大小、创建/修改时间和二进制 SHA-256；对源解析文本返回 UTF-8 字节数和 SHA-256。

源文件二进制大小、时间和 SHA-256 不会从 URL 猜测。FastGPT `readFiles` 未提供这些字段时，响应会明确标为 `unavailable_from_fastgpt_readFiles`。

## 启动

使用 Codex/项目提供的 Python 或你自己的隔离环境：

```powershell
python -m pip install -r document_service_reference\requirements.txt
$env:DOCUMENT_SERVICE_TOKEN = "replace-with-a-random-token"
$env:DOCUMENT_SERVICE_PUBLIC_BASE_URL = "https://documents.example.com"
python document_service_reference\document_service.py
```

可选配置：

```text
DOCUMENT_SERVICE_HOST=0.0.0.0
DOCUMENT_SERVICE_PORT=8010
DOCUMENT_SERVICE_OUTPUT_DIR=绝对输出目录
DOCUMENT_SERVICE_MAX_REQUEST_MB=6
```

生产环境应放在 HTTPS 反向代理之后，并设置随机令牌、请求大小限制、访问日志、下载鉴权、文件过期清理和域名访问控制。

FastGPT 代码沙盒默认禁止访问本机、`127.0.0.1` 和内网地址，因此通常需要可从沙盒访问的公网 HTTPS 地址。不要为了方便关闭 SSRF 防护。

## 工作流配置

编辑“文档生成服务配置”节点：

```text
DOCUMENT_SERVICE_URL=https://documents.example.com/v1/documents/render
DOCUMENT_SERVICE_TOKEN=replace-with-a-random-token
```

不要把生产密钥写进公开分享的工作流 JSON。

## 明确不支持

- 原位 PDF 图层/坐标级编辑、签名或印章保真。
- 精确保留 Word 复杂样式和修订结构。
- XLSX 公式、样式、隐藏表、合并单元格或图表对象修改。
- 图片像素级编辑、OCR 或代码执行。

这些能力可以在同一接口契约下替换为更专业的文档、表格、OCR 或图片服务。
