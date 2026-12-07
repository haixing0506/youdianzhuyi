const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async () => {
  const FALLBACK = ['广州塔', '美食', '亲子', '古镇', '夜景', '爬山', '博物馆', '海岛'];
  try {
    const agg = await db.collection('searchHistory')
      .aggregate()
      .group({ _id: '$keyword', count: _.aggregate.sum(1) })
      .sort({ count: -1 })
      .limit(8)
      .end();
    let list = agg.list.map(x => x._id);
    if (!list.length) list = FALLBACK;
    return { code: 0, data: list, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: FALLBACK, message: e.message, meta: {} };
  }
};
