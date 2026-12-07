// cloudfunctions/knowledgeSearch/index.js
// 知识库混合召回 RAG
const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();

// TODO：实现 知识库混合召回 RAG
exports.main = async (event, context) => {
  const { OPENID } = cloud.getWXContext();
  return { code: 0, data: null, message: 'ok',
    meta: { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false } };
};
