const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async (event) => {
  const { title, date, items = [] } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !title || !Array.isArray(items) || !items.length)
    return { code: 1, data: null, message: '参数缺失（title / items 必填）', meta: {} };
  try {
    const add = await db.collection('routes').add({
      data: { openid, title, date: date || '', items, status: 'draft', createdAt: db.serverDate() }
    });
    return { code: 0, data: { routeId: add._id }, message: '路线已保存', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
