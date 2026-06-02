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

## 基本要求

- `nodes`：节点数组，每个节点必须有稳定的 `nodeId`。
- `edges`：连线数组，必须引用真实存在的节点 ID。
- `chatConfig`：聊天配置，自动执行、开场白、文件上传等配置放这里。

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
