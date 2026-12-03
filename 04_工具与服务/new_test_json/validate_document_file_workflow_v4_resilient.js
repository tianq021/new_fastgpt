const fs = require('fs');
const path = require('path');

const workflowPath = process.argv[2] || path.join(__dirname, 'document_file_workflow_v4_resilient.json');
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

function reachable(selection) {
  const seen = new Set(['start']);
  const queue = ['start'];
  while (queue.length) {
    const source = queue.shift();
    const node = nodeMap.get(source);
    for (const edge of workflow.edges.filter((item) => item.source === source)) {
      if (node?.flowNodeType === 'classifyQuestion') {
        if (edge.sourceHandle !== `${source}-source-${selection.intent}`) continue;
      }
      if (source === 'after_parse_router') {
        if (edge.sourceHandle !== `${source}-source-${selection.afterParse}`) continue;
      }
      if (source === 'simple_task_router') {
        if (edge.sourceHandle !== `${source}-source-${selection.simple}`) continue;
      }
      if (source === 'modify_ready_router') {
        if (edge.sourceHandle !== `${source}-source-${selection.ready}`) continue;
      }
      if (!seen.has(edge.target)) {
        seen.add(edge.target);
        queue.push(edge.target);
      }
    }
  }
  return seen;
}

function assertContainsOnlyOneNumberedQuestion(result, expectedCode) {
  assert(result.taskReady === false, `${expectedCode}: 应被阻止`);
  assert(result.blockerCode === expectedCode, `${expectedCode}: blockerCode 实际为 ${result.blockerCode}`);
  const numberedLines = String(result.clarificationText || '').split(/\r?\n/).filter((line) => /^\d+\./.test(line));
  assert(numberedLines.length === 1, `${expectedCode}: 应只返回一个根因问题，实际 ${numberedLines.length}`);
}

async function run() {
  assert(workflow._documentWorkflowMetadata?.schema === 'document_file_workflow_v4_resilient', 'V4 schema 错误');
  assert(nodeMap.get('simple_task_router')?.flowNodeType === 'ifElseNode', '缺少简单替换判断器');
  assert(nodeMap.get('modify_ready_router')?.flowNodeType === 'ifElseNode', '缺少修改就绪判断器');
  assert(
    JSON.stringify(input('file_profile_code', 'uploadedFileUrls')?.value) === JSON.stringify(['start', 'userFiles']),
    '文件预检必须直接引用 start.userFiles'
  );
  for (const key of ['uploadDetected', 'uploadCount', 'parseError']) {
    assert(nodeMap.get('file_profile_code')?.outputs?.some((item) => item.key === key), `文件预检缺少 ${key} 输出`);
  }

  const routeKeys = input('intent_router', 'agents')?.value?.map((item) => item.key) || [];
  assert(JSON.stringify(routeKeys) === JSON.stringify(['metadata', 'data', 'image', 'check', 'modify', 'help']), '意图分支不完整');
  assert(input('intent_router', 'model')?.value === '', '问题分类模型 ID 应留空');

  const simplePath = reachable({ intent: 'modify', afterParse: 'ELSE', simple: 'IF', ready: 'IF' });
  const complexPath = reachable({ intent: 'modify', afterParse: 'ELSE', simple: 'ELSE', ready: 'IF' });
  const scanPath = reachable({ intent: 'modify', afterParse: 'ELSE', simple: 'IF', ready: 'ELSE' });
  for (const required of [
    'read_files', 'file_profile_code', 'simple_task_parse_code', 'simple_task_router',
    'task_spec_select_code', 'task_gate_code', 'modify_ready_router', 'editor_ai',
    'verifier_ai', 'delivery_code', 'modify_answer'
  ]) {
    assert(simplePath.has(required), `简单替换路径缺少 ${required}`);
  }
  assert(!simplePath.has('task_spec_prompt') && !simplePath.has('task_spec_ai'), '简单替换不应运行任务规格 AI');
  assert(complexPath.has('task_spec_prompt') && complexPath.has('task_spec_ai'), '复杂修改必须运行任务规格 AI');
  assert(scanPath.has('clarification_answer') && !scanPath.has('editor_ai'), '阻塞路径不得运行编辑器');

  const branchSources = new Set(['intent_router', 'after_parse_router', 'simple_task_router', 'modify_ready_router']);
  for (const edge of workflow.edges) {
    assert(nodeMap.has(edge.source), `边引用未知源节点 ${edge.source}`);
    assert(nodeMap.has(edge.target), `边引用未知目标节点 ${edge.target}`);
    if (branchSources.has(edge.source)) {
      assert(edge.sourceHandle.startsWith(`${edge.source}-source-`), `${edge.source}: 分支 handle 错误`);
    } else {
      assert(edge.sourceHandle === `${edge.source}-source-right`, `${edge.source}: 普通 handle 错误`);
    }
    assert(edge.targetHandle === `${edge.target}-target-left`, `${edge.target}: target handle 错误`);
  }

  const profileMain = getMain('file_profile_code');
  const simpleMain = getMain('simple_task_parse_code');
  const selectMain = getMain('task_spec_select_code');
  const gateMain = getMain('task_gate_code');
  getMain('result_extract_code');
  getMain('delivery_code');
  getMain('modify_final_code');

  let textProfile;
  let simpleResult;
  let selected;
  if (profileMain && simpleMain && selectMain && gateMain) {
    const pdfText = [
      '实习责任保险投保单',
      '保险人：张三',
      '被保险人：示例学校',
      '保险期限：2026年7月1日至2027年6月30日',
      '保险责任：实习期间意外责任保障。',
      '本页为文字版测试内容，用于确保解析字符数量充足并验证修改流程可以继续执行。',
      '其他条款、数字、标题和版式语义均应保持不变。'
    ].join('\n');
    textProfile = profileMain({
      rawFiles: [{ filename: '实习责任保险.pdf', url: 'https://files.example/insurance.pdf', text: pdfText }],
      uploadedFileUrls: [['https://files.example/insurance.pdf']],
      combinedText: pdfText,
      userInstruction: '把保险人改成王丽'
    });
    assert(textProfile.uploadDetected === true && textProfile.uploadCount === 1, '上传识别失败');
    assert(textProfile.contentAvailability === 'available', '文字版 PDF 应可用');
    assert(textProfile.parseError === false, '文字版 PDF 不应标记解析错误');

    simpleResult = simpleMain({
      userInstruction: '把保险人改成王丽',
      sourceFiles: textProfile.sourceFiles
    });
    assert(simpleResult.simpleMatch === true, '未识别“把保险人改成王丽”');
    const simpleSpec = JSON.parse(simpleResult.simpleTaskSpecJson || '{}');
    assert(simpleSpec.operationMode === 'targeted_replace', '简单替换任务类型错误');
    assert(simpleSpec.changes?.[0]?.target === '保险人', '简单替换目标错误');
    assert(simpleSpec.changes?.[0]?.replacement === '王丽', '简单替换新值错误');
    assert(simpleSpec.primaryFile === '实习责任保险.pdf', '主文件识别错误');

    selected = selectMain({
      simpleMatch: simpleResult.simpleMatch,
      simpleTaskSpecJson: simpleResult.simpleTaskSpecJson,
      aiTaskSpecText: ''
    });
    assert(selected.taskSpecSource === 'deterministic_simple_replace', '简单替换未选择确定性任务规格');
    const ready = gateMain({
      taskSpecText: selected.taskSpecText,
      taskSpecError: selected.taskSpecError,
      fileProfileJson: textProfile.fileProfileJson,
      sourceContent: textProfile.sourceContent,
      contentAvailability: textProfile.contentAvailability
    });
    assert(ready.taskReady === true && ready.gateStatus === 'READY', '文字版 PDF 简单替换应直接就绪');
    assert(ready.clarificationText === '', '就绪任务不应追问');

    const scanProfile = profileMain({
      rawFiles: [{ filename: '实习责任保险.pdf', url: 'https://files.example/scan.pdf', text: '' }],
      uploadedFileUrls: ['https://files.example/scan.pdf'],
      combinedText: '',
      userInstruction: '把保险人改成王丽'
    });
    const scanSimple = simpleMain({ userInstruction: '把保险人改成王丽', sourceFiles: scanProfile.sourceFiles });
    const scanSelected = selectMain({
      simpleMatch: scanSimple.simpleMatch,
      simpleTaskSpecJson: scanSimple.simpleTaskSpecJson,
      aiTaskSpecText: ''
    });
    const scanGate = gateMain({
      taskSpecText: scanSelected.taskSpecText,
      taskSpecError: scanSelected.taskSpecError,
      fileProfileJson: scanProfile.fileProfileJson,
      sourceContent: scanProfile.sourceContent,
      contentAvailability: scanProfile.contentAvailability
    });
    assertContainsOnlyOneNumberedQuestion(scanGate, 'ocr_required');
    assert(!scanGate.clarificationText.includes('任务类型'), '扫描版提示不应追加任务类型问题');
    assert(!scanGate.clarificationText.includes('把什么改成什么'), '扫描版提示不应重复询问已明确的替换内容');

    const missingProfile = profileMain({ rawFiles: [], uploadedFileUrls: [], combinedText: '', userInstruction: '把保险人改成王丽' });
    const missingGate = gateMain({
      taskSpecText: selected.taskSpecText,
      taskSpecError: '',
      fileProfileJson: missingProfile.fileProfileJson,
      sourceContent: '',
      contentAvailability: missingProfile.contentAvailability
    });
    assertContainsOnlyOneNumberedQuestion(missingGate, 'upload_not_received');

    const errorProfile = profileMain({
      rawFiles: [{ filename: '', url: 'https://files.example/error.pdf', text: 'Load file error: request to private address' }],
      uploadedFileUrls: ['https://files.example/error.pdf'],
      combinedText: '',
      userInstruction: '把保险人改成王丽'
    });
    assert(errorProfile.parseError === true, '解析器错误未被识别');
    const errorGate = gateMain({
      taskSpecText: selected.taskSpecText,
      taskSpecError: '',
      fileProfileJson: errorProfile.fileProfileJson,
      sourceContent: '',
      contentAvailability: errorProfile.contentAvailability
    });
    assertContainsOnlyOneNumberedQuestion(errorGate, 'file_parse_error');

    const invalidSelected = selectMain({ simpleMatch: false, simpleTaskSpecJson: '', aiTaskSpecText: '不是 JSON' });
    assert(invalidSelected.taskSpecSource === 'ai_invalid_json', 'AI 非 JSON 未被识别');
    const invalidGate = gateMain({
      taskSpecText: invalidSelected.taskSpecText,
      taskSpecError: invalidSelected.taskSpecError,
      fileProfileJson: textProfile.fileProfileJson,
      sourceContent: textProfile.sourceContent,
      contentAvailability: textProfile.contentAvailability
    });
    assertContainsOnlyOneNumberedQuestion(invalidGate, 'task_spec_invalid');
    assert(invalidGate.clarificationText.includes('不需要重复描述'), '模型错误提示应避免让用户重复任务');
  }

  const result = {
    file: workflowPath,
    schema: workflow._documentWorkflowMetadata?.schema,
    nodeCount: workflow.nodes.length,
    edgeCount: workflow.edges.length,
    classifierRoutes: routeKeys,
    simpleReplaceSkipsTaskSpecAI: !simplePath.has('task_spec_ai'),
    complexModifyUsesTaskSpecAI: complexPath.has('task_spec_ai'),
    textPdfSimpleReplaceReady: Boolean(textProfile && simpleResult && selected),
    blockerPriorityTests: ['ocr_required', 'upload_not_received', 'file_parse_error', 'task_spec_invalid'],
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
