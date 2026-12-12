const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');
const { tabooOf } = require('../../utils/tagOptions');

Page({
  data: {
    banners: [], categories: [], list: [],
    page: 1, hasMore: true, loading: false,
    intentVisible: false, tabooActive: [], imgErr: {}, activeCat: ''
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
    const taboo = tabooOf(getApp().globalData.profileTags || []);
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
        page, size: 10, tabooTags: this.data.tabooActive,
        categoryId: this.data.activeCat || undefined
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
  // 分类改为「就地筛选景点」，再点一次取消筛选
  onCatTap(e) {
    const id = e.currentTarget.dataset.id || '';
    const next = this.data.activeCat === id ? '' : id;
    this.setData({ activeCat: next, list: [], page: 1, hasMore: true });
    this.loadAttractions(true);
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
