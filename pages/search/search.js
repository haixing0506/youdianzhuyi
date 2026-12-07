const { callFunction } = require('../../utils/request');

Page({
  data: { keyword: '', results: [], hot: [], loading: false, searched: false },

  onLoad() { this.loadHot(); },

  async loadHot() {
    try { const r = await callFunction('getHotKeywords', {}); this.setData({ hot: r.data || [] }); } catch (e) {}
  },

  onInput(e) { this.setData({ keyword: e.detail.value }); },

  async onSearch() {
    const kw = this.data.keyword.trim();
    if (!kw) { wx.showToast({ title: '请输入关键词', icon: 'none' }); return; }
    this.setData({ loading: true, searched: true });
    try {
      const r = await callFunction('searchAttractions', { keyword: kw });
      this.setData({ results: r.data.list || [], loading: false });
    } catch (e) { this.setData({ loading: false }); }
  },

  onHotTap(e) {
    const kw = e.currentTarget.dataset.kw;
    this.setData({ keyword: kw });
    this.onSearch();
  },

  onItemTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/spotDetail/spotDetail?id=' + id });
  }
});
