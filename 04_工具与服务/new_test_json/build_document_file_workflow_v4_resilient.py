import json
from copy import deepcopy
from pathlib import Path

from build_document_review_revision_workflow_v2 import FILE_PROFILE_CODE, code_node
from build_document_file_workflow_v3_branching import (
    branch_edge,
    build_workflow as build_v3_workflow,
    if_else_node,
    normal_edge,
    set_position,
)


OUTPUT_PATH = Path(__file__).with_name("document_file_workflow_v4_resilient.json")


FILE_PROFILE_CODE_V4 = (
    FILE_PROFILE_CODE.replace(
        "const uploadedFileUrls = Array.isArray(params.uploadedFileUrls) ? params.uploadedFileUrls : [];",
        """const uploadedFileUrls = (Array.isArray(params.uploadedFileUrls) ? params.uploadedFileUrls : [])
    .flat(5)
    .map((item) => typeof item === 'string' ? item : String(item?.url || ''))
    .filter(Boolean);""",
    )
    .replace(
        "const size = text.trim().length;",
        """const size = text.trim().length;
    if (!extension && /(?:load file error|request to private|parse failed|读取失败|解析失败|无法读取|文件错误)/i.test(text.trim())) return 'parse_error';""",
    )
    .replace(
        "const scanSuspected = sourceFiles.some((file) => file.parseStatus === 'scan_or_unreadable_pdf');",
        """const parseError = sourceFiles.some((file) => file.parseStatus === 'parse_error');
  const scanSuspected = sourceFiles.some((file) => file.parseStatus === 'scan_or_unreadable_pdf');""",
    )
    .replace(
        "const unreadable = sourceFiles.some((file) => /unreadable|no_text/.test(file.parseStatus));",
        "const unreadable = sourceFiles.some((file) => /unreadable|no_text|parse_error/.test(file.parseStatus));",
    )
    .replace(
        "scanSuspected,\n    analysisTime:",
        "scanSuspected,\n    parseError,\n    uploadDetected: uploadedFileUrls.length > 0 || rawFiles.length > 0,\n    uploadCount: Math.max(uploadedFileUrls.length, rawFiles.length),\n    analysisTime:",
    )
    .replace(
        "contentAvailability,\n    scanWarning:",
        "contentAvailability,\n    uploadDetected: profile.uploadDetected,\n    uploadCount: profile.uploadCount,\n    parseError,\n    scanWarning:",
    )
)


SIMPLE_TASK_PARSE_CODE = r"""function main(params) {
  const instruction = String(params.userInstruction || '').trim();
  const sourceFiles = Array.isArray(params.sourceFiles) ? params.sourceFiles : [];
  const clean = (value) => String(value || '')
    .trim()
    .replace(/^[\s"'“”‘’《》【】]+|[\s"'“”‘’《》【】]+$/g, '')
    .trim();
  const match = instruction.match(/(?:把|将)\s*(.+?)\s*(?:改成|改为|修改为|替换为|换成)\s*(.+?)(?=，|,|。|；|;|\n|$)/);
  if (!match) {
    return { simpleMatch: false, simpleTaskSpecJson: '', simpleParseNote: '未匹配简单替换句式，将使用任务规格 AI。' };
  }
  const target = clean(match[1]);
  const replacement = clean(match[2]);
  if (!target || !replacement || target === replacement) {
    return { simpleMatch: false, simpleTaskSpecJson: '', simpleParseNote: '简单替换目标无效，将使用任务规格 AI。' };
  }
  const primaryFile = String(sourceFiles[0]?.filename || '');
  const extMatch = primaryFile.toLowerCase().match(/\.([a-z0-9]+)$/);
  const primaryExt = extMatch ? extMatch[1] : '';
  const supportedSame = ['pdf','docx','md','txt','csv','tsv','json','html','xml','yaml','yml','js','ts','py','sql','log'];
  const outputFormat = supportedSame.includes(primaryExt) ? 'same' : 'docx';
  const spec = {
    ready: true,
    primaryFile,
    operationMode: 'targeted_replace',
    changes: [{
      target,
      replacement,
      scope: '优先修改同名字段的值；若为普通正文，只修改明确匹配项'
    }],
    rewriteInstruction: '',
    mustPreserve: ['字段名称（除非用户明确要求修改标签）', '其他未指定内容', '原始数字与版式语义'],
    outputFormat,
    preserveLayout: 'preferred',
    allowRebuild: true,
    fallbackFormat: 'docx',
    filenameHint: primaryFile ? `${primaryFile.replace(/\.[^.]+$/, '')}_modified.${primaryExt || 'docx'}` : 'modified_document.docx',
    clarificationQuestions: [],
    notes: [
      'deterministic_simple_replace',
      '若目标是字段标签（例如“保险人”），默认修改该字段的值而不是删除字段名称。',
      '找不到唯一目标时必须停止并报告，禁止批量猜测。'
    ]
  };
  return {
    simpleMatch: true,
    simpleTaskSpecJson: JSON.stringify(spec),
    simpleParseNote: `已确定性识别：把“${target}”改成“${replacement}”。`
  };
}"""


TASK_SPEC_SELECT_CODE = r"""function main(params) {
  const simpleMatch = params.simpleMatch === true || String(params.simpleMatch) === 'true';
  const simpleText = String(params.simpleTaskSpecJson || '').trim();
  const aiText = String(params.aiTaskSpecText || '').trim();
  const extractJson = (text) => {
    const cleaned = String(text || '').replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/i, '').trim();
    const start = cleaned.indexOf('{');
    const end = cleaned.lastIndexOf('}');
    if (start < 0 || end <= start) throw new Error('未找到 JSON 对象');
    const parsed = JSON.parse(cleaned.slice(start, end + 1));
    return JSON.stringify(parsed);
  };
  if (simpleMatch) {
    try {
      return { taskSpecText: extractJson(simpleText), taskSpecSource: 'deterministic_simple_replace', taskSpecError: '' };
    } catch (error) {
      return { taskSpecText: '', taskSpecSource: 'deterministic_error', taskSpecError: error.message };
    }
  }
  try {
    return { taskSpecText: extractJson(aiText), taskSpecSource: 'ai_json', taskSpecError: '' };
  } catch (error) {
    return { taskSpecText: '', taskSpecSource: 'ai_invalid_json', taskSpecError: error.message };
  }
}"""


TASK_GATE_CODE_V4 = r"""function main(params) {
  const taskSpecText = String(params.taskSpecText || '').trim();
  const taskSpecError = String(params.taskSpecError || '').trim();
  const sourceContent = String(params.sourceContent || '').trim();
  const contentAvailability = String(params.contentAvailability || 'none');
  let profile = {};
  try { profile = JSON.parse(params.fileProfileJson || '{}'); } catch (_) {}

  const finish = (ready, spec, questions, policies = []) => ({
    taskReady: ready,
    gateStatus: ready ? 'READY' : 'NEEDS_CLARIFICATION',
    clarificationText: ready ? '' : ['当前无法继续执行：', ...questions.map((q, i) => `${i + 1}. ${q}`)].join('\n'),
    taskSpecJson: JSON.stringify(spec || {}),
    editDirective: ready ? '按任务规格修改完整正文。' : '停止修改，只输出当前最高优先级问题。',
    deliveryPolicyText: policies.join('\n'),
    blockerCode: ready ? '' : String(spec?._blockerCode || 'unknown')
  });
  const blocked = (code, message, spec = {}) => finish(false, { ...spec, ready: false, _blockerCode: code }, [message]);

  const uploadDetected = profile.uploadDetected === true || Number(profile.uploadCount || 0) > 0 || Number(profile.fileCount || 0) > 0;
  if (!uploadDetected) {
    return blocked(
      'upload_not_received',
      '界面可能显示已上传文件，但工作流没有取得文件链接。请在“流程开始”的 userFiles 和“解析上传文档”的 fileUrlList 中确认链接是否存在。'
    );
  }
  if (profile.parseError) {
    return blocked(
      'file_parse_error',
      '平台读取文件失败。请查看“解析上传文档”的完整响应；若文件加密、链接过期或解析器报错，请重新上传可读取版本。'
    );
  }

  let spec = {};
  if (!taskSpecText) {
    return blocked(
      'task_spec_invalid',
      `任务规格节点没有返回有效 JSON${taskSpecError ? `：${taskSpecError}` : ''}。这是流程或模型输出问题，不需要重复描述同一个任务。`
    );
  }
  try { spec = JSON.parse(taskSpecText); }
  catch (error) {
    return blocked('task_spec_invalid', `任务规格 JSON 无法解析：${error.message}。这是流程或模型输出问题。`);
  }

  const mode = String(spec.operationMode || '');
  if ((profile.scanSuspected && sourceContent.length < 100) || contentAvailability === 'none' || !sourceContent) {
    if (mode !== 'check_only') {
      return blocked(
        'ocr_required',
        '文件已经收到，但没有取得可修改的正文。若为扫描 PDF，请启用 OCR/高级 PDF 解析；若为加密或损坏文件，请提供可读取版本。',
        spec
      );
    }
  }

  if (!['targeted_replace', 'section_rewrite', 'full_rewrite', 'check_only'].includes(mode)) {
    return blocked('task_type_missing', '无法确定任务类型。请说明是指定替换、章节改写、全文改写还是仅检查。', spec);
  }
  if (Number(profile.fileCount || 0) > 1 && !String(spec.primaryFile || '').trim()) {
    return blocked('primary_file_missing', '检测到多个文件，请明确主文件名称。', spec);
  }
  if (mode === 'targeted_replace') {
    const changes = Array.isArray(spec.changes) ? spec.changes : [];
    const valid = changes.filter((item) => String(item?.target || '').trim() && String(item?.replacement || '').trim());
    if (!valid.length) {
      return blocked('replacement_missing', '指定替换必须明确“把什么改成什么”。', spec);
    }
  }
  if (['section_rewrite', 'full_rewrite'].includes(mode) && !String(spec.rewriteInstruction || '').trim()) {
    return blocked('rewrite_instruction_missing', '请说明改写范围、目标语气以及必须保留的内容。', spec);
  }

  const allowedFormats = ['same','pdf','docx','md','txt','csv','tsv','json','html','xml','yaml','yml','js','ts','py','sql','log'];
  const format = String(spec.outputFormat || 'same').toLowerCase();
  spec.outputFormat = allowedFormats.includes(format) ? format : 'same';
  spec.preserveLayout = ['required','preferred','not_required'].includes(String(spec.preserveLayout || ''))
    ? spec.preserveLayout : 'preferred';
  spec.ready = true;

  const policies = [];
  if ((profile.formats || []).includes('pdf')) {
    policies.push('PDF：文字版可重建新 PDF；固定表单若要保持坐标和版式，需要支持表单字段或坐标覆盖的专业 PDF 服务。');
  }
  policies.push('找不到唯一目标时停止并报告，不批量猜测。');
  policies.push('不覆盖源文件；交付始终创建新文件。');
  return finish(true, spec, [], policies);
}"""


def replace_code(node, code):
    for item in node["inputs"]:
        if item["key"] == "code":
            item["value"] = code
            return
    raise ValueError(f"{node['nodeId']} missing code input")


def build_workflow():
    workflow = deepcopy(build_v3_workflow())
    old_map = {node["nodeId"]: node for node in workflow["nodes"]}

    welcome = (
        "## 文件与文档助手 V4（稳健分支版）\n\n"
        "简单替换会直接识别“把 A 改成 B”，跳过任务规格 AI；复杂任务才调用规格模型。\n"
        "上传、文件解析/OCR、任务规格分别判断，只返回一个最高优先级问题，不再连续误报。\n\n"
        "示例：将“保险人”字段的值改为“王丽”，保留字段名称、原版式和其他内容，生成新的 PDF。"
    )
    workflow["chatConfig"]["welcomeText"] = welcome
    old_map["userGuide"]["inputs"][0]["value"] = welcome

    file_profile = old_map["file_profile_code"]
    replace_code(file_profile, FILE_PROFILE_CODE_V4)
    for item in file_profile["inputs"]:
        if item["key"] == "uploadedFileUrls":
            item["value"] = ["start", "userFiles"]
    existing_output_keys = {item["key"] for item in file_profile["outputs"]}
    for key, value_type in [
        ("uploadDetected", "boolean"), ("uploadCount", "number"), ("parseError", "boolean")
    ]:
        if key not in existing_output_keys:
            file_profile["outputs"].append(
                {"id": key, "key": key, "type": "dynamic", "valueType": value_type, "label": key}
            )

    task_prompt = set_position(deepcopy(old_map["task_spec_prompt"]), 2950, 760)
    task_prompt["name"] = "复杂任务：明确任务"
    task_ai = set_position(deepcopy(old_map["task_spec_ai"]), 3300, 760)
    task_ai["name"] = "复杂任务：任务规格 AI"
    for item in task_ai["inputs"]:
        if item["key"] == "userChatInput":
            item["value"] = ["task_spec_prompt", "system_text"]

    simple_parse = set_position(
        code_node(
            "simple_task_parse_code",
            "优先识别：把 A 改成 B",
            2600,
            [
                {"key": "userInstruction", "value": ["file_profile_code", "userInstruction"]},
                {"key": "sourceFiles", "valueType": "arrayObject", "value": ["file_profile_code", "sourceFiles"]},
            ],
            [("simpleMatch", "boolean"), ("simpleTaskSpecJson", "string"), ("simpleParseNote", "string")],
            SIMPLE_TASK_PARSE_CODE,
        ),
        2600,
        650,
    )
    simple_router = if_else_node(
        "simple_task_router",
        "是否跳过任务规格 AI",
        2950,
        650,
        [(["simple_task_parse_code", "simpleMatch"], "equalTo", "true")],
    )
    task_select = set_position(
        code_node(
            "task_spec_select_code",
            "选择确定性或 AI 任务规格",
            3650,
            [
                {"key": "simpleMatch", "valueType": "boolean", "value": ["simple_task_parse_code", "simpleMatch"]},
                {"key": "simpleTaskSpecJson", "value": ["simple_task_parse_code", "simpleTaskSpecJson"]},
                {"key": "aiTaskSpecText", "required": False, "value": ["task_spec_ai", "answerText"]},
            ],
            [("taskSpecText", "string"), ("taskSpecSource", "string"), ("taskSpecError", "string")],
            TASK_SPEC_SELECT_CODE,
        ),
        3650,
        650,
    )
    task_gate = set_position(deepcopy(old_map["task_gate_code"]), 4000, 650)
    task_gate["name"] = "单一优先级完整性校验"
    replace_code(task_gate, TASK_GATE_CODE_V4)
    task_gate["inputs"] = [
        item for item in task_gate["inputs"]
        if item["key"] not in {"taskSpecText"}
    ]
    insert_at = next(i for i, item in enumerate(task_gate["inputs"]) if item["key"] == "codeType")
    task_gate["inputs"][insert_at:insert_at] = [
        {
            "key": "taskSpecText", "renderTypeList": ["reference"], "valueType": "string",
            "required": True, "label": "taskSpecText", "value": ["task_spec_select_code", "taskSpecText"]
        },
        {
            "key": "taskSpecError", "renderTypeList": ["reference"], "valueType": "string",
            "required": False, "label": "taskSpecError", "value": ["task_spec_select_code", "taskSpecError"]
        },
    ]
    if not any(item["key"] == "blockerCode" for item in task_gate["outputs"]):
        task_gate["outputs"].insert(-1, {
            "id": "blockerCode", "key": "blockerCode", "type": "dynamic",
            "valueType": "string", "label": "blockerCode"
        })

    ready_router = old_map["modify_ready_router"]
    ready_router["position"] = {"x": 4350, "y": 650}
    clarification = old_map["clarification_answer"]
    clarification["position"] = {"x": 4700, "y": 980}

    downstream_shift = {
        "edit_prompt": 4700, "editor_ai": 5050, "verify_prompt": 5400,
        "verifier_ai": 5750, "result_extract_code": 6100, "delivery_code": 6450,
        "modify_final_code": 6800, "modify_answer": 7150,
    }
    for node_id, x in downstream_shift.items():
        old_map[node_id]["position"] = {"x": x, "y": 650}

    editor_system = next(item for item in old_map["editor_ai"]["inputs"] if item["key"] == "systemPrompt")
    editor_system["value"] += (
        "\n字段替换规则：若目标像字段标签（例如‘保险人’），优先保留标签并修改其对应值；"
        "若无法唯一定位字段或存在多处同名目标，停止并在 CHANGE_LOG 中说明，不得全局盲目替换。"
    )

    remove_ids = {"task_spec_prompt", "task_spec_ai", "task_gate_code"}
    new_nodes = []
    for node in workflow["nodes"]:
        if node["nodeId"] in remove_ids:
            continue
        new_nodes.append(node)
        if node["nodeId"] == "service_config":
            new_nodes.extend([simple_parse, simple_router, task_prompt, task_ai, task_select, task_gate])
    workflow["nodes"] = new_nodes

    workflow["edges"] = [
        edge for edge in workflow["edges"]
        if edge["source"] not in remove_ids and edge["target"] not in remove_ids
    ]
    workflow["edges"].extend([
        normal_edge("service_config", "simple_task_parse_code"),
        normal_edge("simple_task_parse_code", "simple_task_router"),
        branch_edge("simple_task_router", "task_spec_select_code", "IF"),
        branch_edge("simple_task_router", "task_spec_prompt", "ELSE"),
        normal_edge("task_spec_prompt", "task_spec_ai"),
        normal_edge("task_spec_ai", "task_spec_select_code"),
        normal_edge("task_spec_select_code", "task_gate_code"),
        normal_edge("task_gate_code", "modify_ready_router"),
    ])

    workflow["_documentWorkflowMetadata"].update({
        "schema": "document_file_workflow_v4_resilient",
        "description": "Branching workflow with deterministic simple replacement parsing and prioritized blockers.",
        "simpleReplacementPolicy": "Requests matching 把/将 A 改成/改为/替换为 B skip the task-spec AI.",
        "blockerPriority": [
            "upload_not_received", "file_parse_error", "task_spec_invalid", "ocr_required",
            "task_type_missing", "primary_file_missing", "replacement_missing", "rewrite_instruction_missing"
        ],
    })
    return workflow


def main():
    OUTPUT_PATH.write_text(json.dumps(build_workflow(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
