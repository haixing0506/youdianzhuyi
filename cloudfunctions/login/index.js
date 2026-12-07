// cloudfunctions/login/index.js
// 静默登录：查/建 users，返回 openid / userId / hasProfile / 已有标签
// 自愈：集合不存在时自动建（避免首次部署报 -502005）
const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();

const META = { level: 'local', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

function isNotExist(e) {
  const m = String((e && (e.errMsg || e.message)) || '');
  return m.indexOf('-502005') > -1 || /not exist/i.test(m);
}

// 首次调用自动建集合，保证「用户集合不存在」不再是阻塞点
async function ensureCollections() {
  for (const name of ['users', 'user_profiles']) {
    try {
      await db.createCollection(name);
    } catch (e) {
      if (!isNotExist(e) && String(e.errMsg || e.message || '').indexOf('already exist') === -1) {
        // 已存在或并发创建都会走到这里，忽略即可
      }
    }
  }
}

exports.main = async (event, context) => {
  const wxContext = cloud.getWXContext();
  const openid = wxContext.OPENID;
  if (!openid) {
    return { code: -1, message: '获取 openid 失败', data: null, meta: META };
  }

  try {
    return await mainLogic(openid, wxContext);
  } catch (e) {
    if (isNotExist(e)) {
      // 自愈一次：建集合后重试
      await ensureCollections();
      try {
        return await mainLogic(openid, wxContext);
      } catch (e2) {
        return { code: 1, data: null, message: '数据库初始化失败：' + (e2.message || e2.errMsg), meta: META };
      }
    }
    return { code: 1, data: null, message: e.message || e.errMsg || '登录失败', meta: META };
  }
};

async function mainLogic(openid, wxContext) {
  const users = db.collection('users');
  const profiles = db.collection('user_profiles');

  // 查/建用户
  const { data: exist } = await users.where({ openid }).limit(1).get();
  let userId;
  if (exist.length) {
    userId = exist[0]._id;
    await users.doc(userId).update({ data: { lastLoginAt: db.serverDate() } });
  } else {
    const add = await users.add({
      data: {
        openid,
        unionid: wxContext.UNIONID || '',
        nickname: '',
        avatarUrl: '',
        role: 'user',
        status: 'active',
        createdAt: db.serverDate(),
        lastLoginAt: db.serverDate()
      }
    });
    userId = add._id;
  }

  // 查长期画像，返回已有标签（供偏好设置页预选）
  const { data: pf } = await profiles.where({ openid }).limit(1).get();
  const hasProfile = pf.length > 0;
  const tags = hasProfile ? Object.keys(pf[0].tagWeights || {}) : [];

  return {
    code: 0,
    data: {
      openid,
      userId,
      hasProfile,
      nickname: hasProfile ? (pf[0].nickname || '') : '',
      avatarUrl: hasProfile ? (pf[0].avatarUrl || '') : '',
      tags
    },
    message: 'ok',
    meta: META
  };
}
