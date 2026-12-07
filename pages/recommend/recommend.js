const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');
const { CODE_NAME, TASTE } = require('../../utils/tagOptions');
const { scoreL2 } = require('../../utils/tagUtils');

// 服务端若未取到中文名（如标签库未 seed），用本地字典兜底翻译
function normTags(items) {
  return (items || []).map((it) => {
    const arr = (it.tagNames && it.tagNames.length ? it.tagNames : it.tags) || [];
    const names = arr.map((n) => (/^[A-Z]+\.\d+$/.test(n) ? (CODE_NAME[n] || n) : n));
    return Object.assign({}, it, { tagNames: names });
  });
}

const CACHE_KEY = 'rec_cache_v2';

Page({
  data: {
    items: [], loading: true, refreshing: false,
    level: 'offline', levelText: '离线推荐',
    intentNames: [], intentVisible: false, tip: '', imgErr: {}
  },

  onLoad() { this.renderCache(); },
  onShow() { this.refresh(true); },

  // 缓存秒开，避免二次进入白屏
  renderCache() {
    try {
      const c = wx.getStorageSync(CACHE_KEY);
      if (c && c.items && c.items.length) {
        this.setData({
          items: normTags(c.items), loading: false,
          level: 'offline', levelText: '离线推荐（缓存）'
        });
      }
    } catch (e) {}
  },

  async refresh(isFirst) {
    if (this.data.refreshing) return;
    const prevIds = this.data.items.map((i) => i._id);
    const excludeIds = isFirst ? [] : prevIds;
    this.setData({
      refreshing: true,
      loading: isFirst && !this.data.items.length,
      tip: this.data.items.length ? '' : '正在为你挑选…'
    });

    try {
      await ensureLogin().catch(() => {});

      // 第一段：离线池，最多等 3s（拿不到就走第二段）
      const pool = await callFunction('recommendRefresh',
        { scene: 'recommend', excludeIds }, { showError: false, timeout: 3000 }).catch(() => null);
      if (pool && pool.data && pool.data.items && pool.data.items.length) {
        this.apply(pool.data.items, 'offline', '离线推荐');
      }

      // 第二段：实时精排，最多等 8s（有 Key → AI；无 Key → 服务端 L2）
      const live = await callFunction('rerankLive',
        { scene: 'recommend', excludeIds }, { showError: false, timeout: 8000 }).catch(() => null);
      if (live && live.data && live.data.items && live.data.items.length) {
        const lv = (live.meta && live.meta.level) || 'offline';
        this.apply(live.data.items, lv, lv === 'ai' ? 'AI 生成' : '离线推荐');
      }

      // 第三段：两个函数都没给出结果 → 直接读景点表，在本地跑 L2 打分
      if (!this.data.items.length) await this.localFallback(excludeIds);

      // 候选过少时服务端排序可能不变，本地轮换保证「换一批」有变化
      const curIds = this.data.items.map((i) => i._id);
      if (!isFirst && curIds.length > 1 && curIds.join(',') === prevIds.join(',')) {
        this.setData({ items: this.data.items.slice(1).concat(this.data.items.slice(0, 1)) });
      }
      this.loadIntentNames();
    } catch (e) {
      if (!this.data.items.length) await this.localFallback(excludeIds);
    } finally {
      this.setData({ refreshing: false, loading: false, tip: '' });
    }
  },

  apply(items, level, levelText) {
    const norm = normTags(items);
    this.setData({ items: norm, level, levelText, loading: false });
    try { wx.setStorageSync(CACHE_KEY, { items: norm.slice(0, 10), t: Date.now() }); } catch (e) {}
  },

  // 本地兜底：只依赖 getAttractions（已部署），保证页面永不空白
  async localFallback(excludeIds) {
    try {
      const r = await callFunction('getAttractions', { page: 1, size: 30 }, { showError: false, timeout: 6000 });
      const list = (r.data && r.data.list) || [];
      if (!list.length) return;

      const app = getApp();
      const profileCodes = (app.globalData.profileTags || []).map((t) => (t && t.code) ? t.code : t);
      const tabooTags = TASTE.filter((t) => t.taboo).map((t) => t.code)
        .filter((c) => profileCodes.indexOf(c) > -1);
      const intentTags = this.data.intentNames || [];

      const scored = list.map((a) => {
        let s = scoreL2({ tags: a.tags || [] }, {
          intentTags, profileTags: profileCodes, tabooTags,
          contextTags: [], semanticTags: [], repeatPenalty: false
        });
        if (excludeIds.indexOf(a._id) > -1) s -= 0.35;
        const matched = (a.tags || []).filter((c) => intentTags.indexOf(c) > -1 || profileCodes.indexOf(c) > -1);
        return Object.assign({}, a, {
          score: Math.round(s * 1000) / 1000,
          reason: matched.length
            ? '偏好的「' + matched.slice(0, 2).map((c) => CODE_NAME[c] || c).join('、') + '」'
            : '高分热门',
          tagNames: (a.tags || []).map((c) => CODE_NAME[c] || c).slice(0, 4)
        });
      }).filter((x) => x.score >= 0);

      scored.sort((x, y) => y.score - x.score);
      if (scored.length) this.apply(scored.slice(0, 10), 'offline', '离线推荐（本地）');
    } catch (e) {}
  },

  async loadIntentNames() {
    try {
      const r = await callFunction('expireIntent', { action: 'get' }, { showError: false });
      this.setData({ intentNames: (r.data && r.data.tags) || [] });
    } catch (e) {}
  },

  onItemTap(e) {
    wx.navigateTo({ url: '/pages/spotDetail/spotDetail?id=' + e.currentTarget.dataset.id });
  },

  // 图片加载失败 → 说明该图床在你的网络不可达，降级为色块占位（不显示破图）
  onImgErr(e) {
    const id = e.currentTarget.dataset.id;
    if (!id) return;
    this.setData({ ['imgErr.' + id]: true });
  },

  onIntentTap() { this.setData({ intentVisible: true }); },
  onIntentConfirm() { this.setData({ intentVisible: false }); this.refresh(true); },
  onIntentCancel() { this.setData({ intentVisible: false }); },
  onRefreshTap() { this.refresh(false); }
});
