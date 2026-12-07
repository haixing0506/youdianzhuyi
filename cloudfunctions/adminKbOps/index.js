// cloudfunctions/adminKbOps/index.js
// 后台知识库运维
const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();

// TODO：实现 后台知识库运维
exports.main = async (event, context) => {
  const { OPENID } = cloud.getWXContext();
  return { code: 0, data: null, message: 'ok',
    meta: { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false } };
};
