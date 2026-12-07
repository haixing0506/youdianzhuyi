# -*- coding: utf-8 -*-
# 生成 S8 行程规划：planRouteFallback / planRouteAI / nlSearch + timeline 组件 + route 页 + aiPlanDetail 页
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

# 几何 + 排程（服务端唯一真源，AI 只负责选点与理由）
GEO = '''// ---- 几何与排程（时间/坐标一律服务端计算，防 AI 幻觉）----
function haversine(a, b) {
  const R = 6371;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(b.latitude - a.latitude);
  const dLng = toRad(b.longitude - a.longitude);
  const s = Math.sin(dLat / 2) * Math.sin(dLat / 2)
    + Math.cos(toRad(a.latitude)) * Math.cos(toRad(b.latitude)) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
  return 2 * R * Math.asin(Math.sqrt(s));
}

function travelMinutes(km) {
  if (km <= 1.2) return Math.max(3, Math.round((km / 4) * 60)); // 步行 4km/h
  return Math.round((km / 25) * 60) + 8;                          // 公交/驾车 25km/h + 等车
}

function parseTime(s) {
  const m = /^(\\d{1,2}):(\\d{2})$/.exec(String(s || '09:00'));
  if (!m) return 9 * 60;
  return Number(m[1]) * 60 + Number(m[2]);
}

function fmt(min) {
  const t = Math.round(min) % (24 * 60);
  const h = Math.floor(t / 60);
  const m = t % 60;
  return (h < 10 ? '0' + h : String(h)) + ':' + (m < 10 ? '0' + m : String(m));
}

function stayOf(a) {
  if (a.stayMinutes) return a.stayMinutes;
  const tags = a.tags || [];
  if (tags.indexOf('THM.07') > -1) return 120;                       // 山野
  if (tags.indexOf('THM.02') > -1 || tags.indexOf('THM.03') > -1) return 90; // 人文/古迹
  if (tags.indexOf('ACT.09') > -1 || tags.indexOf('ACT.04') > -1) return 60; // 购物/美食
  return 75;
}

function orderByNearest(list) {
  if (!list.length) return [];
  const rest = list.slice();
  const out = [rest.shift()];
  while (rest.length) {
    const last = out[out.length - 1];
    let bi = 0;
    let bd = Infinity;
    rest.forEach((p, i) => {
      const d = haversine(last.location, p.location);
      if (d < bd) { bd = d; bi = i; }
    });
    out.push(rest.splice(bi, 1)[0]);
  }
  return out;
}

// 硬约束：单日 ≤ maxStops、午餐落在 11:30-13:30
function buildSchedule(ordered, startMin, maxStops) {
  let t = startMin;
  let lunchDone = false;
  let prev = null;
  let totalKm = 0;
  const items = [];
  const stops = ordered.slice(0, maxStops || 8);

  for (let i = 0; i < stops.length; i++) {
    const a = stops[i];
    let km = 0;
    if (prev) {
      km = haversine(prev.location, a.location);
      totalKm += km;
      t += travelMinutes(km);
    }
    if (!lunchDone && t >= 11.5 * 60 && t <= 13.5 * 60) {
      items.push({
        type: 'lunch', name: '午餐休息', arriveAt: fmt(t), stayMinutes: 60,
        reason: '就近用餐，避开高峰', travelKm: 0, order: items.length + 1
      });
      t += 60;
      lunchDone = true;
    }
    const stay = stayOf(a);
    items.push({
      type: 'spot', _id: a._id, name: a.name, arriveAt: fmt(t), stayMinutes: stay,
      reason: a.reason || '顺路安排', travelKm: Math.round(km * 10) / 10,
      location: a.location, tags: a.tags || [], order: items.length + 1
    });
    t += stay;
    prev = a;
  }
  return { items, totalKm: Math.round(totalKm * 10) / 10, endAt: fmt(t) };
}

async function loadCandidates(ids, city) {
  if (ids && ids.length) {
    const r = await db.collection('attractions').where({ _id: _.in(ids) }).get();
    return r.data.filter((a) => a.location);
  }
  const where = { status: 'online' };
  if (city) where.city = city;
  const r = await db.collection('attractions').where(where).limit(50).get();
  return r.data.filter((a) => a.location);
}

function cosine(a, b) {
  const sa = new Set(a || []);
  const sb = new Set(b || []);
  if (!sa.size || !sb.size) return 0;
  let dot = 0;
  sa.forEach((x) => { if (sb.has(x)) dot += 1; });
  return dot / (Math.sqrt(sa.size) * Math.sqrt(sb.size));
}
'''

# ---------------- planRouteFallback ----------------
w('cloudfunctions/planRouteFallback/index.js', HEAD + GEO + '''
exports.main = async (event) => {
  const started = Date.now();
  const { ids = [], preferTags = [], startTime = '09:00', maxStops = 8, city = '' } = event || {};
  try {
    let list = await loadCandidates(ids, city);
    if (!list.length) return { code: 1, data: null, message: '没有可用景点，先导入演示数据', meta: OFF };

    if (!ids.length) {
      list = list.map((a) => ({ a, s: cosine(a.tags || [], preferTags) }))
        .sort((x, y) => y.s - x.s).map((x) => x.a);
    }
    const ordered = orderByNearest(list.slice(0, maxStops));
    const sch = buildSchedule(ordered, parseTime(startTime), maxStops);

    return {
      code: 0,
      data: {
        items: sch.items, totalKm: sch.totalKm, endAt: sch.endAt,
        stops: sch.items.filter((i) => i.type === 'spot').length
      },
      message: '离线行程已生成（几何最近邻 + 硬约束）',
      meta: { level: 'offline', model: null, promptVer: null, latencyMs: Date.now() - started, cacheHit: false }
    };
  } catch (e) {
    return { code: 1, data: null, message: e.errMsg || e.message, meta: OFF };
  }
};
''')
w('cloudfunctions/planRouteFallback/package.json', PKG)

# ---------------- planRouteAI ----------------
w('cloudfunctions/planRouteAI/index.js', HEAD + GEO + '''
const PROMPT_VER = 'v1';

const SYSTEM_PROMPT = '你是广州一日游行程规划助手。只能从给定候选景点中选择，禁止编造候选之外的景点。'
  + '输出必须是 JSON：{"items":[{"poiId":"候选id","stayMinutes":60,"reason":"不超过20字的理由"}]}，'
  + '按游览顺序排列，最多 maxStops 个。不要输出 JSON 之外的任何内容。';

function buildUserPrompt(ordered, startTime, maxStops, preferTags) {
  const cands = ordered.map((a) => ({
    poiId: a._id, name: a.name, tags: a.tags || [], rating: a.rating, location: a.location
  }));
  const req = {
    startTime, maxStops, preferTags,
    rules: ['午餐需落在 11:30-13:30', '同一区域尽量连在一起', '总时长不超过 10 小时']
  };
  return '候选景点（JSON）：\\n' + JSON.stringify(cands)
    + '\\n\\n用户需求：\\n<user_input>' + JSON.stringify(req) + '</user_input>';
}

exports.main = async (event) => {
  const started = Date.now();
  const openid = cloud.getWXContext().OPENID;
  const { ids = [], preferTags = [], startTime = '09:00', maxStops = 8, city = '', title = '广州一日行程' } = event || {};
  if (!openid) return { code: 1, data: null, message: '未登录', meta: OFF };

  try {
    let list = await loadCandidates(ids, city);
    if (!list.length) return { code: 1, data: null, message: '没有可用景点，先导入演示数据', meta: OFF };
    if (!ids.length) {
      list = list.map((a) => ({ a, s: cosine(a.tags || [], preferTags) }))
        .sort((x, y) => y.s - x.s).map((x) => x.a);
    }
    const ordered = orderByNearest(list.slice(0, maxStops));

    // L2 兜底结果（任何 AI 异常都返回它）
    const baseSch = buildSchedule(ordered, parseTime(startTime), maxStops);
    const fallback = {
      code: 0,
      data: { planId: null, items: baseSch.items, totalKm: baseSch.totalKm, endAt: baseSch.endAt },
      message: '离线行程（L2 几何排程）',
      meta: { level: 'offline', model: null, promptVer: PROMPT_VER, latencyMs: Date.now() - started, cacheHit: false }
    };
    if (!ordered.length) return fallback;

    // L1：AI 选点 + 理由；时间仍由服务端排程
    const gw = await cloud.callFunction({
      name: 'aiGateway',
      data: {
        system: SYSTEM_PROMPT,
        user: buildUserPrompt(ordered, startTime, maxStops, preferTags),
        temperature: 0.4, maxTokens: 1200, expectJson: true, scene: 'planRoute'
      }
    });
    const g = (gw && gw.result) || {};
    if (g.code !== 0 || !g.data || !g.data.content) return fallback;

    let parsed;
    try { parsed = JSON.parse(g.data.content); } catch (e) { return fallback; }
    const picks = Array.isArray(parsed.items) ? parsed.items : [];
    const byId = {};
    ordered.forEach((a) => { byId[a._id] = a; });

    const seen = new Set();
    const chosen = [];
    let dropped = 0;
    picks.forEach((p) => {
      const id = String(p.poiId || '');
      if (!byId[id] || seen.has(id)) { dropped += 1; return; }
      seen.add(id);
      const stay = Number(p.stayMinutes);
      chosen.push(Object.assign({}, byId[id], {
        reason: String(p.reason || '').slice(0, 40),
        stayMinutes: stay >= 30 && stay <= 240 ? stay : undefined
      }));
    });
    if (chosen.length < 2) return fallback;

    const sch = buildSchedule(chosen, parseTime(startTime), maxStops);

    let planId = null;
    try {
      const add = await db.collection('ai_plans').add({
        data: {
          openid, title, date: '', items: sch.items, totalKm: sch.totalKm,
          level: 'ai', promptVer: PROMPT_VER, createTime: db.serverDate()
        }
      });
      planId = add._id;
    } catch (e) { /* 保存失败不影响返回 */ }

    return {
      code: 0,
      data: { planId, items: sch.items, totalKm: sch.totalKm, endAt: sch.endAt, dropped },
      message: dropped ? ('AI 行程已生成（丢弃 ' + dropped + ' 个越界项）') : 'AI 行程已生成',
      meta: { level: 'ai', model: g.meta && g.meta.model, promptVer: PROMPT_VER, latencyMs: Date.now() - started, cacheHit: false }
    };
  } catch (e) {
    return { code: 1, data: null, message: e.errMsg || e.message, meta: OFF };
  }
};
''')
w('cloudfunctions/planRouteAI/package.json', PKG)

# ---------------- nlSearch（规则版，零成本）----------------
w('cloudfunctions/nlSearch/index.js', HEAD + '''
// 规则版自然语言解析（不调 AI，零成本）：关键词 → 标签
const RULES = [
  { re: /夜|晚上|夜景/, tags: ['ACT.08', 'TIME.07'] },
  { re: /吃|美食|小吃|探店/, tags: ['ACT.04', 'THM.11'] },
  { re: /亲子|孩子|带娃/, tags: ['ACT.05'] },
  { re: /爬山|徒步|登山/, tags: ['ACT.01', 'THM.07'] },
  { re: /古镇|老街|骑楼/, tags: ['THM.08'] },
  { re: /免费|省钱|不花钱/, tags: ['CONS.01'] },
  { re: /拍照|摄影|出片/, tags: ['ACT.03'] },
  { re: /博物馆|展览/, tags: ['THM.02'] },
  { re: /浪漫|约会/, tags: ['MOOD.05'] },
  { re: /安静|清净|人少/, tags: ['MOOD.06'] },
  { re: /观景|俯瞰|高处/, tags: ['ACT.11'] },
  { re: /文化|历史|古迹/, tags: ['ACT.07', 'THM.03'] }
];

exports.main = async (event) => {
  const text = String((event && event.text) || '').trim();
  if (!text) return { code: 1, data: null, message: '请输入需求', meta: OFF };
  const tags = [];
  RULES.forEach((r) => { if (r.re.test(text)) r.tags.forEach((t) => { if (tags.indexOf(t) === -1) tags.push(t); }); });
  let city = '';
  if (/广州|羊城/.test(text)) city = '广州';
  return {
    code: 0,
    data: { text, tags, city, matched: tags.length },
    message: tags.length ? '已解析为 ' + tags.length + ' 个偏好标签' : '没识别出偏好，可手动选心情',
    meta: OFF
  };
};
''')
w('cloudfunctions/nlSearch/package.json', PKG)

# ---------------- timeline 组件 ----------------
w('components/timeline/timeline.js', '''Component({
  properties: {
    items: { type: Array, value: [] }
  },
  methods: {
    onTap(e) {
      this.triggerEvent('itemtap', e.currentTarget.dataset);
    }
  }
});
''')
w('components/timeline/timeline.json', '{ "component": true }')
w('components/timeline/timeline.wxml', '''<view class="tl">
  <view class="tl-row {{item.type === 'lunch' ? 'tl-lunch' : ''}}" wx:for="{{items}}" wx:key="order" bindtap="onTap" data-id="{{item._id}}">
    <view class="tl-time">
      <text class="tl-hm">{{item.arriveAt}}</text>
      <text class="tl-stay">{{item.stayMinutes}}′</text>
    </view>
    <view class="tl-axis">
      <view class="tl-dot"></view>
      <view class="tl-line" wx:if="{{index < items.length - 1}}"></view>
    </view>
    <view class="tl-body">
      <text class="tl-name">{{item.name}}</text>
      <text class="tl-reason">{{item.reason}}</text>
      <text class="tl-travel" wx:if="{{item.travelKm}}">距上一站 {{item.travelKm}}km</text>
    </view>
  </view>
</view>
''')
w('components/timeline/timeline.wxss', '''.tl { padding: 8rpx 0; }
.tl-row { display: flex; align-items: stretch; }
.tl-time { width: 110rpx; display: flex; flex-direction: column; align-items: flex-end; padding-right: 16rpx; padding-top: 4rpx; }
.tl-hm { font-size: 26rpx; color: #1f2733; font-weight: 600; }
.tl-stay { font-size: 20rpx; color: #9aa3b2; margin-top: 4rpx; }
.tl-axis { width: 32rpx; display: flex; flex-direction: column; align-items: center; }
.tl-dot { width: 16rpx; height: 16rpx; border-radius: 50%; background: #13b5a6; margin-top: 10rpx; }
.tl-line { flex: 1; width: 2rpx; background: #e3e9ee; margin: 6rpx 0; }
.tl-body { flex: 1; padding: 0 0 28rpx 16rpx; }
.tl-name { font-size: 28rpx; color: #1f2733; font-weight: 600; display: block; }
.tl-reason { font-size: 22rpx; color: #8a94a6; display: block; margin-top: 6rpx; }
.tl-travel { font-size: 20rpx; color: #b3bcc9; display: block; margin-top: 6rpx; }
.tl-lunch .tl-dot { background: #ff9f43; }
.tl-lunch .tl-name { color: #ff9f43; }
''')

# ---------------- route 页 ----------------
w('pages/route/route.js', '''const { callFunction } = require('../../utils/request');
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

    try {
      // 第一段：几何排程（快，1s 内）
      const fast = await callFunction('planRouteFallback', payload, { showError: false, timeout: 4000 }).catch(() => null);
      if (fast && fast.data && fast.data.items && fast.data.items.length) {
        this.renderPlan(fast.data, 'offline', '离线行程');
      }
      // 第二段：AI 选点（有 Key 走 AI，无 Key 自动回落）
      const ai = await callFunction('planRouteAI', payload, { showError: false, timeout: 10000 }).catch(() => null);
      if (ai && ai.data && ai.data.items && ai.data.items.length) {
        const lv = (ai.meta && ai.meta.level) || 'offline';
        this.renderPlan(ai.data, lv, lv === 'ai' ? 'AI 行程' : '离线行程');
      }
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

  onOpenDetail() {
    if (!this.data.items.length) { wx.showToast({ title: '先生成行程', icon: 'none' }); return; }
    wx.navigateTo({ url: '/subpkgAi/aiPlanDetail/aiPlanDetail' });
  }
});
''')
w('pages/route/route.json', '''{
  "usingComponents": {
    "timeline": "/components/timeline/timeline"
  },
  "enablePullDownRefresh": false
}
''')
w('pages/route/route.wxml', '''<view class="route">
  <view class="head">
    <text class="title">路线规划</text>
    <text class="sub">选好想去的地方，我按距离排时间</text>
  </view>

  <view class="panel">
    <view class="p-row">
      <text class="p-label">出发时间</text>
      <picker mode="time" value="{{startTime}}" bindchange="onStartChange">
        <view class="p-value">{{startTime}} ▾</view>
      </picker>
    </view>
    <view class="p-row">
      <text class="p-label">已选偏好</text>
      <text class="p-value">{{intentNames.length ? intentNames.length + ' 个标签' : '未选（去推荐页选心情）'}}</text>
    </view>
  </view>

  <view class="want">
    <view class="want-head">
      <text class="want-title">想去清单 ({{wantList.length}})</text>
      <text class="want-tip">在景点详情点「加入路线」</text>
    </view>
    <view class="want-list" wx:if="{{wantList.length}}">
      <view class="want-item" wx:for="{{wantList}}" wx:key="id">
        <text class="want-name">{{item.name}}</text>
        <text class="want-del" bindtap="onRemoveWant" data-id="{{item.id}}">移除</text>
      </view>
    </view>
    <view class="want-empty" wx:else>还没选景点，先去首页逛逛</view>
  </view>

  <view class="gen-btn {{loading ? 'gen-loading' : ''}}" bindtap="onGenerate">
    {{loading ? '正在规划…' : '生成行程'}}
  </view>

  <block wx:if="{{items.length}}">
    <view class="result-head">
      <view class="badge {{level === 'ai' ? 'badge-ai' : 'badge-off'}}">{{levelText}}</view>
      <text class="sum">全程约 {{totalKm}}km · 预计 {{endAt}} 结束</text>
      <text class="switch" bindtap="onToggleView">{{view === 'list' ? '看地图' : '看列表'}}</text>
    </view>

    <map wx:if="{{view === 'map'}}" class="plan-map" latitude="{{latitude}}" longitude="{{longitude}}"
         markers="{{markers}}" polyline="{{polyline}}" scale="12" show-location />

    <view wx:else class="plan-list">
      <timeline items="{{items}}" />
    </view>

    <view class="detail-btn" bindtap="onOpenDetail">查看详情 / 分享</view>
  </block>
</view>
''')
w('pages/route/route.wxss', '''.route { padding: 24rpx 24rpx 60rpx; }
.head { margin-bottom: 20rpx; }
.title { font-size: 40rpx; font-weight: 700; color: #1f2733; display: block; }
.sub { font-size: 24rpx; color: #9aa3b2; margin-top: 6rpx; display: block; }
.panel { background: #fff; border-radius: 16rpx; padding: 8rpx 20rpx; box-shadow: 0 4rpx 14rpx rgba(0,0,0,.05); }
.p-row { display: flex; justify-content: space-between; align-items: center; padding: 20rpx 0; border-bottom: 1rpx solid #f2f5f7; }
.p-row:last-child { border-bottom: none; }
.p-label { font-size: 26rpx; color: #55606e; }
.p-value { font-size: 26rpx; color: #13b5a6; }
.want { background: #fff; border-radius: 16rpx; padding: 20rpx; margin-top: 20rpx; box-shadow: 0 4rpx 14rpx rgba(0,0,0,.05); }
.want-head { display: flex; justify-content: space-between; align-items: center; }
.want-title { font-size: 28rpx; font-weight: 600; color: #1f2733; }
.want-tip { font-size: 20rpx; color: #b3bcc9; }
.want-list { margin-top: 12rpx; }
.want-item { display: flex; justify-content: space-between; padding: 12rpx 0; border-bottom: 1rpx dashed #f0f2f5; }
.want-name { font-size: 26rpx; color: #55606e; }
.want-del { font-size: 22rpx; color: #ff6b6b; }
.want-empty { font-size: 24rpx; color: #b3bcc9; padding: 16rpx 0; }
.gen-btn { margin-top: 24rpx; text-align: center; padding: 22rpx; border-radius: 44rpx; color: #fff; font-size: 30rpx;
  background: linear-gradient(135deg, #7c5cff, #13b5a6); }
.gen-loading { opacity: .7; }
.result-head { display: flex; align-items: center; gap: 12rpx; margin: 28rpx 0 16rpx; }
.badge { font-size: 20rpx; padding: 6rpx 14rpx; border-radius: 20rpx; }
.badge-ai { color: #7c5cff; background: rgba(124,92,255,.12); }
.badge-off { color: #8a94a6; background: #f0f2f5; }
.sum { font-size: 22rpx; color: #8a94a6; flex: 1; }
.switch { font-size: 24rpx; color: #13b5a6; }
.plan-map { width: 100%; height: 460rpx; border-radius: 16rpx; }
.plan-list { background: #fff; border-radius: 16rpx; padding: 20rpx; box-shadow: 0 4rpx 14rpx rgba(0,0,0,.05); }
.detail-btn { margin-top: 24rpx; text-align: center; padding: 18rpx; border-radius: 40rpx; font-size: 26rpx;
  color: #13b5a6; background: rgba(19,181,166,.1); }
''')

# ---------------- aiPlanDetail 页 ----------------
w('subpkgAi/aiPlanDetail/aiPlanDetail.js', '''const PLAN_KEY = 'last_plan';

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
''')
w('subpkgAi/aiPlanDetail/aiPlanDetail.json', '''{
  "usingComponents": {
    "timeline": "/components/timeline/timeline"
  },
  "enablePullDownRefresh": false
}
''')
w('subpkgAi/aiPlanDetail/aiPlanDetail.wxml', '''<view class="pd" wx:if="{{plan}}">
  <map class="pd-map" latitude="{{latitude}}" longitude="{{longitude}}" markers="{{markers}}"
       polyline="{{polyline}}" scale="12" show-location />
  <view class="pd-head">
    <text class="pd-title">行程详情</text>
    <view class="badge {{plan.level === 'ai' ? 'badge-ai' : 'badge-off'}}">{{plan.levelText}}</view>
  </view>
  <view class="pd-sum">出发 {{plan.startTime}} · 全程约 {{plan.totalKm}}km · 预计 {{plan.endAt}} 结束</view>
  <view class="pd-body">
    <timeline items="{{items}}" />
  </view>
</view>
<view class="empty" wx:else><text>没有行程数据，请先在「路线」页生成</text></view>
''')
w('subpkgAi/aiPlanDetail/aiPlanDetail.wxss', '''.pd { padding-bottom: 40rpx; }
.pd-map { width: 100%; height: 460rpx; }
.pd-head { display: flex; align-items: center; gap: 14rpx; padding: 24rpx 24rpx 8rpx; }
.pd-title { font-size: 34rpx; font-weight: 700; color: #1f2733; }
.badge { font-size: 20rpx; padding: 6rpx 14rpx; border-radius: 20rpx; }
.badge-ai { color: #7c5cff; background: rgba(124,92,255,.12); }
.badge-off { color: #8a94a6; background: #f0f2f5; }
.pd-sum { font-size: 24rpx; color: #8a94a6; padding: 0 24rpx 16rpx; }
.pd-body { background: #fff; margin: 0 24rpx; border-radius: 16rpx; padding: 24rpx; box-shadow: 0 4rpx 14rpx rgba(0,0,0,.05); }
.empty { text-align: center; color: #9aa3b2; font-size: 26rpx; padding: 120rpx 40rpx; }
''')

print('DONE')
