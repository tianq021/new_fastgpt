# FastGPT 判断器节点 JSON 补丁：真实导出样例追加

建议文件名：FastGPT_判断器节点_JSON补丁_真实样例追加_2026-05-20.md  
建议放入目录：Patch  
用途：补充“真实平台导出的判断器 JSON 样例”，用于修正 AI 生成判断器时的细节。

---

## 0. 本追加补丁来源

本补丁来自真实导出的 `ceshi (1).json` 判断器测试工作流。

该 JSON 包含：

1. 流程开始节点。
2. 1 个基础判断器。
3. 1 个指定回复节点。
4. 3 个继续测试用判断器。
5. 5 条连线。

它不是完整业务流，而是专门用于观察 FastGPT 判断器真实 JSON 结构的测试流。

---

## 1. 真实样例一：isEmpty 空值判断

真实导出：

```json
{
  "nodeId": "df0Vm3xOY0WnLoFc",
  "name": "判断器",
  "intro": "根据一定的条件，执行不同的分支。",
  "avatar": "core/workflow/template/ifelse",
  "flowNodeType": "ifElseNode",
  "showStatus": true,
  "inputs": [
    {
      "key": "ifElseList",
      "renderTypeList": [
        "hidden"
      ],
      "valueType": "any",
      "label": "",
      "value": [
        {
          "condition": "AND",
          "list": [
            {
              "variable": [
                "448745",
                "userChatInput"
              ],
              "condition": "isEmpty",
              "valueType": "input"
            }
          ]
        }
      ]
    }
  ],
  "outputs": [
    {
      "id": "ifElseResult",
      "key": "ifElseResult",
      "label": "判断结果",
      "valueType": "string",
      "type": "static",
      "valueDesc": "",
      "description": ""
    }
  ]
}
```

### 规则提炼

`isEmpty` 空值判断不需要 `value` 字段。

正确：

```json
{
  "variable": [
    "448745",
    "userChatInput"
  ],
  "condition": "isEmpty",
  "valueType": "input"
}
```

不要强制写成：

```json
{
  "variable": [
    "448745",
    "userChatInput"
  ],
  "condition": "isEmpty",
  "value": "",
  "valueType": "input"
}
```

---

## 2. 真实样例二：判断器结果 ifElseResult 等于 "1"

真实导出：

```json
{
  "nodeId": "yxcHpmAdbZ1YdxYs",
  "name": "判断器#2",
  "intro": "根据一定的条件，执行不同的分支。",
  "avatar": "core/workflow/template/ifelse",
  "flowNodeType": "ifElseNode",
  "showStatus": true,
  "inputs": [
    {
      "key": "ifElseList",
      "renderTypeList": [
        "hidden"
      ],
      "valueType": "any",
      "label": "",
      "value": [
        {
          "condition": "AND",
          "list": [
            {
              "variable": [
                "df0Vm3xOY0WnLoFc",
                "ifElseResult"
              ],
              "condition": "equalTo",
              "value": "1",
              "valueType": "input"
            }
          ]
        }
      ]
    }
  ],
  "outputs": [
    {
      "id": "ifElseResult",
      "key": "ifElseResult",
      "label": "判断结果",
      "valueType": "string",
      "type": "static",
      "valueDesc": "",
      "description": ""
    }
  ]
}
```

### 规则提炼

真实导出里，判断器输出 `ifElseResult` 的 `valueType` 是：

```json
"valueType": "string"
```

继续判断 `ifElseResult` 时，比较值使用字符串：

```json
"value": "1"
```

不是数字：

```json
"value": 1
```

### 重要推断

`ifElseResult` 很可能不是布尔值，而是字符串结果。

当前真实样例中：

```json
{
  "variable": [
    "df0Vm3xOY0WnLoFc",
    "ifElseResult"
  ],
  "condition": "equalTo",
  "value": "1",
  "valueType": "input"
}
```

说明如果 AI 要二次判断判断器结果，应该优先把结果当字符串处理。

---

## 3. 真实样例三：判断变量节点 cTime 等于 "true"

真实导出：

```json
{
  "nodeId": "sfy0xzdl2IsHgsEx",
  "name": "判断器#3",
  "intro": "根据一定的条件，执行不同的分支。",
  "avatar": "core/workflow/template/ifelse",
  "flowNodeType": "ifElseNode",
  "showStatus": true,
  "inputs": [
    {
      "key": "ifElseList",
      "renderTypeList": [
        "hidden"
      ],
      "valueType": "any",
      "label": "",
      "value": [
        {
          "condition": "AND",
          "list": [
            {
              "variable": [
                "VARIABLE_NODE_ID",
                "cTime"
              ],
              "condition": "equalTo",
              "value": "true",
              "valueType": "input"
            }
          ]
        }
      ]
    }
  ],
  "outputs": [
    {
      "id": "ifElseResult",
      "key": "ifElseResult",
      "label": "判断结果",
      "valueType": "string",
      "type": "static",
      "valueDesc": "",
      "description": ""
    }
  ]
}
```

### 规则提炼

当前平台真实导出中，判断 true 使用字符串：

```json
"value": "true"
```

这进一步支持补丁主规则：

```text
判断器里为了平台正确显示，true / false 优先写成字符串 "true" / "false"。
```

### 变量节点占位规则

真实导出里出现：

```json
"variable": [
  "VARIABLE_NODE_ID",
  "cTime"
]
```

说明平台可能会用 `VARIABLE_NODE_ID` 表示全局变量或特殊变量节点。  
AI 生成正式业务流时不要直接照抄 `VARIABLE_NODE_ID`，除非目标平台确实要求引用全局变量节点。

正式生成时应该替换成真实节点 ID，例如：

```json
"variable": [
  "normalize_data",
  "parse_ok_text"
]
```

---

## 4. 真实样例四：reg 正则判断

真实导出：

```json
{
  "nodeId": "uYsLIeMEZqdMJs33",
  "name": "判断器#4",
  "intro": "根据一定的条件，执行不同的分支。",
  "avatar": "core/workflow/template/ifelse",
  "flowNodeType": "ifElseNode",
  "showStatus": true,
  "inputs": [
    {
      "key": "ifElseList",
      "renderTypeList": [
        "hidden"
      ],
      "valueType": "any",
      "label": "",
      "value": [
        {
          "condition": "AND",
          "list": [
            {
              "variable": [
                "df0Vm3xOY0WnLoFc",
                "ifElseResult"
              ],
              "condition": "reg",
              "value": "\\S+",
              "valueType": "input"
            }
          ]
        }
      ]
    }
  ],
  "outputs": [
    {
      "id": "ifElseResult",
      "key": "ifElseResult",
      "label": "判断结果",
      "valueType": "string",
      "type": "static",
      "valueDesc": "",
      "description": ""
    }
  ]
}
```

### 规则提炼

真实导出里正则非空判断写法是：

```json
"value": "\\S+"
```

不是：

```json
"value": "\S+"
```

原因：

```text
JSON 字符串里反斜杠必须转义。
```

所以：

```text
正则 \S+ 在 JSON 中必须写成 "\\S+"
```

---

## 5. 真实样例五：一个 IF 分支可以连多个下游节点

真实导出连线：

```json
[
  {
    "source": "df0Vm3xOY0WnLoFc",
    "target": "vdPg5DzVLPuTkeow",
    "sourceHandle": "df0Vm3xOY0WnLoFc-source-ELSE",
    "targetHandle": "vdPg5DzVLPuTkeow-target-left"
  },
  {
    "source": "df0Vm3xOY0WnLoFc",
    "target": "yxcHpmAdbZ1YdxYs",
    "sourceHandle": "df0Vm3xOY0WnLoFc-source-IF",
    "targetHandle": "yxcHpmAdbZ1YdxYs-target-left"
  },
  {
    "source": "df0Vm3xOY0WnLoFc",
    "target": "sfy0xzdl2IsHgsEx",
    "sourceHandle": "df0Vm3xOY0WnLoFc-source-IF",
    "targetHandle": "sfy0xzdl2IsHgsEx-target-left"
  },
  {
    "source": "df0Vm3xOY0WnLoFc",
    "target": "uYsLIeMEZqdMJs33",
    "sourceHandle": "df0Vm3xOY0WnLoFc-source-IF",
    "targetHandle": "uYsLIeMEZqdMJs33-target-left"
  }
]
```

### 规则提炼

同一个判断器的同一个 IF 分支，可以连向多个下游节点。

也就是可以存在多条边：

```json
"sourceHandle": "df0Vm3xOY0WnLoFc-source-IF"
```

这说明：

```text
source-IF 不一定只能连一个节点。
source-ELSE 也理论上可以连多个节点。
```

但是业务工作流里为了可读性，通常建议一个分支只连一个主链路节点。  
如果要并行触发多个节点，可以使用多条同 sourceHandle 的边，但必须确认平台执行顺序和并发行为。

---

## 6. 当前真实 JSON 暴露出的风险

`ceshi (1).json` 里有 3 条边都从同一个 IF 分支出去：

```text
df0Vm3xOY0WnLoFc-source-IF → 判断器#2
df0Vm3xOY0WnLoFc-source-IF → 判断器#3
df0Vm3xOY0WnLoFc-source-IF → 判断器#4
```

这可以证明平台支持或至少导出支持这种结构，但业务生成时要谨慎。

### 风险一：执行顺序不清晰

多个 IF 分支下游节点可能同时执行，或者按内部顺序执行。  
如果这些节点之间有依赖关系，不建议这样连。

### 风险二：多个回答节点可能重复回复

如果同一个 IF 分支连多个 `answerNode`，可能导致用户看到多段回复。

### 风险三：逻辑图复杂

AI 生成工作流时，如果不加约束，可能会把一个判断分支连太多节点，导致流程难读。

### 推荐规则

```text
默认一个判断器分支只连一个下游节点。
只有明确需要并行触发时，才允许同一个 sourceHandle 连多个节点。
```

---

## 7. 补丁合并规则

把本追加补丁合并到主判断器补丁时，建议加入以下规则。

### 7.1 isEmpty / isNotEmpty 不强制 value

```text
condition 为 isEmpty 或 isNotEmpty 时，可以不写 value 字段。
真实导出样例中 isEmpty 没有 value。
```

### 7.2 ifElseResult 是 string

```text
判断器输出 ifElseResult 的 valueType 是 string。
如果继续判断 ifElseResult，比较值优先写字符串，例如 "1"。
```

### 7.3 true / false 优先字符串

```text
当前平台真实导出 true 判断写成 "true"。
为了 UI 正确显示，判断器比较 true / false 优先写 "true" / "false"。
```

### 7.4 正则必须转义

```text
正则 \S+ 在 JSON 中写成 "\\S+"。
```

### 7.5 同一分支可多连，但默认不推荐

```text
真实导出证明同一个 source-IF 可以连多个下游节点。
但 AI 生成业务工作流时，默认一个判断分支只连一个下游节点，避免重复回复和执行顺序混乱。
```

---

## 8. 给 AI 的新增口诀

```text
真实导出样例优先。
isEmpty 不需要 value。
ifElseResult 是 string，继续判断时用 "1" 这类字符串。
true / false 在判断器 value 里优先写 "true" / "false"。
\S+ 在 JSON 里必须写成 "\\S+"。
一个 source-IF 可以连多个节点，但业务流默认不要滥用。
```
