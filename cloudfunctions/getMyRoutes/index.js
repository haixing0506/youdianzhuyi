const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async (event) => {
  const { page = 1, size = 20 } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid) return { code: 1, data: [], message: '未登录', meta: {} };
  try {
    const res = await db.collection('routes')
      .where({ openid })
      .orderBy('createdAt', 'desc')
      .skip((page - 1) * size).limit(size).get();
    return { code: 0, data: res.data, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: [], message: e.message, meta: {} };
  }
};
