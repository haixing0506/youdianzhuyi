// pages/mine/mine.js
// S3 个人中心：展示登录态/画像状态 + 入口九宫格
const { ensureLogin } = require('../../utils/auth');

Page({
  data: {
    userInfo: { nickname: '', avatarUrl: '' },
    avatarText: '游',
    hasProfile: false,
    menus: [
      { icon: '🗺️', text: '我的路线', url: '/pages/myRoutes/myRoutes' },
      { icon: '⭐', text: '我的收藏', url: '/pages/favorites/favorites' },
      { icon: '🎯', text: '偏好设置', needProfile: true },
      { icon: '💬', text: '意见反馈', feedback: true }
    ]
  },

  onShow() {
    this.refresh();
  },

  async refresh() {
    const g = await ensureLogin();
    const nickname = (g.userInfo && g.userInfo.nickname) || '';
    this.setData({
      userInfo: g.userInfo || { nickname: '', avatarUrl: '' },
      avatarText: (nickname || '游').charAt(0),
      hasProfile: g.hasProfile
    });
  },

  onMenuTap(e) {
    const { url, feedback, needProfile } = e.currentTarget.dataset;
    if (feedback) {
      wx.showModal({ title: '意见反馈', content: '反馈能力在后台管理阶段接入，敬请期待～', showCancel: false });
      return;
    }
    if (needProfile) {
      // 未填走向导，已填走设置
      const target = this.data.hasProfile
        ? '/subpkgAi/preferenceSetting/preferenceSetting'
        : '/subpkgAi/preferenceGuide/preferenceGuide';
      wx.navigateTo({ url: target });
      return;
    }
    if (url) wx.navigateTo({ url });
  }
});
