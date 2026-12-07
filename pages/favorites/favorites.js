const { callFunction } = require('../../utils/request');

Page({
  data: { tab: 'attraction', attractions: [], foods: [], loading: true },

  onShow() { this.load(); },

  async load() {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getFavorites', {});
      const d = r.data || { attractions: [], foods: [] };
      this.setData({ attractions: d.attractions, foods: d.foods, loading: false });
    } catch (e) { this.setData({ loading: false }); }
  },

  onTabTap(e) { this.setData({ tab: e.currentTarget.dataset.tab }); },

  onAttrTap(e) {
    wx.navigateTo({ url: '/pages/spotDetail/spotDetail?id=' + e.currentTarget.dataset.id });
  },
  onFoodTap(e) {
    wx.navigateTo({ url: '/pages/foodDetail/foodDetail?id=' + e.currentTarget.dataset.id });
  }
});
