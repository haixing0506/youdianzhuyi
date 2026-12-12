const { callFunction } = require('../../utils/request');

Page({
  data: { list: [], loading: true },

  onShow() { this.load(); },

  onRouteTap(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const route = this.data.list[idx];
    if (!route) return;
    const items = (route.items || []).map((it, i) => ({
      type: 'spot',
      _id: it.refId || ('r' + i),
      name: it.name,
      location: it.location,
      arriveAt: it.arriveAt || '',
      stayMinutes: it.stayMinutes || 60,
      reason: it.reason || '',
      order: it.order || (i + 1),
      travelKm: 0
    }));
    const plan = {
      items,
      level: 'offline',
      levelText: '已保存路线',
      startTime: items.length ? items[0].arriveAt : '',
      totalKm: '—',
      endAt: items.length ? items[items.length - 1].arriveAt : ''
    };
    wx.setStorageSync('last_plan', plan);
    wx.navigateTo({ url: '/subpkgAi/aiPlanDetail/aiPlanDetail' });
  },

  async load() {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getMyRoutes', {});
      this.setData({ list: r.data || [], loading: false });
    } catch (e) { this.setData({ loading: false }); }
  }
});
