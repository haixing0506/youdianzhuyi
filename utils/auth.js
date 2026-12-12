// utils/auth.js
// 静默登录：拿到 openid / userId / hasProfile / 已有标签，写入 globalData
const { callFunction } = require('./request');

async function ensureLogin(force) {
  const app = getApp();
  if (!app) return { openid: null, hasProfile: false };
  // 已有缓存直接返回（避免每次 onShow 都打云函数）；force=true 时强制回源
  if (!force && app.globalData.openid) return app.globalData;
  try {
    const res = await callFunction('login', {});
    const d = res.data || {};
    app.globalData.openid = d.openid || null;
    app.globalData.userId = d.userId || null;
    app.globalData.hasProfile = !!d.hasProfile;
    app.globalData.userInfo = {
      nickname: d.nickname || '',
      avatarUrl: d.avatarUrl || ''
    };
    app.globalData.profileTags = d.tags || [];
    wx.setStorageSync('openid', d.openid || '');
    console.log('[auth] 登录成功', {
      openid: d.openid, hasProfile: !!d.hasProfile, tagCount: (d.tags || []).length
    });
    return app.globalData;
  } catch (e) {
    // -601034：云开发环境未开通，给出可执行的修复指引
    const code = e && (e.errCode !== undefined ? e.errCode : (e.code !== undefined ? e.code : ''));
    if (code === -601034 || (e && String(e.errMsg || '').indexOf('-601034') > -1)) {
      console.warn('[auth] 云开发环境未开通（-601034）。修复步骤：');
      console.warn('  1. 开发者工具工具栏点「云开发」→ 开通（使用当前 AppID）');
      console.warn('  2. 创建环境（按量付费有免费额度），复制环境 ID');
      console.warn('  3. 将环境 ID 填入 app.js 的 globalData.env');
      console.warn('  4. 右键 cloudfunctions/login → 上传并部署：云端安装依赖');
      console.warn('  5. 重新编译，Console 出现 [auth] 登录成功 即通');
    } else if (String((e && (e.errMsg || e.message)) || '').indexOf('-505005') > -1) {
      console.warn('[auth] 云函数未部署（-505005 FUNCTION_NOT_FOUND）。');
      console.warn('  右键 cloudfunctions/login → 上传并部署：云端安装依赖（不上传 node_modules），再重新编译');
    } else {
      console.error('[auth] 登录失败:', e);
    }
    return app.globalData;
  }
}

module.exports = { ensureLogin };
