// utils/request.js
// 统一云函数调用封装。约定后端返回：{ code, data, message, meta }
// meta.level 驱动前端「AI生成 / 离线推荐」角标

const DEFAULT_TIMEOUT = 10000;

/**
 * 调用云函数
 * @param {string} name 云函数名
 * @param {object} data 入参
 * @param {object} opts { timeout, showError }
 * @returns {Promise<{code,data,message,meta}>} resolve 为完整 result；业务 code!==0 时 reject
 */
function callFunction(name, data = {}, opts = {}) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      reject(new Error('请求超时，请稍后重试'));
    }, opts.timeout || DEFAULT_TIMEOUT);

    wx.cloud.callFunction({
      name,
      data,
      success: (res) => {
        clearTimeout(timer);
        const result = res.result || {};
        if (result.code === 0 || result.code === undefined) {
          resolve(result);
        } else {
          if (opts.showError !== false) {
            wx.showToast({ title: result.message || '服务异常', icon: 'none' });
          }
          reject(new Error(result.message || 'service error'));
        }
      },
      fail: (err) => {
        clearTimeout(timer);
        const msg = String((err && (err.errMsg || err.message)) || '');
        // -505005：云函数未上传 → 直接点名，省去翻文档
        if (msg.indexOf('-505005') > -1 || /FUNCTION_NOT_FOUND/i.test(msg)) {
          console.warn('[request] 云函数「' + name + '」未部署（-505005）。右键 cloudfunctions/' + name + ' →「上传并部署：云端安装依赖」');
          if (opts.showError !== false) {
            wx.showToast({ title: '功能未部署：' + name, icon: 'none' });
          }
        } else if (opts.showError !== false) {
          wx.showToast({ title: '网络异常，请检查网络', icon: 'none' });
        }
        reject(err);
      }
    });
  });
}

module.exports = { callFunction };
