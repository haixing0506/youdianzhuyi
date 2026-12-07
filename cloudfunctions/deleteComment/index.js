const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

exports.main = async (event) => {
  const { commentId } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !commentId) return { code: 1, data: null, message: '参数缺失', meta: {} };
  try {
    const res = await db.collection('comments').doc(commentId).get();
    if (!res.data || res.data.openid !== openid)
      return { code: 1, data: null, message: '只能删除自己的评论', meta: {} };
    await db.collection('comments').doc(commentId).update({
      data: { status: 'deleted' }
    });
    return { code: 0, data: null, message: '已删除', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
