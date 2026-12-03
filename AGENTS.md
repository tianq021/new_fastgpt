# AGENTS.md

本仓库是 FastGPT 工作流 JSON 的生成 / 研究与课程作业目录，不是单一应用：没有 `package.json`、测试框架或统一构建入口，脚本都是独立的 Python / Node 单文件。文档、交付物、README 一律用中文。

> 2026-12-03 目录重排：资料/源码/工作区/工具/归档已分层。旧文档里的 `fastgpt_发布包/...`、`fastgptint/10.x/...` 等路径都已失效，一律以下面的新路径为准。

## 目录位置（唯一口径）

| 内容 | 新位置 |
| --- | --- |
| 平台源码（只读参考） | `01_平台源码/FastGPT-main/`（4.15.0-5） |
| 规范与资料 | `02_规范与资料/fastgpt_发布包/`、`02_规范与资料/new_fastgpt_clean_core/` |
| 节点分析 / 防盗标识 / API 备忘 | `02_规范与资料/` 下的三个 md/txt |
| 日期工作区 | `03_工作区/fastgptint/<MM.DD>/` |
| 校验器与生成脚本 | `04_工具与服务/tools/`、`04_工具与服务/new_test_json/` |
| 文档服务 | `04_工具与服务/document_service_reference/` |
| 历史生成器与旧产物 | `99_归档/`（只作存档） |

## 每日工作目录（硬性规则）

1. 工作区是 `03_工作区/fastgptint/`，所有当日新建/生成/下载/修改的文件都放当天目录 `03_工作区/fastgptint/<MM.DD>/`。
2. 不存在就创建；已存在就直接用，不要建重复日期目录。
3. 不得把当日文件放到仓库根目录、其他日期目录或其他业务目录。
4. 其他目录的资料只读参考；未经用户明确要求，不得修改、移动或删除。
5. 用户明确指定工作目录或目标文件时，优先遵循用户指定。

## 不要照旧资料生成 JSON

- `99_归档/workflow_template_generator_V2~V6` 只作历史记录：**不要照它生成 JSON，也不要读它的文档**。
- 生成 JSON 统一先看 `02_规范与资料/fastgpt_发布包/`，规则与节点细节看 `02_规范与资料/new_fastgpt_clean_core/docs/`。
- ⚠️ 这些资料里的节点 `version` 是旧的（如代码节点 481）。**本机 4.14.26 要求代码节点 `version: 482`**，照抄会导致应用页前端白屏（后端接口仍全部 200，只测接口发现不了）。需要标准结构时，从本地实例「从模板新建」一个官方工作流，再用 `GET /api/core/app/detail?appId=` 抄节点。

## 常用命令

校验：

- 工作流 JSON：`node 04_工具与服务/tools/validate_fastgpt_workflow.js <文件.json>`
- ⚠️ 该脚本是给"文档处理任务模板"写的，硬性要求 `readFiles`、`textEditor`、`maxFiles=10`；拿它校验别的任务会报无关错误，其通用检查仍可用。
- 文档服务：`04_工具与服务/document_service_reference/`，需 `pip install -r requirements.txt`，并设 `DOCUMENT_SERVICE_TOKEN`、`DOCUMENT_SERVICE_PUBLIC_BASE_URL`，独立于 `FastGPT-main`。

生成（仅在用户明确要求时使用）：`04_工具与服务/new_test_json/` 下的单文件脚本，直接 `python <脚本>`，产物写入脚本所在目录。

## FastGPT JSON 生成硬规则

完整规则见 `02_规范与资料/new_fastgpt_clean_core/docs/`，最容易踩的几点：

- 顶层 `nodes` / `edges` / `chatConfig`；`nodeId` 唯一。
- 变量引用必须带 `$`：`{{$nodeId.outputKey$}}`；写成 `{{node.output}}` 导入后会当纯文本显示。
- `edges` 只表示顺序：`sourceHandle=<id>-source-right`、`targetHandle=<id>-target-left`；分支节点用 `<id>-source-<分支>`。不要把变量 key 写进 handle。
- 传值写在节点 `inputs[].value`（数组式，如 `["start","userChatInput"]`），不是 edges。
- `chatConfig.autoExecute` 必须是对象 `{"open":true}`（不是布尔）；`welcomeText` 非空。
- 文件上传：`workflowStart.outputs` 要有 `userFiles`，`readFiles.fileUrlList=[["start","userFiles"]]`，`canSelectFile:true`。
- **代码节点**：动态输入容器 key `system_addInputParam`；业务输入带 `canEdit:true`（否则沙箱只收到 `{}`）；输出用 `system_addOutputParam` / `system_rawResponse` / `error`；`code.value` 是纯 JS 字符串（`function main({data1}){...}`）。
- **动态输出引用用 output `id`**：如 `["<codeNodeId>","qLUQfhG0ILRX"]`，写 key（`result`）不报错但拿到空值。
- 绝不编造模型 ID、知识库/数据集 ID、插件/应用 ID、Webhook、Token、API Key——留空或省略，导入后由用户填。不使用 `REPLACE_ME`、`xxx`、`YOUR_WEBHOOK` 等占位符。

## 防盗标识（本仓库特有）

生成 JSON 需要归属标识时，固定用脱敏身份，把 `[SourceMark:tianq|tianq021 at google mail|202403****8046]` 追加到每个节点 `intro` 末尾，保留原 intro：

- 不能写进 `chatConfig.variables` 或 `userGuide.inputs.variables.value`（会被当全局变量）。
- 不能出现完整邮箱 / 学号 / 手机号 / 密钥 / Webhook。
- 不能让 AI 自行推断或替换成其他人身份。
- 自定义 `_antiTheft*` 字段导入后被平台再次导出可能被清洗，需要跨导入存活时用 `intro`。

详见 `02_规范与资料/FastGPT_防盗标识方案总结.md`。

## 约定

- 生成脚本可重复运行且会覆盖产物；要改内容就改脚本再重新运行，不要手改生成的 JSON。
- 日期目录里 `班级_姓名_学号` 是占位符，交付前改成真实信息。
- 环境是 Windows + PowerShell；生成脚本用 `python` 调用。
- 生成 JSON 时，模型 / API / 链接这类环境相关配置必须提醒用户手动改。
- 必须生成防盗约束。
- `01_平台源码/FastGPT-main` 是平台开源文件；资料不足以还原完整工作流时，必要时逆向分析它，并告诉用户"当前文件不足以支撑 json，需要逆向分析平台文件"。
- 一个任务交两个文件：JSON + 使用说明。

## 本地实例（4.14.26）

- 地址 http://127.0.0.1:3000，账号 `root` / `1234`
- 部署目录 `03_工作区/fastgptint/11.29/fastgpt-local/`，启动用 `start-fastgpt.ps1`
- 模型写进 Mongo `system_models`（4.14.26 不读 `config.json` 的 llmModels）
- 不要用单层 sha256 改 root 密码：网页登录的正常存储值是 `sha256(sha256(明文) 的 hex 文本)`
