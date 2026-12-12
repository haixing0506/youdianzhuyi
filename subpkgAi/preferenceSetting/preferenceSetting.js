// subpkgAi/preferenceSetting/preferenceSetting.js
// S3 偏好设置：复用向导逻辑，加载已有画像标签预选，可保存/返回
const { ensureLogin } = require('../../utils/auth');
const { callFunction } = require('../../utils/request');
const { ACT, THM, MOOD, TASTE } = require('../../utils/tagOptions');

const STEPS = [
  { key: 'ACT', title: '活动类型', sub: '可多选' },
  { key: 'THM', title: '主题偏好', sub: '可多选' },
  { key: 'MOOD', title: '心情标签', sub: '可多选' },
  { key: 'TASTE', title: '口味与忌口', sub: '忌口务必勾选' }
];

function toMap(arr) {
  const m = {};
  (arr || []).forEach((c) => { m[c] = true; });
  return m;
}

Page({
  data: {
    steps: STEPS,
    options: { ACT, THM, MOOD, TASTE },
    stepIndex: 0,
    selected: { ACT: [], THM: [], MOOD: [], TASTE: [] },
    current: [],
    currentMap: {},
    submitting: false
  },

  async onLoad() {
    // 强制回源，避免用缓存里的旧画像（例如刚在向导里保存过）
    const g = await ensureLogin(true);
    // 用已有画像标签预选（按维度归类）
    const preset = (g.profileTags || []).reduce((acc, raw) => {
      const code = (raw && raw.code) ? raw.code : raw; // 兼容对象/字符串两种形态
      if (!code) return acc;
      const dim = String(code).split('.')[0];
      if (acc[dim]) acc[dim].push(code);
      return acc;
    }, { ACT: [], THM: [], MOOD: [], TASTE: [] });
    this.setData({ selected: preset });
    this.initStep(0);
  },

  initStep(i) {
    const key = STEPS[i].key;
    const cur = this.data.selected[key] || [];
    this.setData({ stepIndex: i, current: cur, currentMap: toMap(cur) });
  },

  toggleTag(e) {
    const code = e.currentTarget.dataset.code;
    const cur = this.data.current.slice();
    const idx = cur.indexOf(code);
    if (idx >= 0) cur.splice(idx, 1);
    else cur.push(code);
    this.setData({ current: cur, currentMap: toMap(cur) });
  },

  next() {
    const key = STEPS[this.data.stepIndex].key;
    const selected = Object.assign({}, this.data.selected);
    selected[key] = this.data.current;
    if (this.data.stepIndex < STEPS.length - 1) {
      this.setData({ selected });
      this.initStep(this.data.stepIndex + 1);
    } else {
      this.setData({ selected });
      this.submit(selected);
    }
  },

  goBack() {
    wx.navigateBack();
  },

  async submit(selected) {
    this.setData({ submitting: true });
    const tags = Object.keys(selected).reduce((acc, k) => acc.concat(selected[k]), []);
    try {
      await callFunction('savePreferences', { tags });
      // 同步内存态：画像标签 / hasProfile，避免推荐页与下次预选用旧值
      const app = getApp();
      if (app) {
        app.globalData.profileTags = tags.slice();
        app.globalData.hasProfile = true;
      }
      wx.showToast({ title: '已保存', icon: 'success' });
      setTimeout(() => wx.navigateBack(), 700);
    } catch (e) {
      this.setData({ submitting: false });
    }
  }
});
