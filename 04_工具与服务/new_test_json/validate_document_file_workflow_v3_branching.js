const fs = require('fs');
const path = require('path');

const workflowPath = process.argv[2] || path.join(__dirname, 'document_file_workflow_v3_branching.json');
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

function assertExactPath(name, selection, expected) {
  const actual = reachable(selection);
  const expectedSet = new Set(expected);
  const extra = [...actual].filter((item) => !expectedSet.has(item));
  const missing = [...expectedSet].filter((item) => !actual.has(item));
  assert(extra.length === 0 && missing.length === 0, `${name} 分支错误: extra=${extra.join(',')} missing=${missing.join(',')}`);
  return [...actual];
}

async function run() {
  assert(workflow._documentWorkflowMetadata?.schema === 'document_file_workflow_v3_branching', 'V3 schema 错误');
  const router = nodeMap.get('intent_router');
  assert(router?.flowNodeType === 'classifyQuestion', '缺少问题分类路由器');
  const routeKeys = input('intent_router', 'agents')?.value?.map((item) => item.key) || [];
  assert(JSON.stringify(routeKeys) === JSON.stringify(['metadata', 'data', 'image', 'check', 'modify', 'help']), '意图分类分支不完整');
  assert(input('intent_router', 'model')?.value === '', '问题分类模型 ID 应留空');
  assert(input('intent_router', 'history')?.value === 6, '问题分类应使用 6 轮上下文');

  const afterList = input('after_parse_router', 'ifElseList')?.value || [];
  assert(afterList.length === 3, '解析后判断器应有 3 个条件加 ELSE');
  assert(nodeMap.get('modify_ready_router')?.flowNodeType === 'ifElseNode', '修改任务必须使用判断器');

  const chatNodes = workflow.nodes.filter((node) => node.flowNodeType === 'chatNode');
  assert(chatNodes.length === 5, `功能 AI 节点应为 5 个，实际 ${chatNodes.length}`);
  for (const node of chatNodes) {
    assert(input(node.nodeId, 'model')?.value === '', `${node.nodeId}: 模型 ID 应留空`);
    assert(input(node.nodeId, 'history')?.value === 6, `${node.nodeId}: 应使用 6 轮上下文`);
  }
  assert(input('image_analysis_ai', 'aiChatVision')?.value === true, '图片分支必须开启视觉');
  assert(JSON.stringify(input('image_analysis_ai', 'fileUrlList')?.value) === JSON.stringify([['start', 'userFiles']]), '图片分支未接入上传文件');

  const paths = {};
  paths.image = assertExactPath('图片', { intent: 'image' }, [
    'start', 'intent_router', 'image_prompt', 'image_analysis_ai', 'image_answer'
  ]);
  paths.help = assertExactPath('帮助', { intent: 'help' }, [
    'start', 'intent_router', 'help_answer'
  ]);
  paths.metadata = assertExactPath('元数据', { intent: 'metadata', afterParse: 'IF' }, [
    'start', 'intent_router', 'read_files', 'file_profile_code', 'after_parse_router', 'metadata_answer'
  ]);
  paths.data = assertExactPath('数据', { intent: 'data', afterParse: 'ELSE IF 1' }, [
    'start', 'intent_router', 'read_files', 'file_profile_code', 'after_parse_router', 'data_metrics_code', 'data_answer'
  ]);
  paths.check = assertExactPath('检查', { intent: 'check', afterParse: 'ELSE IF 2' }, [
    'start', 'intent_router', 'read_files', 'file_profile_code', 'after_parse_router',
    'check_prompt', 'content_check_ai', 'check_answer'
  ]);
  paths.modifyClarify = assertExactPath('修改需澄清', { intent: 'modify', afterParse: 'ELSE', ready: 'ELSE' }, [
    'start', 'intent_router', 'read_files', 'file_profile_code', 'after_parse_router',
    'service_config', 'task_spec_prompt', 'task_spec_ai', 'task_gate_code',
    'modify_ready_router', 'clarification_answer'
  ]);
  paths.modifyReady = assertExactPath('修改可执行', { intent: 'modify', afterParse: 'ELSE', ready: 'IF' }, [
    'start', 'intent_router', 'read_files', 'file_profile_code', 'after_parse_router',
    'service_config', 'task_spec_prompt', 'task_spec_ai', 'task_gate_code', 'modify_ready_router',
    'edit_prompt', 'editor_ai', 'verify_prompt', 'verifier_ai', 'result_extract_code',
    'delivery_code', 'modify_final_code', 'modify_answer'
  ]);

  assert(!paths.metadata.includes('task_spec_ai') && !paths.metadata.includes('content_check_ai'), '元数据分支不应运行修改或检查 AI');
  assert(!paths.data.includes('task_spec_ai') && !paths.data.includes('content_check_ai'), '数据分支不应运行修改或检查 AI');
  assert(!paths.image.includes('read_files') && !paths.image.includes('task_spec_ai'), '图片分支应绕过文档解析和修改链');
  assert(!paths.check.includes('editor_ai') && !paths.check.includes('delivery_code'), '检查分支不应运行编辑和交付');

  const branchSources = new Set(['intent_router', 'after_parse_router', 'modify_ready_router']);
  for (const edge of workflow.edges) {
    const source = nodeMap.get(edge.source);
    const expectedPrefix = `${edge.source}-source-`;
    if (branchSources.has(edge.source)) {
      assert(edge.sourceHandle.startsWith(expectedPrefix), `${edge.source}: 分支 handle 错误`);
    } else {
      assert(edge.sourceHandle === `${edge.source}-source-right`, `${edge.source}: 普通 handle 错误`);
    }
    assert(edge.targetHandle === `${edge.target}-target-left`, `${edge.target}: target handle 错误`);
    assert(Boolean(source), `边引用未知源节点 ${edge.source}`);
  }

  const profileMain = getMain('file_profile_code');
  const dataMain = getMain('data_metrics_code');
  const gateMain = getMain('task_gate_code');
  const extractMain = getMain('result_extract_code');
  const deliveryMain = getMain('delivery_code');
  const finalMain = getMain('modify_final_code');

  let profile;
  if (profileMain) {
    profile = profileMain({
      rawFiles: [{ filename: 'report.docx', url: 'https://files.example/report.docx', text: '项目名称为星海系统。' }],
      uploadedFileUrls: ['https://files.example/report.docx'],
      combinedText: '## report.docx\n项目名称为星海系统。',
      userInstruction: '把星海系统改成星港系统，输出 DOCX。'
    });
    assert(profile.contentAvailability === 'available', '文件预检失败');
    assert(profile.metadataMarkdown.includes('解析文本指纹'), '元数据缺少文本指纹');
  }

  if (dataMain) {
    const data = dataMain({
      sourceContent: 'name,amount\nA,10\nB,30',
      sourceFiles: [{ extension: 'csv' }]
    });
    const metrics = JSON.parse(data.dataMetricsJson);
    assert(data.datasetDetected === true && metrics.estimatedRows === 2, '数据分支指标失败');
  }

  let gate;
  if (gateMain && profile) {
    gate = gateMain({
      taskSpecText: JSON.stringify({
        ready: true, primaryFile: 'report.docx', operationMode: 'targeted_replace',
        changes: [{ target: '星海系统', replacement: '星港系统' }], outputFormat: 'docx',
        preserveLayout: 'preferred', fallbackFormat: 'docx', filenameHint: 'report_modified.docx',
        clarificationQuestions: []
      }),
      fileProfileJson: profile.fileProfileJson,
      sourceContent: profile.sourceContent,
      contentAvailability: profile.contentAvailability
    });
    assert(gate.taskReady === true, '明确修改任务未通过门控');
  }

  let extracted;
  if (extractMain && gate && profile) {
    extracted = extractMain({
      verifierText: '<FINAL_DOCUMENT>项目名称为星港系统。</FINAL_DOCUMENT><CHANGE_LOG>星海系统 -> 星港系统</CHANGE_LOG><QA_REPORT>通过</QA_REPORT><OUTPUT_META>{"filename":"report_modified.docx","format":"docx"}</OUTPUT_META>',
      editorText: '', gateStatus: gate.gateStatus, clarificationText: gate.clarificationText,
      taskSpecJson: gate.taskSpecJson, sourceFiles: profile.sourceFiles, sourceContent: profile.sourceContent
    });
    assert(extracted.outputFileName === 'report_modified.docx', '修改分支结果提取失败');
  }

  let delivery;
  if (deliveryMain && extracted) {
    delivery = await deliveryMain({
      serviceConfigText: 'DOCUMENT_SERVICE_URL=\nDOCUMENT_SERVICE_TOKEN=',
      taskReady: true, deliveryPayloadJson: extracted.deliveryPayloadJson,
      finalContent: extracted.finalContent, outputFileName: extracted.outputFileName
    });
    assert(delivery.deliveryStatus === 'service_not_configured', '未配置服务时应安全降级');
  }

  if (finalMain && delivery && extracted && profile) {
    const final = finalMain({
      ...delivery, changeLog: extracted.changeLog, qaReport: extracted.qaReport,
      sourceMetadataMarkdown: profile.metadataMarkdown
    });
    assert(final.finalText.includes('尚未生成可下载文件'), '修改分支最终答复未说明降级');
  }

  const result = {
    file: workflowPath,
    nodeCount: workflow.nodes.length,
    edgeCount: workflow.edges.length,
    classifierRoutes: routeKeys,
    executedNodeCounts: Object.fromEntries(Object.entries(paths).map(([key, value]) => [key, value.length])),
    imageBypassesReadFiles: !paths.image.includes('read_files'),
    metadataSkipsAllFeatureAI: !paths.metadata.some((id) => nodeMap.get(id)?.flowNodeType === 'chatNode'),
    dataSkipsAllFeatureAI: !paths.data.some((id) => nodeMap.get(id)?.flowNodeType === 'chatNode'),
    checkSkipsModifyDelivery: !paths.check.includes('delivery_code'),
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
