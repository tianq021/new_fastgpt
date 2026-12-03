# FastGPT 防盗与标识方案总结

## 目标

在 FastGPT 工作流 JSON 中加入源码可见的防盗、归属、标识信息，同时保证：

- 平台可以正常导入 JSON。
- 工作流节点、连线、变量引用不受影响。
- 不把防盗信息写进平台变量。
- 不暴露完整个人敏感信息。
- 导入平台后再次导出时，标识信息尽量仍然保留。

## 固定脱敏身份

防盗信息必须固定使用以下脱敏身份，不能让 AI 自行生成、推断或替换成其他人信息：

```text
ownerAlias = tianq
contactHint = tianq021 at google mail
studentIdHint = 202403****8046
```

禁止写入完整邮箱、完整学号、手机号、密钥、Webhook、Token、API Key。

## 已验证结论

### 1. 自定义字段不可靠

之前尝试过添加：

```json
"_antiTheftMetadata"
"_virtualMetadata"
"_antiTheftNodeMetadata"
```

这些字段可以保存在本地 JSON 中，也不影响 JSON 解析。

但是对比平台导出的 `H:\Downloads\aa.json` 后发现：FastGPT 平台再次导出时会清洗掉这些自定义字段。

结论：如果目标是“导入平台后再导出仍能看到标识”，自定义字段不适合作为主要防盗方案。

### 2. 不能写入平台变量

不要把防盗信息写入：

```text
chatConfig.variables
userGuide.inputs.variables.value
```

否则平台会把它识别成全局变量，出现在界面里，甚至影响变量管理。

### 3. 应使用官方导出字段

防盗信息应该放在 FastGPT 官方 JSON 已经支持、导入导出更可能保留、且不影响运行的位置。

优先考虑：

```text
node.name
node.intro
inputs[].description
inputs[].placeholder
chatConfig.welcomeText
userGuide.inputs.welcomeText.value
```

谨慎考虑：

```text
inputs[].label
inputs[].debugLabel
inputs[].toolDescription
```

原因：平台可能会把部分 label 改成 i18n key，例如 `workflow:user_question` 或 `common:...`，稳定性不如 intro / description。

## 推荐方案

### 首选：节点 intro 标识

在每个节点的 `intro` 字段后追加一段短标识。

示例：

```json
{
  "nodeId": "reply_001",
  "name": "指定回复",
  "intro": "直接返回一段整理后的文本\n\n[SourceMark:tianq|tianq021 at google mail|202403****8046]"
}
```

优点：

- `intro` 是官方节点字段。
- 不属于变量。
- 不影响 `inputs`、`outputs`、`edges`。
- 平台导出时更可能保留。

### 次选：description / placeholder 标识

对于节点输入项，可以在 `description` 或 `placeholder` 中追加标识。

适合补强，但不要过量影响界面可读性。

### 不推荐：name 字段

可以在节点 `name` 中加短标识，但不建议默认使用。

原因：

- 会直接影响画布节点显示。
- 信息太长会影响界面阅读。

## 生成规则

以后生成 FastGPT JSON 时，如果需要防盗和标识：

1. 使用固定脱敏身份。
2. 不使用自定义顶层字段作为主要方案。
3. 不写入平台变量字段。
4. 不写入真实配置字段，例如 pluginId、datasetId、Webhook、Token。
5. 优先把标识追加到每个节点的 `intro`。
6. 保留原有 intro 内容，不要覆盖节点说明。
7. 追加标识时使用统一格式：

```text
[SourceMark:tianq|tianq021 at google mail|202403****8046]
```

8. 修改后必须检查：

```text
JSON 能解析
nodes / edges / chatConfig 存在
edge source / target 仍然存在
变量引用仍然指向真实输出
chatConfig.variables 未加入防盗信息
userGuide.inputs.variables.value 未加入防盗信息
没有完整邮箱或完整学号
```

## 当前判断

防盗目标如果只是本地源码可见，自定义字段可以用。

防盗目标如果包括“导入 FastGPT 后再导出仍能看到”，必须转向官方字段方案，尤其是每个节点的 `intro` 或输入项 `description`。
