# new_fastgpt

FastGPT JSON 生成与工作流模板研究目录，仅用于学习和本地实验。

当前统一入口：

`workflow_template_generator_V4/`

当前只保留一条最终路线：基于 `FastGPT-main` 源码节点模板生成可导入的工作流模板生成器。

构建命令：

```powershell
python workflow_template_generator_V4\build_workflow_template_generator.py
```

输出：

`workflow_template_generator_V4/fastgpt_workflow_template_generator.json`

核心方向：AI 只生成快、稳、清晰的 FastGPT 工作流模板骨架；模型、提示词、知识库、Webhook、数据库等核心内容由用户导入后填写。
