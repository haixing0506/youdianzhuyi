const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

const OFF = { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

// ---- 几何与排程（时间/坐标一律服务端计算，防 AI 幻觉）----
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
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || '09:00'));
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
  return '候选景点（JSON）：\n' + JSON.stringify(cands)
    + '\n\n用户需求：\n<user_input>' + JSON.stringify(req) + '</user_input>';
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
