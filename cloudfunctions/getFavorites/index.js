const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async (event) => {
  const openid = cloud.getWXContext().OPENID;
  if (!openid) return { code: 1, data: { attractions: [], foods: [] }, message: '未登录', meta: {} };
  try {
    const colRes = await db.collection('collections')
      .where({ openid })
      .orderBy('createTime', 'desc').limit(100).get();
    const attrIds = colRes.data.filter(c => c.targetType === 'attraction').map(c => c.targetId);
    const foodIds = colRes.data.filter(c => c.targetType === 'food').map(c => c.targetId);
    let attractions = [], foods = [];
    if (attrIds.length) {
      const r = await db.collection('attractions').where({ _id: _.in(attrIds) }).get();
      attractions = r.data;
    }
    if (foodIds.length) {
      const r = await db.collection('foods').where({ _id: _.in(foodIds) }).get();
      foods = r.data;
    }
    return { code: 0, data: { attractions, foods }, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: { attractions: [], foods: [] }, message: e.message, meta: {} };
  }
};
