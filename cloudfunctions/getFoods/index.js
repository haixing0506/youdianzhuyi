const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

// 服务端兜底：客户端没传忌口时，自己从画像+标签库推导
async function deriveTaboo(openid) {
  try {
    const pr = await db.collection('user_profiles').where({ openid }).limit(1).get();
    if (!pr.data.length) return [];
    const picked = Object.keys(pr.data[0].tagWeights || {});
    if (!picked.length) return [];
    const tr = await db.collection('tag_library').where({ taboo: true }).limit(100).get();
    return tr.data.map((t) => t.code).filter((c) => picked.indexOf(c) > -1);
  } catch (e) { return []; }
}

exports.main = async (event) => {
  const { id, categoryId, city, page = 1, size = 10, tabooTags = [] } = event;
  const openid = cloud.getWXContext().OPENID;
  let tb = Array.isArray(tabooTags) ? tabooTags.slice() : [];
  if (!tb.length && openid) tb = await deriveTaboo(openid);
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
    if (tb.length) {
      list = list.filter(f => !f.tags || !f.tags.some(t => tb.includes(t)));
    }
    const total = await db.collection('foods').where(where).count();
    return { code: 0, data: { list, hasMore: page * size < total.total, total: total.total }, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: { list: [], hasMore: false, total: 0 }, message: e.message, meta: {} };
  }
};
