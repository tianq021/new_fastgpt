# FastGPT 工作区索引

整理日期：2026-12-03　｜　目标：只保留关键内容，结构一层可读

这个文件夹是 **FastGPT 平台源码 + 规范资料 + 日期工作区** 的集合，不是单一应用：没有统一构建入口，脚本都是独立的 Python / Node 单文件。

## 目录结构

```
G:\new_fastgpt\
├─ 01_平台源码\
│   └─ FastGPT-main\            FastGPT 开源代码快照（4.15.0-5，只读参考）
├─ 02_规范与资料\
│   ├─ fastgpt_发布包\          完整资料包 A002：规范、节点母版、通过 JSON、校验脚本
│   ├─ new_fastgpt_clean_core\  第二批整理：docs / templates / examples / archive
│   ├─ FastGPT工作流节点全量分析.md
│   ├─ FastGPT_防盗标识方案总结.md
│   └─ API.txt
├─ 03_工作区\
│   └─ fastgptint\              日期工作区（所有当日产出放这里）
│       ├─ 11.29\fastgpt-local\ 本地 Docker 部署：docker-compose.yml、config.json、start-fastgpt.ps1
│       └─ 12.03\               文本翻译官工作流 JSON + 使用说明
├─ 04_工具与服务\
│   ├─ tools\                   工作流 JSON 校验器、docx/pdf 渲染脚本
│   ├─ new_test_json\           生成脚本与产出 JSON（v3/v4/v5、审查修订）
│   └─ document_service_reference\ 独立文档服务（FastAPI，需单独装依赖）
├─ 99_归档\
│   ├─ workflow_template_generator_V2~V6\  历史生成器（只作存档，不要照它生成）
│   ├─ generated\ output\ tmp\  历史中间产物
│   └─ .idea\ .agents\ .workbuddy\  旧 IDE / 工具痕迹
├─ AGENTS.md                     AI 协作规则（硬规则在这里）
├─ README.md                     本文件
└─ .gitignore
```

## 快速导航

| 我要做什么 | 去哪里 |
| --- | --- |
| 写 / 改工作流 JSON | 先看 `02_规范与资料/fastgpt_发布包/`，细节看 `02_规范与资料/new_fastgpt_clean_core/docs/` |
| 查节点能填什么 | `02_规范与资料/FastGPT工作流节点全量分析.md` |
| 校验收到的 JSON | `04_工具与服务/tools/validate_fastgpt_workflow.js`（注意：它是给"文档处理模板"写的，要求 readFiles/textEditor/maxFiles=10） |
| 起本地 FastGPT | `03_工作区/fastgptint/11.29/fastgpt-local/start-fastgpt.ps1` |
| 今天的产出 | `03_工作区/fastgptint/<MM.DD>/` |
| 看平台实现逻辑 | `01_平台源码/FastGPT-main/`（**版本 4.15.0-5，不等于运行版本**） |

## 本地实例关键信息

| 项 | 值 |
| --- | --- |
| 访问地址 | http://127.0.0.1:3000 |
| 账号 | `root` / `1234` |
| 运行版本 | 镜像 `ghcr.io/labring/fastgpt:v4.14.26`（**不是**源码 4.15.0-5） |
| 部署目录 | `03_工作区/fastgptint/11.29/fastgpt-local/` |
| 模型 | 本地 Ollama：`qwen3:1.7b`（对话）、`quentinz/bge-large-zh-v1.5:f32`（向量） |
| 模型注册方式 | 4.14.26 **不读** `config.json` 里的 llmModels，模型要写进 Mongo `system_models`（走 `POST /api/core/ai/model/update`） |

## 两个必知的版本差异（踩过坑）

1. **代码节点 `version` 是 `482`**（`userGuide`/`workflowStart`/`chatNode`/`answerNode` 是 `481`，`textEditor` 是 `486`）。写成 481 会导致应用页前端白屏，但后端接口全部 200——只测接口发现不了。
2. **动态输出引用要用 output `id` 不是 `key`**：代码节点 `result` 的 id 是 `qLUQfhG0ILRX`，下游要写 `["<codeNodeId>","qLUQfhG0ILRX"]`，写 key 会静默拿到空值。
3. 代码节点动态输入容器 key 是 `system_addInputParam`，业务输入需 `canEdit: true`。

## 版本与状态说明

- `01_平台源码/FastGPT-main`：4.15.0-5（2026 年快照）
- 实际运行：4.14.26 镜像，官方已停止维护 4.14.x（当前维护 4.15–4.18）
- 工作流交付格式参照 4.14.26 实测验证结果，不以源码版本推断行为

详细工作约定见 [AGENTS.md](AGENTS.md)。
