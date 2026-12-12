const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');

const WANT_KEY = 'want_list';
const PLAN_KEY = 'last_plan';

function buildMap(items) {
  const spots = (items || []).filter((i) => i.type === 'spot' && i.location);
  const markers = spots.map((s, idx) => ({
    id: idx,
    latitude: s.location.latitude,
    longitude: s.location.longitude,
    title: s.name,
    width: 30,
    height: 30,
    callout: { content: (idx + 1) + '. ' + s.name, display: 'ALWAYS', fontSize: 11, padding: 4 }
  }));
  const polyline = spots.length > 1 ? [{
    points: spots.map((s) => ({ latitude: s.location.latitude, longitude: s.location.longitude })),
    color: '#13b5a6', width: 4, arrowLine: true
  }] : [];
  const center = spots.length ? spots[0].location : { latitude: 23.1291, longitude: 113.2644 };
  return { markers, polyline, latitude: center.latitude, longitude: center.longitude };
}

Page({
  data: {
    wantList: [], intentNames: [], startTime: '09:00', days: 1,
    items: [], totalKm: 0, endAt: '', loading: false,
    level: 'offline', levelText: '离线行程',
    view: 'list', markers: [], polyline: [],
    latitude: 23.1291, longitude: 113.2644
  },

  onShow() {
    this.loadWant();
    this.loadIntent();
  },

  loadWant() {
    let list = [];
    try { list = wx.getStorageSync(WANT_KEY) || []; } catch (e) {}
    this.setData({ wantList: list });
  },

  async loadIntent() {
    try {
      const r = await callFunction('expireIntent', { action: 'get' }, { showError: false });
      this.setData({ intentNames: (r.data && r.data.tags) || [] });
    } catch (e) {}
  },

  onRemoveWant(e) {
    const id = e.currentTarget.dataset.id;
    const list = this.data.wantList.filter((w) => w.id !== id);
    wx.setStorageSync(WANT_KEY, list);
    this.setData({ wantList: list });
  },

  onStartChange(e) { this.setData({ startTime: e.detail.value }); },
  onToggleView() { this.setData({ view: this.data.view === 'list' ? 'map' : 'list' }); },

  async onGenerate() {
    if (this.data.loading) return;
    await ensureLogin().catch(() => {});
    const ids = this.data.wantList.map((w) => w.id);
    this.setData({ loading: true, level: 'offline', levelText: '生成中…' });

    const payload = {
      ids, preferTags: this.data.intentNames,
      startTime: this.data.startTime, maxStops: 8 * this.data.days, city: '广州'
    };

    let finalData = null;
    try {
      // 第一段：几何排程（快，1s 内）
      const fast = await callFunction('planRouteFallback', payload, { showError: false, timeout: 4000 }).catch(() => null);
      if (fast && fast.data && fast.data.items && fast.data.items.length) {
        this.renderPlan(fast.data, 'offline', '离线行程');
        finalData = fast.data;
      }
      // 第二段：AI 选点（有 Key 走 AI，无 Key 自动回落）
      const ai = await callFunction('planRouteAI', payload, { showError: false, timeout: 10000 }).catch(() => null);
      if (ai && ai.data && ai.data.items && ai.data.items.length) {
        const lv = (ai.meta && ai.meta.level) || 'offline';
        this.renderPlan(ai.data, lv, lv === 'ai' ? 'AI 行程' : '离线行程');
        finalData = ai.data;
      }
      if (finalData) await this.savePlan(finalData);
    } catch (e) {
      wx.showToast({ title: '生成失败，请重试', icon: 'none' });
    } finally {
      this.setData({ loading: false });
    }
  },

  renderPlan(data, level, levelText) {
    const map = buildMap(data.items);
    const plan = {
      items: data.items, totalKm: data.totalKm, endAt: data.endAt,
      level, levelText, startTime: this.data.startTime
    };
    wx.setStorageSync(PLAN_KEY, plan);
    this.setData(Object.assign({
      items: data.items, totalKm: data.totalKm, endAt: data.endAt || '',
      level, levelText
    }, map));
  },

  // 写入 routes 集合（「我的路线」可见）；同一份行程不重复写
  async savePlan(data) {
    try {
      const spots = (data.items || []).filter((i) => i.type === 'spot');
      if (!spots.length) return;
      const sig = spots.map((s) => s._id).join(',') + '@' + this.data.startTime;
      if (this._savedSig === sig) return;
      const items = spots.map((i) => ({
        type: 'spot', name: i.name, location: i.location,
        arriveAt: i.arriveAt, stayMinutes: i.stayMinutes,
        order: i.order, reason: i.reason, refId: i._id
      }));
      const title = '广州一日游 ' + (this.data.startTime || '09:00') + ' 起';
      await callFunction('saveRoute', { title, date: '', items }, { showError: false });
      this._savedSig = sig;
    } catch (e) { /* 保存失败不影响展示 */ }
  },

  onOpenDetail() {
    if (!this.data.items.length) { wx.showToast({ title: '先生成行程', icon: 'none' }); return; }
    wx.navigateTo({ url: '/subpkgAi/aiPlanDetail/aiPlanDetail' });
  }
});
