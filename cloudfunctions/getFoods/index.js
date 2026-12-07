const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async (event) => {
  const { id, categoryId, city, page = 1, size = 10, tabooTags = [] } = event;
  if (id) {
    try {
      const fRes = await db.collection('foods').doc(id).get();
      const food = fRes.data;
      const tagRes = await db.collection('poi_tags')
        .where({ poiType: 'food', poiId: id, confirmed: true }).get();
      const codes = tagRes.data.map(t => t.tagCode);
      let tags = [];
      if (codes.length) {
        const lib = await db.collection('tag_library').where({ code: _.in(codes) }).get();
        tags = lib.data;
      }
      return { code: 0, data: { food, tags }, message: 'ok', meta: {} };
    } catch (e) { return { code: 1, data: null, message: e.message, meta: {} }; }
  }
  const where = { status: 'online' };
  if (categoryId) where.categoryId = categoryId;
  if (city) where.city = city;
  try {
    const res = await db.collection('foods')
      .where(where).orderBy('rating', 'desc')
      .skip((page - 1) * size).limit(size).get();
    let list = res.data;
    if (Array.isArray(tabooTags) && tabooTags.length) {
      list = list.filter(f => !f.tags || !f.tags.some(t => tabooTags.includes(t)));
    }
    const total = await db.collection('foods').where(where).count();
    return { code: 0, data: { list, hasMore: page * size < total.total, total: total.total }, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: { list: [], hasMore: false, total: 0 }, message: e.message, meta: {} };
  }
};
