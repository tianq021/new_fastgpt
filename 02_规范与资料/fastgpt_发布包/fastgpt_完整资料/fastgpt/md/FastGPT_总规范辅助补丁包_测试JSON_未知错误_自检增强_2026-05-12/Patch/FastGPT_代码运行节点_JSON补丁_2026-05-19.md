<!--
授权水印 / AUTH WATERMARK
AUTH_ID=A001
BATCH=20260519
SOURCE_ID=Q田-FastGPT-A001-20260519
OWNER=Q田 / @tianq021
PURPOSE=仅供指定接收者用于 AI 辅助分析、学习与工作流生成；请勿二次传播。
-->

# FastGPT 代码运行节点 JSON 补丁

版本：2026-05-19  
用途：用于生成 FastGPT 工作流 JSON 时，避免代码运行节点出现语言不识别、变量引用为空、输出引用错误、批量执行内部节点失效等问题。  
依据：`代码运行补丁1.json`、`代码运行补丁2.json`、`代码运行补丁3.json` 的真实导出结构。

---

## 1. 代码运行节点基础结构

代码运行节点必须使用以下核心字段：

```json
{
  "name": "代码运行",
  "intro": "执行一段简单的脚本代码，通常用于进行复杂的数据处理。",
  "avatar": "core/workflow/template/codeRun",
  "flowNodeType": "code",
  "showStatus": true
}
```

注意：

```text
flowNodeType 必须是 code。
avatar 必须是 core/workflow/template/codeRun。
不要写成 codeRun、python、js、scriptNode、codeRunNode。
```

---

## 2. 语言字段 codeType

代码运行节点通过 `codeType` 选择语言。

### 2.1 JavaScript

```json
{
  "key": "codeType",
  "renderTypeList": ["hidden"],
  "label": "",
  "valueType": "string",
  "value": "js"
}
```

### 2.2 Python

```json
{
  "key": "codeType",
  "renderTypeList": ["hidden"],
  "label": "",
  "valueType": "string",
  "value": "py"
}
```

### 2.3 禁止写法

禁止写：

```json
"value": "python"
```

禁止写：

```json
"value": "Python 3"
```

禁止写：

```json
"value": "javascript"
```

禁止写：

```json
"value": "py3"
```

说明：

```text
任务书或界面里显示“Python 3”，但 JSON 里应写 codeType = py。
界面里显示 JavaScript，JSON 里应写 codeType = js。
```

---

## 3. JS 入口函数写法

JS 代码推荐使用：

```js
function main({ data1, data2 }) {
  return {
    result: data1,
    data2
  };
}
```

单参数示例：

```js
function main({ data1 }) {
  return {
    text: "文本",
    count: 3,
    ok: true,
    list: ["高", "中", "低"],
    rows: [{ name: "技术部", count: 2 }]
  };
}
```

规则：

```text
1. 必须有 function main(...)。
2. 参数名必须对应代码节点 inputs 里的 key。
3. 必须 return 一个对象。
4. 不要直接 return 字符串、数字或数组。
```

---

## 4. Python 入口函数写法

Python 代码推荐使用：

```python
def main(data1, data2):
    return {
        "result": data1,
        "data2": data2
    }
```

单参数示例：

```python
def main(data1):
    return {
        "result": "PY测试成功：" + str(data1)
    }
```

规则：

```text
1. 必须有 def main(...)。
2. 参数名必须对应代码节点 inputs 里的 key。
3. 必须 return 字典对象。
4. 不要默认写 def main(params)，除非已单独测试当前版本支持。
5. 不要把 JS 的对象参数写法照搬到 Python。
```

---

## 5. 输入变量 inputs 规则

代码节点中，`system_addInputParam` 是“添加输入参数”的配置项，不是代码里的真实业务变量。

真实传入代码的变量是后面的自定义输入，例如：

```json
{
  "renderTypeList": ["reference"],
  "valueType": "string",
  "canEdit": true,
  "key": "data1",
  "label": "data1",
  "required": true,
  "value": [
    "上游节点ID",
    "上游输出ID"
  ]
}
```

正确示例：

```json
"value": [
  "448745",
  "userChatInput"
]
```

错误示例：

```json
"value": [
  "448745",
  null
]
```

错误示例：

```json
"value": [
  null
]
```

规则：

```text
1. 输入变量 value 必须引用真实存在的上游输出。
2. 禁止出现 ["节点ID", null]。
3. 禁止出现 [null]。
4. 代码里的变量名必须和 inputs 的 key 一致。
```

---

## 6. 输出变量 outputs 规则

代码中 return 的字段，必须在 outputs 中声明。

### 6.1 JS 代码

```js
function main({ data1 }) {
  return {
    text: "文本",
    count: 3,
    ok: true,
    list: ["高", "中", "低"],
    rows: [{ name: "技术部", count: 2 }]
  };
}
```

### 6.2 对应 outputs

```json
{
  "id": "text_output_id",
  "type": "dynamic",
  "key": "text",
  "label": "text",
  "valueType": "string"
}
```

```json
{
  "id": "count_output_id",
  "type": "dynamic",
  "key": "count",
  "label": "count",
  "valueType": "number"
}
```

```json
{
  "id": "ok_output_id",
  "type": "dynamic",
  "key": "ok",
  "label": "ok",
  "valueType": "boolean"
}
```

```json
{
  "id": "list_output_id",
  "type": "dynamic",
  "key": "list",
  "label": "list",
  "valueType": "arrayString"
}
```

```json
{
  "id": "rows_output_id",
  "type": "dynamic",
  "key": "rows",
  "label": "rows",
  "valueType": "arrayObject"
}
```

规则：

```text
1. return 的 key 必须和 outputs.key 对应。
2. return 的数据类型必须和 outputs.valueType 对应。
3. string 对应字符串。
4. number 对应数字。
5. boolean 对应布尔值。
6. arrayString 对应字符串数组。
7. arrayObject 对应对象数组。
```

---

## 7. 必备系统输出

代码运行节点建议保留以下系统输出：

```json
{
  "id": "system_addOutputParam",
  "key": "system_addOutputParam",
  "type": "dynamic",
  "valueType": "dynamic",
  "description": "将代码中 return 的对象作为输出，传递给后续的节点。变量名需要对应 return 的 key"
}
```

```json
{
  "id": "system_rawResponse",
  "key": "system_rawResponse",
  "label": "完整响应数据",
  "valueType": "object",
  "type": "static"
}
```

```json
{
  "id": "error",
  "key": "error",
  "label": "错误信息",
  "valueType": "string",
  "type": "error"
}
```

---

## 8. 下游引用规则：使用 outputs.id

下游文本模板引用代码运行输出时，应使用：

```text
{{$节点ID.输出ID$}}
```

例如代码节点 ID 为：

```text
bsFYflOLMnvDSFi9
```

输出字段为：

```json
{
  "id": "qLUQfhG0ILRX",
  "key": "text"
}
```

指定回复中应引用：

```text
{{$bsFYflOLMnvDSFi9.qLUQfhG0ILRX$}}
```

不要写：

```text
{{$bsFYflOLMnvDSFi9.text$}}
```

多字段示例：

```text
text
{{$bsFYflOLMnvDSFi9.qLUQfhG0ILRX$}}

count
{{$bsFYflOLMnvDSFi9.gR0mkQpJ4Og8$}}

ok
{{$bsFYflOLMnvDSFi9.lFcWIe$}}

list
{{$bsFYflOLMnvDSFi9.yzNS4J$}}

rows
{{$bsFYflOLMnvDSFi9.zOnMjQ$}}
```

规则：

```text
1. 指定回复、AI提示词、判断器、其他节点引用代码输出时，优先使用 outputs.id。
2. 不要只使用 outputs.key。
3. 同一节点内部 outputs.id 不要重复。
4. 不同节点之间 outputs.id 可以重复，但生成 JSON 时建议尽量唯一，便于排查。
```

---

## 9. 批量执行内部的代码运行节点

当代码运行节点放在批量执行内部时，它本身结构不变，仍然是：

```json
{
  "avatar": "core/workflow/template/codeRun",
  "flowNodeType": "code",
  "codeType": "js 或 py"
}
```

但必须额外满足：

```json
"parentNodeId": "批量执行节点ID"
```

并且该代码节点 ID 必须出现在批量执行节点的 `childrenNodeIdList` 中。

---

## 10. 批量执行节点结构

批量执行节点基础结构：

```json
{
  "name": "批量执行",
  "avatar": "core/workflow/template/loop",
  "flowNodeType": "loop",
  "showStatus": true
}
```

输入数组：

```json
{
  "key": "loopInputArray",
  "renderTypeList": ["reference"],
  "valueType": "arrayString",
  "required": true,
  "label": "数组",
  "value": [
    [
      "上游节点ID",
      "上游输出ID"
    ]
  ]
}
```

子节点列表：

```json
{
  "key": "childrenNodeIdList",
  "renderTypeList": ["hidden"],
  "valueType": "arrayString",
  "value": [
    "loopStart节点ID",
    "代码运行节点ID",
    "loopEnd节点ID"
  ]
}
```

最终输出：

```json
{
  "id": "loopArray",
  "key": "loopArray",
  "label": "数组执行结果",
  "type": "static",
  "valueType": "arrayString"
}
```

规则：

```text
1. 批量执行节点 flowNodeType = loop。
2. 批量执行输入数组必须引用 arrayString 或 arrayObject。
3. childrenNodeIdList 必须包含所有内部节点。
4. childrenNodeIdList 推荐按 loopStart → 中间节点 → loopEnd 顺序排列。
5. 批量执行最终输出为 loopArray。
```

---

## 11. loopStart 节点规则

批量执行内部开始节点：

```json
{
  "name": "开始",
  "avatar": "core/workflow/template/loopStart",
  "flowNodeType": "loopStart",
  "parentNodeId": "批量执行节点ID"
}
```

输出：

```json
{
  "id": "loopStartIndex",
  "key": "loopStartIndex",
  "label": "workflow:Array_element_index",
  "type": "static",
  "valueType": "number"
}
```

```json
{
  "id": "loopStartInput",
  "key": "loopStartInput",
  "label": "数组元素",
  "type": "static",
  "valueType": "string"
}
```

循环体内引用当前数组元素：

```json
"value": [
  "loopStart节点ID",
  "loopStartInput"
]
```

循环体内引用当前下标：

```json
"value": [
  "loopStart节点ID",
  "loopStartIndex"
]
```

---

## 12. loopEnd 节点规则

批量执行内部结束节点：

```json
{
  "name": "结束",
  "avatar": "core/workflow/template/loopEnd",
  "flowNodeType": "loopEnd",
  "parentNodeId": "批量执行节点ID"
}
```

结束节点必须配置 `loopEndInput`：

```json
{
  "key": "loopEndInput",
  "renderTypeList": ["reference"],
  "valueType": "any",
  "required": true,
  "value": [
    "循环体内部某节点ID",
    "该节点输出ID"
  ]
}
```

规则：

```text
1. loopEndInput 必须引用循环体内部某个真实输出。
2. 建议引用 outputs.id。
3. 不要空着。
4. 不要引用不存在的 key。
5. 每轮 loopEndInput 的结果会汇总成批量执行节点的 loopArray。
```

如果批量执行结果是：

```json
[null, null, null]
```

优先检查：

```text
1. loopEndInput 是否引用正确。
2. childrenNodeIdList 是否包含所有内部节点。
3. 内部节点是否都有 parentNodeId。
4. edges 是否连到 loopEnd。
5. 代码节点 outputs.id 是否被正确引用。
```

---

## 13. 批量执行内部连线规则

批量执行外部连线：

```json
{
  "source": "流程开始节点ID",
  "target": "批量执行节点ID",
  "sourceHandle": "流程开始节点ID-source-right",
  "targetHandle": "批量执行节点ID-target-left"
}
```

批量执行内部连线：

```json
{
  "source": "loopStart节点ID",
  "target": "代码运行节点ID",
  "sourceHandle": "loopStart节点ID-source-right",
  "targetHandle": "代码运行节点ID-target-left"
}
```

```json
{
  "source": "代码运行节点ID",
  "target": "loopEnd节点ID",
  "sourceHandle": "代码运行节点ID-source-right",
  "targetHandle": "loopEnd节点ID-target-left"
}
```

规则：

```text
1. parentNodeId 控制节点归属。
2. childrenNodeIdList 控制批量执行内部节点列表。
3. edges 控制实际执行路线。
4. 三者缺一不可。
```

---

## 14. catchError 错误捕获字段

代码运行节点真实导出中存在：

```json
"catchError": false
```

同时 outputs 中通常存在：

```json
{
  "id": "error",
  "key": "error",
  "label": "错误信息",
  "valueType": "string",
  "type": "error"
}
```

目前观察：

```text
1. 当前真实节点默认 catchError = false。
2. 界面中没有明显的“错误捕获”选项。
3. 该字段可能是隐藏字段、预留字段或通用字段。
4. 不建议默认主动生成 catchError = true。
5. 如果需要实验，可以手动将 catchError 改为 true，并用故意报错的代码测试是否生效。
```

推荐稳定做法：在代码内部自己 try/catch。

JS 示例：

```js
function main({ data1 }) {
  try {
    const obj = JSON.parse(data1);
    return {
      success: true,
      result: obj,
      error: ""
    };
  } catch (e) {
    return {
      success: false,
      result: null,
      error: String(e.message || e)
    };
  }
}
```

Python 示例：

```python
def main(data1):
    try:
        import json
        obj = json.loads(data1)
        return {
            "success": True,
            "result": obj,
            "error": ""
        }
    except Exception as e:
        return {
            "success": False,
            "result": None,
            "error": str(e)
        }
```

如果采用代码内部错误处理，outputs 应声明：

```text
success → boolean
result → object / string / arrayObject / any
error → string
```

---

## 15. 代码运行节点不适合承担的任务

默认不要让代码运行节点做：

```text
1. 直接读写本地文件。
2. 自己下载上传文件。
3. 直接访问数据库。
4. 直接发 HTTP 请求。
5. 安装第三方库。
6. 长时间循环。
7. 超大文件处理。
```

推荐用途：

```text
1. JSON.parse / json.loads。
2. 字段清洗。
3. 数组筛选。
4. 简单统计。
5. 类型转换。
6. 组装下游节点需要的数据。
```

文档解析应交给 `readFiles` 节点；文件上传应交给 `workflowStart.userFiles` 或 `formInput.fileSelect`，不要在代码节点里自己读文件。

---

## 16. 生成 JSON 自检清单

生成代码运行节点后必须检查：

```text
1. flowNodeType 是否为 code。
2. avatar 是否为 core/workflow/template/codeRun。
3. JS 是否写 codeType = js。
4. Python 是否写 codeType = py。
5. 是否误写 python / Python 3 / javascript。
6. 是否存在 main 函数。
7. main 是否 return 对象。
8. inputs.value 是否没有 null。
9. 代码参数名是否和 inputs.key 对应。
10. return 的字段是否都在 outputs 中声明。
11. outputs.valueType 是否和实际返回值类型一致。
12. 下游引用是否使用 outputs.id。
13. system_addInputParam 是否保留。
14. system_addOutputParam 是否保留。
15. system_rawResponse 是否保留。
16. error 输出是否保留。
17. catchError 是否默认保持 false。
18. 如果在批量执行内部，是否存在 parentNodeId。
19. 如果在批量执行内部，节点 ID 是否写入 childrenNodeIdList。
20. 如果在批量执行内部，edges 是否连到 loopEnd。
21. loopEndInput 是否引用真实输出 ID。
```

---

## 17. 常见错误与对应原因

### 17.1 代码运行节点没有自动选择语言

常见原因：

```text
codeType 写成了 python、Python 3、javascript。
```

正确写法：

```text
JS → js
Python → py
```

### 17.2 代码节点运行后输出为空

常见原因：

```text
1. return 不是对象。
2. return 的 key 没有在 outputs 中声明。
3. outputs.valueType 和实际返回值类型不一致。
```

### 17.3 下游节点引用不到结果

常见原因：

```text
1. 使用了 {{$节点ID.key$}}。
2. 应该使用 {{$节点ID.outputs.id$}}。
3. 引用了不存在的输出 ID。
```

### 17.4 批量执行输出为 [null, null, null]

常见原因：

```text
1. loopEndInput 没有正确引用。
2. 循环体没有连到 loopEnd。
3. childrenNodeIdList 缺少内部节点。
4. 内部节点没有 parentNodeId。
5. 代码节点报错或输出字段不存在。
```

### 17.5 代码节点输入为 undefined / None

常见原因：

```text
1. inputs.value 中存在 null。
2. 引用了错误的上游节点。
3. 引用了错误的上游输出。
```

---

## 18. 推荐最小 JS 模板

```json
{
  "nodeId": "code_js_example",
  "name": "代码运行",
  "intro": "执行一段简单的脚本代码，通常用于进行复杂的数据处理。",
  "avatar": "core/workflow/template/codeRun",
  "flowNodeType": "code",
  "showStatus": true,
  "inputs": [
    {
      "key": "system_addInputParam",
      "renderTypeList": ["addInputParam"],
      "valueType": "dynamic",
      "label": "",
      "required": false,
      "description": "这些变量会作为代码的运行的输入参数"
    },
    {
      "renderTypeList": ["reference"],
      "valueType": "string",
      "canEdit": true,
      "key": "data1",
      "label": "data1",
      "required": true,
      "value": ["start", "userChatInput"]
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
      "value": "function main({ data1 }) {\n  return {\n    result: data1\n  };\n}"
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
      "label": "完整响应数据",
      "valueType": "object",
      "type": "static"
    },
    {
      "id": "result_output",
      "type": "dynamic",
      "key": "result",
      "valueType": "string",
      "label": "result"
    },
    {
      "id": "error",
      "key": "error",
      "label": "错误信息",
      "valueType": "string",
      "type": "error"
    }
  ],
  "catchError": false
}
```

---

## 19. 推荐最小 Python 模板

```json
{
  "nodeId": "code_py_example",
  "name": "代码运行",
  "intro": "执行一段简单的脚本代码，通常用于进行复杂的数据处理。",
  "avatar": "core/workflow/template/codeRun",
  "flowNodeType": "code",
  "showStatus": true,
  "inputs": [
    {
      "key": "system_addInputParam",
      "renderTypeList": ["addInputParam"],
      "valueType": "dynamic",
      "label": "",
      "required": false,
      "description": "这些变量会作为代码的运行的输入参数"
    },
    {
      "renderTypeList": ["reference"],
      "valueType": "string",
      "canEdit": true,
      "key": "data1",
      "label": "data1",
      "required": true,
      "value": ["start", "userChatInput"]
    },
    {
      "key": "codeType",
      "renderTypeList": ["hidden"],
      "label": "",
      "valueType": "string",
      "value": "py"
    },
    {
      "key": "code",
      "renderTypeList": ["custom"],
      "label": "",
      "valueType": "string",
      "value": "def main(data1):\n    return {\n        \"result\": str(data1)\n    }"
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
      "label": "完整响应数据",
      "valueType": "object",
      "type": "static"
    },
    {
      "id": "result_output",
      "type": "dynamic",
      "key": "result",
      "valueType": "string",
      "label": "result"
    },
    {
      "id": "error",
      "key": "error",
      "label": "错误信息",
      "valueType": "string",
      "type": "error"
    }
  ],
  "catchError": false
}
```

---

## 20. 最终结论

代码运行节点生成时，最核心的规则是：

```text
1. 节点类型是 flowNodeType = code。
2. JS 语言是 codeType = js。
3. Python 语言是 codeType = py。
4. 代码必须有 main 函数。
5. main 必须 return 对象。
6. return 的字段必须与 outputs.key 对应。
7. 下游引用必须使用 outputs.id。
8. 批量执行内部节点必须同时满足 parentNodeId、childrenNodeIdList、edges。
9. catchError 字段存在，但默认保持 false；稳定错误处理优先写在代码内部。
```
