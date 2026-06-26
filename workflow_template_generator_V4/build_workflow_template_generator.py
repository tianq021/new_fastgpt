import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = Path(__file__).resolve().parent
OUT_JSON = OUT_DIR / "fastgpt_workflow_template_generator.json"
OUT_MD = OUT_DIR / "README.md"

WORKFLOW_CORE_FILES = [
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "node" / "constant.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "node" / "agent" / "constants.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "constants.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "utils.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "type" / "node.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "type" / "edge.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "type" / "io.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "type" / "index.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "template" / "constants.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "template" / "input.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "template" / "output.ts",
    ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "template" / "tip.ts",
    ROOT / "FastGPT-main" / "projects" / "app" / "src" / "pageComponents" / "dashboard" / "agent" / "utils" / "appTemplateParse.ts",
]

SYSTEM_TEMPLATE_DIR = ROOT / "FastGPT-main" / "packages" / "global" / "core" / "workflow" / "template" / "system"
SYSTEM_TEMPLATE_FILES = sorted(
    [
        *SYSTEM_TEMPLATE_DIR.rglob("*.ts"),
        *SYSTEM_TEMPLATE_DIR.rglob("*.tsx"),
    ],
    key=lambda path: path.relative_to(ROOT).as_posix(),
)

SOURCE_CODE_FILES = list(dict.fromkeys([*WORKFLOW_CORE_FILES, *SYSTEM_TEMPLATE_FILES]))

REFERENCE_JSON_TEMPLATES = [
    ROOT / "new_fastgpt_clean_core" / "templates" / "01_file_upload_summary.json",
    ROOT / "new_fastgpt_clean_core" / "templates" / "02_form_input.json",
    ROOT / "new_fastgpt_clean_core" / "templates" / "03_user_select_branch.json",
    ROOT / "new_fastgpt_clean_core" / "templates" / "04_loop_batch.json",
    ROOT / "new_fastgpt_clean_core" / "templates" / "09_variable_update.json",
    ROOT / "new_fastgpt_clean_core" / "templates" / "10_tool_call_basic.json",
]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").strip()


def compact_text(text: str, max_chars: int = 18000) -> str:
    text = re.sub(r"\n{3,}", "\n\n", text)
    if len(text) <= max_chars:
        return text
    head = text[: max_chars // 2]
    tail = text[-max_chars // 2 :]
    return head + "\n\n...中间源码略，保留首尾关键定义...\n\n" + tail


def section(title: str, body: str) -> str:
    return f"\n\n## {title}\n\n```text\n{body}\n```"


def node_catalog_text() -> str:
    return """FastGPT 源码节点选择目录。

目标：根据用户需求，先判断需要哪些节点，再用源码节点模板库生成可导入工作流模板。

底层事实：
1. 导入工作流识别顶层 nodes、edges、chatConfig。
2. workflow 应用必须包含 flowNodeType=workflowStart 的入口节点。
3. 画布存储节点是 StoreNodeItemType：必须有 nodeId、flowNodeType、name、inputs、outputs，可带 position。
4. 源码模板是 FlowNodeTemplateType，生成时要转成 StoreNodeItemType，不要原样保留 id/templateType 当作运行必需字段。
5. edges 只需要 source、target、sourceHandle、targetHandle。

节点选择规则：
- 必须以 FlowNodeTypeEnum 和 template/system 源码模板为准。
- 普通 workflow 默认包含 userGuide、workflowStart、answerNode。
- AI 处理优先使用 chatNode；分类可考虑 classifyQuestion；结构化抽取可考虑 contentExtract。
- 知识库检索可考虑 datasetSearchNode，知识库引用拼接可考虑 datasetConcatNode。
- 文本拼接和固定模板文本使用 textEditor。
- 文件上传解析使用 readFiles，并同步开启 chatConfig.fileSelectConfig。
- 条件分支使用 ifElseNode。
- 用户交互表单使用 formInput，多选/单选交互使用 userSelect。
- JS/Python 处理、校验、格式转换、合并数据使用 code。
- 流程变量更新使用 variableUpdate。
- AI 工具链使用 tools；单工具或系统工具节点使用 tool、toolSet、toolParams；工具链结束使用 stopTool。
- HTTP 请求使用 httpRequest468。
- Agent 能力使用 agent。
- 运行应用或插件使用 appModule、pluginModule、runApp、runPlugin、pluginInput、pluginOutput。
- 循环和批处理根据源码模板使用 loop、loopStart、loopEnd、loopRun、loopRunStart、loopRunBreak、parallelRun。
- comment、emptyNode、pluginConfig、customFeedback 等节点只有在需求明确需要时使用。

模板生成策略：
1. 先选择节点，不要直接生成 nodes。
2. 必须只选择 FastGPT 源码 FlowNodeTypeEnum 和源码模板中存在的 flowNodeType。
3. 复杂需求拆成输入、预处理、AI 处理、分支、工具、输出。
4. 业务核心内容只写导入后填写说明，不编造模型、知识库、Webhook、数据库、Token、插件 ID。
5. 节点越少越好，优先清晰稳定；只有需求明确时才选择高级节点或容器节点。"""


def source_template_library_text() -> str:
    chunks = [
        "FastGPT 源码节点模板库轻量索引。\n",
        "使用方式：nodes AI 必须参考这些源码定义生成 StoreNodeItemType 节点；不要编造源码中不存在的 flowNodeType、input key 或 output key。\n",
        "注意：V4 引用 template/system 下所有节点模板，但这里只内置轻量源码摘要，避免导入后页面过重导致无法进入。\n",
    ]
    for path in SOURCE_CODE_FILES:
        rel = path.relative_to(ROOT).as_posix()
        chunks.append(section(rel, compact_text(read_text(path))))
    return "\n".join(chunks)


def verified_json_library_text() -> str:
    chunks = [
        "已测导出 JSON 模板参考库。\n",
        "这些模板用于观察真实导出形态。源码模板优先，已测 JSON 用于连线、position、chatConfig 和复杂结构参考。\n",
    ]
    for path in REFERENCE_JSON_TEMPLATES:
        rel = path.relative_to(ROOT).as_posix()
        chunks.append(section(rel, compact_text(read_text(path), max_chars=12000)))
    return "\n".join(chunks)


def node_meta(label: str) -> dict:
    return {
        "schema": "source_node_template_workflow_v1",
        "purpose": "生成器自身节点说明；不作为 FastGPT 运行变量使用。",
        "label": label,
    }


def user_guide() -> dict:
    return {
        "nodeId": "userGuide",
        "name": "common:core.module.template.system_config",
        "intro": "common:core.module.template.system_config_info",
        "avatar": "core/workflow/template/systemConfig",
        "flowNodeType": "userGuide",
        "position": {"x": 120, "y": -520},
        "version": "481",
        "inputs": [
            {
                "key": "welcomeText",
                "renderTypeList": ["hidden"],
                "valueType": "string",
                "label": "core.app.Welcome Text",
                "value": "#### FastGPT 源码节点模板生成器\n输入想搭建的工作流类型，我会先判断节点，再按 FastGPT 源码模板生成可导入模板 JSON。",
            },
            {
                "key": "variables",
                "renderTypeList": ["hidden"],
                "valueType": "any",
                "label": "core.app.Chat Variable",
                "value": [],
            },
            {
                "key": "questionGuide",
                "valueType": "any",
                "renderTypeList": ["hidden"],
                "label": "core.app.Question Guide",
                "value": {"open": False},
            },
            {"key": "tts", "renderTypeList": ["hidden"], "valueType": "any", "label": "", "value": {"type": "web"}},
            {
                "key": "whisper",
                "renderTypeList": ["hidden"],
                "valueType": "any",
                "label": "",
                "value": {"open": False, "autoSend": False, "autoTTSResponse": False},
            },
            {"key": "scheduleTrigger", "renderTypeList": ["hidden"], "valueType": "any", "label": "", "value": None},
        ],
        "outputs": [],
        "_generatorNodeMetadata": node_meta("系统配置"),
    }


def workflow_start() -> dict:
    return {
        "nodeId": "start",
        "name": "流程开始",
        "intro": "接收用户要生成的 FastGPT 工作流模板需求",
        "avatar": "core/workflow/template/workflowStart",
        "flowNodeType": "workflowStart",
        "position": {"x": 620, "y": -360},
        "version": "481",
        "inputs": [
            {
                "key": "userChatInput",
                "renderTypeList": ["reference", "textarea"],
                "valueType": "string",
                "label": "workflow:user_question",
                "required": True,
                "toolDescription": "用户要生成的 FastGPT 工作流模板需求",
                "debugLabel": "",
            }
        ],
        "outputs": [
            {
                "id": "userChatInput",
                "key": "userChatInput",
                "label": "common:core.module.input.label.user question",
                "type": "static",
                "valueType": "string",
                "description": "",
            }
        ],
        "_generatorNodeMetadata": node_meta("流程开始"),
    }


def text_editor(node_id: str, name: str, value: str, x: int, y: int) -> dict:
    return {
        "nodeId": node_id,
        "name": name,
        "intro": "文本拼接节点，内置源码资料或拼接 AI 输入",
        "avatar": "core/workflow/template/textConcat",
        "flowNodeType": "textEditor",
        "position": {"x": x, "y": y},
        "inputs": [
            {
                "key": "system_textareaInput",
                "renderTypeList": ["textarea"],
                "valueType": "string",
                "required": True,
                "label": "workflow:concatenation_text",
                "placeholder": "workflow:input_variable_list",
                "value": value,
                "debugLabel": "",
                "toolDescription": "",
            }
        ],
        "outputs": [
            {
                "id": "system_text",
                "key": "system_text",
                "label": "workflow:concatenation_result",
                "type": "static",
                "valueType": "string",
                "description": "",
            }
        ],
        "_generatorNodeMetadata": node_meta(name),
    }


def chat_node(node_id: str, name: str, system_prompt: str, user_input, x: int, y: int) -> dict:
    return {
        "nodeId": node_id,
        "name": name,
        "intro": "AI 大模型对话",
        "avatar": "core/workflow/template/aiChat",
        "flowNodeType": "chatNode",
        "showStatus": True,
        "position": {"x": x, "y": y},
        "version": "4.9.7",
        "inputs": [
            {"key": "model", "renderTypeList": ["settingLLMModel", "reference"], "label": "common:core.module.input.label.aiModel", "valueType": "string", "debugLabel": "", "toolDescription": ""},
            {"key": "temperature", "renderTypeList": ["hidden"], "label": "", "valueType": "number", "value": 0},
            {"key": "maxToken", "renderTypeList": ["hidden"], "label": "", "valueType": "number"},
            {"key": "isResponseAnswerText", "renderTypeList": ["hidden"], "label": "", "value": True, "valueType": "boolean"},
            {"key": "aiChatQuoteRole", "renderTypeList": ["hidden"], "label": "", "valueType": "string", "value": "system"},
            {"key": "quoteTemplate", "renderTypeList": ["hidden"], "label": "", "valueType": "string"},
            {"key": "quotePrompt", "renderTypeList": ["hidden"], "label": "", "valueType": "string"},
            {"key": "aiChatVision", "renderTypeList": ["hidden"], "label": "", "valueType": "boolean", "value": False},
            {"key": "aiChatReasoning", "renderTypeList": ["hidden"], "label": "", "valueType": "boolean", "value": True},
            {"key": "aiChatTopP", "renderTypeList": ["hidden"], "label": "", "valueType": "number"},
            {"key": "aiChatStopSign", "renderTypeList": ["hidden"], "label": "", "valueType": "string"},
            {"key": "aiChatResponseFormat", "renderTypeList": ["hidden"], "label": "", "valueType": "string", "value": "json_object"},
            {"key": "aiChatJsonSchema", "renderTypeList": ["hidden"], "label": "", "valueType": "string"},
            {
                "key": "systemPrompt",
                "renderTypeList": ["textarea", "reference"],
                "maxLength": 100000,
                "isRichText": True,
                "valueType": "string",
                "label": "common:core.ai.Prompt",
                "value": system_prompt,
                "description": "common:core.app.tip.systemPromptTip",
                "placeholder": "common:core.app.tip.chatNodeSystemPromptTip",
                "debugLabel": "",
                "toolDescription": "",
            },
            {"key": "history", "renderTypeList": ["numberInput", "reference"], "valueType": "chatHistory", "label": "common:core.module.input.label.chat history", "required": True, "min": 0, "max": 50, "value": 0, "description": "workflow:max_dialog_rounds"},
            {"key": "quoteQA", "renderTypeList": ["settingDatasetQuotePrompt"], "label": "", "debugLabel": "知识库引用", "valueType": "datasetQuote"},
            {"key": "fileUrlList", "renderTypeList": ["reference", "input"], "label": "app:workflow.user_file_input", "debugLabel": "文件链接", "valueType": "arrayString", "description": "app:workflow.user_file_input_desc"},
            {"key": "userChatInput", "renderTypeList": ["reference", "textarea"], "valueType": "string", "label": "workflow:user_question", "toolDescription": "用户问题", "required": True, "value": user_input, "debugLabel": ""},
        ],
        "outputs": [
            {"id": "history", "key": "history", "required": True, "label": "common:core.module.output.label.New context", "valueType": "chatHistory", "type": "static", "description": "将本次回复内容拼接上历史记录，作为新的上下文返回", "valueDesc": "{\n  obj: System | Human | AI;\n  value: string;\n}[]"},
            {"id": "answerText", "key": "answerText", "required": True, "label": "common:core.module.output.label.Ai response content", "valueType": "string", "type": "static", "description": "将在 stream 回复完毕后触发"},
            {"id": "reasoningText", "key": "reasoningText", "required": False, "label": "workflow:reasoning_text", "valueType": "string", "type": "static", "invalid": True, "description": ""},
            {"id": "system_error_text", "key": "system_error_text", "type": "error", "valueType": "string", "label": "workflow:error_text", "description": ""},
        ],
        "catchError": False,
        "_generatorNodeMetadata": node_meta(name),
    }


def code_merge_node() -> dict:
    code = """function main({ nodesText, edgesText, chatConfigText }) {
  function clean(text) {
    return String(text || "").trim().replace(/^```json\\s*/i, "").replace(/^```\\s*/i, "").replace(/```$/i, "").trim();
  }
  function parsePart(text, name) {
    try {
      return JSON.parse(clean(text));
    } catch (e) {
      return { __parseError: true, part: name, message: String(e && e.message ? e.message : e), raw: String(text || "") };
    }
  }
  function normalizeFastGptReferenceText(text) {
    return String(text).replace(/{{\\s*\\$?([A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+)\\$?\\s*}}/g, function (_, ref) {
      return "{{" + "$" + ref + "$" + "}}";
    });
  }
  function normalizeFastGptReferences(value) {
    if (typeof value === "string") return normalizeFastGptReferenceText(value);
    if (Array.isArray(value)) return value.map(normalizeFastGptReferences);
    if (value && typeof value === "object") {
      for (const key of Object.keys(value)) {
        value[key] = normalizeFastGptReferences(value[key]);
      }
    }
    return value;
  }
  const nodes = parsePart(nodesText, "nodes");
  const edges = parsePart(edgesText, "edges");
  const chatConfig = parsePart(chatConfigText, "chatConfig");
  if (Array.isArray(nodes)) {
    const firstChat = nodes.find((node) => node && node.flowNodeType === "chatNode");
    const answerNodes = nodes.filter((node) => node && node.flowNodeType === "answerNode");
    if (firstChat) {
      for (const answerNode of answerNodes) {
        if (!Array.isArray(answerNode.inputs)) answerNode.inputs = [];
        let textInput = answerNode.inputs.find((input) => input && input.key === "text");
        if (!textInput) {
          textInput = { key: "text" };
          answerNode.inputs.unshift(textInput);
        }
        textInput.renderTypeList = ["textarea", "reference"];
        textInput.valueType = "any";
        textInput.required = true;
        textInput.value = "{{" + "$" + firstChat.nodeId + ".answerText" + "$" + "}}";
      }
    }
    normalizeFastGptReferences(nodes);
  }
  const workflow = { nodes, edges, chatConfig };
  workflow._templateMetadata = {
    schema: "fastgpt_source_node_template_v1",
    sourceBasis: "FastGPT-main source FlowNodeTypeEnum, NodeInputKeyEnum, NodeOutputKeyEnum, FlowNodeTemplateType and StoreNodeItemType",
    purpose: "AI 根据 FastGPT 源码节点模板生成可导入工作流模板；核心业务内容由用户导入后填写。",
    fillAfterImport: ["选择实际模型", "填写业务提示词", "绑定知识库或数据集", "配置 Webhook、数据库、插件或工具", "补充表单字段、输出字段和判断条件", "完成导入和运行测试"]
  };
  return { workflowJsonText: JSON.stringify(workflow, null, 2) };
}"""
    return {
        "nodeId": "merge_workflow_json",
        "name": "合并完整模板 JSON",
        "intro": "把 nodes、edges、chatConfig 三段合并为完整工作流模板 JSON",
        "avatar": "core/workflow/template/codeRun",
        "flowNodeType": "code",
        "showStatus": True,
        "position": {"x": 4140, "y": -360},
        "inputs": [
            {"key": "system_addInputParam", "renderTypeList": ["addInputParam"], "valueType": "dynamic", "label": "", "required": False, "description": "这些变量会作为代码的运行的输入参数"},
            {"renderTypeList": ["reference"], "valueType": "string", "canEdit": True, "key": "nodesText", "label": "nodesText", "required": True, "value": ["nodes_ai", "answerText"]},
            {"renderTypeList": ["reference"], "valueType": "string", "canEdit": True, "key": "edgesText", "label": "edgesText", "required": True, "value": ["edges_ai", "answerText"]},
            {"renderTypeList": ["reference"], "valueType": "string", "canEdit": True, "key": "chatConfigText", "label": "chatConfigText", "required": True, "value": ["chat_config_ai", "answerText"]},
            {"key": "codeType", "renderTypeList": ["hidden"], "label": "", "valueType": "string", "value": "js"},
            {"key": "code", "renderTypeList": ["custom"], "label": "", "valueType": "string", "value": code},
        ],
        "outputs": [
            {"id": "system_addOutputParam", "key": "system_addOutputParam", "type": "dynamic", "valueType": "dynamic", "label": ""},
            {"id": "system_rawResponse", "key": "system_rawResponse", "label": "完整响应数据", "valueType": "object", "type": "static"},
            {"id": "workflowJsonText", "type": "dynamic", "key": "workflowJsonText", "valueType": "string", "label": "workflowJsonText"},
            {"id": "error", "key": "error", "label": "错误信息", "valueType": "string", "type": "error"},
        ],
        "catchError": False,
        "_generatorNodeMetadata": node_meta("合并完整模板 JSON"),
    }


def code_final_normalize_node() -> dict:
    code = """function main({ repairText }) {
  function clean(text) {
    return String(text || "").trim().replace(/^```json\\s*/i, "").replace(/^```\\s*/i, "").replace(/```$/i, "").trim();
  }
  function normalizeFastGptReferenceText(text) {
    return String(text).replace(/{{\\s*\\$?([A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+)\\$?\\s*}}/g, function (_, ref) {
      return "{{" + "$" + ref + "$" + "}}";
    });
  }
  function normalizeFastGptReferences(value) {
    if (typeof value === "string") return normalizeFastGptReferenceText(value);
    if (Array.isArray(value)) return value.map(normalizeFastGptReferences);
    if (value && typeof value === "object") {
      for (const key of Object.keys(value)) {
        value[key] = normalizeFastGptReferences(value[key]);
      }
    }
    return value;
  }
  const text = clean(repairText);
  try {
    const workflow = normalizeFastGptReferences(JSON.parse(text));
    return { normalizedJsonText: JSON.stringify(workflow, null, 2) };
  } catch (e) {
    return { normalizedJsonText: normalizeFastGptReferenceText(text) };
  }
}"""
    return {
        "nodeId": "final_normalize_workflow_json",
        "name": "最终变量引用归一化",
        "intro": "修复最终 JSON 中遗漏的 FastGPT 变量引用 $ 符号",
        "avatar": "core/workflow/template/codeRun",
        "flowNodeType": "code",
        "showStatus": True,
        "position": {"x": 5800, "y": -520},
        "inputs": [
            {"key": "system_addInputParam", "renderTypeList": ["addInputParam"], "valueType": "dynamic", "label": "", "required": False, "description": "这些变量会作为代码的运行的输入参数"},
            {"renderTypeList": ["reference"], "valueType": "string", "canEdit": True, "key": "repairText", "label": "repairText", "required": True, "value": ["repair_ai", "answerText"]},
            {"key": "codeType", "renderTypeList": ["hidden"], "label": "", "valueType": "string", "value": "js"},
            {"key": "code", "renderTypeList": ["custom"], "label": "", "valueType": "string", "value": code},
        ],
        "outputs": [
            {"id": "system_addOutputParam", "key": "system_addOutputParam", "type": "dynamic", "valueType": "dynamic", "label": ""},
            {"id": "system_rawResponse", "key": "system_rawResponse", "label": "完整响应数据", "valueType": "object", "type": "static"},
            {"id": "normalizedJsonText", "type": "dynamic", "key": "normalizedJsonText", "valueType": "string", "label": "normalizedJsonText"},
            {"id": "error", "key": "error", "label": "错误信息", "valueType": "string", "type": "error"},
        ],
        "catchError": False,
        "_generatorNodeMetadata": node_meta("最终变量引用归一化"),
    }


def code_parse_clarification_node() -> dict:
    code = """function main({ clarificationText }) {
  function clean(text) {
    return String(text || "").trim().replace(/^```json\\s*/i, "").replace(/^```\\s*/i, "").replace(/```$/i, "").trim();
  }
  function fallbackQuestion() {
    return "请补充这个工作流要处理什么输入、输出什么结果、是否需要文件上传、知识库、外部工具或通知。";
  }
  const raw = clean(clarificationText);
  let data = {};
  try {
    data = JSON.parse(raw);
  } catch (e) {
    data = { canGenerate: false, clarificationQuestion: fallbackQuestion(), raw };
  }
  const canGenerate = data.canGenerate === true;
  const clarificationQuestion = String(data.clarificationQuestion || fallbackQuestion()).trim();
  const normalizedRequirement = [
    "澄清后的工作流目标：" + String(data.clarifiedGoal || "").trim(),
    "工作流类型：" + String(data.workflowType || "未明确").trim(),
    "需要能力：" + (Array.isArray(data.requiredCapabilities) ? data.requiredCapabilities.join("、") : String(data.requiredCapabilities || "未明确")),
    "缺失信息：" + (Array.isArray(data.missingInfo) ? data.missingInfo.join("、") : String(data.missingInfo || "")),
    "生成假设：" + (Array.isArray(data.assumptions) ? data.assumptions.join("、") : String(data.assumptions || "")),
    "原始需求：" + String(data.originalRequest || "").trim()
  ].filter(function (line) {
    return line && !line.endsWith("：");
  }).join("\\n");
  return {
    canGenerateText: canGenerate ? "true" : "false",
    clarificationQuestion,
    normalizedRequirement: normalizedRequirement || raw
  };
}"""
    return {
        "nodeId": "parse_clarification",
        "name": "解析澄清结果",
        "intro": "把需求澄清 AI 的 JSON 结果解析成可分支字段",
        "avatar": "core/workflow/template/codeRun",
        "flowNodeType": "code",
        "showStatus": True,
        "position": {"x": 1480, "y": -360},
        "inputs": [
            {"key": "system_addInputParam", "renderTypeList": ["addInputParam"], "valueType": "dynamic", "label": "", "required": False, "description": "这些变量会作为代码的运行的输入参数"},
            {"renderTypeList": ["reference"], "valueType": "string", "canEdit": True, "key": "clarificationText", "label": "clarificationText", "required": True, "value": ["clarify_ai", "answerText"]},
            {"key": "codeType", "renderTypeList": ["hidden"], "label": "", "valueType": "string", "value": "js"},
            {"key": "code", "renderTypeList": ["custom"], "label": "", "valueType": "string", "value": code},
        ],
        "outputs": [
            {"id": "system_addOutputParam", "key": "system_addOutputParam", "type": "dynamic", "valueType": "dynamic", "label": ""},
            {"id": "system_rawResponse", "key": "system_rawResponse", "label": "完整响应数据", "valueType": "object", "type": "static"},
            {"id": "canGenerateText", "type": "dynamic", "key": "canGenerateText", "valueType": "string", "label": "canGenerateText"},
            {"id": "clarificationQuestion", "type": "dynamic", "key": "clarificationQuestion", "valueType": "string", "label": "clarificationQuestion"},
            {"id": "normalizedRequirement", "type": "dynamic", "key": "normalizedRequirement", "valueType": "string", "label": "normalizedRequirement"},
            {"id": "error", "key": "error", "label": "错误信息", "valueType": "string", "type": "error"},
        ],
        "catchError": False,
        "_generatorNodeMetadata": node_meta("解析澄清结果"),
    }


def if_else_clarification_node() -> dict:
    return {
        "nodeId": "clarification_gate",
        "name": "需求是否足够明确",
        "intro": "只有需求足够明确时才继续生成工作流 JSON，否则返回澄清问题",
        "avatar": "core/workflow/template/ifelse",
        "flowNodeType": "ifElseNode",
        "showStatus": True,
        "position": {"x": 1880, "y": -360},
        "inputs": [
            {
                "key": "ifElseList",
                "renderTypeList": ["hidden"],
                "valueType": "any",
                "label": "",
                "value": [
                    {
                        "condition": "AND",
                        "list": [
                            {
                                "variable": ["parse_clarification", "canGenerateText"],
                                "condition": "equalTo",
                                "value": "true",
                                "valueType": "input",
                            }
                        ],
                    }
                ],
            }
        ],
        "outputs": [
            {
                "id": "ifElseResult",
                "key": "ifElseResult",
                "label": "判断结果",
                "valueType": "string",
                "type": "static",
                "description": "",
            }
        ],
        "_generatorNodeMetadata": node_meta("需求是否足够明确"),
    }


def answer_node() -> dict:
    return {
        "nodeId": "answer",
        "name": "指定回复",
        "intro": "输出最终修复后的完整工作流模板 JSON",
        "avatar": "core/workflow/template/reply",
        "flowNodeType": "answerNode",
        "position": {"x": 5640, "y": -360},
        "inputs": [
            {
                "key": "text",
                "renderTypeList": ["textarea", "reference"],
                "valueType": "any",
                "required": True,
                "isRichText": False,
                "maxLength": 100000,
                "label": "common:core.module.input.label.Response content",
                "value": "{{$final_normalize_workflow_json.normalizedJsonText$}}",
                "description": "common:core.module.input.description.Response content",
                "placeholder": "common:core.module.input.description.Response content",
            }
        ],
        "outputs": [],
        "_generatorNodeMetadata": node_meta("指定回复"),
    }


def clarification_answer_node() -> dict:
    return {
        "nodeId": "clarification_answer",
        "name": "返回澄清问题",
        "intro": "当需求不足以生成严谨模板时，直接返回需要补充的问题",
        "avatar": "core/workflow/template/reply",
        "flowNodeType": "answerNode",
        "position": {"x": 2240, "y": 80},
        "inputs": [
            {
                "key": "text",
                "renderTypeList": ["textarea", "reference"],
                "valueType": "any",
                "required": True,
                "isRichText": False,
                "maxLength": 100000,
                "label": "common:core.module.input.label.Response content",
                "value": "{{$parse_clarification.clarificationQuestion$}}",
                "description": "common:core.module.input.description.Response content",
                "placeholder": "common:core.module.input.description.Response content",
            }
        ],
        "outputs": [],
        "_generatorNodeMetadata": node_meta("返回澄清问题"),
    }


def edge(source: str, target: str, source_handle: str | None = None, target_handle: str | None = None) -> dict:
    return {
        "source": source,
        "target": target,
        "sourceHandle": source_handle or f"{source}-source-right",
        "targetHandle": target_handle or f"{target}-target-left",
    }


def build_workflow() -> dict:
    clarification_prompt = """你是 FastGPT 工作流模板生成前的需求澄清器。

你的任务不是生成工作流 JSON，而是判断用户需求是否足够明确，能否生成一个严谨、可导入、结构清晰的 FastGPT 工作流模板。
只输出 JSON 对象，不要 Markdown，不要解释。

输出格式：
{
  "canGenerate": true,
  "originalRequest": "用户原始需求",
  "clarifiedGoal": "澄清后的工作流目标",
  "workflowType": "工作流类型",
  "requiredCapabilities": ["需要的能力"],
  "missingInfo": [],
  "assumptions": ["模型、提示词、知识库、Webhook、数据库等核心配置由用户导入后填写"],
  "riskLevel": "low"
}

如果需求太模糊，无法判断输入、处理过程或输出目标，输出：
{
  "canGenerate": false,
  "originalRequest": "用户原始需求",
  "clarificationQuestion": "请说明这个工作流要处理什么输入、输出什么结果、是否需要文件上传、知识库、外部工具或通知。",
  "missingInfo": ["输入", "输出", "处理目标"],
  "riskLevel": "high"
}

判断规则：
1. 只要能生成模板骨架即可，不要求用户提供模型、知识库 ID、Webhook、数据库连接、Token 或业务密钥。
2. 必须能判断工作流的大致输入、处理目标和输出形式。
3. 如果用户只说“做个自动化”“弄个工作流”“帮我搭一个”这类不明意义要求，canGenerate 必须为 false。
4. 如果用户表达了明确场景，例如“上传文件后总结”“表单收集后通知”“调用工具查询后回复”，可以 canGenerate=true。
5. canGenerate=true 时，要把用户口语化需求改写为严谨的模板生成任务说明。
6. 不要编造真实资源配置，只能写导入后填写的假设。"""

    selection_prompt = """你是 FastGPT 源码节点选择器。

你只负责根据用户需求和节点目录判断应该使用哪些 FastGPT 节点。
只输出 JSON 对象，不要 Markdown，不要解释。

输出格式：
{
  "requiredNodes": ["userGuide", "workflowStart", "chatNode", "answerNode"],
  "optionalNodes": [],
  "flowPlan": ["入口", "处理", "输出"],
  "fillAfterImport": ["模型", "业务提示词"],
  "reason": ""
}

规则：
1. requiredNodes 只能使用 FastGPT 源码中存在的 flowNodeType。
2. 普通 workflow 必须包含 userGuide、workflowStart、answerNode。
3. 需要 AI 处理时选择 chatNode。
4. 需要分类时可选择 classifyQuestion；需要结构化抽取时可选择 contentExtract。
5. 需要知识库检索时可选择 datasetSearchNode；需要引用拼接时可选择 datasetConcatNode。
6. 需要文件解析时选择 readFiles。
7. 需要表单时选择 formInput；需要用户选项时选择 userSelect。
8. 需要判断分支时选择 ifElseNode。
9. 需要代码处理时选择 code；需要变量更新时选择 variableUpdate。
10. 需要工具链时选择 tools / tool / toolSet / toolParams / stopTool。
11. 需要 HTTP 请求时选择 httpRequest468。
12. 需要 Agent、应用或插件运行时，可选择 agent、appModule、pluginModule、runApp、runPlugin、pluginInput、pluginOutput。
13. 需要循环、批处理、并行时，可选择 loop、loopStart、loopEnd、loopRun、loopRunStart、loopRunBreak、parallelRun。
14. comment、emptyNode、pluginConfig、customFeedback 等节点只有需求明确时使用。
15. 不要选择过多节点，优先清晰稳定。
16. 真实模型、知识库、Webhook、数据库、Token、插件配置由用户导入后填写。"""

    nodes_prompt = """你是 FastGPT 源码节点模板组装器。

你只负责生成工作流模板的 nodes 数组。
只输出 JSON 数组，不要对象外壳，不要 edges，不要 chatConfig，不要 Markdown，不要解释。

硬规则：
1. 必须基于 FastGPT 源码节点模板库生成 StoreNodeItemType。
2. StoreNodeItemType 必须包含 nodeId、flowNodeType、name、intro、avatar、inputs、outputs、position。
3. 不要把源码模板的 id/templateType 当作运行必需字段。
4. 必须包含节点选择 AI requiredNodes 中的节点。
5. 普通 workflow 必须包含 userGuide、workflowStart、answerNode。
6. 节点类型必须来自 FlowNodeTypeEnum。
7. input key 必须来自 NodeInputKeyEnum 或源码模板中的真实 key。
8. output id/key 必须来自 NodeOutputKeyEnum 或源码模板中的真实输出。
9. answerNode 输入 key 必须是 text，value 先写 "__ANSWER_TEXT__"，由合并阶段替换。
10. chatNode 后接 answerNode 时，chatNode 的 isResponseAnswerText 必须为 false。
11. chatNode 的 model 不要填假模型，未知时留空。
12. 知识库、Webhook、数据库、插件、Token、API Key、secret 等未知资源必须留空、null、空数组或省略。
13. 可以在节点 intro 或 _templateFillGuide 写导入后填写说明。
14. 禁止 REPLACE_ME、YOUR_WEBHOOK、xxx、示例链接、假 ID、假 Token。
15. 所有 FastGPT 文本变量引用必须使用 {{$nodeId.outputKey$}} 格式，禁止 {{nodeId.outputKey}}、{{ nodeId.outputKey }}、数组引用字符串。
16. 如果生成 code 节点，代码 return 对象字段必须在 outputs 中声明为同名 dynamic 输出；引用代码输出时必须用 {{$codeNodeId.outputKey$}}。
17. answerNode 的变量插值由合并阶段兜底修正，但你仍必须按 {{$nodeId.outputKey$}} 写所有非占位引用。
18. position 要横向排布，便于导入后阅读。"""

    edges_prompt = """你只负责生成 FastGPT 工作流模板的 edges 数组。

只输出 JSON 数组，不要对象外壳，不要 nodes，不要 chatConfig，不要 Markdown，不要解释。

规则：
1. edges 必须只包含 source、target、sourceHandle、targetHandle。
2. source/target 必须来自已生成 nodes 的 nodeId。
3. 普通连线 handle 使用 节点ID-source-right 和 节点ID-target-left。
4. 从 workflowStart 出发，连到第一个业务节点，最后连到 answerNode。
5. 如果有 ifElseNode，可使用 source-IF / source-ELSE 这类源码/模板中出现的分支 handle。
6. 不要生成孤立节点和无效引用。"""

    chat_config_prompt = """你只负责生成 FastGPT 工作流模板的 chatConfig 对象。

只输出 JSON 对象，不要 nodes，不要 edges，不要 Markdown，不要解释。

规则：
1. 必须包含 variables 数组、scheduledTriggerConfig 对象、welcomeText 字符串。
2. 如果节点选择结果涉及文件上传或 readFiles，必须包含 fileSelectConfig 并开启 canSelectFile。
3. 如果不涉及文件上传，fileSelectConfig 可以省略或关闭。
4. welcomeText 要说明这是模板，导入后填写模型、提示词、知识库、工具、Webhook、数据库等核心配置。
5. 不要在 variables 里写业务占位变量、个人信息、Token、Webhook 或数据库配置。"""

    check_prompt = """你是 FastGPT 源码节点模板 JSON 检查器。

只输出 JSON 对象，不要 Markdown，不要解释。
输出格式：{"pass": true, "errors": [], "suggestion": ""}

重点检查：
1. 完整 JSON 是否可解析。
2. 顶层是否包含 nodes、edges、chatConfig。
3. nodes/edges 是否是数组。
4. workflow 是否包含 workflowStart。
5. 是否包含 answerNode。
6. 每个节点是否有 nodeId、flowNodeType、inputs、outputs。
7. flowNodeType 是否来自 FastGPT 源码 FlowNodeTypeEnum。
8. edges 是否只引用真实节点。
9. answerNode 输入 key 是否为 text。
10. answerNode.text.value 是否为真实 FastGPT 文本插值字符串，格式必须是 {{$nodeId.outputKey$}}，不是 {{nodeId.outputKey}} 或数组引用。
11. chatNode 的 systemPrompt 是否在 inputs 数组里。
12. chatNode 后接 answerNode 时 isResponseAnswerText 是否为 false。
13. 是否编造模型、知识库 ID、datasetId、pluginId、Webhook、Token、API Key、数据库密码。
14. 未知资源是否留空、null、空数组或省略。
15. 是否出现 REPLACE_ME、YOUR_WEBHOOK、xxx、示例链接、假 ID、假 Token。
16. code 节点 return 对象字段是否在 outputs 中声明为同名 dynamic 输出。
17. 模板是否包含清晰的导入后填写说明。"""

    repair_prompt = """你是 FastGPT 源码节点模板 JSON 修复器。

只输出修复后的完整 JSON 对象，不要 Markdown，不要解释。

规则：
1. 如果检查结果 pass=true，原样输出完整 JSON。
2. 如果不通过，修复成顶层包含 nodes、edges、chatConfig 的完整工作流模板 JSON。
3. 保证普通 workflow 包含 workflowStart 和 answerNode。
4. 修复无效 flowNodeType、无效 edges、缺失 inputs/outputs。
5. 所有 FastGPT 文本变量引用必须修复成 {{$nodeId.outputKey$}}，尤其 answerNode.text.value 必须是连续一行 FastGPT 文本插值字符串。
6. 删除所有编造的模型、知识库 ID、datasetId、Webhook、Token、API Key、数据库密码。
7. 把未知资源配置修成空字符串、null、空数组或省略。
8. 删除 REPLACE_ME、YOUR_WEBHOOK、xxx、示例链接、假 ID、假 Token。
9. 如果 code 节点 return 对象字段未在 outputs 中声明，补充同名 dynamic 输出后再引用。
10. 保留模板填写说明。"""

    clarification_input = """用户原始需求：
{{$start.userChatInput$}}

请判断是否足够明确，并输出澄清结果 JSON。"""

    selection_input = """用户需求：
{{$parse_clarification.normalizedRequirement$}}

节点目录：
{{$text_node_catalog.system_text$}}

请输出节点选择结果。"""

    nodes_input = """用户需求：
{{$parse_clarification.normalizedRequirement$}}

节点选择结果：
{{$node_select_ai.answerText$}}

FastGPT 源码节点模板库：
{{$text_source_template_library.system_text$}}

已测导出 JSON 参考：
{{$text_verified_json_library.system_text$}}

请只生成 nodes 数组。"""

    edges_input = """用户需求：
{{$parse_clarification.normalizedRequirement$}}

节点选择结果：
{{$node_select_ai.answerText$}}

已生成 nodes：
{{$nodes_ai.answerText$}}

请只生成 edges 数组。"""

    chat_config_input = """用户需求：
{{$parse_clarification.normalizedRequirement$}}

节点选择结果：
{{$node_select_ai.answerText$}}

已生成 nodes：
{{$nodes_ai.answerText$}}

请只生成 chatConfig 对象。"""

    check_input = """用户需求：
{{$parse_clarification.normalizedRequirement$}}

节点选择结果：
{{$node_select_ai.answerText$}}

完整 JSON：
{{$merge_workflow_json.workflowJsonText$}}

请检查。"""

    repair_input = """用户需求：
{{$parse_clarification.normalizedRequirement$}}

节点选择结果：
{{$node_select_ai.answerText$}}

完整 JSON：
{{$merge_workflow_json.workflowJsonText$}}

检查结果：
{{$check_ai.answerText$}}

请输出最终完整工作流模板 JSON。"""

    nodes = [
        user_guide(),
        workflow_start(),
        text_editor("text_clarification_input", "需求澄清输入文本拼接", clarification_input, 1040, -360),
        chat_node("clarify_ai", "需求澄清 AI", clarification_prompt, ["text_clarification_input", "system_text"], 1480, -360),
        code_parse_clarification_node(),
        if_else_clarification_node(),
        clarification_answer_node(),
        text_editor("text_node_catalog", "源码节点目录文本拼接", node_catalog_text(), 1040, -900),
        text_editor("text_source_template_library", "源码节点模板库文本拼接", source_template_library_text(), 1040, -520),
        text_editor("text_verified_json_library", "已测 JSON 模板参考文本拼接", verified_json_library_text(), 1040, -140),
        text_editor("text_selection_input", "节点选择输入文本拼接", selection_input, 1620, -900),
        chat_node("node_select_ai", "节点选择 AI", selection_prompt, ["text_selection_input", "system_text"], 2040, -720),
        text_editor("text_nodes_input", "nodes 输入文本拼接", nodes_input, 2460, -900),
        chat_node("nodes_ai", "nodes 生成 AI", nodes_prompt, ["text_nodes_input", "system_text"], 2880, -540),
        text_editor("text_edges_input", "edges 输入文本拼接", edges_input, 3300, -900),
        chat_node("edges_ai", "edges 生成 AI", edges_prompt, ["text_edges_input", "system_text"], 3720, -520),
        text_editor("text_chat_config_input", "chatConfig 输入文本拼接", chat_config_input, 3300, -140),
        chat_node("chat_config_ai", "chatConfig 生成 AI", chat_config_prompt, ["text_chat_config_input", "system_text"], 3720, -140),
        code_merge_node(),
        text_editor("text_check_input", "检查输入文本拼接", check_input, 4560, -900),
        chat_node("check_ai", "完整 JSON 检查 AI", check_prompt, ["text_check_input", "system_text"], 4880, -520),
        text_editor("text_repair_input", "修复输入文本拼接", repair_input, 5180, -900),
        chat_node("repair_ai", "完整 JSON 修复 AI", repair_prompt, ["text_repair_input", "system_text"], 5380, -520),
        code_final_normalize_node(),
        answer_node(),
    ]

    edges = [
        edge("start", "text_clarification_input"),
        edge("text_clarification_input", "clarify_ai"),
        edge("clarify_ai", "parse_clarification"),
        edge("parse_clarification", "clarification_gate"),
        edge("clarification_gate", "clarification_answer", source_handle="clarification_gate-source-ELSE"),
        edge("clarification_gate", "text_node_catalog", source_handle="clarification_gate-source-IF"),
        edge("clarification_gate", "text_source_template_library", source_handle="clarification_gate-source-IF"),
        edge("clarification_gate", "text_verified_json_library", source_handle="clarification_gate-source-IF"),
        edge("parse_clarification", "text_selection_input"),
        edge("text_node_catalog", "text_selection_input"),
        edge("text_selection_input", "node_select_ai"),
        edge("node_select_ai", "text_nodes_input"),
        edge("text_source_template_library", "text_nodes_input"),
        edge("text_verified_json_library", "text_nodes_input"),
        edge("text_nodes_input", "nodes_ai"),
        edge("node_select_ai", "text_edges_input"),
        edge("nodes_ai", "text_edges_input"),
        edge("text_edges_input", "edges_ai"),
        edge("node_select_ai", "text_chat_config_input"),
        edge("nodes_ai", "text_chat_config_input"),
        edge("text_chat_config_input", "chat_config_ai"),
        edge("nodes_ai", "merge_workflow_json"),
        edge("edges_ai", "merge_workflow_json"),
        edge("chat_config_ai", "merge_workflow_json"),
        edge("node_select_ai", "text_check_input"),
        edge("merge_workflow_json", "text_check_input"),
        edge("text_check_input", "check_ai"),
        edge("node_select_ai", "text_repair_input"),
        edge("merge_workflow_json", "text_repair_input"),
        edge("check_ai", "text_repair_input"),
        edge("text_repair_input", "repair_ai"),
        edge("repair_ai", "final_normalize_workflow_json"),
        edge("final_normalize_workflow_json", "answer"),
    ]

    return {
        "nodes": nodes,
        "edges": edges,
        "chatConfig": {
            "variables": [],
            "scheduledTriggerConfig": {"cronString": "", "timezone": "Etc/GMT-8", "defaultPrompt": ""},
            "welcomeText": "#### FastGPT 源码节点模板生成器\n输入工作流目标后，系统会先判断需要哪些源码节点，再生成可导入模板 JSON；业务核心内容由你导入后填写。",
        },
    }


def build_readme() -> str:
    source_list = "\n".join(f"- `{path.relative_to(ROOT).as_posix()}`" for path in SOURCE_CODE_FILES)
    json_list = "\n".join(f"- `{path.relative_to(ROOT).as_posix()}`" for path in REFERENCE_JSON_TEMPLATES)
    return f"""# FastGPT 工作流模板生成器

## 最终定位

`workflow_template_generator_V4` 是当前主线生成工作流 JSON 的源码目录；V3 保留为稳定备份。

目录只保留三个文件：

- `build_workflow_template_generator.py`：唯一源码，用 FastGPT 主分支源码和已测 JSON 参考生成工作流模板生成器。
- `fastgpt_workflow_template_generator.json`：唯一总工作流 JSON，可导入 FastGPT 使用。
- `README.md`：唯一总文档，记录目标、转向原因、实现思路和使用方式。

## 研究方向转变

### 之前的方向

最早的目标是让 AI 直接生成完整业务工作流，甚至尽量把模型、提示词、Webhook、数据库、插件、输出字段等内容一次性写进去。

这个方向的问题是：

- 工作流最难的不是“搭出来”，而是搭得快、稳、清晰。
- AI 容易编造模型 ID、知识库 ID、Webhook、Token、数据库配置和插件 ID。
- AI 容易把 FastGPT 节点结构写错，例如把 `id` 当成 `nodeId`，把 `chatNode` 写成不存在的节点类型，或把 `inputs/outputs` 写成对象。
- AI 容易把变量引用写成错误格式，例如 `{{{{chatNode.answerText}}}}`，导入后会原样显示文本。
- 一次性生成完整业务流不可控，后续排错成本高。

### 当前方向

现在目标改为：让 AI 生成一个完整、可导入、结构清晰的 FastGPT 工作流模板。

模板负责搭好：

- 节点类型
- 节点命名
- 节点输入输出
- 节点连线
- 基础 `chatConfig`
- 变量引用
- 导入后填写说明
- 对模糊需求先澄清，不强行生成

用户导入后自己填写：

- 实际模型
- 业务提示词
- 知识库或数据集
- Webhook
- 数据库连接
- 插件和工具配置
- API Key、Token、secret
- 表单字段、输出字段和判断条件

一句话：AI 做模板工程师，人做业务配置者。

## 为什么只保留这一版

之前有三条尝试路线：

1. `scripts`：把旧文档、模板和示例打包成规则资源，让 AI 直接生成完整 JSON。
2. `split_ai_workflow`：把生成拆成 nodes、edges、chatConfig 三段，再合并。
3. `source_node_template_workflow`：基于 FastGPT 主分支源码节点模板，让 AI 先选节点，再生成模板。

最终保留第三条路线，因为它最接近 FastGPT 底层：

- 节点类型来自 `FlowNodeTypeEnum`。
- 输入 key 来自 `NodeInputKeyEnum` 或源码模板。
- 输出 key 来自 `NodeOutputKeyEnum` 或源码模板。
- 画布节点按 `StoreNodeItemType` 生成。
- 连线按 `StoreEdgeItemType` 生成。
- 导入结构参考 `parseWorkflowLikeImportConfig`。

旧的 `scripts`、`split_ai_workflow`、`source_node_template_workflow` 已不再作为最终入口；它们的有效思路已经合并到当前唯一源码中。

## V4：全节点源码引用版

V3 保留为稳定版；V4 在 V3 的基础上把源码引用范围扩展到 FastGPT workflow 下的核心类型、枚举、输入输出定义，以及 `template/system` 目录中的所有 `.ts/.tsx` 节点模板文件。

V4 的目标不是让模型盲目生成所有复杂节点，而是让模型在需要时能查到所有源码节点模板，再按需求选择最少、最清晰的节点组合。

为了避免工作流 JSON 过大导致平台能保存但进入页面卡住，V4 不再把每个源码文件全文塞进节点，而是内置全节点源码轻量索引：保留文件路径、首尾关键定义和节点选择规则。完整源码仍以 `FastGPT-main` 为依据。

当前 V4 自动引用：

- workflow 核心枚举、类型、输入输出定义。
- `template/system` 下所有系统节点模板源码。
- 导入解析逻辑 `appTemplateParse.ts`。
- 已测 JSON 模板参考。

因此 V4 可覆盖 `FlowNodeTypeEnum` 中大多数可由源码模板描述的节点，包括常用节点、知识库节点、分类/抽取节点、工具节点、HTTP 节点、Agent 节点、插件/应用节点、循环和并行节点等。对于源码中标记为废弃、容器内部子节点或需要平台上下文自动生成的节点，仍要求模型谨慎使用，只有需求明确且源码模板支持时才生成。

## 工作流生成链路

```text
workflowStart
-> 需求澄清输入文本拼接
-> 需求澄清 AI
-> 解析澄清结果
-> 需求是否足够明确
   -> 不明确：返回澄清问题
   -> 明确：继续生成模板
-> 源码节点目录文本拼接
-> 节点选择 AI
-> 源码节点模板库文本拼接
-> 已测 JSON 模板参考文本拼接
-> nodes 生成 AI
-> edges 生成 AI
-> chatConfig 生成 AI
-> 代码节点合并完整 JSON
-> 检查 AI
-> 修复 AI
-> 最终变量引用归一化
-> 指定回复输出模板 JSON
```

核心思想是先判断节点，再生成结构，最后统一检查和修复。

## 需求澄清闸门

如果用户输入不明意义的要求，例如“做个自动化”“弄个工作流”“帮我搭一个”，后续模型会被迫猜测节点和输出，容易生成不严谨 JSON。

因此当前版本在生成前新增了三步：

1. `需求澄清 AI`：判断需求是否足够明确，并把口语化需求改写成结构化生成任务。
2. `解析澄清结果`：把澄清 AI 的 JSON 结果解析成 `canGenerateText`、`normalizedRequirement`、`clarificationQuestion`。
3. `需求是否足够明确`：如果 `canGenerateText=false`，直接返回澄清问题；如果为 `true`，才进入节点选择和 JSON 生成。

澄清节点只判断模板生成条件，不要求用户提前提供模型、知识库 ID、Webhook、数据库连接、Token 或业务密钥。这些内容仍然由用户导入后填写。

## 变量引用规则

FastGPT 文本输入里的变量引用必须带 `$`：

```text
{{{{$nodeId.outputKey$}}}}
```

错误格式：

```text
{{{{nodeId.outputKey}}}}
```

本工作流做了三层处理：

1. `nodes 生成 AI` 的提示词要求所有变量引用使用 `{{{{$nodeId.outputKey$}}}}`。
2. `检查 AI` 和 `修复 AI` 会把 `{{{{nodeId.outputKey}}}}` 识别为错误格式。
3. `最终变量引用归一化` 代码节点会在最终输出前兜底修正，把遗漏的 `{{{{node.output}}}}` 统一改成 `{{{{$node.output$}}}}`。

最终输出节点引用：

```text
{{{{$final_normalize_workflow_json.normalizedJsonText$}}}}
```

这样可以避免修复模型最后一步又把 `$` 符号丢掉。

## 底层依据

FastGPT 源码中关键结构是：

- `FlowNodeTypeEnum`：所有合法节点类型。
- `NodeInputKeyEnum`：合法输入 key。
- `NodeOutputKeyEnum`：合法输出 key。
- `FlowNodeTemplateType`：源码节点模板类型。
- `StoreNodeItemType`：真正存储/导入的画布节点类型。
- `StoreEdgeItemType`：导入连线类型。
- `parseWorkflowLikeImportConfig`：导入普通 workflow 时要求存在 `workflowStart`。

因此本方案要求 AI 输出的是 `StoreNodeItemType[]`，不是源码 `FlowNodeTemplateType[]` 原样。

## 内置源码文件

{source_list}

## 内置已测 JSON 参考

{json_list}

## 使用原则

- 必须先判断节点，再生成 nodes。
- 节点类型只能来自 FastGPT 源码。
- input/output key 优先来自源码枚举和源码模板。
- 变量引用必须使用 FastGPT 文本插值格式：`{{{{$nodeId.outputKey$}}}}`。
- 未知资源配置必须留空、`null`、空数组或省略。
- 不编造模型、知识库、Webhook、数据库、插件、Token、API Key。
- 不使用 `REPLACE_ME`、`YOUR_WEBHOOK`、`xxx`、示例链接、假 ID、假 Token。
- 生成结果是模板，不是最终投产业务流。

## 构建方式

在仓库根目录运行：

```powershell
python workflow_template_generator_V4\\build_workflow_template_generator.py
```

输出：

```text
workflow_template_generator_V4/fastgpt_workflow_template_generator.json
workflow_template_generator_V4/README.md
```

## 使用方式

1. 运行构建命令生成 `fastgpt_workflow_template_generator.json`。
2. 将该 JSON 导入 FastGPT。
3. 在导入后的生成器工作流中配置模型。
4. 输入你要生成的工作流目标。
5. 生成器输出一个新的完整工作流模板 JSON。
6. 再把生成出的模板 JSON 导入 FastGPT。
7. 按模板说明填写模型、提示词、知识库、Webhook、数据库、工具等核心配置。
"""


def main() -> None:
    missing = [path for path in [*SOURCE_CODE_FILES, *REFERENCE_JSON_TEMPLATES] if not path.exists()]
    if missing:
        raise FileNotFoundError("\n".join(str(path) for path in missing))

    OUT_JSON.write_text(json.dumps(build_workflow(), ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_MD.write_text(build_readme(), encoding="utf-8")
    print(OUT_JSON)
    print(OUT_MD)


if __name__ == "__main__":
    main()
