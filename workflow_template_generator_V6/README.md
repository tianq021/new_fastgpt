# FastGPT 工作流模板生成器 V6 设计

## 目标

V6 的目标是把 FastGPT 工作流生成器从“规则提示”升级为“真实节点模板驱动”。

也就是说，后面的 AI 不再凭经验写节点，也不只看文字规则，而是先读取内置的真实节点代码和节点 JSON 模板，再根据用户需求选择、复制、改写这些模板，最后生成可导入 FastGPT 的完整工作流 JSON。

V6 的核心由三部分组成：

1. 真实的节点代码和节点 JSON 模板。
2. 全局分析 AI，负责判断用户需求需要哪些节点、变量、连线和输出结构。
3. AI 检查与修复闭环，负责检查生成结果是否偏离真实模板。

## 工作边界

1. 只能在 `workflow_template_generator_V6/` 内新建、修改和整理文件。
2. `FastGPT-main/` 是平台源码依据，只能读取、对照和总结，不能修改。
3. V2、V3、V4、V5 目录只作为历史参考，不直接覆盖。
4. `new_fastgpt_clean_core/`、`fastgpt_发布包/` 只作为只读参考。
5. V6 产物必须服务于一个目标：让 AI 依据真实节点模板生成工作流 JSON。

## V6 和 V5 的区别

V5 的重点是把规则、提示词和资料包写进文本拼接节点，让 AI 根据资料生成 JSON。

V6 的重点是把“真实节点模板”作为第一资料源，让 AI 先做全局分析，再按节点模板填空生成。

简单说：

- V5：规则资料包驱动。
- V6：真实节点模板 + 全局分析 + AI 检查驱动。

## 总体流程

推荐工作流结构：

```text
workflowStart
-> text_node_template_catalog
-> text_global_rules
-> global_analysis_ai
-> text_selected_node_templates
-> generate_workflow_ai
-> check_workflow_ai
-> repair_workflow_ai
-> final_normalize_code
-> answerNode
```

流程说明：

1. `workflowStart` 接收用户需求。
2. `text_node_template_catalog` 提供节点模板目录。
3. `text_global_rules` 提供全局规则，包括顶层结构、变量引用、连线、禁止项。
4. `global_analysis_ai` 分析用户需求，输出需要哪些节点、每个节点作用、变量流向和最终输出。
5. `text_selected_node_templates` 拼接本次需要的真实节点模板。
6. `generate_workflow_ai` 只能根据分析结果和真实模板生成完整 JSON。
7. `check_workflow_ai` 检查 JSON 是否真实、完整、可导入。
8. `repair_workflow_ai` 根据检查结果修复。
9. `final_normalize_code` 清理 Markdown、格式化 JSON、统一变量引用。
10. `answerNode` 输出最终工作流 JSON。

## 资料包分层

V6 建议把文本拼接资料分为 5 层。

### 1. 节点目录包

节点目录包只写每个节点能做什么，不放完整模板。

示例：

```text
workflowStart：所有普通工作流入口，接收 userChatInput，可选 userFiles。
textEditor：文本拼接，把固定文本和变量引用拼成 system_text。
chatNode：AI 对话，输入 userChatInput，输出 answerText。
code：运行 JS/Python，返回对象字段作为动态输出。
answerNode：最终回复，输入 text，无输出。
ifElseNode：条件判断，输出 ifElseResult，分支使用 source-IF/source-ELSE。
readFiles：读取用户上传文件，输出 system_text。
formInput：表单输入，输出 formInputResult 或字段值。
```

### 2. 全局规则包

全局规则包写所有节点都必须遵守的规则。

```text
顶层必须包含 nodes、edges、chatConfig。
nodes 必须是数组。
edges 必须是数组。
普通工作流必须包含 workflowStart 和 answerNode。
节点必须使用 nodeId。
inputs 和 outputs 必须是数组。
节点运行配置必须写在 inputs 数组项中。
禁止把 codeType、code、model、systemPrompt 写在节点根对象上。
普通连线 sourceHandle 使用 实际源节点ID-source-right。
普通连线 targetHandle 使用 实际目标节点ID-target-left。
变量引用使用 {{$nodeId.outputKey$}}。
answerNode.text 不能留空。
不要编造模型、知识库 ID、Webhook、Token、API Key。
```

### 3. 真实节点模板包

真实节点模板包是 V6 的核心。这里必须放可复制的真实 JSON 节点结构。

每个节点模板必须包含：

- 节点用途
- 可修改字段
- 禁止修改字段
- 完整 JSON 模板
- 常见错误

### 4. 场景模板包

场景模板包描述多个节点如何组合。

例如：

```text
随机数 JSON 输出：
workflowStart -> code -> answerNode

文件上传总结：
workflowStart -> readFiles -> textEditor -> chatNode -> answerNode

AI 生成 JSON：
workflowStart -> textEditor 资料包 -> chatNode 生成 -> chatNode 检查 -> chatNode 修复 -> answerNode
```

### 5. 检查规则包

检查规则包给检查 AI 使用，专门识别伪结构。

```text
检查 code 节点是否把 codeType/code 写在根层。
检查 edges.sourceHandle 是否误写为输出 key。
检查 edges.targetHandle 是否误写为输入 key。
检查 textEditor.value 是否存在未转义 JSON 字符串。
检查 answerNode.text 是否为空。
检查 chatNode.model 是否为空；如果为空，标记为需要用户导入后配置。
检查节点输出字段是否被下游引用但未在 outputs 声明。
```

## 真实节点模板示例

下面模板是 V6 应该内置进文本拼接节点的形式。注意：模板文本里应该尽量避免让 AI 抄错转义。

### workflowStart

```json
{
  "nodeId": "start",
  "name": "流程开始",
  "avatar": "core/workflow/template/workflowStart",
  "flowNodeType": "workflowStart",
  "position": { "x": 800, "y": -300 },
  "version": "481",
  "inputs": [
    {
      "key": "userChatInput",
      "renderTypeList": ["reference", "textarea"],
      "valueType": "string",
      "label": "workflow:user_question",
      "required": true
    }
  ],
  "outputs": [
    {
      "id": "userChatInput",
      "key": "userChatInput",
      "type": "static",
      "valueType": "string"
    }
  ]
}
```

### code

代码节点是真正写 JS/Python 的节点。

关键规则：

- `flowNodeType` 必须是 `code`。
- `codeType` 必须写在 `inputs` 数组里。
- `code` 必须写在 `inputs` 数组里。
- `main` 必须返回对象。
- 返回对象里的字段必须在 `outputs` 中声明。

```json
{
  "nodeId": "generate_random",
  "name": "生成随机数",
  "avatar": "core/workflow/template/codeRun",
  "flowNodeType": "code",
  "showStatus": true,
  "position": { "x": 1200, "y": -300 },
  "inputs": [
    {
      "key": "system_addInputParam",
      "renderTypeList": ["addInputParam"],
      "valueType": "dynamic",
      "label": "",
      "required": false
    },
    {
      "key": "codeType",
      "renderTypeList": ["hidden"],
      "label": "",
      "valueType": "string",
      "value": "js"
    },
    {
      "key": "code",
      "renderTypeList": ["custom"],
      "label": "",
      "valueType": "string",
      "value": "function main(params) {\n  return {\n    jsonText: JSON.stringify({ random_number: Math.random() })\n  };\n}"
    }
  ],
  "outputs": [
    {
      "id": "system_addOutputParam",
      "key": "system_addOutputParam",
      "type": "dynamic",
      "valueType": "dynamic",
      "label": ""
    },
    {
      "id": "system_rawResponse",
      "key": "system_rawResponse",
      "type": "static",
      "valueType": "object",
      "label": "system_rawResponse"
    },
    {
      "id": "jsonText",
      "key": "jsonText",
      "type": "dynamic",
      "valueType": "string",
      "label": "jsonText"
    },
    {
      "id": "error",
      "key": "error",
      "type": "error",
      "valueType": "string",
      "label": "error"
    }
  ],
  "catchError": false
}
```

这个写法避免了 `textEditor` 拼 JSON 字符串时的二次转义问题。

最终回复直接引用：

```text
{{$generate_random.jsonText$}}
```

### textEditor

文本拼接节点适合拼普通提示词、资料包、用户输入，不优先用于拼复杂 JSON 字符串。

```json
{
  "nodeId": "text_prompt",
  "name": "提示词拼接",
  "avatar": "core/workflow/template/textConcat",
  "flowNodeType": "textEditor",
  "position": { "x": 1200, "y": -100 },
  "inputs": [
    {
      "key": "system_textareaInput",
      "renderTypeList": ["textarea"],
      "valueType": "string",
      "required": true,
      "label": "workflow:concatenation_text",
      "value": "用户需求：{{$start.userChatInput$}}"
    }
  ],
  "outputs": [
    {
      "id": "system_text",
      "key": "system_text",
      "label": "workflow:concatenation_result",
      "type": "static",
      "valueType": "string"
    }
  ]
}
```

### chatNode

AI 节点负责生成、检查或修复文本。

```json
{
  "nodeId": "generate_ai",
  "name": "生成 AI",
  "avatar": "core/workflow/template/aiChat",
  "flowNodeType": "chatNode",
  "showStatus": true,
  "position": { "x": 1800, "y": -300 },
  "version": "4.9.7",
  "inputs": [
    {
      "key": "model",
      "renderTypeList": ["settingLLMModel", "reference"],
      "label": "common:core.module.input.label.aiModel",
      "valueType": "string"
    },
    {
      "key": "temperature",
      "renderTypeList": ["hidden"],
      "label": "",
      "valueType": "number",
      "value": 0
    },
    {
      "key": "isResponseAnswerText",
      "renderTypeList": ["hidden"],
      "label": "",
      "value": true,
      "valueType": "boolean"
    },
    {
      "key": "systemPrompt",
      "renderTypeList": ["textarea", "reference"],
      "valueType": "string",
      "label": "common:core.ai.Prompt",
      "value": "只输出 JSON，不要 Markdown，不要解释。"
    },
    {
      "key": "history",
      "renderTypeList": ["numberInput", "reference"],
      "valueType": "chatHistory",
      "label": "common:core.module.input.label.chat history",
      "required": true,
      "value": 0
    },
    {
      "key": "userChatInput",
      "renderTypeList": ["reference", "textarea"],
      "valueType": "string",
      "label": "workflow:user_question",
      "required": true,
      "value": ["text_prompt", "system_text"]
    }
  ],
  "outputs": [
    {
      "id": "history",
      "key": "history",
      "type": "static",
      "valueType": "chatHistory"
    },
    {
      "id": "answerText",
      "key": "answerText",
      "type": "static",
      "valueType": "string"
    },
    {
      "id": "system_error_text",
      "key": "system_error_text",
      "type": "error",
      "valueType": "string"
    }
  ]
}
```

### answerNode

```json
{
  "nodeId": "answer",
  "name": "指定回复",
  "avatar": "core/workflow/template/reply",
  "flowNodeType": "answerNode",
  "position": { "x": 2400, "y": -300 },
  "inputs": [
    {
      "key": "text",
      "renderTypeList": ["textarea", "reference"],
      "valueType": "any",
      "required": true,
      "isRichText": false,
      "maxLength": 100000,
      "value": "{{$generate_ai.answerText$}}"
    }
  ],
  "outputs": []
}
```

## 连线规则

普通节点连线：

```json
{
  "source": "start",
  "target": "generate_random",
  "sourceHandle": "start-source-right",
  "targetHandle": "generate_random-target-left"
}
```

不要这样写：

```json
{
  "source": "generate_random",
  "target": "answer",
  "sourceHandle": "jsonText",
  "targetHandle": "text"
}
```

原因：`sourceHandle` 和 `targetHandle` 是画布桩位，不是变量名。

变量引用应该写在节点输入里：

```json
{
  "key": "text",
  "value": "{{$generate_random.jsonText$}}"
}
```

## 全局分析 AI

全局分析 AI 不生成最终工作流 JSON，只输出分析结果。

输入：

```text
用户需求
节点目录
全局规则
```

输出：

```json
{
  "taskType": "random_json_output",
  "requiredNodes": ["workflowStart", "code", "answerNode"],
  "nodePlan": [
    {
      "nodeId": "start",
      "flowNodeType": "workflowStart",
      "purpose": "接收用户请求"
    },
    {
      "nodeId": "generate_random",
      "flowNodeType": "code",
      "purpose": "生成随机数并返回 JSON 字符串",
      "outputs": ["jsonText"]
    },
    {
      "nodeId": "answer",
      "flowNodeType": "answerNode",
      "purpose": "输出 jsonText"
    }
  ],
  "edges": [
    "start -> generate_random",
    "generate_random -> answer"
  ],
  "finalOutput": "{{$generate_random.jsonText$}}",
  "notes": [
    "不使用 textEditor 拼 JSON，避免转义错误",
    "code 节点必须声明 jsonText 输出"
  ]
}
```

## 生成 AI

生成 AI 的职责：

1. 读取全局分析结果。
2. 读取被选中的真实节点模板。
3. 按模板复制节点结构。
4. 只改必要字段。
5. 输出完整 JSON。

生成 AI 的硬提示词：

```text
你只能使用资料包中的真实节点模板生成工作流。
不要凭空发明节点字段。
不要把代码节点配置写到根层。
不要把变量名写到 edges.sourceHandle 或 edges.targetHandle。
如果需要输出 JSON 字符串，优先使用 code 节点 JSON.stringify，避免 textEditor 二次转义。
只输出完整 JSON 对象。
```

## AI 检查

检查 AI 必须输出固定结构：

```json
{
  "pass": false,
  "errors": [
    {
      "level": "fatal",
      "nodeId": "generate_random",
      "message": "codeType 写在节点根层，必须放到 inputs 数组"
    }
  ],
  "repairHints": [
    "移动 codeType/code 到 inputs",
    "把 answer.text 改为 {{$generate_random.jsonText$}}"
  ]
}
```

检查重点：

1. 顶层是否有 `nodes`、`edges`、`chatConfig`。
2. 是否有 `workflowStart`。
3. 是否有 `answerNode`。
4. `inputs`、`outputs` 是否是数组。
5. `code` 节点的 `codeType`、`code` 是否在 `inputs` 中。
6. `code` 返回字段是否在 `outputs` 中声明。
7. `answerNode.text` 是否为空。
8. 普通连线 handle 是否使用 `nodeId-source-right` 和 `nodeId-target-left`。
9. 是否把变量名写进 `sourceHandle` 或 `targetHandle`。
10. 是否存在 JSON 字符串转义错误。
11. 是否存在伪节点类型，例如 `flowNodeType: ai`。
12. 是否编造模型、知识库、Webhook、Token。

## 修复 AI

修复 AI 只做结构修复，不改变用户需求。

修复规则：

```text
如果 codeType/code 在根层，移动到 inputs。
如果 code 返回字段未声明 outputs，补 outputs。
如果 answerNode.text 为空，引用最终输出。
如果 sourceHandle/targetHandle 写成变量名，改成画布桩位。
如果 textEditor 拼 JSON 字符串有转义风险，优先改为 code 节点 JSON.stringify 输出。
```

## V6 的关键原则

1. 真实模板优先，文字规则其次。
2. AI 只能按模板填空，不允许自由造节点。
3. 复杂 JSON 字符串不要交给 textEditor 拼，优先交给 code 节点生成。
4. 连线只表示执行流，变量引用写在输入值里。
5. 检查 AI 必须检查结构问题、引用问题、转义问题。
6. 修复 AI 必须输出完整工作流 JSON，而不是补丁片段。

## 后续待做

1. 从 `FastGPT-main/` 继续提取更多真实节点模板。
2. 为每类节点拆分独立资料包。
3. 设计 V6 的实际工作流 JSON。
4. 增加专门的转义检查包。
5. 增加场景样例包，例如随机数 JSON、文件上传总结、表单收集、判断分支、代码格式化。
