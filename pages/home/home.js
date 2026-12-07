const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');

Page({
  data: {
    banners: [], categories: [], list: [],
    page: 1, hasMore: true, loading: false,
    intentVisible: false, tabooActive: [], imgErr: {}
  },

  onLoad() {
    this.loadBanners();
    this.loadCategories();
    this.loadAttractions(true);
  },

  onShow() {
    if (!getApp().globalData.openid) {
      ensureLogin().then(() => this.refreshTaboo()).catch(() => {});
    } else {
      this.refreshTaboo();
    }
  },

  refreshTaboo() {
    const tags = getApp().globalData.profileTags || [];
    const taboo = tags.filter(t => t.taboo);
    if (taboo.length !== this.data.tabooActive.length) {
      this.setData({ tabooActive: taboo });
    }
  },

  async loadBanners() {
    try { const r = await callFunction('getBanners', {}); this.setData({ banners: r.data || [] }); } catch (e) {}
  },

  async loadCategories() {
    try { const r = await callFunction('getCategories', {}); this.setData({ categories: r.data || [] }); } catch (e) {}
  },

  async loadAttractions(reset) {
    if (this.data.loading) return;
    const page = reset ? 1 : this.data.page;
    this.setData({ loading: true });
    try {
      const r = await callFunction('getAttractions', {
        page, size: 10, tabooTags: this.data.tabooActive.map(t => t.code)
      });
      const d = r.data || { list: [], hasMore: false };
      const list = reset ? d.list : this.data.list.concat(d.list);
      this.setData({ list, hasMore: d.hasMore, page: page + 1, loading: false });
    } catch (e) { this.setData({ loading: false }); }
  },

  onReachBottom() { if (this.data.hasMore) this.loadAttractions(false); },

  onImgErr(e) {
    const id = e.currentTarget.dataset.id;
    if (!id) return;
    this.setData({ ['imgErr.' + id]: true });
  },

  onSearchTap() { wx.navigateTo({ url: '/pages/search/search' }); },
  onBannerTap(e) {
    const link = e.currentTarget.dataset.link;
    if (link) wx.navigateTo({ url: link });
  },
  onCatTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/foodList/foodList?categoryId=' + id });
  },
  onItemTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/spotDetail/spotDetail?id=' + id });
  },
  onIntentTap() { this.setData({ intentVisible: true }); },
  onIntentConfirm() { this.setData({ intentVisible: false }); this.loadAttractions(true); },
  onIntentCancel() { this.setData({ intentVisible: false }); },
  goTab(e) { wx.switchTab({ url: e.currentTarget.dataset.url }); }
});
