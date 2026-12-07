const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

// 画像权重回写：收藏+0.6 / 点赞+0.3 / 浏览+0.1，30 天半衰，上限 1.5
async function bumpWeights(openid, poiType, poiId, inc) {
  try {
    const tagRes = await db.collection('poi_tags')
      .where({ poiType, poiId, confirmed: true }).get();
    const codes = tagRes.data.map(t => t.tagCode);
    if (!codes.length) return;
    const profRes = await db.collection('user_profiles').where({ openid }).limit(1).get();
    if (!profRes.data.length) return; // 无画像（未填偏好）则跳过
    const prof = profRes.data[0];
    const weights = prof.weights || {};
    const now = Date.now();
    const HALF = 30 * 24 * 3600 * 1000;
    for (const c of codes) {
      const rec = weights[c] || { v: 0, t: now };
      const decay = Math.pow(0.5, (now - rec.t) / HALF);
      weights[c] = { v: Math.min(1.5, rec.v * decay + inc), t: now };
    }
    await db.collection('user_profiles').doc(prof._id).update({
      data: { weights, updatedAt: db.serverDate() }
    });
  } catch (e) { console.error('bumpWeights失败:', e.message); }
}

exports.main = async (event) => {
  const { targetType, targetId } = event;
  if (!targetType || !targetId) return { code: 1, data: null, message: '参数缺失', meta: {} };
  try {
    const openid = cloud.getWXContext().OPENID;
    await db.collection('browseHistory').add({
      data: { openid, targetType, targetId, createTime: db.serverDate() }
    });
    if (openid) await bumpWeights(openid, targetType, targetId, 0.1);
    return { code: 0, data: null, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
