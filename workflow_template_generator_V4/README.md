# FastGPT 工作流模板生成器

## 最终定位

`workflow_template_generator_V4` 是当前主线生成工作流 JSON 的源码目录；V3 保留为稳定备份。

目录只保留三个文件：

- `build_workflow_template_generator.py`：唯一源码，用 FastGPT 主分支源码和已测 JSON 参考生成工作流模板生成器。
- `fastgpt_workflow_template_generator.json`：唯一总工作流 JSON，可导入 FastGPT 使用。
- `README.md`：唯一总文档，记录目标、转向原因、实现思路和使用方式。

## 研究方向转变

### 之前的方向

最早的目标是让 AI 直接生成完整业务工作流，甚至尽量把模型、提示词、Webhook、数据库、插件、输出字段等内容一次性写进去。

这个方向的问题是：

- 工作流最难的不是“搭出来”，而是搭得快、稳、清晰。
- AI 容易编造模型 ID、知识库 ID、Webhook、Token、数据库配置和插件 ID。
- AI 容易把 FastGPT 节点结构写错，例如把 `id` 当成 `nodeId`，把 `chatNode` 写成不存在的节点类型，或把 `inputs/outputs` 写成对象。
- AI 容易把变量引用写成错误格式，例如 `{{chatNode.answerText}}`，导入后会原样显示文本。
- 一次性生成完整业务流不可控，后续排错成本高。

### 当前方向

现在目标改为：让 AI 生成一个完整、可导入、结构清晰的 FastGPT 工作流模板。

模板负责搭好：

- 节点类型
- 节点命名
- 节点输入输出
- 节点连线
- 基础 `chatConfig`
- 变量引用
- 导入后填写说明
- 对模糊需求先澄清，不强行生成

用户导入后自己填写：

- 实际模型
- 业务提示词
- 知识库或数据集
- Webhook
- 数据库连接
- 插件和工具配置
- API Key、Token、secret
- 表单字段、输出字段和判断条件

一句话：AI 做模板工程师，人做业务配置者。

## 为什么只保留这一版

之前有三条尝试路线：

1. `scripts`：把旧文档、模板和示例打包成规则资源，让 AI 直接生成完整 JSON。
2. `split_ai_workflow`：把生成拆成 nodes、edges、chatConfig 三段，再合并。
3. `source_node_template_workflow`：基于 FastGPT 主分支源码节点模板，让 AI 先选节点，再生成模板。

最终保留第三条路线，因为它最接近 FastGPT 底层：

- 节点类型来自 `FlowNodeTypeEnum`。
- 输入 key 来自 `NodeInputKeyEnum` 或源码模板。
- 输出 key 来自 `NodeOutputKeyEnum` 或源码模板。
- 画布节点按 `StoreNodeItemType` 生成。
- 连线按 `StoreEdgeItemType` 生成。
- 导入结构参考 `parseWorkflowLikeImportConfig`。

旧的 `scripts`、`split_ai_workflow`、`source_node_template_workflow` 已不再作为最终入口；它们的有效思路已经合并到当前唯一源码中。

## V4：全节点源码引用版

V3 保留为稳定版；V4 在 V3 的基础上把源码引用范围扩展到 FastGPT workflow 下的核心类型、枚举、输入输出定义，以及 `template/system` 目录中的所有 `.ts/.tsx` 节点模板文件。

V4 的目标不是让模型盲目生成所有复杂节点，而是让模型在需要时能查到所有源码节点模板，再按需求选择最少、最清晰的节点组合。

为了避免工作流 JSON 过大导致平台能保存但进入页面卡住，V4 不再把每个源码文件全文塞进节点，而是内置全节点源码轻量索引：保留文件路径、首尾关键定义和节点选择规则。完整源码仍以 `FastGPT-main` 为依据。

当前 V4 自动引用：

- workflow 核心枚举、类型、输入输出定义。
- `template/system` 下所有系统节点模板源码。
- 导入解析逻辑 `appTemplateParse.ts`。
- 已测 JSON 模板参考。

因此 V4 可覆盖 `FlowNodeTypeEnum` 中大多数可由源码模板描述的节点，包括常用节点、知识库节点、分类/抽取节点、工具节点、HTTP 节点、Agent 节点、插件/应用节点、循环和并行节点等。对于源码中标记为废弃、容器内部子节点或需要平台上下文自动生成的节点，仍要求模型谨慎使用，只有需求明确且源码模板支持时才生成。

## 工作流生成链路

```text
workflowStart
-> 需求澄清输入文本拼接
-> 需求澄清 AI
-> 解析澄清结果
-> 需求是否足够明确
   -> 不明确：返回澄清问题
   -> 明确：继续生成模板
-> 源码节点目录文本拼接
-> 节点选择 AI
-> 源码节点模板库文本拼接
-> 已测 JSON 模板参考文本拼接
-> nodes 生成 AI
-> edges 生成 AI
-> chatConfig 生成 AI
-> 代码节点合并完整 JSON
-> 检查 AI
-> 修复 AI
-> 最终变量引用归一化
-> 指定回复输出模板 JSON
```

核心思想是先判断节点，再生成结构，最后统一检查和修复。

## 需求澄清闸门

如果用户输入不明意义的要求，例如“做个自动化”“弄个工作流”“帮我搭一个”，后续模型会被迫猜测节点和输出，容易生成不严谨 JSON。

因此当前版本在生成前新增了三步：

1. `需求澄清 AI`：判断需求是否足够明确，并把口语化需求改写成结构化生成任务。
2. `解析澄清结果`：把澄清 AI 的 JSON 结果解析成 `canGenerateText`、`normalizedRequirement`、`clarificationQuestion`。
3. `需求是否足够明确`：如果 `canGenerateText=false`，直接返回澄清问题；如果为 `true`，才进入节点选择和 JSON 生成。

澄清节点只判断模板生成条件，不要求用户提前提供模型、知识库 ID、Webhook、数据库连接、Token 或业务密钥。这些内容仍然由用户导入后填写。

## 变量引用规则

FastGPT 文本输入里的变量引用必须带 `$`：

```text
{{$nodeId.outputKey$}}
```

错误格式：

```text
{{nodeId.outputKey}}
```

本工作流做了三层处理：

1. `nodes 生成 AI` 的提示词要求所有变量引用使用 `{{$nodeId.outputKey$}}`。
2. `检查 AI` 和 `修复 AI` 会把 `{{nodeId.outputKey}}` 识别为错误格式。
3. `最终变量引用归一化` 代码节点会在最终输出前兜底修正，把遗漏的 `{{node.output}}` 统一改成 `{{$node.output$}}`。

最终输出节点引用：

```text
{{$final_normalize_workflow_json.normalizedJsonText$}}
```

这样可以避免修复模型最后一步又把 `$` 符号丢掉。

## 底层依据

FastGPT 源码中关键结构是：

- `FlowNodeTypeEnum`：所有合法节点类型。
- `NodeInputKeyEnum`：合法输入 key。
- `NodeOutputKeyEnum`：合法输出 key。
- `FlowNodeTemplateType`：源码节点模板类型。
- `StoreNodeItemType`：真正存储/导入的画布节点类型。
- `StoreEdgeItemType`：导入连线类型。
- `parseWorkflowLikeImportConfig`：导入普通 workflow 时要求存在 `workflowStart`。

因此本方案要求 AI 输出的是 `StoreNodeItemType[]`，不是源码 `FlowNodeTemplateType[]` 原样。

## 内置源码文件

- `FastGPT-main/packages/global/core/workflow/node/constant.ts`
- `FastGPT-main/packages/global/core/workflow/node/agent/constants.ts`
- `FastGPT-main/packages/global/core/workflow/constants.ts`
- `FastGPT-main/packages/global/core/workflow/utils.ts`
- `FastGPT-main/packages/global/core/workflow/type/node.ts`
- `FastGPT-main/packages/global/core/workflow/type/edge.ts`
- `FastGPT-main/packages/global/core/workflow/type/io.ts`
- `FastGPT-main/packages/global/core/workflow/type/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/constants.ts`
- `FastGPT-main/packages/global/core/workflow/template/input.ts`
- `FastGPT-main/packages/global/core/workflow/template/output.ts`
- `FastGPT-main/packages/global/core/workflow/template/tip.ts`
- `FastGPT-main/projects/app/src/pageComponents/dashboard/agent/utils/appTemplateParse.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/abandoned/loop/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/abandoned/runApp/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/abandoned/runApp/type.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/agent/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/aiChat/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/aiChat/type.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/assignedAnswer.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/classifyQuestion/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/classifyQuestion/type.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/comment.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/contextExtract/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/contextExtract/type.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/customFeedback.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/datasetConcat.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/datasetSearch.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/emptyNode.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/http468.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/ifElse/constant.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/ifElse/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/ifElse/type.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/interactive/constants.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/interactive/formInput.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/interactive/type.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/interactive/userSelect.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/loop/loopEnd.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/loop/loopStart.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/loopRun/loopRun.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/loopRun/loopRunBreak.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/loopRun/loopRunStart.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/parallelRun/parallelRun.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/pluginConfig.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/pluginInput.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/pluginOutput.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/queryExtension.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/readFiles/index.tsx`
- `FastGPT-main/packages/global/core/workflow/template/system/readFiles/type.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/runApp.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/runPlugin.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/runTool.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/runToolSet.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/sandbox/constants.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/sandbox/index.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/stopTool.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/systemConfig.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/textEditor.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/toolCall.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/toolParams.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/variableUpdate/index.tsx`
- `FastGPT-main/packages/global/core/workflow/template/system/variableUpdate/type.ts`
- `FastGPT-main/packages/global/core/workflow/template/system/workflowStart.ts`

## 内置已测 JSON 参考

- `new_fastgpt_clean_core/templates/01_file_upload_summary.json`
- `new_fastgpt_clean_core/templates/02_form_input.json`
- `new_fastgpt_clean_core/templates/03_user_select_branch.json`
- `new_fastgpt_clean_core/templates/04_loop_batch.json`
- `new_fastgpt_clean_core/templates/09_variable_update.json`
- `new_fastgpt_clean_core/templates/10_tool_call_basic.json`

## 使用原则

- 必须先判断节点，再生成 nodes。
- 节点类型只能来自 FastGPT 源码。
- input/output key 优先来自源码枚举和源码模板。
- 变量引用必须使用 FastGPT 文本插值格式：`{{$nodeId.outputKey$}}`。
- 未知资源配置必须留空、`null`、空数组或省略。
- 不编造模型、知识库、Webhook、数据库、插件、Token、API Key。
- 不使用 `REPLACE_ME`、`YOUR_WEBHOOK`、`xxx`、示例链接、假 ID、假 Token。
- 生成结果是模板，不是最终投产业务流。

## 构建方式

在仓库根目录运行：

```powershell
python workflow_template_generator_V4\build_workflow_template_generator.py
```

输出：

```text
workflow_template_generator_V4/fastgpt_workflow_template_generator.json
workflow_template_generator_V4/README.md
```

## 使用方式

1. 运行构建命令生成 `fastgpt_workflow_template_generator.json`。
2. 将该 JSON 导入 FastGPT。
3. 在导入后的生成器工作流中配置模型。
4. 输入你要生成的工作流目标。
5. 生成器输出一个新的完整工作流模板 JSON。
6. 再把生成出的模板 JSON 导入 FastGPT。
7. 按模板说明填写模型、提示词、知识库、Webhook、数据库、工具等核心配置。
