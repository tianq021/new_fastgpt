# 安全检查简表

已按文本关键词扫描敏感字段。说明：Webhook、password、secret 等词在规范文档和模板字段名中正常出现，不代表存在真实密钥。

处理原则：

- 真实密钥、真实 Token、真实 Webhook 不应进入仓库。
- 模板中的密码、secret、webhook 字段只保留字段结构，导入后手动配置。
- 环境相关 appModule/pluginId 示例放在 examples，不作为通用模板。
