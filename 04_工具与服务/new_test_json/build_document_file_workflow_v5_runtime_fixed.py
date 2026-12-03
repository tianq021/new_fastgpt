import json
from copy import deepcopy
from pathlib import Path

from build_document_file_workflow_v4_resilient import build_workflow as build_v4_workflow


OUTPUT_PATH = Path(__file__).with_name("document_file_workflow_v5_runtime_fixed.json")


SIMPLE_TASK_PARSE_CODE_V5 = r"""function main(params) {
  const instruction = String(params.userInstruction || '').trim();
  const sourceFiles = Array.isArray(params.sourceFiles) ? params.sourceFiles : [];
  const trimQuotes = (value) => String(value || '')
    .trim()
    .replace(/^[\s"'“”‘’《》【】]+|[\s"'“”‘’《》【】]+$/g, '')
    .trim();
  const normalizeFieldName = (value) => trimQuotes(value)
    .replace(/(?:字段)?(?:当前的|原来的|现有的)?(?:字段)?(?:值|内容)$/u, '')
    .replace(/字段$/u, '')
    .replace(/["'“”‘’]+/g, '')
    .trim();
  const normalizeReplacement = (value) => trimQuotes(value)
    .replace(/(?:，|,|。|；|;).*$/s, '')
    .trim();

  let target = '';
  let replacement = '';
  let targetType = 'text';

  const quotedField = instruction.match(
    /(?:把|将)?\s*[“"‘']([^”"’']+)[”"’']\s*(?:字段)?\s*(?:当前的|原来的|现有的)?\s*(?:值|内容)?\s*(?:改成|改为|修改为|替换为|换成)\s*[“"‘']([^”"’']+)[”"’']/u
  );
  if (quotedField) {
    target = normalizeFieldName(quotedField[1]);
    replacement = normalizeReplacement(quotedField[2]);
    targetType = /字段|(?:当前的|原来的|现有的)?值/u.test(instruction.slice(0, quotedField.index + quotedField[0].length))
      ? 'field_value' : 'text';
  } else {
    const general = instruction.match(
      /(?:把|将)\s*(.+?)\s*(?:改成|改为|修改为|替换为|换成)\s*(.+?)(?=，|,|。|；|;|\n|$)/u
    );
    if (general) {
      const rawTarget = trimQuotes(general[1]);
      targetType = /字段|(?:当前的|原来的|现有的)?值$/u.test(rawTarget) ? 'field_value' : 'text';
      target = targetType === 'field_value' ? normalizeFieldName(rawTarget) : rawTarget;
      replacement = normalizeReplacement(general[2]);
    }
  }

  if (!target || !replacement || target === replacement) {
    return {
      simpleMatch: false,
      simpleTaskSpecJson: '',
      simpleParseNote: '未匹配可靠的简单替换或字段值修改句式，将使用任务规格 AI。'
    };
  }

  const primaryFile = String(sourceFiles[0]?.filename || '');
  const extMatch = primaryFile.toLowerCase().match(/\.([a-z0-9]+)$/);
  const primaryExt = extMatch ? extMatch[1] : '';
  const requestedFormatMatch = instruction.match(/(?:生成|输出|保存为|转为)[^，,。；;\n]{0,12}\b(PDF|DOCX|WORD|MD|TXT|CSV|XLSX)\b/i);
  const requestedRaw = String(requestedFormatMatch?.[1] || '').toLowerCase();
  const requestedFormat = requestedRaw === 'word' ? 'docx' : requestedRaw;
  const supportedSame = ['pdf','docx','md','txt','csv','tsv','json','html','xml','yaml','yml','js','ts','py','sql','log'];
  const outputFormat = requestedFormat || (supportedSame.includes(primaryExt) ? 'same' : 'docx');
  const preserveLayout = /保留[^，,。；;\n]*(?:排版|版式|格式)|原始排版|原版式/u.test(instruction)
    ? 'required' : 'preferred';
  const baseName = primaryFile ? primaryFile.replace(/\.[^.]+$/, '') : 'modified_document';
  const outputExt = outputFormat === 'same' ? (primaryExt || 'docx') : outputFormat;

  const change = {
    target,
    replacement,
    targetType,
    fieldName: targetType === 'field_value' ? target : '',
    expectedOldValue: '',
    scope: targetType === 'field_value'
      ? `定位字段标签“${target}”，只修改该字段对应的值，保留字段标签`
      : '只修改明确匹配的正文目标；多处歧义时停止'
  };
  const spec = {
    ready: true,
    primaryFile,
    operationMode: 'targeted_replace',
    changes: [change],
    rewriteInstruction: '',
    mustPreserve: ['字段名称', '其他未指定内容', '原始数字与版式语义'],
    outputFormat,
    preserveLayout,
    allowRebuild: preserveLayout !== 'required',
    fallbackFormat: 'docx',
    filenameHint: `${baseName}_modified.${outputExt}`,
    clarificationQuestions: [],
    notes: [
      'deterministic_simple_replace_v5',
      targetType === 'field_value'
        ? `修改字段“${target}”的值，不修改字段名称。`
        : `把“${target}”替换为“${replacement}”。`,
      '找不到唯一目标时必须停止并报告，禁止批量猜测。'
    ]
  };
  return {
    simpleMatch: true,
    simpleTaskSpecJson: JSON.stringify(spec),
    simpleParseNote: targetType === 'field_value'
      ? `已确定性识别：把字段“${target}”的值改为“${replacement}”。`
      : `已确定性识别：把“${target}”改成“${replacement}”。`
  };
}"""


def replace_code(node, code):
    for item in node["inputs"]:
        if item["key"] == "code":
            item["value"] = code
            return
    raise ValueError(f"{node['nodeId']} missing code input")


def apply_fastgpt_code_runtime_contract(node):
    """Match FastGPT's code node contract: only canEdit inputs enter system_addInputParam."""
    if node.get("flowNodeType") != "code":
        return

    dynamic = None
    for item in node.get("inputs", []):
        if item.get("key") == "system_addInputParam":
            dynamic = item
            break
    if dynamic is None:
        raise ValueError(f"{node['nodeId']} is a code node without system_addInputParam")

    dynamic["description"] = "以下可编辑变量会作为代码 main(params) 的输入参数。"
    dynamic["customInputConfig"] = {
        "selectValueTypeList": [
            "string", "number", "boolean", "object", "arrayString", "arrayNumber",
            "arrayBoolean", "arrayObject", "arrayAny", "any"
        ],
        "showDescription": False,
        "showDefaultValue": True,
    }

    system_keys = {"system_addInputParam", "codeType", "code"}
    for item in node.get("inputs", []):
        if item.get("key") in system_keys:
            continue
        item["canEdit"] = True
        item["customInputConfig"] = {
            "selectValueTypeList": [
                "string", "number", "boolean", "object", "arrayString", "arrayNumber",
                "arrayBoolean", "arrayObject", "arrayAny", "any"
            ],
            "showDescription": False,
            "showDefaultValue": True,
        }


def build_workflow():
    workflow = deepcopy(build_v4_workflow())
    node_map = {node["nodeId"]: node for node in workflow["nodes"]}

    welcome = (
        "## 文件与文档助手 V5（FastGPT 运行时修复版）\n\n"
        "已按 FastGPT 代码节点真实参数规则修复：文件、解析正文和用户指令会进入代码 main(params)。\n"
        "支持直接识别“把 A 改成 B”和“将某字段当前的值改为 B”；扫描 PDF 无正文时只提示 OCR。"
    )
    workflow["chatConfig"]["welcomeText"] = welcome
    workflow["chatConfig"]["fileSelectConfig"]["customPdfParse"] = True
    for item in node_map["userGuide"]["inputs"]:
        if item["key"] == "welcomeText":
            item["value"] = welcome

    replace_code(node_map["simple_task_parse_code"], SIMPLE_TASK_PARSE_CODE_V5)
    node_map["simple_task_parse_code"]["name"] = "优先识别：替换或字段值修改"

    for node in workflow["nodes"]:
        apply_fastgpt_code_runtime_contract(node)

    editor_system = next(
        item for item in node_map["edit_prompt"]["inputs"] if item["key"] == "system_textareaInput"
    )
    editor_system["value"] += (
        "\nV5 字段值规则：changes.targetType 为 field_value 时，target/fieldName 表示字段标签，"
        "replacement 表示新的字段值。必须保留字段标签，只替换它对应的值；不能把标签文字本身替换掉。"
    )

    workflow["_documentWorkflowMetadata"].update({
        "schema": "document_file_workflow_v5_runtime_fixed",
        "description": "FastGPT runtime-correct code inputs, deterministic field-value parsing, and OCR-safe PDF handling.",
        "codeRuntimeContract": "Every editable code input has canEdit=true so FastGPT packs it into system_addInputParam.",
        "pdfParsePolicy": "customPdfParse is enabled; missing extracted text still blocks modification as OCR_REQUIRED.",
        "fieldValuePolicy": "Quoted field value instructions preserve the label and change only its associated value.",
    })
    return workflow


def main():
    workflow = build_workflow()
    OUTPUT_PATH.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
