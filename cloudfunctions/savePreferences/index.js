// cloudfunctions/savePreferences/index.js
// 保存长期画像：tags -> tagWeights 基础初始权重 1.0（行为回写在 S5 叠加）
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

  const { nickname = '', avatarUrl = '', city = '', partner = '', tags = [] } = event;

  // 构造标签权重字典（基础画像：每个选中标签 1.0）
  const tagWeights = {};
  (tags || []).forEach((t) => { tagWeights[t] = 1.0; });

  const profiles = db.collection('user_profiles');
  const users = db.collection('users');
  const { data: exist } = await profiles.where({ openid }).limit(1).get();

  if (exist.length) {
    await profiles.doc(exist[0]._id).update({
      data: { nickname, avatarUrl, city, partner, tagWeights, updatedAt: db.serverDate() }
    });
  } else {
    const { data: u } = await users.where({ openid }).limit(1).get();
    const userId = u.length ? u[0]._id : '';
    await profiles.add({
      data: { openid, userId, nickname, avatarUrl, city, partner, tagWeights, updatedAt: db.serverDate() }
    });
  }

  return { code: 0, data: { saved: true, tagCount: tags.length }, message: 'ok', meta: META };
};
