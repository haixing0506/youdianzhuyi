# -*- coding: utf-8 -*-
# S6：knowledgeBuild / knowledgeSearch + aiAssistant 对话页
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def w(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(content)
    print('WROTE', rel)

PKG = '''{
  "name": "fn",
  "version": "1.0.0",
  "description": "游点主意云函数",
  "main": "index.js",
  "dependencies": {
    "wx-server-sdk": "~2.6.3"
  }
}
'''

HEAD = ("const cloud = require('wx-server-sdk');\n"
        "cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });\n"
        "const db = cloud.database();\n"
        "const _ = db.command;\n\n"
        "const OFF = { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false };\n\n")

TOKENS = '''// 轻量分词：空格切分 + 中文二元组（零成本，无需 embedding 服务）
function tokensOf(text) {
  const str = String(text || '').toLowerCase()
    .replace(/[\\s，。、；：！？,.!?;:（）()《》"'/\\\\|\\[\\]{}<>~`@#$%^&*+=_-]+/g, ' ');
  const parts = str.split(' ').filter(Boolean);
  const set = new Set();
  parts.forEach((p) => {
    set.add(p);
    for (let i = 0; i < p.length - 1; i++) set.add(p.slice(i, i + 2));
  });
  return Array.from(set).filter((t) => t.length > 0);
}

'''

# ---------------- knowledgeBuild ----------------
w('cloudfunctions/knowledgeBuild/index.js', HEAD + TOKENS + '''const CHUNK_LIMIT = 300;

async function upsertChunk(poiType, doc, tagNames) {
  const content = [doc.name, doc.city || '', doc.address || '', doc.desc || '', tagNames.join('、')]
    .filter(Boolean).join(' ');
  const tokens = tokensOf(content).slice(0, CHUNK_LIMIT);

  const old = await db.collection('knowledge_chunks')
    .where({ poiType, poiId: doc._id }).limit(50).get();
  for (const o of old.data) {
    await db.collection('knowledge_chunks').doc(o._id).remove();
  }

  await db.collection('knowledge_chunks').add({
    data: {
      poiType, poiId: doc._id, title: doc.name, city: doc.city || '',
      content: content.slice(0, 600), tokens, createdAt: db.serverDate()
    }
  });
}

exports.main = async (event) => {
  const started = Date.now();
  const { action = 'build', limit = 100 } = event || {};
  try {
    if (action !== 'build') {
      const c = await db.collection('knowledge_chunks').count();
      return { code: 0, data: { total: c.total }, message: 'ok', meta: OFF };
    }

    // 标签编码 → 中文名
    const nameOf = {};
    try {
      const tl = await db.collection('tag_library').limit(1000).get();
      tl.data.forEach((t) => { nameOf[t.code] = t.name; });
    } catch (e) { /* tag_library 为空也能建 */ }

    const at = await db.collection('attractions').where({ status: 'online' }).limit(limit).get();
    const fo = await db.collection('foods').where({ status: 'online' }).limit(limit).get();

    let built = 0;
    for (const a of at.data) {
      await upsertChunk('attraction', a, (a.tags || []).map((c) => nameOf[c] || c));
      built += 1;
    }
    for (const f of fo.data) {
      await upsertChunk('food', f, (f.tags || []).map((c) => nameOf[c] || c));
      built += 1;
    }

    return {
      code: 0,
      data: { built, attractions: at.data.length, foods: fo.data.length, latencyMs: Date.now() - started },
      message: '知识库已重建',
      meta: OFF
    };
  } catch (e) {
    return { code: 1, data: null, message: e.errMsg || e.message, meta: OFF };
  }
};
''')
w('cloudfunctions/knowledgeBuild/package.json', PKG)

# ---------------- knowledgeSearch ----------------
w('cloudfunctions/knowledgeSearch/index.js', HEAD + TOKENS + '''exports.main = async (event) => {
  const started = Date.now();
  const { query = '', topK = 3 } = event || {};
  const q = String(query || '').trim();
  if (!q) return { code: 1, data: { list: [] }, message: '请输入问题', meta: OFF };

  const qt = tokensOf(q);
  try {
    const res = await db.collection('knowledge_chunks').limit(500).get();
    if (!res.data.length) {
      return {
        code: 0, data: { list: [], empty: true },
        message: '知识库为空，请先在控制台执行 knowledgeBuild({"action":"build"})', meta: OFF
      };
    }

    const scored = res.data.map((c) => {
      const set = new Set(c.tokens || []);
      let hits = 0;
      qt.forEach((t) => { if (set.has(t)) hits += 1; });
      let score = hits;
      if (c.title && q.indexOf(c.title) > -1) score += 3;   // 直接问景点名
      if (c.title && c.title.indexOf(q) > -1) score += 2;
      return { c, score };
    }).filter((x) => x.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, topK);

    return {
      code: 0,
      data: {
        list: scored.map((x) => ({
          poiType: x.c.poiType, poiId: x.c.poiId, title: x.c.title,
          content: x.c.content, score: x.score
        })),
        latencyMs: Date.now() - started
      },
      message: 'ok',
      meta: OFF
    };
  } catch (e) {
    return { code: 1, data: { list: [] }, message: e.errMsg || e.message, meta: OFF };
  }
};
''')
w('cloudfunctions/knowledgeSearch/package.json', PKG)

# ---------------- aiAssistant 页 ----------------
w('pages/aiAssistant/aiAssistant.js', '''const { callFunction } = require('../../utils/request');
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
  if (more) text += '\\n\\n还可以看看：' + more;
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
      const ctx = chunks.map((c, i) => '[' + (i + 1) + '] ' + c.title + '：' + c.content).join('\\n');
      const gw = await callFunction('aiGateway', {
        system: SYSTEM,
        user: '站内资料：\\n' + ctx + '\\n\\n用户问题：\\n<user_input>' + q + '</user_input>',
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
''')
w('pages/aiAssistant/aiAssistant.json', '{ "enablePullDownRefresh": false }')
w('pages/aiAssistant/aiAssistant.wxml', '''<view class="ai">
  <scroll-view class="chat" scroll-y scroll-into-view="{{toView}}" scroll-with-animation>
    <view class="tips">
      <text class="tips-t">AI 助手</text>
      <text class="tips-s">只基于站内资料回答，不编造；没配 AI Key 时会用资料直接答</text>
    </view>

    <view wx:for="{{messages}}" wx:key="index" id="m{{index}}" class="msg {{item.role === 'user' ? 'msg-user' : 'msg-ai'}}">
      <view class="bubble">
        <text class="bubble-text">{{item.text}}</text>
        <view class="msg-foot" wx:if="{{item.role === 'ai'}}">
          <text class="badge {{item.level === 'ai' ? 'badge-ai' : 'badge-off'}}">{{item.levelText || '站内资料'}}</text>
          <text class="link" wx:if="{{item.link}}" bindtap="onOpenLink" data-id="{{item.link.id}}" data-type="{{item.link.type}}">查看{{item.link.name}} ▸</text>
        </view>
      </view>
    </view>

    <view wx:if="{{sending}}" class="msg msg-ai" id="typing">
      <view class="bubble typing"><text>正在查资料…</text></view>
    </view>

    <view class="sugs" wx:if="{{!messages.length}}">
      <view class="sug" wx:for="{{suggestions}}" wx:key="*this" bindtap="onSuggestion" data-q="{{item}}">{{item}}</view>
    </view>
  </scroll-view>

  <view class="bar safe-bottom">
    <input class="bar-input" value="{{input}}" bindinput="onInput" placeholder="问问广州怎么玩…"
      confirm-type="send" bindconfirm="onSend" maxlength="200" />
    <view class="bar-send {{sending ? 'sending' : ''}}" bindtap="onSend">{{sending ? '···' : '发送'}}</view>
  </view>

  <view class="clear" bindtap="onClear" wx:if="{{messages.length}}">清空</view>
</view>
''')
w('pages/aiAssistant/aiAssistant.wxss', '''.ai { height: 100vh; display: flex; flex-direction: column; background: #f6f8f9; }
.chat { flex: 1; padding: 24rpx; box-sizing: border-box; }
.tips { margin-bottom: 24rpx; }
.tips-t { font-size: 34rpx; font-weight: 700; color: #1f2733; display: block; }
.tips-s { font-size: 22rpx; color: #9aa3b2; margin-top: 8rpx; display: block; line-height: 1.6; }
.msg { display: flex; margin-bottom: 20rpx; }
.msg-user { justify-content: flex-end; }
.msg-ai { justify-content: flex-start; }
.bubble { max-width: 80%; padding: 18rpx 22rpx; border-radius: 18rpx; }
.msg-user .bubble { background: linear-gradient(135deg, #7c5cff, #13b5a6); border-bottom-right-radius: 6rpx; }
.msg-user .bubble-text { color: #fff; }
.msg-ai .bubble { background: #fff; border-bottom-left-radius: 6rpx; box-shadow: 0 4rpx 14rpx rgba(0,0,0,.05); }
.bubble-text { font-size: 28rpx; color: #1f2733; line-height: 1.7; white-space: pre-wrap; }
.msg-foot { display: flex; align-items: center; gap: 12rpx; margin-top: 12rpx; }
.badge { font-size: 20rpx; padding: 4rpx 12rpx; border-radius: 16rpx; }
.badge-ai { color: #7c5cff; background: rgba(124,92,255,.12); }
.badge-off { color: #8a94a6; background: #f0f2f5; }
.link { font-size: 22rpx; color: #13b5a6; }
.typing { opacity: .7; }
.sugs { display: flex; flex-wrap: wrap; gap: 14rpx; margin-top: 8rpx; }
.sug { font-size: 24rpx; color: #55606e; background: #fff; border: 1rpx solid #eef1f4;
  padding: 12rpx 22rpx; border-radius: 30rpx; }
.bar { display: flex; gap: 14rpx; align-items: center; padding: 16rpx 24rpx; background: #fff;
  box-shadow: 0 -4rpx 16rpx rgba(0,0,0,.06); }
.bar-input { flex: 1; background: #f0f2f5; border-radius: 36rpx; padding: 16rpx 24rpx; font-size: 28rpx; }
.bar-send { background: linear-gradient(135deg, #7c5cff, #13b5a6); color: #fff;
  padding: 14rpx 30rpx; border-radius: 36rpx; font-size: 26rpx; }
.sending { opacity: .6; }
.safe-bottom { padding-bottom: calc(16rpx + env(safe-area-inset-bottom)); }
.clear { position: fixed; right: 24rpx; top: 20rpx; font-size: 22rpx; color: #b3bcc9; }
''')

print('DONE')
