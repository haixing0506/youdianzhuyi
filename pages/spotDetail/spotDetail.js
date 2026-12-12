const { callFunction } = require('../../utils/request');

Page({
  data: {
    id: '', attraction: null, tags: [], commentCount: 0, comments: [],
    myOpenid: '', commentDraft: '', submitting: false, loading: true,
    collected: false, liked: false, markers: [], latitude: 23.1291, longitude: 113.2644,
    imgErr: false
  },

  onLoad(options) {
    const id = options.id || '';
    this.setData({ id, myOpenid: getApp().globalData.openid || '' });
    this.loadDetail(id);
  },

  async loadDetail(id) {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getAttractionDetail', { id });
      const d = r.data || {};
      const a = d.attraction || {};
      const loc = a.location || { latitude: 23.1291, longitude: 113.2644 };
      const markers = a.location ? [{
        id: 0, latitude: loc.latitude, longitude: loc.longitude,
        title: a.name, width: 32, height: 32
      }] : [];
      this.setData({
        attraction: a, tags: d.tags || [], commentCount: d.commentCount || 0,
        comments: d.comments || [], loading: false,
        collected: !!d.isCollected, liked: !!d.isLiked,
        latitude: loc.latitude, longitude: loc.longitude, markers
      });
      callFunction('recordBrowse', { targetType: 'attraction', targetId: id }, { showError: false }).catch(() => {});
    } catch (e) { this.setData({ loading: false }); }
  },

  onImgErr() { this.setData({ imgErr: true }); },

  // 打开内置地图导航（openLocation 不需要位置授权）
  onNavigate() {
    const a = this.data.attraction || {};
    const loc = a.location;
    if (!loc) { wx.showToast({ title: '暂无坐标', icon: 'none' }); return; }
    wx.openLocation({
      latitude: loc.latitude,
      longitude: loc.longitude,
      name: a.name || '',
      address: a.address || '',
      scale: 16
    });
  },

  onCommentInput(e) { this.setData({ commentDraft: e.detail.value }); },

  async onCommentSubmit() {
    const text = this.data.commentDraft.trim();
    if (!text) { wx.showToast({ title: '先写点内容吧', icon: 'none' }); return; }
    if (this.data.submitting) return;
    this.setData({ submitting: true });
    try {
      await callFunction('submitComment', { attractionId: this.data.id, content: text });
      this.setData({ commentDraft: '', submitting: false });
      wx.showToast({ title: '评论成功', icon: 'success' });
      this.loadDetail(this.data.id);
    } catch (e) { this.setData({ submitting: false }); }
  },

  onDelComment(e) {
    const id = e.currentTarget.dataset.id;
    wx.showModal({
      title: '删除评论',
      content: '确定删除这条评论吗？',
      success: async (res) => {
        if (!res.confirm) return;
        await callFunction('deleteComment', { commentId: id }).catch(() => {});
        this.loadDetail(this.data.id);
      }
    });
  },

  async onCollectTap() {
    const r = await callFunction('toggleCollect', { targetType: 'attraction', targetId: this.data.id })
      .catch(() => ({ data: { collected: this.data.collected } }));
    this.setData({ collected: !!(r.data && r.data.collected) });
    wx.showToast({ title: this.data.collected ? '已收藏' : '已取消', icon: 'none' });
  },

  async onLikeTap() {
    const r = await callFunction('toggleLike', { targetType: 'attraction', targetId: this.data.id })
      .catch(() => ({ data: { liked: this.data.liked } }));
    this.setData({ liked: !!(r.data && r.data.liked) });
    wx.showToast({ title: this.data.liked ? '已点赞' : '已取消', icon: 'none' });
  },

  // 加入「想去清单」，供路线页生成行程
  onAddToRoute() {
    const a = this.data.attraction || {};
    if (!a._id) return;
    let list = [];
    try { list = wx.getStorageSync('want_list') || []; } catch (e) {}
    if (list.some((w) => w.id === a._id)) {
      wx.showToast({ title: '已在想去清单', icon: 'none' });
      return;
    }
    list.push({ id: a._id, name: a.name });
    wx.setStorageSync('want_list', list);
    wx.showToast({ title: '已加入路线（' + list.length + '）', icon: 'success' });
  },

  onShareAppMessage() {
    return { title: (this.data.attraction && this.data.attraction.name) || '游点主意', path: '/pages/spotDetail/spotDetail?id=' + this.data.id };
  }
});
