<!--
授权水印 / AUTH WATERMARK
AUTH_ID=A001
BATCH=20260519
SOURCE_ID=Q田-FastGPT-A001-20260519
OWNER=Q田 / @tianq021
PURPOSE=仅供指定接收者用于 AI 辅助分析、学习与工作流生成；请勿二次传播。
-->

# FastGPT 开场白、自动执行、文件上传 JSON 生成补丁

版本：2026-05-19  
适用范围：FastGPT 工作流 JSON 生成、导入、修复  
补丁目标：解决“开场白不显示 / 自动执行不开启 / 表单不自动弹出 / 文件上传配置混乱”等问题。

---

## 1. 问题来源

在 FastGPT 工作流 JSON 中，开场白、自动执行、文件上传并不是同一个配置。

本次测试发现：

1. `userGuide.inputs.welcomeText.value` 可能为空。
2. 真正保存开场白文本的位置是 `chatConfig.welcomeText`。
3. 自动执行不是布尔值，不能写成 `autoExecute: true`。
4. 自动执行应写成对象：`chatConfig.autoExecute.open = true`。
5. 全局文件上传由 `chatConfig.fileSelectConfig` 控制。
6. 如果开启全局文件上传，`workflowStart.outputs` 应包含 `userFiles`。
7. 表单上传和聊天框上传是两条不同路线，不能混用。

---

## 2. 开场白字段规则

### 2.1 主字段

开场白文本必须写在根级 `chatConfig.welcomeText` 中。

正确写法：

```json
{
  "chatConfig": {
    "welcomeText": "这里写开场白文本"
  }
}
```

### 2.2 兼容字段

为了兼容不同 FastGPT 版本，也建议同步写入 `userGuide.inputs` 中 key 为 `welcomeText` 的字段。

推荐写法：

```json
{
  "nodeId": "userGuide",
  "flowNodeType": "userGuide",
  "inputs": [
    {
      "key": "welcomeText",
      "renderTypeList": ["hidden"],
      "valueType": "string",
      "label": "core.app.Welcome Text",
      "value": "这里写开场白文本"
    }
  ]
}
```

### 2.3 不推荐写法

不要只写：

```json
{
  "nodeId": "userGuide",
  "inputs": [
    {
      "key": "welcomeText",
      "value": "这里写开场白文本"
    }
  ]
}
```

原因：当前测试导出的 JSON 中，`userGuide.inputs.welcomeText.value` 可以为空，而实际开场白保存在 `chatConfig.welcomeText`。

---

## 3. 自动执行字段规则

### 3.1 正确写法

自动执行必须写在根级 `chatConfig.autoExecute` 中，并且必须是对象。

正确写法：

```json
{
  "chatConfig": {
    "autoExecute": {
      "open": true,
      "defaultPrompt": ""
    }
  }
}
```

关闭自动执行时：

```json
{
  "chatConfig": {
    "autoExecute": {
      "open": false,
      "defaultPrompt": ""
    }
  }
}
```

### 3.2 禁止写法

禁止写：

```json
{
  "chatConfig": {
    "autoExecute": true
  }
}
```

禁止写：

```json
{
  "chatConfig": {
    "autoExecute": false
  }
}
```

禁止把自动执行写进 `userGuide.inputs`。

禁止把自动执行当成一个单独节点。

---

## 4. 表单输入场景规则

如果工作流开始后第一个业务节点是：

```text
表单输入 formInput
```

并且希望运行预览时直接弹出表单，则必须同时满足：

```text
1. chatConfig.welcomeText 存在。
2. chatConfig.autoExecute.open = true。
3. 流程开始节点已经连到表单输入节点。
4. autoExecute.defaultPrompt 保持空字符串。
```

推荐：

```json
{
  "chatConfig": {
    "welcomeText": "请填写表单并上传文件。",
    "autoExecute": {
      "open": true,
      "defaultPrompt": ""
    }
  }
}
```

如果 `autoExecute.open = true`，但没有 `start -> formInput` 连线，表单仍然不会自动弹出。

---

## 5. 文件上传字段规则

### 5.1 全局文件上传

全局文件上传指聊天输入框旁边的附件上传。

它由 `chatConfig.fileSelectConfig` 控制。

正确写法：

```json
{
  "chatConfig": {
    "fileSelectConfig": {
      "canSelectFile": true,
      "canSelectImg": false,
      "maxFiles": 1,
      "canSelectVideo": false,
      "canSelectAudio": false,
      "canSelectCustomFileExtension": false,
      "customFileExtensionList": []
    }
  }
}
```

如果开启全局文件上传：

```json
"canSelectFile": true
```

则 `workflowStart.outputs` 建议包含：

```json
{
  "id": "userFiles",
  "key": "userFiles",
  "label": "app:workflow.user_file_input",
  "description": "app:workflow.user_file_input_desc",
  "type": "static",
  "valueType": "arrayString"
}
```

### 5.2 表单文件上传

表单文件上传指 `formInput` 节点里的文件上传控件。

示例：

```json
{
  "type": "fileSelect",
  "key": "工单数据",
  "label": "工单数据",
  "valueType": "arrayString",
  "required": true,
  "canLocalUpload": true,
  "canUrlUpload": false,
  "canSelectFile": true,
  "canSelectImg": false,
  "maxFiles": 1
}
```

如果文件来自表单输入节点，文档解析节点应引用表单字段：

```json
{
  "key": "fileUrlList",
  "value": [
    ["form_ticket_upload", "工单数据"]
  ]
}
```

不要错误改成：

```json
{
  "key": "fileUrlList",
  "value": [
    ["start", "userFiles"]
  ]
}
```

除非文件确实来自聊天框上传。

---

## 6. 标准 chatConfig 模板

### 6.1 表单上传工作流推荐模板

适合：用户通过表单输入节点上传文件。

```json
{
  "chatConfig": {
    "welcomeText": "#### 尊敬的用户，您好！\n请在弹出的表单中上传文件并填写筛选条件。",
    "variables": [],
    "scheduledTriggerConfig": {
      "cronString": "",
      "timezone": "Etc/GMT-8",
      "defaultPrompt": ""
    },
    "fileSelectConfig": {
      "canSelectFile": false,
      "canSelectImg": false,
      "maxFiles": 0,
      "canSelectVideo": false,
      "canSelectAudio": false,
      "canSelectCustomFileExtension": false,
      "customFileExtensionList": []
    },
    "autoExecute": {
      "open": true,
      "defaultPrompt": ""
    }
  }
}
```

说明：

```text
表单上传路线中，可以关闭全局文件上传，避免用户误把文件传到聊天框。
真正文件上传入口在 formInput 节点。
```

### 6.2 聊天框上传工作流推荐模板

适合：用户直接在聊天输入框上传文件。

```json
{
  "chatConfig": {
    "welcomeText": "请点击输入框旁边的附件按钮上传文件。",
    "variables": [],
    "scheduledTriggerConfig": {
      "cronString": "",
      "timezone": "Etc/GMT-8",
      "defaultPrompt": ""
    },
    "fileSelectConfig": {
      "canSelectFile": true,
      "canSelectImg": false,
      "maxFiles": 1,
      "canSelectVideo": false,
      "canSelectAudio": false,
      "canSelectCustomFileExtension": false,
      "customFileExtensionList": []
    },
    "autoExecute": {
      "open": false,
      "defaultPrompt": ""
    }
  }
}
```

说明：

```text
聊天框上传路线通常不需要自动弹出表单。
如果后面需要自动执行，也必须保证流程开始节点输出 userFiles。
```

---

## 7. 生成 JSON 时的自检清单

生成或修改 FastGPT 工作流 JSON 后，必须检查：

```text
1. 是否存在 chatConfig.welcomeText。
2. chatConfig.welcomeText 是否不为空。
3. 是否存在 chatConfig.autoExecute。
4. chatConfig.autoExecute 是否为对象，而不是 true/false。
5. chatConfig.autoExecute.open 是否按需求设置为 true 或 false。
6. autoExecute.defaultPrompt 是否为空字符串。
7. 如果第一个业务节点是 formInput，是否存在 start -> formInput 连线。
8. 如果使用表单上传，readFiles 是否引用 formInput 的文件字段。
9. 如果使用聊天框上传，workflowStart.outputs 是否包含 userFiles。
10. 如果开启 chatConfig.fileSelectConfig.canSelectFile，maxFiles 是否符合业务逻辑。
11. 不要固定复制 chatConfig._id。
12. 开场白里不要出现 webhook、Token、API Key、密码、密钥。
```

---

## 8. 常见错误与修复

### 错误 1：导入后开场白不显示

可能原因：

```text
只写了 userGuide.inputs.welcomeText.value，没有写 chatConfig.welcomeText。
```

修复：

```json
{
  "chatConfig": {
    "welcomeText": "这里写开场白"
  }
}
```

---

### 错误 2：自动执行显示关闭

可能原因：

```json
"autoExecute": true
```

修复：

```json
"autoExecute": {
  "open": true,
  "defaultPrompt": ""
}
```

---

### 错误 3：运行预览没有自动弹出表单

可能原因：

```text
1. autoExecute.open 没开。
2. start 没有连到 formInput。
3. 第一个节点不是表单输入。
4. 导入后没有保存刷新。
```

修复：

```text
1. 设置 chatConfig.autoExecute.open = true。
2. 检查 edges 中是否存在 start -> formInput。
3. 导入后保存一次，再重新打开运行预览。
```

---

### 错误 4：文件上传按钮显示关闭

可能原因：

```text
chatConfig.fileSelectConfig.canSelectFile = false
```

修复：

```json
"fileSelectConfig": {
  "canSelectFile": true,
  "canSelectImg": false,
  "maxFiles": 1,
  "canSelectVideo": false,
  "canSelectAudio": false,
  "canSelectCustomFileExtension": false,
  "customFileExtensionList": []
}
```

注意：如果工作流使用表单上传，系统文件上传关闭不一定是错误。

---

### 错误 5：用户上传了文件但解析节点读不到

可能原因：

```text
文件上传入口和 readFiles 引用不一致。
```

修复：

表单上传路线：

```json
"value": [
  ["form_ticket_upload", "工单数据"]
]
```

聊天框上传路线：

```json
"value": [
  ["start", "userFiles"]
]
```

---

## 9. 关于 chatConfig._id

导出的 JSON 中可能包含：

```json
"_id": "xxxxxxxxxxxxxxxxxxxxxxxx"
```

该字段属于当前应用或当前配置的内部 ID。

生成通用 JSON 时建议：

```text
1. 不要固定照抄。
2. 可以删除。
3. 不要把它当作模板必要字段。
```

---

## 10. 最终硬规则

以后生成 FastGPT 工作流 JSON 时，关于开场白和自动执行必须遵守：

```text
1. 开场白主字段写 chatConfig.welcomeText。
2. userGuide.inputs.welcomeText.value 可以同步写一份用于兼容。
3. 自动执行写 chatConfig.autoExecute.open。
4. 禁止 autoExecute: true / false。
5. 表单自动弹出必须检查 start -> formInput 连线。
6. 表单上传和聊天框上传必须区分。
7. 开场白中禁止写 webhook、Token、API Key、密码、密钥。
8. chatConfig._id 不要硬编码。
```

---

## 11. 推荐最小正确片段

```json
{
  "chatConfig": {
    "welcomeText": "#### 尊敬的用户，您好！\n请按照提示提交信息。",
    "variables": [],
    "scheduledTriggerConfig": {
      "cronString": "",
      "timezone": "Etc/GMT-8",
      "defaultPrompt": ""
    },
    "autoExecute": {
      "open": true,
      "defaultPrompt": ""
    }
  }
}
```

---

## 12. 推荐完整片段：表单自动弹出

```json
{
  "chatConfig": {
    "welcomeText": "#### 尊敬的用户，您好！\n请在弹出的表单中填写信息。",
    "variables": [],
    "scheduledTriggerConfig": {
      "cronString": "",
      "timezone": "Etc/GMT-8",
      "defaultPrompt": ""
    },
    "fileSelectConfig": {
      "canSelectFile": false,
      "canSelectImg": false,
      "maxFiles": 0,
      "canSelectVideo": false,
      "canSelectAudio": false,
      "canSelectCustomFileExtension": false,
      "customFileExtensionList": []
    },
    "autoExecute": {
      "open": true,
      "defaultPrompt": ""
    }
  }
}
```

---

## 13. 推荐完整片段：全局文件上传开启

```json
{
  "chatConfig": {
    "welcomeText": "#### 尊敬的用户，您好！\n请上传文件后开始处理。",
    "variables": [],
    "scheduledTriggerConfig": {
      "cronString": "",
      "timezone": "Etc/GMT-8",
      "defaultPrompt": ""
    },
    "fileSelectConfig": {
      "canSelectFile": true,
      "canSelectImg": false,
      "maxFiles": 1,
      "canSelectVideo": false,
      "canSelectAudio": false,
      "canSelectCustomFileExtension": false,
      "customFileExtensionList": []
    },
    "autoExecute": {
      "open": false,
      "defaultPrompt": ""
    }
  }
}
```

对应 `workflowStart.outputs` 需要有：

```json
{
  "id": "userFiles",
  "key": "userFiles",
  "label": "app:workflow.user_file_input",
  "description": "app:workflow.user_file_input_desc",
  "type": "static",
  "valueType": "arrayString"
}
```
