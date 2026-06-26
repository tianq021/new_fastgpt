# FastGPT 工作流模板生成器 V5 目标

## 当前目标

V5 的目标重新回到“文本拼接写入节点模板”的路线。

也就是说，V5 暂时不优先沿用 V4 的源码轻量索引思路，而是把生成 FastGPT 工作流所需的节点模板、节点说明、输入输出规则、连线规则和自检规则，整理成可直接拼接进工作流节点提示词或文本节点中的模板文本。

更具体地说，V5 要把项目里的文档、结构说明、提示词、已测 JSON、节点模板和错误自检规则，整理成工作流内部可读取的静态资料。最终目标是让 AI 模型运行时能根据这些内置资料，生成对应的 FastGPT 工作流 JSON。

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
- 保持输出目标为可导入 FastGPT 的完整工作流 JSON。
- 所有模板文本必须能追溯到平台源码、当前规则文档或已测 JSON。
- 不凭空编造模型、知识库 ID、Webhook、数据库连接、插件 ID、Token、API Key 或其它真实资源。

## 和 V4 的区别

V4 的重点是引用 FastGPT 源码和轻量源码索引，让模型按源码选择节点。

V5 的重点是把节点模板本身整理成文本内容，通过文本拼接喂给模型，让模型直接依据模板文本生成节点结构。

## 当前边界

当前只新建目标文档，不创建构建脚本，不生成工作流 JSON，不迁移 V4 内容。

后续再决定：

- 节点模板文本如何分组。
- 是否按节点类型拆分文档。
- 是否复用 `new_fastgpt_clean_core/templates` 中的已测 JSON。
- 是否生成一个新的 V5 工作流生成器 JSON。
- 是否把参考资料整理成多个资料包文档，例如核心规则包、节点模板包、文件上传包、表单包、判断分支包、代码运行包、Webhook/工具包、示例 JSON 包和自检包。
