<!--
授权水印 / AUTH WATERMARK
AUTH_ID=A001
BATCH=20260519
SOURCE_ID=Q田-FastGPT-A001-20260519
OWNER=Q田 / @tianq021
PURPOSE=仅供指定接收者用于 AI 辅助分析、学习与工作流生成；请勿二次传播。
-->

# FastGPT 飞书 webhook 节点 JSON 补丁

版本：2026-05-19  
适用场景：生成或修复 FastGPT 工作流 JSON 中的飞书 webhook 节点，避免飞书链接写死、错误变量误引用、推送失败难排查等问题。

---

## 1. 飞书 webhook 节点真实结构

飞书 webhook 节点不是普通 HTTP 请求节点，而是 FastGPT 的系统工具节点。

标准结构：

```json
{
  "name": "飞书 webhook",
  "intro": "向飞书机器人发起 webhook 请求。",
  "avatar": "core/app/templates/plugin-feishu",
  "flowNodeType": "tool",
  "showStatus": true,
  "version": "",
  "pluginId": "systemTool-feishu",
  "toolConfig": {
    "systemTool": {
      "toolId": "systemTool-feishu"
    }
  }
}
```

必须保留：

```text
flowNodeType = tool
avatar = core/app/templates/plugin-feishu
pluginId = systemTool-feishu
toolConfig.systemTool.toolId = systemTool-feishu
```

不要写成：

```text
flowNodeType = http
flowNodeType = code
flowNodeType = feishu
pluginId = feishu
webhookUrl
```

---

## 2. 飞书节点输入字段

飞书 webhook 节点核心输入只有两个：

```text
content
hook_url
```

### 2.1 content

`content` 是发送到飞书群的消息内容。

标准结构：

```json
{
  "key": "content",
  "label": "content",
  "selectedTypeIndex": 0,
  "renderTypeList": ["input", "reference"],
  "valueType": "string",
  "description": "需要发送的消息",
  "required": true,
  "toolDescription": "需要发送的消息",
  "value": "这里写要发送的消息"
}
```

注意：

```text
content 支持 input/reference。
可以写固定文本。
可以引用上游变量。
可以拼接部门名、工单数量、格式化后的工单内容。
```

推荐消息格式：

```text
技术部工单任务通知：
{推送数据格式化 > AI回复内容}
```

```text
行政部工单任务通知：
{推送数据格式化 > AI回复内容}
```

```text
运营部工单任务通知：
{推送数据格式化 > AI回复内容}
```

这样可以命中飞书机器人可能设置的关键词，例如：

```text
技术部
行政部
运营部
工单
任务
```

---

### 2.2 hook_url

`hook_url` 是飞书群机器人的 webhook 地址。

标准结构：

```json
{
  "key": "hook_url",
  "label": "hook_url",
  "selectedTypeIndex": 0,
  "renderTypeList": ["input"],
  "valueType": "string",
  "description": "飞书机器人地址",
  "required": true,
  "value": ""
}
```

注意：

```text
hook_url 的 renderTypeList 只有 input。
hook_url 不建议依赖变量引用。
每个飞书节点应单独填写一个固定 hook_url。
```

---

## 3. hook_url 安全规则：没有真实链接就留空

如果用户没有提供真实飞书 webhook，必须留空：

```json
"value": ""
```

或者不写 `value` 字段。

禁止写：

```text
REPLACE_ME
YOUR_WEBHOOK
FEISHU_WEBHOOK_REPLACE_ME
这是链接
示例链接
测试链接
xxx
https://example.com/xxx
```

原因：

```text
1. 占位符会让用户误以为已经配置完成。
2. 运行时会导致飞书推送失败。
3. 多个部门节点容易把链接填错，例如技术部节点填成行政部链接。
4. webhook 属于敏感配置，不应暴露在开场白、回复文本或公开文档中。
```

正确做法：

```text
导入后打开每个飞书 webhook 节点，手动填写对应群机器人的 hook_url。
```

三部门场景建议分成 3 个节点：

```text
推送飞书技术部群 → 技术部机器人 hook_url
推送飞书行政部群 → 行政部机器人 hook_url
推送飞书运营部群 → 运营部机器人 hook_url
```

---

## 4. 飞书节点输出字段

飞书 webhook 节点输出通常包含：

```json
{
  "id": "result",
  "type": "static",
  "key": "result",
  "valueType": "object",
  "label": "result"
}
```

以及：

```json
{
  "id": "system_error_text",
  "key": "system_error_text",
  "type": "error",
  "valueType": "string",
  "label": "错误信息"
}
```

### 4.1 result

`result` 是普通可引用输出。

可以在指定回复中引用：

```text
{{$飞书节点ID.result$}}
```

例如：

```text
{{$lOXeIRb8W2pdqG7n.result$}}
```

但 `result` 的类型是 `object`，直接展示给用户可能是一段对象/JSON，不适合作为正式反馈。

正式反馈建议写固定文案，例如：

```text
【技术部】已完成推送，筛选工单数量：3。
```

---

### 4.2 system_error_text

`system_error_text` 是错误类型输出：

```json
"type": "error"
```

重要规则：

```text
system_error_text 虽然存在于 JSON outputs 中，但不会作为普通可引用变量出现在 “/” 变量选择器中。
```

也就是说，用 `/` 选择变量时，通常只能看到：

```text
飞书 webhook > result
```

不会出现：

```text
飞书 webhook > system_error_text
```

如果手动写：

```text
{{$飞书节点ID.system_error_text$}}
```

在当前测试中会显示为：

```text
无效变量
```

因此补丁规则为：

```text
不要在指定回复、content、普通文本模板中引用 system_error_text。
不要把 system_error_text 当作普通变量使用。
```

---

## 5. 关于 catchError

飞书 webhook 节点中可能出现：

```json
"catchError": false
```

也可以在 JSON 中看到：

```json
"catchError": true
```

但是需要注意：

```text
catchError = true 不代表 system_error_text 会成为普通可引用变量。
```

当前已确认：

```text
1. 飞书节点 JSON 中可以出现 catchError。
2. system_error_text 仍然是 type:error。
3. / 变量选择器不会显示 system_error_text。
4. 手动引用 system_error_text 会出现无效变量。
```

因此正式生成 JSON 时建议：

```json
"catchError": false
```

或者仅在实验性错误处理测试中使用：

```json
"catchError": true
```

但不要依赖：

```text
{{$飞书节点ID.system_error_text$}}
```

作为用户可见错误反馈。

---

## 6. 飞书错误处理建议

由于 `system_error_text` 不是普通可引用变量，正式工作流不要把飞书错误输出作为用户回复的一部分。

更稳的处理方式：

```text
1. 每个飞书节点单独配置正确 hook_url。
2. 运行前手动测试三个群机器人。
3. 飞书节点后接固定成功反馈。
4. 如果没有收到消息，查看运行详情里的飞书节点返回与错误信息。
5. 不在最终用户回复里直接展示 system_error_text。
```

飞书推送失败时优先排查：

```text
1. hook_url 是否填错群。
2. hook_url 是否多了空格或缺少字符。
3. 群机器人是否被删除或禁用。
4. 是否开启关键词校验。
5. 是否开启签名校验。
6. 是否配置 IP 白名单。
7. content 是否包含机器人关键词。
8. 判断器是否真的走到了对应飞书节点。
9. 批量执行内部是否真的执行到了 loopEnd。
```

---

## 7. 部门分支推荐结构

如果需要按部门推送，不建议动态传 hook_url，而是使用判断器分支。

推荐结构：

```text
判断推送接口
├─ 当前部门包含/等于 技术部 → 推送飞书技术部群
├─ 当前部门包含/等于 行政部 → 推送飞书行政部群
└─ 当前部门包含/等于 运营部 → 推送飞书运营部群
```

每个飞书节点单独配置：

```text
content
hook_url
```

这样最稳定，也最方便排查哪个部门没收到消息。

---

## 8. content 编写规则

推荐 content 中包含：

```text
部门名
工单
任务
筛选结果
格式化后的工单内容
```

示例：

```text
技术部工单任务通知：
新工作任务来啦，请大家认真阅读并完成。

{推送数据格式化 > AI回复内容}
```

不要在 content 中写：

```text
飞书 webhook
Token
API Key
数据库密码
个人隐私信息
```

---

## 9. 生成 JSON 自检清单

生成或修改飞书 webhook JSON 后，必须检查：

```text
1. flowNodeType 是否为 tool。
2. avatar 是否为 core/app/templates/plugin-feishu。
3. pluginId 是否为 systemTool-feishu。
4. toolConfig.systemTool.toolId 是否为 systemTool-feishu。
5. inputs 是否包含 content 和 hook_url。
6. content 是否包含部门名、工单、任务等关键词。
7. hook_url 没有真实链接时是否为空。
8. 是否没有 REPLACE_ME / YOUR_WEBHOOK / 这是链接 等占位符。
9. 是否没有把 webhook 写进开场白、指定回复、content 或公开说明。
10. outputs 是否包含 result。
11. 不要在普通回复中引用 system_error_text。
12. 如果飞书没收到消息，先查运行详情和 webhook 是否填错。
```

---

## 10. 最终结论

飞书 webhook 节点补丁核心规则：

```text
1. 飞书 webhook 是 systemTool-feishu 工具节点。
2. content 可以引用变量，hook_url 只手动输入。
3. 没有真实 hook_url 时必须留空，不写占位符。
4. result 是普通可引用输出。
5. system_error_text 是 type:error，不会出现在 / 变量选择器。
6. 手动引用 system_error_text 会出现无效变量，不要依赖它。
7. catchError 即使为 true，也不代表错误输出能作为普通变量使用。
8. 正式反馈使用固定成功文案，错误排查看运行详情。
```
