const fs = require('fs');
const path = require('path');

const workflowPath = process.argv[2] || path.join(__dirname, 'document_review_revision_workflow_v2.json');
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

async function run() {
  const expectedNodes = [
    'file_profile_code', 'data_metrics_code', 'context_analysis_prompt', 'context_analysis_ai',
    'task_gate_code', 'result_extract_code', 'delivery_code', 'final_answer_v2_code'
  ];
  for (const nodeId of expectedNodes) assert(nodeMap.has(nodeId), `缺少节点: ${nodeId}`);

  const chatNodes = workflow.nodes.filter((node) => node.flowNodeType === 'chatNode');
  assert(chatNodes.length === 4, `AI 节点应为 4 个，实际为 ${chatNodes.length}`);
  for (const node of chatNodes) {
    assert(node.inputs.find((item) => item.key === 'model')?.value === '', `${node.nodeId}: 不应预填模型 ID`);
    assert(node.inputs.find((item) => item.key === 'history')?.value === 6, `${node.nodeId}: 应启用 6 轮上下文`);
  }
  assert(input('context_analysis_ai', 'aiChatVision')?.value === true, '上下文分析节点必须开启视觉');
  assert(
    JSON.stringify(input('context_analysis_ai', 'fileUrlList')?.value) === JSON.stringify([['start', 'userFiles']]),
    '上下文分析节点必须引用上传文件链接'
  );
  assert(workflow.chatConfig?.fileSelectConfig?.canSelectImg === true, '必须允许上传图片');
  assert(workflow.chatConfig?.fileSelectConfig?.canSelectCustomFileExtension === true, '必须允许自定义文件扩展名');
  assert(workflow.chatConfig?.fileSelectConfig?.customFileExtensionList?.includes('.json'), '自定义扩展名缺少 .json');

  const configText = input('service_config', 'system_textareaInput')?.value || '';
  assert(/DOCUMENT_SERVICE_URL=\s*(?:\n|$)/.test(configText), '服务 URL 默认值必须为空');
  assert(/DOCUMENT_SERVICE_TOKEN=\s*$/.test(configText), '服务 Token 默认值必须为空');

  const profileMain = getMain('file_profile_code');
  const dataMain = getMain('data_metrics_code');
  const gateMain = getMain('task_gate_code');
  const extractMain = getMain('result_extract_code');
  const deliveryMain = getMain('delivery_code');
  const finalMain = getMain('final_answer_v2_code');

  let profile;
  if (profileMain) {
    profile = profileMain({
      rawFiles: [{ filename: 'notice.docx', url: 'https://files.example/notice.docx', text: '项目名称为星海系统。其他内容保持不变。' }],
      uploadedFileUrls: ['https://files.example/notice.docx'],
      combinedText: '## notice.docx\n项目名称为星海系统。其他内容保持不变。',
      userInstruction: '把“星海系统”改成“星港系统”，其他内容不变，输出 DOCX。'
    });
    assert(profile.contentAvailability === 'available', '文字版文件应判定为 available');
    assert(profile.sourceFiles[0].extension === 'docx', '未识别 DOCX 扩展名');
    assert(/^fnv1a32:[0-9a-f]{8}$/.test(profile.sourceFiles[0].parsedTextHash), '缺少解析文本指纹');
    assert(profile.sourceFiles[0].sourceSizeBytes === null, '不得编造源二进制大小');
    assert(profile.metadataMarkdown.includes('原始二进制 SHA-256'), '元数据报告缺少哈希口径');

    const imageProfile = profileMain({
      rawFiles: [],
      uploadedFileUrls: ['https://files.example/chart.png'],
      combinedText: '',
      userInstruction: '分析图片中的图表，不修改图片。'
    });
    assert(imageProfile.sourceFiles.length === 1, '图片链接应进入源文件清单');
    assert(imageProfile.sourceFiles[0].parseStatus === 'visual_input_requires_vision', '图片应标为视觉输入');

    if (gateMain) {
      const imageGate = gateMain({
        taskSpecText: JSON.stringify({
          ready: true, primaryFile: 'chart.png', operationMode: 'check_only', changes: [],
          rewriteInstruction: '', outputFormat: 'docx', preserveLayout: 'not_required', clarificationQuestions: []
        }),
        fileProfileJson: imageProfile.fileProfileJson,
        sourceContent: '',
        contentAvailability: imageProfile.contentAvailability
      });
      assert(imageGate.taskReady === true, '图片 check_only 分析不应因无解析正文被拦截');
    }
  }

  let dataMetrics;
  if (dataMain) {
    dataMetrics = dataMain({
      sourceContent: 'name,amount,status\nA,10,ok\nB,,ok\nC,30,bad',
      sourceFiles: [{ extension: 'csv' }]
    });
    const metrics = JSON.parse(dataMetrics.dataMetricsJson);
    const amount = metrics.numericSummary.find((item) => item.column === 'amount');
    assert(dataMetrics.datasetDetected === true, 'CSV 应识别为数据集');
    assert(metrics.estimatedRows === 3 && metrics.estimatedColumns === 3, 'CSV 行列指标错误');
    assert(metrics.missingCells === 1, 'CSV 缺失值指标错误');
    assert(amount?.mean === 20 && amount?.sum === 40, 'CSV 数值统计错误');
  }

  const readySpec = {
    ready: true,
    primaryFile: 'notice.docx',
    operationMode: 'targeted_replace',
    changes: [{ target: '星海系统', replacement: '星港系统', scope: '全文' }],
    rewriteInstruction: '', mustPreserve: ['其他内容'], outputFormat: 'docx',
    preserveLayout: 'preferred', allowRebuild: true, fallbackFormat: 'docx',
    filenameHint: 'notice_modified.docx', clarificationQuestions: [], notes: []
  };
  let gate;
  if (gateMain && profile) {
    gate = gateMain({
      taskSpecText: JSON.stringify(readySpec), fileProfileJson: profile.fileProfileJson,
      sourceContent: profile.sourceContent, contentAvailability: profile.contentAvailability
    });
    assert(gate.taskReady === true, '明确替换任务应通过门控');

    const unclear = gateMain({
      taskSpecText: JSON.stringify({ ready: true, primaryFile: 'notice.docx', operationMode: 'targeted_replace', changes: [] }),
      fileProfileJson: profile.fileProfileJson, sourceContent: profile.sourceContent,
      contentAvailability: profile.contentAvailability
    });
    assert(unclear.taskReady === false, '缺少“改成什么”的任务必须被拦截');

    const scanProfile = profileMain({
      rawFiles: [{ filename: 'scan.pdf', url: 'https://files.example/scan.pdf', text: '' }],
      uploadedFileUrls: ['https://files.example/scan.pdf'], combinedText: '', userInstruction: '修改第二页标题'
    });
    const scanGate = gateMain({
      taskSpecText: JSON.stringify({
        ready: true, primaryFile: 'scan.pdf', operationMode: 'section_rewrite',
        rewriteInstruction: '修改第二页标题', outputFormat: 'pdf', clarificationQuestions: []
      }),
      fileProfileJson: scanProfile.fileProfileJson, sourceContent: '', contentAvailability: scanProfile.contentAvailability
    });
    assert(scanGate.taskReady === false, '无正文的扫描 PDF 必须被拦截');
  }

  let extracted;
  if (extractMain && gate && profile) {
    extracted = extractMain({
      verifierText: '<FINAL_DOCUMENT>项目名称为星港系统。其他内容保持不变。</FINAL_DOCUMENT><CHANGE_LOG>星海系统 -> 星港系统</CHANGE_LOG><QA_REPORT>结论：通过</QA_REPORT><OUTPUT_META>{"filename":"notice_modified.docx","format":"docx"}</OUTPUT_META>',
      editorText: '<EDITED_DOCUMENT>项目名称为星港系统。其他内容保持不变。</EDITED_DOCUMENT>',
      gateStatus: gate.gateStatus, clarificationText: gate.clarificationText,
      taskSpecJson: gate.taskSpecJson, sourceFiles: profile.sourceFiles, sourceContent: profile.sourceContent
    });
    assert(extracted.taskReady === true, '终审结果提取失败');
    assert(extracted.outputFileName === 'notice_modified.docx', '输出文件名错误');
    assert(extracted.finalContent.includes('星港系统'), '最终正文提取失败');

    const jsonSpec = { ...readySpec, primaryFile: 'config.json', outputFormat: 'same', filenameHint: '' };
    const jsonExtracted = extractMain({
      verifierText: '<FINAL_DOCUMENT>{"enabled":true}</FINAL_DOCUMENT><OUTPUT_META>{"format":"same"}</OUTPUT_META>',
      editorText: '', gateStatus: 'READY', clarificationText: '', taskSpecJson: JSON.stringify(jsonSpec),
      sourceFiles: [{ filename: 'config.json', extension: 'json', text: '{"enabled":false}' }],
      sourceContent: '{"enabled":false}'
    });
    assert(jsonExtracted.outputFormat === 'json' && jsonExtracted.outputFileName.endsWith('.json'), '通用 JSON 文件应支持同格式重建');
  }

  let unconfiguredDelivery;
  let configuredDelivery;
  if (deliveryMain && extracted) {
    unconfiguredDelivery = await deliveryMain({
      serviceConfigText: 'DOCUMENT_SERVICE_URL=\nDOCUMENT_SERVICE_TOKEN=', taskReady: true,
      deliveryPayloadJson: extracted.deliveryPayloadJson, finalContent: extracted.finalContent,
      outputFileName: extracted.outputFileName
    });
    assert(unconfiguredDelivery.deliveryStatus === 'service_not_configured', '未配置服务时必须安全降级');
    assert(unconfiguredDelivery.downloadUrl === '', '未配置服务时不得返回下载链接');
    assert(unconfiguredDelivery.fallbackNewFileContent.includes('星港系统'), '降级结果必须保留最终正文');

    global.SystemHelper = {
      httpRequest: async () => ({
        status: 200,
        data: JSON.stringify({
          status: 'rebuilt_new_file', filename: 'notice_modified.docx',
          downloadUrl: 'https://documents.example/files/abc_notice_modified.docx',
          note: '已生成新文件。',
          metadata: { name: 'notice_modified.docx', sizeBytes: 1234, sha256: 'a'.repeat(64), hashScope: 'generated_file_binary' },
          sourceMetadata: [{ name: 'notice.docx', parsedTextBytes: 40, hashScope: 'parsed_text_utf8' }]
        })
      })
    };
    configuredDelivery = await deliveryMain({
      serviceConfigText: 'DOCUMENT_SERVICE_URL=https://documents.example/v1/documents/render\nDOCUMENT_SERVICE_TOKEN=test',
      taskReady: true, deliveryPayloadJson: extracted.deliveryPayloadJson,
      finalContent: extracted.finalContent, outputFileName: extracted.outputFileName
    });
    assert(configuredDelivery.downloadUrl.startsWith('https://documents.example/'), '已配置服务时未透传下载链接');
    assert(JSON.parse(configuredDelivery.generatedMetadataJson).sizeBytes === 1234, '未透传生成文件元数据');
    assert(JSON.parse(configuredDelivery.serviceSourceMetadataJson).length === 1, '未透传源内容元数据');
  }

  let finalAnswer;
  if (finalMain && configuredDelivery && extracted && gate && profile && dataMetrics) {
    finalAnswer = finalMain({
      ...configuredDelivery, changeLog: extracted.changeLog, qaReport: extracted.qaReport,
      clarificationText: extracted.clarificationText, deliveryPolicyText: gate.deliveryPolicyText,
      sourceMetadataMarkdown: profile.metadataMarkdown, dataMetricsText: dataMetrics.dataMetricsText,
      analysisContext: '已结合当前任务分析文档结构；未发现图片输入。'
    });
    assert(finalAnswer.finalText.includes('[下载 notice_modified.docx]'), '最终答复缺少下载链接');
    assert(finalAnswer.finalText.includes('生成文件元数据'), '最终答复缺少生成文件元数据');
    assert(finalAnswer.finalText.includes('数据与 Excel 文本指标'), '最终答复缺少数据指标');
    assert(finalAnswer.finalText.includes('上下文、文档与图片分析'), '最终答复缺少上下文分析');
  }

  const result = {
    file: workflowPath,
    nodeCount: workflow.nodes.length,
    edgeCount: workflow.edges.length,
    chatNodeCount: chatNodes.length,
    modelIdsBlank: chatNodes.every((node) => input(node.nodeId, 'model')?.value === ''),
    historyTurns: [...new Set(chatNodes.map((node) => input(node.nodeId, 'history')?.value))],
    visionEnabled: input('context_analysis_ai', 'aiChatVision')?.value,
    readyGateStatus: gate?.gateStatus || null,
    datasetDetected: dataMetrics?.datasetDetected || false,
    unconfiguredDeliveryStatus: unconfiguredDelivery?.deliveryStatus || null,
    configuredDownloadUrl: configuredDelivery?.downloadUrl || null,
    errors,
    pass: errors.length === 0
  };
  console.log(JSON.stringify(result, null, 2));
  process.exit(errors.length === 0 ? 0 : 1);
}

run().catch((error) => {
  console.error(error);
  process.exit(1);
});
