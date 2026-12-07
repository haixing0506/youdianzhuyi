const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

// msgSecCheck v2：scene 2=评论
// 返回 { ok, risk, msg }：
//   ok=true        通过（或检测服务不可用但已放行）
//   risk=true      87014 明确违规 → 必须拒绝
//   risk=false     检测服务不可用（未开通 openapi 权限 / 网络等）
//
// 策略：违规一律拒绝；服务不可用时默认放行（实训/demo 可用），
//      上线前配置云函数环境变量 SEC_CHECK_STRICT=1 改为严格拒绝。
async function secCheck(openid, content) {
  try {
    const res = await cloud.openapi.security.msgSecCheck({
      openid, scene: 2, version: 2, content
    });
    if (res.errCode === 0) return { ok: true };
    if (res.errCode === 87014) return { ok: false, risk: true, msg: res.errMsg };
    return { ok: false, risk: false, msg: res.errMsg || ('errCode ' + res.errCode) };
  } catch (e) {
    if (e.errCode === 87014) return { ok: false, risk: true, msg: e.errMsg };
    return { ok: false, risk: false, msg: e.errMsg || e.message };
  }
}

exports.main = async (event) => {
  const { attractionId, content, rating = 5 } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !attractionId) return { code: 1, data: null, message: '参数缺失', meta: {} };
  const text = (content || '').trim();
  if (!text) return { code: 1, data: null, message: '评论不能为空', meta: {} };
  if (text.length > 500) return { code: 1, data: null, message: '评论最多 500 字', meta: {} };

  try {
    const sec = await secCheck(openid, text);
    if (!sec.ok) {
      if (sec.risk) {
        return { code: 1, data: null, message: '评论含违规内容，请修改后重试', meta: {} };
      }
      // 检测服务不可用（常见：未配置 openapi 权限 / 未认证主体）
      const strict = process.env.SEC_CHECK_STRICT === '1';
      console.warn('[submitComment] msgSecCheck 不可用，已' + (strict ? '拒绝' : '放行') + '：', sec.msg);
      if (strict) {
        return { code: 1, data: null, message: '安全检测暂不可用，请稍后再试', meta: {} };
      }
    }

    const uRes = await db.collection('users').where({ openid }).limit(1).get();
    const user = uRes.data[0] || {};
    const add = await db.collection('comments').add({
      data: {
        attractionId, openid, userId: user._id || null,
        nickname: user.nickname || '游客', content: text,
        rating, status: 'normal',
        secCheck: sec.ok ? 'pass' : 'skipped',
        createTime: db.serverDate()
      }
    });
    return { code: 0, data: { commentId: add._id }, message: '评论成功', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
