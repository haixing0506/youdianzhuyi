const { callFunction } = require('../../utils/request');

Page({
  data: { list: [], loading: true },

  onShow() { this.load(); },

  async load() {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getMyRoutes', {});
      this.setData({ list: r.data || [], loading: false });
    } catch (e) { this.setData({ loading: false }); }
  }
});
