const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');
const { namesOf } = require('../../utils/tagOptions');

Page({
  data: {
    categories: [], list: [], activeCat: '', page: 1, hasMore: true, loading: false,
    tabooActive: [], tabooOn: true
  },

  onLoad(options) {
    this.activeCat = options.categoryId || '';
    this.loadCategories();
    this.refreshTabooThenLoad(true);
  },

  async refreshTabooThenLoad(reset) {
    await ensureLogin().catch(() => {});
    const tags = getApp().globalData.profileTags || [];
    const taboo = tags.filter(t => t.taboo).map(t => t.code);
    this.setData({ tabooActive: taboo });
    this.loadFoods(reset);
  },

  async loadCategories() {
    try { const r = await callFunction('getCategories', {}); this.setData({ categories: r.data || [] }); } catch (e) {}
  },

  async loadFoods(reset) {
    if (this.data.loading) return;
    const page = reset ? 1 : this.data.page;
    this.setData({ loading: true });
    try {
      const r = await callFunction('getFoods', {
        categoryId: this.activeCat || undefined, page, size: 10,
        tabooTags: this.data.tabooOn ? this.data.tabooActive : []
      });
      const d = r.data || { list: [], hasMore: false };
      const raw = reset ? d.list : this.data.list.concat(d.list);
      const list = raw.map((f) => Object.assign({}, f, { tagNames: namesOf(f.tags) }));
      this.setData({ list, hasMore: d.hasMore, page: page + 1, loading: false });
    } catch (e) { this.setData({ loading: false }); }
  },

  onReachBottom() { if (this.data.hasMore) this.loadFoods(false); },

  onCatTap(e) {
    this.activeCat = e.currentTarget.dataset.id || '';
    this.setData({ list: [], page: 1 });
    this.loadFoods(true);
  },
  onItemTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/foodDetail/foodDetail?id=' + id });
  },
  onToggleTaboo() {
    const on = !this.data.tabooOn;
    this.setData({ tabooOn: on, list: [], page: 1 });
    this.loadFoods(true);
  }
});
