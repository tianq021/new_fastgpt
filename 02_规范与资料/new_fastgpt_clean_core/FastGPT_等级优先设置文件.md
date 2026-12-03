# FastGPT 等级优先设置文件

文件名建议：`00_等级优先_生成与检查FastGPT_JSON必读.md`

用途：给 AI 或 Trae/Codex 生成、修改、检查 FastGPT 工作流 JSON 时使用。所有模板、示例、任务书都必须服从本文件的等级优先规则。

---

## 0. 总原则

生成或检查 FastGPT 工作流 JSON 时，不能只看模板。模板只能提供节点结构参考，不能覆盖补丁、核心规范和自检规则。

优先级规则：

```text
等级 S > 等级 A > 等级 B > 等级 C > 等级 D > 等级 E
```

如果不同文件冲突，永远采用更高等级文件的规则。

---

## 1. 等级 S：最高规则，必须先读

这些文件决定“先看什么、谁覆盖谁、发生冲突听谁的”。

```text
docs/00_AI读取顺序.md
docs/reference/原始_AI读取规则_2026-05-19.txt
```

执行要求：

```text
1. 先确认任务属于生成、修复、检查、补丁还是导入排错。
2. 先看核心规范，再看节点规范，再看自检清单。
3. 遇到具体问题时必须读取 patches 对应补丁。
4. 模板只能在规则明确后作为结构参考。
5. archive、duplicates、旧资料不能覆盖当前 docs 和 patches。
```

冲突处理：

```text
新补丁 > 旧总规范
当前 docs > reference 历史资料
patches > templates
真实导出母版 > 普通示例
任务书需求 > 模板流程，但不能违反 FastGPT JSON 规范
```

---

## 2. 等级 A：关键补丁，遇到对应场景必须读

这些文件用于修复最容易“JSON 合法但导入后不工作”的问题。

```text
docs/patches/03_开场白自动执行_JSON补丁.md
docs/patches/05_文件上传文档解析规则补丁.md
docs/patches/02_判断器节点_JSON补丁.md
docs/patches/01_代码运行节点_JSON补丁.md
docs/patches/04_飞书Webhook节点_JSON补丁.md
```

### 2.1 开场白 / 自动执行 / 文件上传

只要工作流有开场白、自动执行、文件上传，就必须按下面规则检查：

```text
开场白主字段：chatConfig.welcomeText
兼容字段：userGuide.inputs.welcomeText.value
禁止只写 userGuide.inputs.welcomeText.value
自动执行：chatConfig.autoExecute.open
禁止写 autoExecute: true
文件上传：chatConfig.fileSelectConfig
```

最低合格结构：

```json
{
  "chatConfig": {
    "welcomeText": "这里写开场白",
    "autoExecute": {
      "open": false,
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
    }
  }
}
```

### 2.2 文件上传 + 文档解析

只要使用上传文件、文档解析、文件总结，就必须同时满足：

```text
1. workflowStart.outputs 必须有 userFiles。
2. chatConfig.fileSelectConfig.canSelectFile 必须为 true。
3. readFiles.fileUrlList 必须引用 userFiles。
4. 禁止把 userChatInput 当文件链接传给 readFiles。
5. 后续 AI 或指定回复必须引用真实存在的 readFiles 输出。
```

正确引用示例：

```json
"value": [["start", "userFiles"]]
```

错误引用示例：

```json
"value": [["start", "userChatInput"]]
```

---

## 3. 等级 B：核心结构规范，所有 JSON 都必须满足

```text
docs/01_FastGPT_JSON核心规范.md
docs/02_节点规范速查.md
docs/03_常见错误与自检清单.md
```

必须检查：

```text
1. JSON 能正常解析。
2. 顶层包含 nodes、edges、chatConfig。
3. 每个 nodeId 唯一。
4. 每条 edge 的 source / target 都存在。
5. edges 不允许连接不存在的节点。
6. 指定回复引用的输出必须真实存在。
7. flowNodeType 不能编造。
8. 节点 inputs / outputs 的 key、id、valueType 要匹配。
9. 变量引用格式要符合当前模板风格。
10. 不写死 API Key、Token、Webhook、数据库密码。
11. 源码防盗/归属信息只能写入 `_antiTheftMetadata` 和 `_antiTheftNodeMetadata`。
12. 防盗/归属信息不能写入 `chatConfig.variables`、`userGuide.inputs.variables.value`、节点 inputs/outputs。
13. 防盗/归属信息必须脱敏，不能包含完整邮箱、完整学号、手机号、密钥或真实链接。
14. 防盗/归属信息必须固定使用 `tianq`、`tianq021 at google mail`、`202403****8046`，禁止 AI 生成其他人身份。
```

推荐顶层：

```json
{
  "nodes": [],
  "edges": [],
  "chatConfig": {}
}
```

---

## 4. 等级 C：生成提示词与模板索引，负责“怎么选模板”

```text
docs/04_工作流生成提示词.md
docs/05_模板索引.md
```

使用规则：

```text
1. 先判断任务类型，再选模板。
2. 任务书需要判断器时，不允许直接套无判断器模板。
3. 数据分析类任务优先选文件上传/文档解析/AI处理结构。
4. Webhook、数据库、工具调用类模板导入后大概率需要手动配置真实资源。
5. 如果任务要求源码防盗或归属标记，生成提示词必须要求顶层和每个节点都包含非平台识别元数据。
```

---

## 5. 等级 D：templates 模板，只能当母版，不能当规范

```text
templates/01_file_upload_summary.json
templates/02_form_input.json
templates/03_user_select_branch.json
templates/04_loop_batch.json
templates/05_database_connection.json
templates/06_wecom_webhook.json
templates/07_dingtalk_webhook.json
templates/08_feishu_webhook.json
templates/09_variable_update.json
templates/10_tool_call_basic.json
templates/11_fetch_url_tool.json
```

模板使用限制：

```text
1. 模板只提供节点字段参考。
2. 模板里的 chatConfig 不一定完整。
3. 模板里的 userGuide.inputs.welcomeText.value 可能为空。
4. 模板不一定包含异常处理分支。
5. 模板不一定能直接满足任务书。
6. 生成最终 JSON 时必须回到等级 A、B 文件重新检查。
```

特别提醒：

```text
templates/01_file_upload_summary.json 的主要风险：
- 有 userGuide.inputs.welcomeText.value，但可能为空。
- chatConfig 可能没有 welcomeText。
- 有上传解析总结主流程，但没有“未上传文件”和“内容不足”的异常分支。
```

所以任务三、四、五这种任务不能只套 01 模板，必须补：

```text
判断是否上传文件
文档解析
判断内容有效
AI处理
指定回复
异常结束分支
```

---

## 6. 等级 E：examples 示例，只能参考结构

```text
examples/app_module_chain_example_env_specific.json
examples/file_upload_ai_summary_alt.json
examples/tool_call_complex_all_nodes_example.json
examples/tool_call_with_dataset_example.json
```

使用限制：

```text
1. examples 可能包含环境相关字段。
2. examples 可能有私有 appModule、pluginId、知识库、工具配置。
3. 不允许直接复制私有 ID 到新工作流。
4. 只参考节点排列、引用方式、结构设计。
```

---

## 7. 等级 F：archive / duplicates / metadata，默认不参与生成

```text
archive/duplicates/
archive/metadata/
.gitignore
MANIFEST.md
README.md
SECURITY_NOTE.md
```

使用规则：

```text
1. metadata 只用于文件来源、哈希、水印、授权说明。
2. duplicates 不作为主参考。
3. archive 不能覆盖 docs、patches、templates。
4. README 只能说明包用途，不能作为 JSON 结构规范。
```

---

## 8. 最终生成前强制检查顺序

每次生成或修改 JSON 后，必须按下面顺序检查：

```text
第 1 步：JSON 是否能解析。
第 2 步：顶层是否有 nodes、edges、chatConfig。
第 3 步：chatConfig.welcomeText 是否存在，开场白是否正确。
第 4 步：chatConfig.autoExecute 是否为对象，不能是布尔值。
第 5 步：chatConfig.fileSelectConfig 是否符合任务上传类型。
第 6 步：workflowStart.outputs 是否有 userFiles。
第 7 步：readFiles.fileUrlList 是否引用 userFiles。
第 8 步：所有 nodeId 是否唯一。
第 9 步：所有 edge 的 source / target 是否存在。
第 10 步：判断器 true / false 分支是否接对。
第 11 步：所有变量引用是否指向真实节点输出。
第 12 步：指定回复是否引用最终 AI 输出。
第 13 步：是否写死密钥、Token、Webhook、数据库密码。
第 14 步：任务书要求是否全部覆盖。
第 15 步：模板中的空字段是否已按任务补全。
第 16 步：防盗/归属信息是否只在 `_antiTheftMetadata` 和 `_antiTheftNodeMetadata`。
第 17 步：防盗/归属信息是否没有进入平台变量、节点输入输出、插件配置。
第 18 步：防盗/归属信息是否已脱敏，未包含完整邮箱、完整学号或真实联系方式。
第 19 步：防盗/归属信息是否只使用固定身份，未出现其他人姓名、邮箱、学号、账号或组织。
```

---

必须检查的字段：

```text
chatConfig.welcomeText
chatConfig.fileSelectConfig.canSelectFile
workflowStart.outputs.userFiles
readFiles.fileUrlList -> userFiles
AI节点输入变量 -> readFiles输出
answer节点 -> AI输出
```

---

## 9. 禁止行为

```text
1. 禁止只凭模板生成最终 JSON。
2. 禁止把 userGuide.welcomeText 当唯一开场白字段。
3. 禁止漏写 chatConfig.welcomeText。
4. 禁止把 autoExecute 写成 true / false。
5. 禁止把 userChatInput 当文件传给 readFiles。
6. 禁止编造 flowNodeType。
7. 禁止编造模型名、知识库 ID、插件 ID、Webhook URL。
8. 禁止写 REPLACE_ME、YOUR_WEBHOOK、示例链接、xxx 作为真实配置。
9. 禁止生成后只做 JSON 语法检查，不做字段级检查。
10. 禁止让低等级模板覆盖高等级补丁。
11. 禁止把防盗/归属信息写进平台能识别的变量字段。
12. 禁止把完整邮箱、完整学号、手机号、真实密钥写进 JSON。
13. 禁止 AI 自行生成、推断或替换防盗身份为其他人信息。
```

---

## 10. 一句话执行规则

```text
生成 FastGPT JSON 时：先读等级 S，遇场景读等级 A，再按等级 B 自检，最后才使用等级 D 模板；模板永远不能覆盖补丁和自检清单。
```
