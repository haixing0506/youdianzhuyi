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
    plan: null, items: [], markers: [], polyline: [],
    latitude: 23.1291, longitude: 113.2644
  },

  onLoad() {
    let plan = null;
    try { plan = wx.getStorageSync(PLAN_KEY); } catch (e) {}
    if (!plan || !plan.items || !plan.items.length) {
      wx.showToast({ title: '没有行程数据', icon: 'none' });
      return;
    }
    const map = buildMap(plan.items);
    this.setData(Object.assign({ plan, items: plan.items }, map));
  },

  onShareAppMessage() {
    return {
      title: '我的广州行程：' + (this.data.items.filter((i) => i.type === 'spot').length) + ' 个站点',
      path: '/pages/home/home'
    };
  }
});
