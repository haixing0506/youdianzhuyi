const { callFunction } = require('../../utils/request');

Page({
  data: { id: '', food: null, tags: [], loading: true, collected: false, liked: false },

  onLoad(options) {
    const id = options.id || '';
    this.setData({ id });
    this.load();
  },

  async load() {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getFoods', { id: this.data.id });
      const d = r.data || {};
      this.setData({ food: d.food || null, tags: d.tags || [], loading: false });
      callFunction('recordBrowse', { targetType: 'food', targetId: this.data.id }, { showError: false }).catch(() => {});
    } catch (e) { this.setData({ loading: false }); }
  },

  async toggle(fn, key) {
    const r = await callFunction(fn, { targetType: 'food', targetId: this.data.id })
      .catch(() => ({ data: {} }));
    const val = key === 'collected' ? (r.data && r.data.collected) : (r.data && r.data.liked);
    if (val !== undefined) {
      this.setData({ [key]: val });
      wx.showToast({ title: val ? '已收藏' : '已取消', icon: 'none' });
    }
  },
  onCollectTap() { this.toggle('toggleCollect', 'collected'); },
  onLikeTap() { this.toggle('toggleLike', 'liked'); }
});
