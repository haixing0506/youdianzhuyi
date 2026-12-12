const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');

const HIST_KEY = 'chat_history';
const SYSTEM = '你是「游点主意」的旅游助手。只能依据提供的站内资料回答，不要编造资料以外的信息；'
  + '资料不足时明确说明「站内暂无相关资料」。回答控制在 120 字以内，用中文。';

function localAnswer(query, chunks) {
  if (!chunks || !chunks.length) {
    return { text: '站内暂时没有相关资料。可以换个问法，或去首页看看景点详情。', link: null };
  }
  const top = chunks[0];
  const more = chunks.slice(1, 3).map((c) => c.title).join('、');
  const snippet = top.content.length > 120 ? top.content.slice(0, 120) + '…' : top.content;
  let text = '根据站内资料：' + snippet;
  if (more) text += '\n\n还可以看看：' + more;
  return { text, link: { id: top.poiId, name: top.title, type: top.poiType } };
}

Page({
  data: {
    messages: [],
    input: '',
    sending: false,
    toView: '',
    suggestions: ['广州塔几点关门', '亲子半日游去哪', '珠江夜游值不值']
  },

  onLoad() {
    let hist = [];
    try { hist = wx.getStorageSync(HIST_KEY) || []; } catch (e) {}
    if (hist.length) {
      this.setData({ messages: hist, toView: 'm' + (hist.length - 1) });
    }
  },

  onInput(e) { this.setData({ input: e.detail.value }); },

  onSuggestion(e) {
    const q = e.currentTarget.dataset.q;
    this.setData({ input: q });
    this.onSend();
  },

  async onSend() {
    const q = (this.data.input || '').trim();
    if (!q) { wx.showToast({ title: '先输入问题', icon: 'none' }); return; }
    if (this.data.sending) return;

    const messages = this.data.messages.concat([{ role: 'user', text: q }]);
    this.setData({
      messages, input: '', sending: true,
      toView: 'm' + (messages.length - 1)
    });

    await ensureLogin().catch(() => {});

    let chunks = [];
    try {
      const kr = await callFunction('knowledgeSearch', { query: q, topK: 3 }, { showError: false, timeout: 6000 });
      chunks = (kr.data && kr.data.list) || [];
    } catch (e) { /* 检索失败按无资料处理 */ }

    // 先尝试 AI（有 Key 才会真正调用；无 Key 直接回落本地拼装）
    let reply = null;
    if (chunks.length) {
      const ctx = chunks.map((c, i) => '[' + (i + 1) + '] ' + c.title + '：' + c.content).join('\n');
      const gw = await callFunction('aiGateway', {
        system: SYSTEM,
        user: '站内资料：\n' + ctx + '\n\n用户问题：\n<user_input>' + q + '</user_input>',
        temperature: 0.4, maxTokens: 600, scene: 'assistant'
      }, { showError: false, timeout: 12000 }).catch(() => null);

      if (gw && gw.code === 0 && gw.data && gw.data.content) {
        reply = { role: 'ai', text: gw.data.content, level: 'ai', levelText: 'AI 生成' };
      }
    }

    if (!reply) {
      const local = localAnswer(q, chunks);
      reply = { role: 'ai', text: local.text, level: 'offline', levelText: '站内资料', link: local.link };
    }

    const next = messages.concat([reply]);
    this.setData({
      messages: next, sending: false,
      toView: 'm' + (next.length - 1)
    });
    try { wx.setStorageSync(HIST_KEY, next.slice(-20)); } catch (e) {}
  },

  onOpenLink(e) {
    const { id, type } = e.currentTarget.dataset;
    if (!id) return;
    wx.navigateTo({
      url: type === 'food' ? '/pages/foodDetail/foodDetail?id=' + id : '/pages/spotDetail/spotDetail?id=' + id
    });
  },

  onClear() {
    wx.showModal({
      title: '清空对话', content: '确定清空聊天记录吗？',
      success: (r) => {
        if (!r.confirm) return;
        this.setData({ messages: [] });
        try { wx.removeStorageSync(HIST_KEY); } catch (e) {}
      }
    });
  }
});
