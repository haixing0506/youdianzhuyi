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
