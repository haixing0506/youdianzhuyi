// components/intentPicker/intentPicker.js
// 短期意图弹层（推荐页/路线页复用，3 秒可选完）
function toMap(arr) {
  const m = {};
  (arr || []).forEach((c) => { m[c] = true; });
  return m;
}

// 用法：<intent-picker visible="{{showIntent}}" scene="recommend" bind:confirm="onIntentConfirm" bind:close="onIntentClose" />
Component({
  options: { multipleSlots: true },
  properties: {
    visible: { type: Boolean, value: false },
    scene: { type: String, value: 'home' },
    title: { type: String, value: '今天想去哪类？' }
  },
  data: {
    groups: [
      { key: 'ACT', name: '活动', options: [] },
      { key: 'THM', name: '主题', options: [] },
      { key: 'MOOD', name: '心情', options: [] },
      { key: 'TIME', name: '时间', options: [] }
    ],
    selected: [],
    selMap: {}
  },

  lifetimes: {
    attached() {
      const { ACT, THM, MOOD, TIME } = require('../../utils/tagOptions');
      this.setData({
        groups: [
          { key: 'ACT', name: '活动', options: ACT },
          { key: 'THM', name: '主题', options: THM },
          { key: 'MOOD', name: '心情', options: MOOD },
          { key: 'TIME', name: '时间', options: TIME }
        ]
      });
    }
  },

  methods: {
    noop() {},
    toggle(e) {
      const code = e.currentTarget.dataset.code;
      const sel = this.data.selected.slice();
      const i = sel.indexOf(code);
      if (i >= 0) sel.splice(i, 1);
      else sel.push(code);
      this.setData({ selected: sel, selMap: toMap(sel) });
    },
    async confirm() {
      const { ensureLogin } = require('../../utils/auth');
      const { callFunction } = require('../../utils/request');
      await ensureLogin();
      try {
        await callFunction('createIntent', { tags: this.data.selected, scene: this.properties.scene });
        this.triggerEvent('confirm', { tags: this.data.selected });
        this.setData({ visible: false });
      } catch (e) {
        // 错误提示已在 request 封装内 toast
      }
    },
    close() {
      this.setData({ visible: false });
      this.triggerEvent('close');
    }
  }
});
