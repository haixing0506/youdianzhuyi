const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async (event) => {
  const { categoryId, city, page = 1, size = 10, tabooTags = [] } = event;
  const where = { status: 'online' };
  if (categoryId) where.categoryId = categoryId;
  if (city) where.city = city;
  try {
    const res = await db.collection('attractions')
      .where(where)
      .orderBy('rating', 'desc')
      .skip((page - 1) * size)
      .limit(size)
      .get();
    const total = await db.collection('attractions').where(where).count();
    // 忌口过滤（美食/景点通用兜底）
    let list = res.data;
    if (Array.isArray(tabooTags) && tabooTags.length) {
      list = list.filter(a => !a.tags || !a.tags.some(t => tabooTags.includes(t)));
    }
    return {
      code: 0,
      data: { list, hasMore: page * size < total.total, total: total.total },
      message: 'ok', meta: {}
    };
  } catch (e) {
    return { code: 1, data: { list: [], hasMore: false, total: 0 }, message: e.message, meta: {} };
  }
};
