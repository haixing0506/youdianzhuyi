// cloudfunctions/aiSpotBrief/index.js
// 景点 AI 一句话简介
const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();

// TODO：实现 景点 AI 一句话简介
exports.main = async (event, context) => {
  const { OPENID } = cloud.getWXContext();
  return { code: 0, data: null, message: 'ok',
    meta: { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false } };
};
