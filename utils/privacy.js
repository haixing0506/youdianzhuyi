// utils/privacy.js
// 隐私授权：调用隐私接口（如位置）前先确保用户已同意
// 说明：app.json 已开启 __usePrivacyCheck__，平台会在未同意时展示标准隐私弹窗
function ensurePrivacy() {
  return new Promise((resolve) => {
    if (!wx.requirePrivacyAuthorize) { resolve(true); return; } // 低版本基础库直接放行
    wx.requirePrivacyAuthorize({
      success: () => resolve(true),
      fail: () => resolve(false)
    });
  });
}

module.exports = { ensurePrivacy };
