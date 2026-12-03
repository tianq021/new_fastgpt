# 文件与文档助手 V4（稳健分支版）

主文件：`document_file_workflow_v4_resilient.json`

这一版针对运行截图中的问题做了两项核心调整：

1. 简单、明确的“把 A 改成 B”任务使用代码确定性识别，直接生成任务规格，不再调用“任务规格 AI”。例如“把保险人改成王丽”会被识别为指定替换。
2. 完整性校验每次只返回一个最高优先级根因，不再把上传、解析、OCR、任务类型和替换内容等依赖问题一次性全部列出。

## 分支逻辑

```text
开始
  -> 按意图选择功能
     -> 图片分析：直接走视觉节点
     -> 元数据 / 数据 / 检查 / 修改：解析文件一次
        -> 元数据：只输出元数据
        -> 数据：只运行数据指标代码
        -> 检查：只运行检查 AI
        -> 修改：
           -> 能识别“把 A 改成 B”
              -> 跳过任务规格 AI
           -> 复杂改写任务
              -> 运行任务规格 AI
           -> 单一优先级校验
              -> 可执行：编辑、复核、生成新文件
              -> 不可执行：只提示当前根因
```

## 截图案例的预期行为

输入文件：`实习责任保险.pdf`

任务：`把保险人改成王丽`

- 若 PDF 已解析出文字：任务直接通过校验，进入编辑和复核。
- 若 PDF 是扫描版且没有正文：只返回“需要 OCR/高级 PDF 解析”。任务本身仍保留，不会再问任务类型或“把什么改成什么”。
- 若界面有附件但工作流未收到文件链接：只提示检查 `流程开始.userFiles` 和 `解析上传文档.fileUrlList`。
- 若平台解析文件报错：只提示查看“解析上传文档”的完整响应。
- 若复杂任务的 AI 没返回有效 JSON：明确说明这是流程或模型输出问题，不要求用户重复描述任务。

## 根因优先级

V4 按以下顺序只报告一个阻塞项：

1. `upload_not_received`：工作流没有收到上传链接。
2. `file_parse_error`：平台读取文件失败。
3. `task_spec_invalid`：复杂任务规格不是有效 JSON。
4. `ocr_required`：文件已收到，但没有可修改正文。
5. `task_type_missing`：复杂任务类型仍不明确。
6. `primary_file_missing`：上传多个文件但没有指定主文件。
7. `replacement_missing`：指定替换缺少旧值或新值。
8. `rewrite_instruction_missing`：改写任务缺少范围或要求。

## 若仍异常，需要的三段信息

优先提供以下节点的“完整响应”，不用重新描述同一个修改任务：

1. `解析上传文档`：确认 `fileUrlList`、文件名、URL 和解析正文是否存在。
2. `文件与元数据预检`：确认 `uploadDetected`、`uploadCount`、`parseError`、`contentAvailability`、`scanWarning`。
3. `复杂任务：任务规格 AI`：仅复杂任务需要，确认是否返回完整 JSON；简单“把 A 改成 B”不会执行此节点。

若第一项没有文件 URL，还应同时提供 `流程开始` 节点中的 `userFiles`。

## PDF 修改边界

- 文字版 PDF：当前参考流程可提取正文并重建一个新的 PDF。
- 扫描版 PDF：需要先接入 OCR，识别成功后再修改。
- 固定表单或保险单：若必须保持原坐标、字体和版式，需要文档服务支持 PDF 表单字段编辑或坐标覆盖；否则只能生成内容等价的新文件。
- 加密、损坏、权限受限或解析器不支持的 PDF：不能安全修改。流程会停止；文档服务可采用“新建文件并写入已成功读取的内容”的降级方案，但不得编造未读取内容。
- 所有修改都应生成新文件，不覆盖源文件。

## 导入与配置

1. 在 FastGPT 中导入 `document_file_workflow_v4_resilient.json`。
2. 为问题分类和各 AI 节点选择当前环境可用的模型；JSON 中模型 ID 保持为空，避免绑定另一套环境的模型。
3. 若要生成可下载的 PDF、DOCX 等二进制文件，配置文档服务地址和令牌。未配置时流程只返回修改后的正文、变更记录、质量检查和元数据，不会伪造下载链接。
4. 扫描 PDF 需要在文件解析环节启用 OCR 或替换为支持 OCR 的解析服务。

## 验证

```powershell
node tools\validate_fastgpt_workflow.js new_test_json\document_file_workflow_v4_resilient.json
node new_test_json\validate_document_file_workflow_v4_resilient.js
```

专项验证覆盖：

- 文字版 PDF 的“把保险人改成王丽”直接就绪。
- 简单替换路径不执行任务规格 AI。
- 复杂修改路径仍执行任务规格 AI。
- 扫描 PDF 只返回 `ocr_required`。
- 上传链路丢失只返回 `upload_not_received`。
- 解析失败只返回 `file_parse_error`。
- AI 非 JSON 只返回 `task_spec_invalid`。
