const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

// 与 submitComment 同策略：87014 拒绝；服务不可用默认放行（SEC_CHECK_STRICT=1 严格）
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
  const { content, contact = '' } = event;
  const openid = cloud.getWXContext().OPENID;
  const text = (content || '').trim();
  if (!text) return { code: 1, data: null, message: '反馈不能为空', meta: {} };
  if (text.length > 300) return { code: 1, data: null, message: '反馈最多 300 字', meta: {} };

  try {
    const sec = await secCheck(openid, text);
    if (!sec.ok) {
      if (sec.risk) {
        return { code: 1, data: null, message: '反馈含违规内容，请修改后重试', meta: {} };
      }
      const strict = process.env.SEC_CHECK_STRICT === '1';
      console.warn('[submitFeedback] msgSecCheck 不可用，已' + (strict ? '拒绝' : '放行') + '：', sec.msg);
      if (strict) {
        return { code: 1, data: null, message: '安全检测暂不可用，请稍后再试', meta: {} };
      }
    }

    await db.collection('feedbacks').add({
      data: {
        openid, content: text, contact, status: 'open',
        secCheck: sec.ok ? 'pass' : 'skipped', createTime: db.serverDate()
      }
    });
    return { code: 0, data: null, message: '反馈已提交，感谢你的建议', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
