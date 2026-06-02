# 整理清单

整理时间：2026-06-02

## 核心模板校验

- `templates/01_file_upload_summary.json`：JSON 有效，nodes=6，edges=4
- `templates/02_form_input.json`：JSON 有效，nodes=4，edges=2
- `templates/03_user_select_branch.json`：JSON 有效，nodes=6，edges=4
- `templates/04_loop_batch.json`：JSON 有效，nodes=9，edges=9
- `templates/05_database_connection.json`：JSON 有效，nodes=4，edges=2
- `templates/06_wecom_webhook.json`：JSON 有效，nodes=4，edges=2
- `templates/07_dingtalk_webhook.json`：JSON 有效，nodes=4，edges=2
- `templates/08_feishu_webhook.json`：JSON 有效，nodes=4，edges=2
- `templates/09_variable_update.json`：JSON 有效，nodes=6，edges=4
- `templates/10_tool_call_basic.json`：JSON 有效，nodes=6，edges=4
- `templates/11_fetch_url_tool.json`：JSON 有效，nodes=5，edges=3
- `examples/app_module_chain_example_env_specific.json`：JSON 有效，nodes=6，edges=4
- `examples/file_upload_ai_summary_alt.json`：JSON 有效，nodes=6，edges=4
- `examples/tool_call_complex_all_nodes_example.json`：JSON 有效，nodes=29，edges=16
- `examples/tool_call_with_dataset_example.json`：JSON 有效，nodes=10，edges=8

## 主要调整

- 根目录只保留 README 和 .gitignore。
- 规则集中到 docs。
- 稳定母版集中到 templates。
- 环境相关案例集中到 examples。
- 旧资料与重复样例集中到 archive，默认不作为主线读取。
- JSON 已统一 pretty format，便于 Git diff 和人工检查。
