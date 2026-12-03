# 文件与文档助手 V5（FastGPT 运行时修复版）

主文件：`document_file_workflow_v5_runtime_fixed.json`

V5 根据 FastGPT 实际运行详情重做。V4 的主要故障并不是附件上传失败，而是代码节点输入缺少 `canEdit: true`，导致 FastGPT 只向代码沙箱传递空对象 `{}`。

## V5 修复内容

### 1. 修复全部代码节点的真实输入

FastGPT 会把 `canEdit: true` 的输入包装进 `system_addInputParam`，并将该对象作为 `main(params)` 的参数。V5 已为全部 8 个代码节点的业务输入增加该标记，包括：

- 文件与元数据预检
- 数据指标分析
- 简单替换或字段值修改识别
- 任务规格选择
- 单一优先级完整性校验
- 修改结果提取
- 文档服务交付
- 最终响应生成

导入 V5 后，在运行详情中打开“文件与元数据预检”，其“自定义输入”不应再是 `{}`，而应包含：

```json
{
  "rawFiles": ["来自解析上传文档的原始文件对象"],
  "uploadedFileUrls": ["来自流程开始的文件 URL"],
  "combinedText": "解析正文",
  "userInstruction": "用户当前任务"
}
```

### 2. 增加字段值修改解析

以下指令会直接识别，不再运行“复杂任务：任务规格 AI”：

```text
将“保险人”字段当前的值改为“王丽”，保留字段名称、原始排版和其他内容，生成新的 PDF
```

确定性任务规格为：

- 操作：`targeted_replace`
- 目标类型：`field_value`
- 字段名称：`保险人`
- 新值：`王丽`
- 输出格式：`pdf`
- 排版要求：`required`
- 规则：保留“保险人”字段标签，只修改它对应的值

普通短句“把保险人改成王丽”仍然支持。

### 3. 启用高级 PDF 解析开关

`chatConfig.fileSelectConfig.customPdfParse` 已设置为 `true`。

- 平台已经配置自定义 PDF、TextIn 或 Doc2X 服务时，会尝试高级解析/OCR。
- 平台没有配置时，FastGPT 会自动回退到系统解析器。
- 回退后正文仍为空时，V5 返回唯一阻塞项 `ocr_required`，不会误报附件丢失，也不会重复询问任务类型。

该开关不会自动安装 OCR 服务。

## 实习责任保险 PDF 的预期结果

当前实测解析预览为：

```text
File: 实习责任保险_j0LQCW.pdf
<Content>

</Content>
```

这表示文件 URL 已收到，但没有提取到正文。

导入 V5 后：

1. 文件预检应显示 `fileCount=1`、`uploadDetected=true`、`scanSuspected=true`。
2. 字段修改识别应显示 `simpleMatch=true`。
3. “是否跳过任务规格 AI”应返回 `IF`。
4. 完整性校验应只返回 `ocr_required`。
5. OCR 成功并取得正文后，文字版流程才会进入编辑、复核和交付。

## PDF 能力边界

- 文字版 PDF：可根据解析正文修改并生成新文件。
- 扫描 PDF：必须先 OCR；没有识别正文时禁止编造修改结果。
- 固定保险表单：若要求保持原坐标、字体和版式，需要文档服务支持 PDF 表单字段或坐标覆盖。
- 当前参考交付服务未配置时，只能返回可写入新文件的内容、修改清单和复核结果，不能伪造下载链接。
- 所有修改生成新文件，不覆盖源文件。

## 导入步骤

1. 新建一个 FastGPT 应用并导入 `document_file_workflow_v5_runtime_fixed.json`，避免旧应用保留 V4 节点配置。
2. 为问题分类和 AI 节点选择当前平台可用模型。
3. 保存并发布后重新开始一次新对话，再上传 PDF。
4. 查看“文件与元数据预检”的自定义输入，确认不再是 `{}`。
5. 如需扫描 PDF，确认平台全局高级 PDF/OCR 服务已经配置。
6. 如需生成可下载 PDF/DOCX，配置工作流中的文档服务地址和令牌。

## 验证

```powershell
node tools\validate_fastgpt_workflow.js new_test_json\document_file_workflow_v5_runtime_fixed.json
node new_test_json\validate_document_file_workflow_v5_runtime_fixed.js
```

专项验证器模拟 FastGPT 源码中的真实行为：只有 `canEdit: true` 的输入才会进入 `main(params)`。验证范围包括：

- 8 个代码节点全部符合运行时输入规则。
- 文件预检实际收到 4 个输入字段。
- 截图中的完整字段修改指令被正确解析。
- 空正文扫描 PDF 返回 `ocr_required`。
- 文字版 PDF 通过完整性校验。
- 简单任务绕过任务规格 AI。
- 复杂任务仍然使用任务规格 AI。
- 删除 `canEdit` 后会复现 V4 的空输入故障。
