# -*- coding: utf-8 -*-
# 生成 S7 推荐链路：aiGateway / recommendFallback / recommendRefresh / rerankLive + recommend 页面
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
        "const META_OFFLINE = { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false };\n\n")

# 与 utils/tagUtils 同公式的服务端实现
HELPERS = '''// ---- 与 utils/tagUtils.js 同源（服务端复现，避免跨端不一致）----
function parseTags(t) { return Array.isArray(t) ? t : (t ? [t] : []); }

function cosine(a, b) {
  const sa = new Set(parseTags(a));
  const sb = new Set(parseTags(b));
  let dot = 0;
  sa.forEach((x) => { if (sb.has(x)) dot += 1; });
  const mag = Math.sqrt(sa.size) * Math.sqrt(sb.size);
  return mag === 0 ? 0 : dot / mag;
}

function hasTaboo(itemTags, tabooTags) {
  const st = new Set(parseTags(tabooTags));
  return parseTags(itemTags).some((t) => st.has(t));
}

// Score = 0.45 短期意图 + 0.30 长期画像 + 0.15 上下文 + 0.10 语义 - 1.0 忌口 - 0.3 重复
function scoreL2(item, ctx) {
  if (hasTaboo(item.tags, ctx.tabooTags)) return -1;
  const sInt = cosine(item.tags, ctx.intentTags);
  const sProf = cosine(item.tags, ctx.profileTags);
  const sCtx = ctx.cityMatch ? 1 : 0;
  const sSem = cosine(item.tags, ctx.semanticTags || []);
  let s = 0.45 * sInt + 0.30 * sProf + 0.15 * sCtx + 0.10 * sSem;
  if (ctx.repeatPenalty) s -= 0.3;
  return s;
}

// 统一取候选 + 用户上下文，返回 { scored, levelMeta }
async function buildRanked(openid, opts) {
  const { city = '', limit = 100, topN = 10 } = opts || {};
  const out = { scored: [], profileTags: [], intentTags: [], tabooTags: [], candidates: 0 };

  // 长期画像（tagWeights 基础 + weights 行为回写）
  let profileTags = [];
  let profileWeights = {};
  let profCity = '';
  try {
    const pr = await db.collection('user_profiles').where({ openid }).limit(1).get();
    if (pr.data.length) {
      const pf = pr.data[0];
      profileWeights = pf.tagWeights || {};
      profileTags = Object.keys(profileWeights);
      profCity = pf.city || '';
      const bw = pf.weights || {};
      Object.keys(bw).forEach((code) => {
        const v = bw[code] && bw[code].v ? bw[code].v : 0;
        if (v > 0) profileWeights[code] = Math.max(profileWeights[code] || 0, v);
      });
    }
  } catch (e) { /* 无画像不阻塞 */ }

  // 短期意图（24h 内有效）
  let intentTags = [];
  let intentCity = '';
  try {
    const ir = await db.collection('intent_sessions')
      .where({ openid, expireAt: _.gt(Date.now()) })
      .orderBy('createdAt', 'desc').limit(1).get();
    if (ir.data.length) {
      intentTags = ir.data[0].tags || [];
      intentCity = ir.data[0].city || '';
    }
  } catch (e) { /* ignore */ }

  // 忌口：标签库 taboo=true ∩ 用户已选
  let tabooTags = [];
  try {
    const tr = await db.collection('tag_library').where({ taboo: true }).limit(100).get();
    const tabooCodes = tr.data.map((t) => t.code);
    tabooTags = tabooCodes.filter((c) => profileWeights[c] !== undefined);
  } catch (e) { /* ignore */ }

  // 候选景点
  const where = { status: 'online' };
  if (city) where.city = city;
  let list = [];
  try {
    const ar = await db.collection('attractions').where(where).orderBy('rating', 'desc').limit(limit).get();
    list = ar.data;
  } catch (e) {
    return Object.assign(out, { error: e.errMsg || e.message });
  }
  out.candidates = list.length;

  // POI 标签（已确认）
  const ids = list.map((a) => a._id);
  const tagMap = {};
  if (ids.length) {
    try {
      const ptr = await db.collection('poi_tags')
        .where({ poiType: 'attraction', poiId: _.in(ids), confirmed: true }).limit(1000).get();
      ptr.data.forEach((t) => { (tagMap[t.poiId] = tagMap[t.poiId] || []).push(t.tagCode); });
    } catch (e) { /* ignore */ }
  }

  // 24h 内浏览过的（重复惩罚）
  const repeatSet = new Set();
  try {
    const bh = await db.collection('browseHistory')
      .where({ openid, targetType: 'attraction', createTime: _.gt(new Date(Date.now() - 24 * 3600 * 1000)) })
      .limit(100).get();
    bh.data.forEach((r) => repeatSet.add(r.targetId));
  } catch (e) { /* ignore */ }

  const ctx = {
    intentTags,
    profileTags,
    tabooTags,
    semanticTags: [],
    cityMatch: !!(city && ((intentCity && intentCity === city) || (profCity && profCity === city))),
    repeatPenalty: false
  };

  const scored = list.map((a) => {
    const tags = tagMap[a._id] && tagMap[a._id].length ? tagMap[a._id] : (a.tags || []);
    const item = Object.assign({}, a, { tags });
    ctx.repeatPenalty = repeatSet.has(a._id);
    const s = scoreL2(item, ctx);
    return Object.assign(item, {
      score: Math.round(s * 1000) / 1000,
      matched: tags.filter((t) => intentTags.indexOf(t) > -1 || profileTags.indexOf(t) > -1)
    });
  }).filter((x) => x.score >= 0);

  scored.sort((x, y) => y.score - x.score);
  out.scored = scored.slice(0, topN);
  out.profileTags = profileTags;
  out.intentTags = intentTags;
  out.tabooTags = tabooTags;
  return out;
}
'''

# ---- aiGateway ----
w('cloudfunctions/aiGateway/index.js', HEAD + '''// AI 统一出口：密钥/限流/超时/重试/日志
// 入参：{ system, user, temperature?, maxTokens?, expectJson?, scene? }
// 返回：{ code:0, data:{ content, usage }, meta:{ level:'ai', model, latencyMs } }
// 无 Key / 超限 → code:2/3, meta.level='offline'（调用方走 L2）
const https = require('https');
const { URL } = require('url');

const API_KEY = process.env.DEEPSEEK_API_KEY;
const BASE_URL = process.env.LLM_BASE_URL || 'https://api.deepseek.com';
const MODEL = process.env.LLM_MODEL || 'deepseek-chat';
const DAILY_LIMIT = Number(process.env.AI_DAILY_LIMIT || 20);

function chat(payload, timeout) {
  return new Promise((resolve, reject) => {
    let url;
    try { url = new URL(BASE_URL + '/v1/chat/completions'); }
    catch (e) { reject(new Error('BASE_URL 非法')); return; }
    const body = JSON.stringify(payload);
    const req = https.request({
      hostname: url.hostname,
      path: url.pathname,
      method: 'POST',
      timeout,
      headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + API_KEY,
        'Content-Length': Buffer.byteLength(body)
      }
    }, (res) => {
      let buf = '';
      res.on('data', (c) => (buf += c));
      res.on('end', () => {
        try { resolve(JSON.parse(buf)); }
        catch (e) { reject(new Error('响应解析失败: ' + buf.slice(0, 160))); }
      });
    });
    req.on('timeout', () => req.destroy(new Error('上游超时')));
    req.on('error', reject);
    req.write(body);
    req.end();
  });
}

async function logCall(openid, ok, latency, usage) {
  try {
    await db.collection('llm_call_logs').add({
      data: {
        openid, function: 'aiGateway', model: MODEL, level: 'ai',
        promptTokens: (usage && usage.prompt_tokens) || 0,
        completionTokens: (usage && usage.completion_tokens) || 0,
        latencyMs: latency, success: ok, createTime: db.serverDate()
      }
    });
  } catch (e) { /* 日志失败不影响主流程 */ }
}

exports.main = async (event) => {
  const openid = cloud.getWXContext().OPENID;
  const { system = '', user = '', temperature = 0.3, maxTokens = 1200, expectJson = false } = event;
  const started = Date.now();

  if (!API_KEY) {
    return { code: 2, data: null, message: '未配置 DEEPSEEK_API_KEY，走离线降级', meta: META_OFFLINE };
  }
  if (!user) return { code: 1, data: null, message: '缺少输入', meta: META_OFFLINE };

  // 每人每日限额
  try {
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const cnt = await db.collection('llm_call_logs')
      .where({ openid, createTime: _.gte(today) }).count();
    if (cnt.total >= DAILY_LIMIT) {
      return { code: 3, data: null, message: '今日 AI 次数已用完，已切换离线推荐', meta: META_OFFLINE };
    }
  } catch (e) { /* 计数失败放行 */ }

  const payload = {
    model: MODEL,
    messages: [
      { role: 'system', content: system },
      { role: 'user', content: user }
    ],
    temperature,
    max_tokens: maxTokens,
    stream: false
  };
  if (expectJson) payload.response_format = { type: 'json_object' };

  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const r = await chat(payload, 8000);
      if (r.error) throw new Error(r.error.message || '上游返回错误');
      const content = r.choices && r.choices[0] && r.choices[0].message.content;
      if (!content) throw new Error('空响应');
      await logCall(openid, true, Date.now() - started, r.usage);
      return {
        code: 0,
        data: { content, usage: r.usage || null },
        message: 'ok',
        meta: { level: 'ai', model: MODEL, promptVer: null, latencyMs: Date.now() - started, cacheHit: false }
      };
    } catch (e) {
      if (attempt === 1) {
        await logCall(openid, false, Date.now() - started, null);
        return { code: 2, data: null, message: 'AI 调用失败，走离线降级：' + e.message, meta: META_OFFLINE };
      }
    }
  }
  return { code: 2, data: null, message: 'AI 不可用，走离线降级', meta: META_OFFLINE };
};
''')
w('cloudfunctions/aiGateway/package.json', PKG)

# ---- recommendFallback (L2) ----
w('cloudfunctions/recommendFallback/index.js', HEAD + HELPERS + '''
exports.main = async (event) => {
  const started = Date.now();
  const openid = cloud.getWXContext().OPENID;
  const { city = '', topN = 10 } = event || {};
  if (!openid) return { code: 1, data: null, message: '未登录', meta: META_OFFLINE };

  const r = await buildRanked(openid, { city, topN });
  if (r.error) return { code: 1, data: null, message: r.error, meta: META_OFFLINE };

  const items = r.scored.map((x) => ({
    _id: x._id, name: x.name, city: x.city, images: x.images, rating: x.rating,
    ticketPrice: x.ticketPrice, address: x.address, location: x.location,
    tags: x.tags, score: x.score,
    reason: x.matched.length ? '与你偏好的「' + x.matched.slice(0, 2).join('、') + '」契合' : '高分热门推荐'
  }));

  return {
    code: 0,
    data: { items, intentTags: r.intentTags, profileTags: r.profileTags, candidates: r.candidates },
    message: items.length ? '离线推荐完成' : '暂无候选，先导入景点数据',
    meta: { level: 'offline', model: null, promptVer: null, latencyMs: Date.now() - started, cacheHit: false }
  };
};
''')
w('cloudfunctions/recommendFallback/package.json', PKG)

# ---- recommendRefresh（离线池 TTL 12h）----
w('cloudfunctions/recommendRefresh/index.js', HEAD + HELPERS + '''
const TTL = 12 * 3600 * 1000;

exports.main = async (event) => {
  const started = Date.now();
  const openid = cloud.getWXContext().OPENID;
  const { scene = 'recommend', city = '', topN = 10 } = event || {};
  if (!openid) return { code: 1, data: null, message: '未登录', meta: META_OFFLINE };

  const r = await buildRanked(openid, { city, topN });
  if (r.error) return { code: 1, data: null, message: r.error, meta: META_OFFLINE };

  const items = r.scored.map((x) => ({
    _id: x._id, name: x.name, city: x.city, images: x.images, rating: x.rating,
    ticketPrice: x.ticketPrice, address: x.address, location: x.location,
    tags: x.tags, score: x.score,
    reason: x.matched.length ? '偏好的「' + x.matched.slice(0, 2).join('、') + '」' : '热门'
  }));
  const expireAt = Date.now() + TTL;

  try {
    const old = await db.collection('ai_recommend_pool')
      .where({ openid, scene }).limit(100).get();
    for (const d of old.data) {
      await db.collection('ai_recommend_pool').doc(d._id).remove();
    }
    await db.collection('ai_recommend_pool').add({
      data: { openid, scene, items, expireAt, createdAt: db.serverDate() }
    });
  } catch (e) { /* 池写入失败仍返回结果 */ }

  return {
    code: 0,
    data: { items, expireAt, intentTags: r.intentTags, profileTags: r.profileTags },
    message: '离线池已刷新',
    meta: { level: 'offline', model: null, promptVer: null, latencyMs: Date.now() - started, cacheHit: false }
  };
};
''')
w('cloudfunctions/recommendRefresh/package.json', PKG)

# ---- rerankLive（L1 精排，失败自动 L2）----
w('cloudfunctions/rerankLive/index.js', HEAD + HELPERS + '''
const PROMPT_VER = 'v1';

const SYSTEM_PROMPT = '你是旅游行程推荐助手。只能从给定候选列表中选择，禁止编造候选之外的景点。'
  + '输出必须是 JSON 对象：{"items":[{"poiId":"候选id","reason":"不超过20字的推荐理由","score":0-1的小数}]}，'
  + '按匹配度从高到低排序，最多返回 topN 个。不要输出任何 JSON 之外的内容。';

function buildUserPrompt(candidates, intentTags, profileTags, topN) {
  const lines = candidates.map((c) => ({
    poiId: c._id,
    name: c.name,
    city: c.city,
    rating: c.rating,
    tags: c.tags
  }));
  // 用户输入用 <user_input> 包裹，隔离提示词注入
  return '候选景点（JSON）：\\n' + JSON.stringify(lines)
    + '\\n\\n用户偏好：\\n<user_input>' + JSON.stringify({ intentTags, profileTags, topN }) + '</user_input>';
}

exports.main = async (event) => {
  const started = Date.now();
  const openid = cloud.getWXContext().OPENID;
  const { city = '', topN = 8 } = event || {};
  if (!openid) return { code: 1, data: null, message: '未登录', meta: META_OFFLINE };

  // 1) 先跑 L2 取候选（兼作降级结果）
  const base = await buildRanked(openid, { city, topN: 20 });
  if (base.error) return { code: 1, data: null, message: base.error, meta: META_OFFLINE };

  const toItem = (x, reason) => ({
    _id: x._id, name: x.name, city: x.city, images: x.images, rating: x.rating,
    ticketPrice: x.ticketPrice, address: x.address, location: x.location,
    tags: x.tags, score: x.score,
    reason: reason || (x.matched.length ? '偏好的「' + x.matched.slice(0, 2).join('、') + '」' : '高分热门')
  });
  const fallback = {
    code: 0,
    data: { items: base.scored.slice(0, topN).map((x) => toItem(x)), candidates: base.candidates },
    message: '离线推荐（L2）',
    meta: { level: 'offline', model: null, promptVer: PROMPT_VER, latencyMs: Date.now() - started, cacheHit: false }
  };
  if (!base.scored.length) return fallback;

  // 2) 调 aiGateway 做精排；任何失败都回落到 L2
  try {
    const gw = await cloud.callFunction({
      name: 'aiGateway',
      data: {
        system: SYSTEM_PROMPT,
        user: buildUserPrompt(base.scored, base.intentTags, base.profileTags, topN),
        temperature: 0.3,
        maxTokens: 1200,
        expectJson: true,
        scene: 'rerank'
      }
    });
    const g = (gw && gw.result) || {};
    if (g.code !== 0 || !g.data || !g.data.content) return fallback;

    let parsed;
    try { parsed = JSON.parse(g.data.content); } catch (e) { return fallback; }
    const picks = Array.isArray(parsed.items) ? parsed.items : [];
    const byId = {};
    base.scored.forEach((x) => { byId[x._id] = x; });

    const seen = new Set();
    const items = [];
    let dropped = 0;
    picks.forEach((p) => {
      const id = String(p.poiId || '');
      if (!byId[id] || seen.has(id)) { dropped += 1; return; } // 白名单外一律丢弃
      seen.add(id);
      items.push(toItem(byId[id], String(p.reason || '').slice(0, 40)));
    });
    // 精排数量不足时用 L2 补足
    base.scored.forEach((x) => {
      if (items.length >= topN || seen.has(x._id)) return;
      seen.add(x._id);
      items.push(toItem(x));
    });

    return {
      code: 0,
      data: { items: items.slice(0, topN), candidates: base.candidates, dropped },
      message: dropped ? ('AI 精排完成（丢弃 ' + dropped + ' 个越界项）') : 'AI 精排完成',
      meta: { level: 'ai', model: g.meta && g.meta.model, promptVer: PROMPT_VER, latencyMs: Date.now() - started, cacheHit: false }
    };
  } catch (e) {
    return fallback;
  }
};
''')
w('cloudfunctions/rerankLive/package.json', PKG)

# ---- recommend 页面 ----
w('pages/recommend/recommend.js', '''const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');

Page({
  data: {
    items: [], loading: true, refreshing: false,
    level: 'offline', levelText: '离线推荐',
    intentNames: [], intentVisible: false, poolLoaded: false
  },

  onShow() { this.refresh(true); },

  async refresh(isFirst) {
    if (this.data.refreshing) return;
    this.setData({ refreshing: true, loading: isFirst });
    try {
      await ensureLogin().catch(() => {});
      // 第一段：离线池（快，≤1s）
      const pool = await callFunction('recommendRefresh', { scene: 'recommend' }, { showError: false })
        .catch(() => null);
      if (pool && pool.data && pool.data.items && pool.data.items.length) {
        this.setData({
          items: pool.data.items, loading: false, poolLoaded: true,
          level: 'offline', levelText: '离线推荐'
        });
      }
      // 第二段：实时精排（有 Key 走 AI，无 Key 自动回落 L2）
      const live = await callFunction('rerankLive', { scene: 'recommend' }, { showError: false, timeout: 12000 })
        .catch(() => null);
      if (live && live.data && live.data.items && live.data.items.length) {
        const lv = (live.meta && live.meta.level) || 'offline';
        this.setData({
          items: live.data.items,
          level: lv,
          levelText: lv === 'ai' ? 'AI 生成' : '离线推荐',
          loading: false
        });
      }
      this.loadIntentNames();
    } catch (e) {
      this.setData({ loading: false });
    } finally {
      this.setData({ refreshing: false });
    }
  },

  async loadIntentNames() {
    try {
      const r = await callFunction('expireIntent', { action: 'get' }, { showError: false });
      const tags = (r.data && r.data.tags) || [];
      this.setData({ intentNames: tags });
    } catch (e) {}
  },

  onItemTap(e) {
    wx.navigateTo({ url: '/pages/spotDetail/spotDetail?id=' + e.currentTarget.dataset.id });
  },

  onIntentTap() { this.setData({ intentVisible: true }); },
  onIntentConfirm() { this.setData({ intentVisible: false }); this.refresh(true); },
  onIntentCancel() { this.setData({ intentVisible: false }); },
  onRefreshTap() { this.refresh(false); }
});
''')

w('pages/recommend/recommend.json', '''{
  "usingComponents": {
    "intent-picker": "/components/intentPicker/intentPicker"
  },
  "enablePullDownRefresh": false
}
''')

w('pages/recommend/recommend.wxml', '''<view class="rec">
  <view class="top">
    <view class="hello">
      <text class="hi">今天想去哪儿？</text>
      <text class="sub">说说心情，我来挑</text>
    </view>
    <view class="intent-entry" bindtap="onIntentTap">
      <text wx:if="{{!intentNames.length}}">选个心情 ▸</text>
      <text wx:else>{{intentNames.length}} 个意图 ▸</text>
    </view>
  </view>

  <view class="bar">
    <view class="badge {{level === 'ai' ? 'badge-ai' : 'badge-off'}}">{{levelText}}</view>
    <view class="refresh" bindtap="onRefreshTap">{{refreshing ? '生成中...' : '换一批'}}</view>
  </view>

  <view class="skeleton" wx:if="{{loading}}">
    <view class="sk-card" wx:for="{{[1,2,3]}}" wx:key="*this">
      <view class="sk-img"></view>
      <view class="sk-line"></view>
      <view class="sk-line short"></view>
    </view>
  </view>

  <view class="list" wx:else>
    <view class="card" wx:for="{{items}}" wx:key="_id" bindtap="onItemTap" data-id="{{item._id}}">
      <view class="card-main">
        <image class="cover" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
        <view class="info">
          <view class="name-row">
            <text class="name">{{item.name}}</text>
            <text class="rating">★ {{item.rating}}</text>
          </view>
          <text class="city">{{item.city}}</text>
          <view class="tags">
            <text class="tag" wx:for="{{item.tags}}" wx:for-item="tg" wx:key="*this">{{tg}}</text>
          </view>
        </view>
      </view>
      <view class="reason">
        <text class="reason-t">推荐理由</text>
        <text class="reason-c">{{item.reason}}</text>
      </view>
    </view>
    <view class="empty" wx:if="{{!items.length}}">
      <text>暂无推荐，先去「我的」完成偏好设置，或点右上「选个心情」</text>
    </view>
  </view>

  <intent-picker visible="{{intentVisible}}" bind:confirm="onIntentConfirm" bind:cancel="onIntentCancel" />
</view>
''')

w('pages/recommend/recommend.wxss', '''.rec { padding:24rpx 24rpx 40rpx; }
.top { display:flex; justify-content:space-between; align-items:flex-start; }
.hi { font-size:40rpx; font-weight:700; color:#1f2733; display:block; }
.sub { font-size:24rpx; color:#9aa3b2; margin-top:6rpx; display:block; }
.intent-entry { font-size:24rpx; color:#13b5a6; background:rgba(19,181,166,.1); padding:10rpx 22rpx; border-radius:30rpx; }
.bar { display:flex; justify-content:space-between; align-items:center; margin:20rpx 0 16rpx; }
.badge { font-size:22rpx; padding:6rpx 16rpx; border-radius:20rpx; }
.badge-ai { color:#7c5cff; background:rgba(124,92,255,.12); }
.badge-off { color:#8a94a6; background:#f0f2f5; }
.refresh { font-size:26rpx; color:#13b5a6; }
.card { background:#fff; border-radius:18rpx; padding:16rpx; margin-bottom:18rpx; box-shadow:0 6rpx 20rpx rgba(0,0,0,.05); }
.card-main { display:flex; }
.cover { width:190rpx; height:150rpx; border-radius:12rpx; background:#eef1f4; flex-shrink:0; }
.info { flex:1; margin-left:16rpx; display:flex; flex-direction:column; }
.name-row { display:flex; justify-content:space-between; align-items:center; }
.name { font-size:32rpx; font-weight:600; color:#1f2733; }
.rating { font-size:24rpx; color:#ff9f43; }
.city { font-size:22rpx; color:#9aa3b2; margin-top:6rpx; }
.tags { display:flex; flex-wrap:wrap; gap:8rpx; margin-top:auto; }
.tag { font-size:20rpx; color:#13b5a6; background:rgba(19,181,166,.1); padding:4rpx 12rpx; border-radius:16rpx; }
.reason { display:flex; gap:12rpx; margin-top:14rpx; padding-top:14rpx; border-top:1rpx dashed #eef1f4; }
.reason-t { font-size:22rpx; color:#7c5cff; flex-shrink:0; }
.reason-c { font-size:24rpx; color:#55606e; }
.sk-card { background:#fff; border-radius:18rpx; padding:16rpx; margin-bottom:18rpx; }
.sk-img { height:150rpx; border-radius:12rpx; background:#f0f2f5; }
.sk-line { height:24rpx; background:#f0f2f5; border-radius:12rpx; margin-top:14rpx; }
.sk-line.short { width:55%; }
.empty { text-align:center; color:#9aa3b2; font-size:26rpx; padding:100rpx 20rpx; line-height:1.7; }
''')

print('DONE')
