const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async () => {
  try {
    const res = await db.collection('categories')
      .where({ status: 'online' })
      .orderBy('sort', 'asc')
      .limit(20)
      .get();
    return { code: 0, data: res.data, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: [], message: e.message, meta: {} };
  }
};
