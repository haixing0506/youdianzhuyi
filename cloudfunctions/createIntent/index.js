// cloudfunctions/createIntent/index.js
// 创建短期意图会话：先清旧意图，再写新（单一当前意图，TTL 24h）
const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();

const META = { level: 'local', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

exports.main = async (event, context) => {
  const wxContext = cloud.getWXContext();
  const openid = wxContext.OPENID;
  if (!openid) {
    return { code: -1, message: '未登录', data: null, meta: META };
  }

  const { tags = [], scene = 'home' } = event;

  const users = db.collection('users');
  const intents = db.collection('intent_sessions');
  const { data: u } = await users.where({ openid }).limit(1).get();
  const userId = u.length ? u[0]._id : '';

  // 删除该用户旧意图（保证单一当前意图）
  await intents.where({ openid }).remove();

  const expireAt = new Date(Date.now() + 24 * 3600 * 1000);
  const add = await intents.add({
    data: { openid, userId, tags, scene, expireAt, createdAt: db.serverDate() }
  });

  return { code: 0, data: { intentId: add._id, tags, expireAt }, message: 'ok', meta: META };
};
