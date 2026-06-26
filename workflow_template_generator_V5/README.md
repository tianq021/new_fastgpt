# FastGPT 工作流模板生成器 V5 / V5.1 目标

## 当前目标

V5 当前已经存在实验性工作流 JSON：

```text
workflow_template_generator_V5/fastgpt_workflow_template_generator_v5.json
```

该 JSON 是实验性生成器，用于验证“文本拼接资料包 + AI 生成 + AI 检查 + AI 修复”的工作流模板生成路线。

V5.1 的目标调整为：骨架模板生成器 + 连线专项自检修复。

也就是说，V5.1 不再追求一次性生成完整可投产的 FastGPT 业务工作流 JSON，而是生成“大致可导入、可参考、可人工补全”的工作流骨架模板，并重点增强对 FastGPT 连线错误的识别和修复能力。

重点修复的问题包括：

- `sourceHandle` 被错误写成输出变量 key，例如 `userFiles`、`answerText`、`system_text`。
- `targetHandle` 被错误写成输入变量 key，例如 `fileUrlList`、`userChatInput`、`text`。
- 把变量传值误写到 `edges` 里，而不是写到节点 `inputs.value` 或文本变量 `{{$nodeId.outputKey$}}` 中。
- 普通节点连线没有使用 `nodeId-source-right` / `nodeId-target-left` 这类平台连接点。

V5.1 不再只检查 edges 连线，还必须检查变量传值链路。

重点检查：

- edges 只表示流程顺序。
- `inputs.value` / 文本变量引用负责传值。
- code `params.xxx` 必须有同名 inputs。
- code return 必须匹配 outputs。
- textEditor 必须拼接上游变量。
- chatNode.userChatInput 必须引用真实上游输出。
- answerNode 必须引用最终输出。

V5.1 新增代码节点 JSON 字符串转义检查。

code 节点的 `code.value` 是 JSON 字符串，因此 JS 正则和换行符必须二次转义。

重点禁止：

- `/\s+/`
- `split('\n')`

推荐：

- `/\\s+/`
- `split(/\\r?\\n/)`

最终归一化节点会先清理 Markdown 包裹，再尝试 `JSON.parse`；如果失败，会尝试修复常见代码字符串转义问题后再次解析。如果仍然失败，会返回修正后的原文本，此类错误需要人工检查。

V5.1 输出重点是结构清楚、节点合理、方便人工配置的模板，而不是完整业务 JSON。

也就是说，V5 暂时不优先沿用 V4 的源码轻量索引思路，而是把生成 FastGPT 工作流所需的节点模板、节点说明、输入输出规则、连线规则和自检规则，整理成可直接拼接进工作流节点提示词或文本节点中的模板文本。

更具体地说，V5 要把项目里的文档、结构说明、提示词、已测 JSON、节点模板和错误自检规则，整理成工作流内部可读取的静态资料。V5.1 则在此基础上，把最终输出定位为可导入、可人工补全的 FastGPT 工作流模板 JSON，并增加连线专项自检修复步骤。

## 工作边界

1. 只能在 `workflow_template_generator_V5/` 文件夹内新建、修改和整理文件。
2. 不修改 `FastGPT-main/` 平台源码。
3. 不修改 V2、V3、V4 目录。
4. 不修改 `new_fastgpt_clean_core/`、`fastgpt_发布包/` 或其它参考资料目录。
5. `FastGPT-main/` 是平台源码依据，只能读取、摘录、对照和总结。
6. 其它项目文件、文档、模板、示例 JSON 都可以作为只读参考。

## 参考范围

V5 可以参考项目内任何有帮助的文件，但所有产物必须落在 `workflow_template_generator_V5/`。

主要参考来源：

- `FastGPT-main/`：FastGPT 平台源码，用于确认真实节点类型、输入输出、源码模板和导入逻辑。
- `new_fastgpt_clean_core/docs/`：当前整理后的规则文档，用于确定 JSON 顶层结构、节点规范、常见错误和自检清单。
- `new_fastgpt_clean_core/docs/patches/`：代码运行、判断器、开场白、Webhook、文件上传等专项补丁。
- `new_fastgpt_clean_core/templates/`：已测模板 JSON，优先用于抽取真实节点结构。
- `new_fastgpt_clean_core/examples/`：复杂案例参考，只学习结构，不直接当通用模板照抄。
- `workflow_template_generator_V4/`：上一版思路参考，只读，不迁移实现。
- 根目录 `目标.md`：文本拼接资料包路线的流程参考。

参考优先级暂定为：

`FastGPT-main/` 平台源码 > `new_fastgpt_clean_core/docs/` 当前规则 > `new_fastgpt_clean_core/docs/patches/` 专项补丁 > `new_fastgpt_clean_core/templates/` 已测 JSON > `new_fastgpt_clean_core/examples/` 案例 > V4 历史实现。

## 预期方向

- 用文本拼接承载节点模板。
- 让 AI 在生成工作流 JSON 时直接读取这些模板文本。
- 节点模板文本要尽量清晰、稳定、可复用。
- 优先覆盖常用、已测、可导入的节点结构。
- 对复杂节点先写规则和注意事项，再逐步补模板。
- 输出目标改为可导入、可参考、可人工补全的 FastGPT 工作流模板 JSON。
- 不追求完整业务流，不自动补齐真实模型、知识库、Webhook、数据库、插件、Token、API Key 或 secret。
- 连线检查要作为 V5.1 的重点能力，特别检查 `sourceHandle` / `targetHandle` 是否误用了变量 key。
- 变量传值链路也要作为 V5.1 的重点能力，特别检查 code 输入输出、textEditor 变量拼接、chatNode 输入引用和 answerNode 最终回复引用。
- 所有模板文本必须能追溯到平台源码、当前规则文档或已测 JSON。
- 不凭空编造模型、知识库 ID、Webhook、数据库连接、插件 ID、Token、API Key 或其它真实资源。

## 和 V4 的区别

V4 的重点是引用 FastGPT 源码和轻量源码索引，让模型按源码选择节点。

V5 的重点是把节点模板本身整理成文本内容，通过文本拼接喂给模型，让模型直接依据模板文本生成节点结构。

## 当前边界

当前 V5 已有实验性 JSON。后续修改优先围绕该 JSON 的文本资料包、检查提示词、修复提示词和最终归一化链路进行。

V5.1 的修改边界：

1. 可以修改 `workflow_template_generator_V5/README.md`。
2. 可以修改 `workflow_template_generator_V5/fastgpt_workflow_template_generator_v5.json`。
3. 不修改 V2、V3、V4。
4. 不修改 `FastGPT-main/`、`new_fastgpt_clean_core/`、`fastgpt_发布包/`。
5. 不追求完整业务 JSON，只生成可导入、可人工补全的模板。

后续再决定：

- 节点模板文本如何分组。
- 是否按节点类型拆分文档。
- 是否复用 `new_fastgpt_clean_core/templates` 中的已测 JSON。
- 是否生成一个新的 V5 工作流生成器 JSON。
- 是否把参考资料整理成多个资料包文档，例如核心规则包、节点模板包、文件上传包、表单包、判断分支包、代码运行包、Webhook/工具包、示例 JSON 包和自检包。
