const { callFunction } = require('../../utils/request');

Page({
  data: { content: '', contact: '', submitting: false, count: 0 },

  onInput(e) {
    const v = e.detail.value;
    this.setData({ content: v, count: v.length });
  },
  onContactInput(e) { this.setData({ contact: e.detail.value }); },

  async onSubmit() {
    const content = this.data.content.trim();
    if (!content) { wx.showToast({ title: '先写点内容吧', icon: 'none' }); return; }
    if (this.data.submitting) return;
    this.setData({ submitting: true });
    try {
      await callFunction('submitFeedback', { content, contact: this.data.contact.trim() });
      wx.showToast({ title: '已提交，感谢反馈', icon: 'success' });
      setTimeout(() => wx.navigateBack(), 800);
    } catch (e) {
      this.setData({ submitting: false });
    }
  }
});
