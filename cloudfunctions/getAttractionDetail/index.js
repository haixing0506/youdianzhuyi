const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async (event) => {
  const { id } = event;
  if (!id) return { code: 1, data: null, message: '缺少 id', meta: {} };
  try {
    const aRes = await db.collection('attractions').doc(id).get();
    const attraction = aRes.data;
    const tagRes = await db.collection('poi_tags')
      .where({ poiType: 'attraction', poiId: id, confirmed: true })
      .get();
    const codes = tagRes.data.map(t => t.tagCode);
    let tags = [];
    if (codes.length) {
      const lib = await db.collection('tag_library').where({ code: _.in(codes) }).get();
      tags = lib.data;
    }
    // 当前用户的收藏 / 点赞状态
    const openid = cloud.getWXContext().OPENID;
    let isCollected = false;
    let isLiked = false;
    if (openid) {
      const col = await db.collection('collections')
        .where({ openid, targetType: 'attraction', targetId: id }).count();
      const lik = await db.collection('likes')
        .where({ openid, targetType: 'attraction', targetId: id }).count();
      isCollected = col.total > 0;
      isLiked = lik.total > 0;
    }

    const cRes = await db.collection('comments')
      .where({ attractionId: id, status: 'normal' })
      .count();
    // 最新 10 条评论（昵称在提交时冗余存储，避免二次联表）
    const comRes = await db.collection('comments')
      .where({ attractionId: id, status: 'normal' })
      .orderBy('createTime', 'desc').limit(10).get();
    return {
      code: 0,
      data: { attraction, tags, commentCount: cRes.total, comments: comRes.data, isCollected, isLiked },
      message: 'ok', meta: {}
    };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
