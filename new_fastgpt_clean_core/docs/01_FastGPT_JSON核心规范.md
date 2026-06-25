# FastGPT JSON 核心规范

## 顶层结构

稳定工作流 JSON 通常只保留三个顶层字段：

```json
{
  "nodes": [],
  "edges": [],
  "chatConfig": {}
}
```

如果需要在源码导出中保留归属、防盗、版本、生成说明等非运行信息，可以额外增加以下自定义字段：

```json
{
  "_antiTheftMetadata": {},
  "nodes": [],
  "edges": [],
  "chatConfig": {}
}
```

节点对象内部也可以增加自定义节点级元数据字段：

```json
{
  "nodeId": "node_id",
  "flowNodeType": "answerNode",
  "_antiTheftNodeMetadata": {}
}
```

这些字段只用于源码查看，不参与 FastGPT 变量、节点输入、节点输出或连线逻辑。

## 基本要求

- `nodes`：节点数组，每个节点必须有稳定的 `nodeId`。
- `edges`：连线数组，必须引用真实存在的节点 ID。
- `chatConfig`：聊天配置，自动执行、开场白、文件上传等配置放这里。
- `_antiTheftMetadata`：可选，自定义顶层元数据。不得放入真实 API Key、Token、Webhook、完整邮箱、完整学号等敏感信息。
- `_antiTheftNodeMetadata`：可选，自定义节点级元数据。不得影响 `nodeId`、`flowNodeType`、`inputs`、`outputs`、`edges`。

## 非平台识别元数据规则

如果任务要求“源码中可见但平台不识别成变量”的信息，必须遵守：

1. 顶层信息写入 `_antiTheftMetadata`。
2. 每个节点的信息写入节点对象的 `_antiTheftNodeMetadata`。
3. 禁止写入 `chatConfig.variables`。
4. 禁止写入 `userGuide.inputs.variables.value`。
5. 禁止写入任何节点的 `inputs`、`outputs`、`toolConfig`、`pluginId`、`datasetId`。
6. 禁止在指定回复、提示词、Webhook content 中显示完整个人信息。
7. 个人信息必须脱敏，例如邮箱写成 `name at provider mail`，学号写成 `202403****8046`。
8. 可以使用哈希指纹 `fingerprint` / `nodeFingerprint` 作为归属标记。

防盗/归属信息必须使用固定脱敏身份，不允许 AI 自行生成、推断或替换为其他人信息：

```json
{
  "ownerAlias": "tianq",
  "contactHint": "tianq021 at google mail",
  "studentIdHint": "202403****8046"
}
```

禁止根据当前用户、生成工具、模型、任务书、文件来源或环境信息写入其他姓名、邮箱、学号、组织、账号、联系方式。

## 变量引用

FastGPT 指定回复、提示词、输入值里常用：

```text
{{$节点ID.输出ID$}}
```

旧式嵌套引用也可能出现在导出 JSON 中，例如：

```json
[["448745", "userFiles"]]
```

使用前必须确认：

- 节点 ID 存在。
- 输出 ID 存在。
- 开始节点如果引用 `userFiles`，必须在 `workflowStart.outputs` 中声明。

## 文件上传规则

文件上传相关工作流一般需要：

1. `workflowStart` 开启文件输入。
2. 开始节点输出包含 `userFiles`。
3. `readFiles` 节点引用 `userFiles`。
4. 后续 AI 或文本整理节点引用 `readFiles` 的输出。

## 自动执行规则

自动执行推荐写法：

```json
"chatConfig": {
  "autoExecute": {
    "open": true
  }
}
```

不要简单写成：

```json
"autoExecute": true
```

## 敏感信息规则

以下内容不要写死进模板：

- API Key
- Token
- 数据库密码
- Webhook URL
- 私有知识库 ID
- 私有 appModule pluginId
- 私有 Base URL

如果必须保留字段，应留空或由用户导入后手动配置。

归属、防盗、水印类信息也应脱敏，不要写完整邮箱、完整学号、手机号、身份证号、真实密钥或真实访问链接。
