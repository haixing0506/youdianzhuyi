// app.js
// 全局初始化：云开发环境、静默登录、主题
const { ensureLogin } = require('./utils/auth');

App({
  globalData: {
    // 多环境切换：测试/正式各一个云环境 ID，在微信开发者工具「云开发」控制台获取
    env: 'cloud1-d2gd3ru2q8c54ac31',
    openid: null,
    userId: null,
    userInfo: null,
    hasProfile: false,
    profileTags: []   // 长期画像已选标签，供偏好设置页预选
  },

  onLaunch() {
    if (!wx.cloud) {
      console.error('当前基础库不支持云开发，请使用 2.2.3 及以上的基础库');
      return;
    }
    wx.cloud.init({
      // env 留空则使用项目默认环境；多环境时填入上方 globalData.env 对应值
      env: this.globalData.env || undefined,
      traceUser: true
    });
    // 静默登录（后台进行，不阻塞首屏；云函数部署后自动生效）
    ensureLogin().catch(console.error);
  }
});
