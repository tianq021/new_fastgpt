const fs = require('fs');
const path = require('path');

const workflowPath = process.argv[2] || path.join(__dirname, 'document_file_workflow_v5_runtime_fixed.json');
const workflow = JSON.parse(fs.readFileSync(workflowPath, 'utf8'));
const nodeMap = new Map(workflow.nodes.map((node) => [node.nodeId, node]));
const errors = [];

function assert(condition, message) {
  if (!condition) errors.push(message);
}

function input(nodeId, key) {
  return nodeMap.get(nodeId)?.inputs?.find((item) => item.key === key);
}

function getMain(nodeId) {
  const source = input(nodeId, 'code')?.value;
  assert(typeof source === 'string' && source.length > 0, `${nodeId}: 缺少代码`);
  if (typeof source !== 'string') return null;
  try {
    return new Function(`${source}\nreturn main;`)();
  } catch (error) {
    errors.push(`${nodeId}: JavaScript 无法编译: ${error.message}`);
    return null;
  }
}

function isSingleReference(value) {
  return Array.isArray(value) && value.length === 2 && typeof value[0] === 'string' && typeof value[1] === 'string';
}

function resolveReference(value, runtimeOutputs) {
  if (isSingleReference(value)) {
    return runtimeOutputs[value[0]]?.[value[1]];
  }
  if (Array.isArray(value) && value.length && value.every(isSingleReference)) {
    return value.flatMap((ref) => {
      const resolved = runtimeOutputs[ref[0]]?.[ref[1]];
      if (resolved === undefined) return [];
      return Array.isArray(resolved) ? resolved : [resolved];
    });
  }
  return value;
}

function formatByType(value, valueType) {
  if (value === undefined || value === null) return undefined;
  if (String(valueType || '').startsWith('array')) return Array.isArray(value) ? value : undefined;
  if (valueType === 'boolean') return Boolean(value);
  if (valueType === 'number') return Number(value);
  if (valueType === 'string') return typeof value === 'object' ? JSON.stringify(value) : String(value);
  if (valueType === 'object') return typeof value === 'object' ? value : undefined;
  return value;
}

// Mirrors FastGPT getWorkflowNodeRunParams + dispatchCodeSandbox:
// only inputs with canEdit=true are packed into system_addInputParam and sent to main(params).
function packFastGptCodeCustomInputs(nodeId, runtimeOutputs) {
  const node = nodeMap.get(nodeId);
  const custom = {};
  for (const item of node?.inputs || []) {
    if (!item.canEdit) continue;
    const resolved = resolveReference(item.value, runtimeOutputs);
    custom[item.key] = formatByType(resolved, item.valueType);
  }
  return custom;
}

function setOutputs(runtimeOutputs, nodeId, result) {
  runtimeOutputs[nodeId] = { ...(runtimeOutputs[nodeId] || {}), ...(result || {}) };
}

function countNumberedQuestions(text) {
  return String(text || '').split(/\r?\n/).filter((line) => /^\d+\./.test(line)).length;
}

function reachable(selection) {
  const seen = new Set(['start']);
  const queue = ['start'];
  while (queue.length) {
    const source = queue.shift();
    const node = nodeMap.get(source);
    for (const edge of workflow.edges.filter((item) => item.source === source)) {
      if (node?.flowNodeType === 'classifyQuestion' && edge.sourceHandle !== `${source}-source-${selection.intent}`) continue;
      if (source === 'after_parse_router' && edge.sourceHandle !== `${source}-source-${selection.afterParse}`) continue;
      if (source === 'simple_task_router' && edge.sourceHandle !== `${source}-source-${selection.simple}`) continue;
      if (source === 'modify_ready_router' && edge.sourceHandle !== `${source}-source-${selection.ready}`) continue;
      if (!seen.has(edge.target)) {
        seen.add(edge.target);
        queue.push(edge.target);
      }
    }
  }
  return seen;
}

async function run() {
  assert(workflow._documentWorkflowMetadata?.schema === 'document_file_workflow_v5_runtime_fixed', 'V5 schema 错误');
  assert(workflow.chatConfig?.fileSelectConfig?.customPdfParse === true, 'V5 应启用高级 PDF 解析配置');

  const codeNodes = workflow.nodes.filter((node) => node.flowNodeType === 'code');
  assert(codeNodes.length === 8, `代码节点应为 8 个，实际 ${codeNodes.length}`);
  for (const node of codeNodes) {
    const dynamic = node.inputs.find((item) => item.key === 'system_addInputParam');
    assert(dynamic?.renderTypeList?.[0] === 'addInputParam', `${node.nodeId}: 缺少动态输入容器`);
    const businessInputs = node.inputs.filter((item) => !['system_addInputParam', 'codeType', 'code'].includes(item.key));
    assert(businessInputs.length > 0, `${node.nodeId}: 没有业务输入`);
    for (const item of businessInputs) {
      assert(item.canEdit === true, `${node.nodeId}.${item.key}: 必须设置 canEdit=true`);
    }
    getMain(node.nodeId);
  }

  const profileMain = getMain('file_profile_code');
  const simpleMain = getMain('simple_task_parse_code');
  const selectMain = getMain('task_spec_select_code');
  const gateMain = getMain('task_gate_code');
  if (!profileMain || !simpleMain || !selectMain || !gateMain) {
    throw new Error('核心代码节点无法加载');
  }

  const instruction = '将“保险人”字段当前的值改为“王丽”，保留字段名称、原始排版和其他内容，生成新的 PDF';
  const scanUrl = 'https://files.example/实习责任保险_j0LQCW.pdf';
  const scanRuntime = {
    start: {
      userFiles: [scanUrl],
      userChatInput: instruction
    },
    read_files: {
      system_rawResponse: [{ filename: '实习责任保险_j0LQCW.pdf', url: scanUrl, text: '' }],
      // FastGPT buildReadFilesOutputText still emits the markdown filename when file content is empty.
      system_text: '## 实习责任保险_j0LQCW.pdf\n'
    }
  };

  const profileInputs = packFastGptCodeCustomInputs('file_profile_code', scanRuntime);
  assert(Object.keys(profileInputs).sort().join(',') === 'combinedText,rawFiles,uploadedFileUrls,userInstruction', '文件预检的 FastGPT 自定义输入不完整');
  assert(profileInputs.rawFiles.length === 1, '文件预检没有取得 read_files.system_rawResponse');
  assert(profileInputs.uploadedFileUrls.length === 1, '文件预检没有取得 start.userFiles');
  assert(profileInputs.userInstruction === instruction, '文件预检没有取得用户指令');
  const scanProfile = profileMain(profileInputs);
  setOutputs(scanRuntime, 'file_profile_code', scanProfile);
  const scanProfileJson = JSON.parse(scanProfile.fileProfileJson);
  assert(scanProfileJson.fileCount === 1, '扫描 PDF 文件数量应为 1');
  assert(scanProfile.uploadDetected === true && scanProfile.uploadCount === 1, '扫描 PDF 应识别为已上传');
  assert(scanProfileJson.scanSuspected === true, '空正文 PDF 应标记为扫描件或不可读');
  assert(scanProfile.userInstruction === instruction, '预检输出丢失用户指令');

  const simpleInputs = packFastGptCodeCustomInputs('simple_task_parse_code', scanRuntime);
  assert(Object.keys(simpleInputs).sort().join(',') === 'sourceFiles,userInstruction', '简单任务节点的 FastGPT 自定义输入不完整');
  const simpleResult = simpleMain(simpleInputs);
  setOutputs(scanRuntime, 'simple_task_parse_code', simpleResult);
  assert(simpleResult.simpleMatch === true, '字段值修改没有命中确定性分支');
  const fieldSpec = JSON.parse(simpleResult.simpleTaskSpecJson || '{}');
  const fieldChange = fieldSpec.changes?.[0] || {};
  assert(fieldSpec.operationMode === 'targeted_replace', '字段值修改类型错误');
  assert(fieldChange.targetType === 'field_value', '应识别为字段值修改');
  assert(fieldChange.target === '保险人' && fieldChange.fieldName === '保险人', '字段名称提取错误');
  assert(fieldChange.replacement === '王丽', '字段新值提取错误');
  assert(fieldSpec.outputFormat === 'pdf', '输出格式应识别为 PDF');
  assert(fieldSpec.preserveLayout === 'required', '原始排版要求未识别');
  assert(simpleResult.simpleParseNote.includes('字段“保险人”的值'), '字段值修改说明错误');

  const selectInputs = packFastGptCodeCustomInputs('task_spec_select_code', scanRuntime);
  assert(selectInputs.simpleMatch === true, '任务规格选择节点没有取得 simpleMatch');
  const selected = selectMain(selectInputs);
  setOutputs(scanRuntime, 'task_spec_select_code', selected);
  assert(selected.taskSpecSource === 'deterministic_simple_replace', '字段值修改不应运行任务规格 AI');

  const gateInputs = packFastGptCodeCustomInputs('task_gate_code', scanRuntime);
  assert(Object.keys(gateInputs).sort().join(',') === 'contentAvailability,fileProfileJson,sourceContent,taskSpecError,taskSpecText', '校验节点的 FastGPT 自定义输入不完整');
  const scanGate = gateMain(gateInputs);
  assert(scanGate.taskReady === false, '扫描 PDF 不应直接修改');
  assert(scanGate.blockerCode === 'ocr_required', `扫描 PDF 应返回 ocr_required，实际 ${scanGate.blockerCode}`);
  assert(countNumberedQuestions(scanGate.clarificationText) === 1, '扫描 PDF 只能返回一个根因问题');
  assert(!scanGate.clarificationText.includes('没有取得文件链接'), '扫描 PDF 不应误报附件丢失');
  assert(!scanGate.clarificationText.includes('任务类型'), '扫描 PDF 不应重复询问任务类型');

  const textUrl = 'https://files.example/insurance-text.pdf';
  const textContent = [
    '实习责任保险投保单', '保险人：张三', '被保险人：示例学校',
    '保险期限：2026年7月1日至2027年6月30日',
    '保险责任：实习期间意外责任保障。',
    '这是用于验证文字版 PDF 修改流程的正文，确保解析长度超过扫描件判断阈值。',
    '其他条款、数字、字段名称和原始版式语义均应保持不变。'
  ].join('\n');
  const textRuntime = {
    start: { userFiles: [textUrl], userChatInput: instruction },
    read_files: {
      system_rawResponse: [{ filename: '实习责任保险.pdf', url: textUrl, text: textContent }],
      system_text: textContent
    }
  };
  const textProfile = profileMain(packFastGptCodeCustomInputs('file_profile_code', textRuntime));
  setOutputs(textRuntime, 'file_profile_code', textProfile);
  const textSimple = simpleMain(packFastGptCodeCustomInputs('simple_task_parse_code', textRuntime));
  setOutputs(textRuntime, 'simple_task_parse_code', textSimple);
  const textSelected = selectMain(packFastGptCodeCustomInputs('task_spec_select_code', textRuntime));
  setOutputs(textRuntime, 'task_spec_select_code', textSelected);
  const textGate = gateMain(packFastGptCodeCustomInputs('task_gate_code', textRuntime));
  assert(textGate.taskReady === true && textGate.gateStatus === 'READY', '文字版 PDF 字段值修改应通过校验');

  const shortRuntime = {
    start: { userChatInput: '把保险人改成王丽', userFiles: [textUrl] },
    read_files: textRuntime.read_files
  };
  const shortProfile = profileMain(packFastGptCodeCustomInputs('file_profile_code', shortRuntime));
  setOutputs(shortRuntime, 'file_profile_code', shortProfile);
  const shortSimple = simpleMain(packFastGptCodeCustomInputs('simple_task_parse_code', shortRuntime));
  const shortSpec = JSON.parse(shortSimple.simpleTaskSpecJson || '{}');
  assert(shortSimple.simpleMatch === true, '“把保险人改成王丽”应命中简单替换');
  assert(shortSpec.changes?.[0]?.target === '保险人' && shortSpec.changes?.[0]?.replacement === '王丽', '短句替换提取错误');

  // Failure shield: this reproduces the V4 bug. Without canEdit, FastGPT sends {} to main(params).
  const brokenNode = JSON.parse(JSON.stringify(nodeMap.get('file_profile_code')));
  brokenNode.inputs.forEach((item) => { delete item.canEdit; });
  const brokenCustom = {};
  for (const item of brokenNode.inputs) {
    if (item.canEdit) brokenCustom[item.key] = resolveReference(item.value, scanRuntime);
  }
  assert(Object.keys(brokenCustom).length === 0, '失败保护样例应复现 V4 的空自定义输入');

  const simpleReadyPath = reachable({ intent: 'modify', afterParse: 'ELSE', simple: 'IF', ready: 'IF' });
  const complexReadyPath = reachable({ intent: 'modify', afterParse: 'ELSE', simple: 'ELSE', ready: 'IF' });
  assert(!simpleReadyPath.has('task_spec_ai'), '确定性字段值修改不应执行任务规格 AI');
  assert(complexReadyPath.has('task_spec_ai'), '复杂任务仍应执行任务规格 AI');

  const result = {
    file: workflowPath,
    schema: workflow._documentWorkflowMetadata?.schema,
    nodeCount: workflow.nodes.length,
    edgeCount: workflow.edges.length,
    codeNodeCount: codeNodes.length,
    allCodeBusinessInputsCanEdit: codeNodes.every((node) => node.inputs
      .filter((item) => !['system_addInputParam', 'codeType', 'code'].includes(item.key))
      .every((item) => item.canEdit === true)),
    fastGptPackedFileProfileInputKeys: Object.keys(profileInputs).sort(),
    exactFieldInstruction: {
      fieldName: fieldChange.fieldName,
      replacement: fieldChange.replacement,
      outputFormat: fieldSpec.outputFormat,
      preserveLayout: fieldSpec.preserveLayout
    },
    scanPdfBlocker: scanGate.blockerCode,
    textPdfReady: textGate.taskReady,
    simpleTaskSkipsTaskSpecAI: !simpleReadyPath.has('task_spec_ai'),
    complexTaskUsesTaskSpecAI: complexReadyPath.has('task_spec_ai'),
    errors,
    pass: errors.length === 0
  };
  console.log(JSON.stringify(result, null, 2));
  process.exit(errors.length ? 1 : 0);
}

run().catch((error) => {
  console.error(error);
  process.exit(1);
});
