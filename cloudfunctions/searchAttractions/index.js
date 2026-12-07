const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async (event) => {
  const { keyword = '', page = 1, size = 10 } = event;
  try {
    if (keyword) {
      const openid = cloud.getWXContext().OPENID;
      if (openid) {
        await db.collection('searchHistory').add({
          data: { openid, keyword, createTime: db.serverDate() }
        }).catch(() => {});
      }
      const res = await db.collection('attractions')
        .where({ status: 'online', name: db.RegExp({ regex: keyword, options: 'i' }) })
        .orderBy('rating', 'desc')
        .skip((page - 1) * size).limit(size).get();
      return { code: 0, data: { list: res.data, hasMore: res.data.length >= size }, message: 'ok', meta: {} };
    }
    return { code: 0, data: { list: [], hasMore: false }, message: '请输入关键词', meta: {} };
  } catch (e) {
    return { code: 1, data: { list: [], hasMore: false }, message: e.message, meta: {} };
  }
};
