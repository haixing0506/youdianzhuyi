// cloudfunctions/expireIntent/index.js
// 短期意图维护：action=clean 清理全局过期意图（可由定时触发器调用）；action=get 取当前有效意图
const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

const META = { level: 'local', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

exports.main = async (event, context) => {
  const wxContext = cloud.getWXContext();
  const openid = wxContext.OPENID;
  const { action = 'get' } = event;
  const intents = db.collection('intent_sessions');

  if (action === 'clean') {
    // 清理全局过期意图（注意：批量删除建议在云函数内执行，前端无权限）
    const res = await intents.where({ expireAt: _.lt(new Date()) }).remove();
    return { code: 0, data: { removed: res.stats ? res.stats.removed : 0 }, message: 'ok', meta: META };
  }

  // get：取当前用户有效意图
  const { data } = await intents.where({ openid, expireAt: _.gt(new Date()) }).limit(1).get();
  return { code: 0, data: { intent: data.length ? data[0] : null }, message: 'ok', meta: META };
};
