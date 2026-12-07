const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

const META_OFFLINE = { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

// ---- 与 utils/tagUtils.js 同源（服务端复现，避免跨端不一致）----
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
  if (ctx.excludeIds && ctx.excludeIds.indexOf(item._id) > -1) s -= 0.35; // 换一批软惩罚
  s += Math.random() * 0.05; // 微小扰动，避免同分永远同序
  return s;
}

// 统一取候选 + 用户上下文，返回 { scored, levelMeta }
async function buildRanked(openid, opts) {
  const { city = '', limit = 100, topN = 10, excludeIds = [] } = opts || {};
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

  // 标签字典（编码→中文名）+ 忌口集合
  const codeName = {};
  let tabooTags = [];
  try {
    const tr = await db.collection('tag_library').limit(1000).get();
    const tabooCodes = [];
    tr.data.forEach((t) => {
      codeName[t.code] = t.name;
      if (t.taboo) tabooCodes.push(t.code);
    });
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
    repeatPenalty: false,
    excludeIds
  };

  const scored = list.map((a) => {
    const tags = tagMap[a._id] && tagMap[a._id].length ? tagMap[a._id] : (a.tags || []);
    const item = Object.assign({}, a, { tags });
    ctx.repeatPenalty = repeatSet.has(a._id);
    const s = scoreL2(item, ctx);
    const matched = tags.filter((t) => intentTags.indexOf(t) > -1 || profileTags.indexOf(t) > -1);
    return Object.assign(item, {
      score: Math.round(s * 1000) / 1000,
      matched,
      tagNames: tags.map((c) => codeName[c] || c).slice(0, 4)
    });
  }).filter((x) => x.score >= 0);

  scored.sort((x, y) => y.score - x.score);
  out.scored = scored.slice(0, topN);
  out.profileTags = profileTags;
  out.intentTags = intentTags;
  out.tabooTags = tabooTags;
  out.codeName = codeName;
  return out;
}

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
  return '候选景点（JSON）：\n' + JSON.stringify(lines)
    + '\n\n用户偏好：\n<user_input>' + JSON.stringify({ intentTags, profileTags, topN }) + '</user_input>';
}

exports.main = async (event) => {
  const started = Date.now();
  const openid = cloud.getWXContext().OPENID;
  const { city = '', topN = 8, excludeIds = [] } = event || {};
  if (!openid) return { code: 1, data: null, message: '未登录', meta: META_OFFLINE };

  // 1) 先跑 L2 取候选（兼作降级结果）
  const base = await buildRanked(openid, { city, topN: 20, excludeIds });
  if (base.error) return { code: 1, data: null, message: base.error, meta: META_OFFLINE };

  const toItem = (x, reason) => ({
    _id: x._id, name: x.name, city: x.city, images: x.images, rating: x.rating,
    ticketPrice: x.ticketPrice, address: x.address, location: x.location,
    tags: x.tags, tagNames: x.tagNames, score: x.score,
    reason: reason || (x.matched.length
      ? '偏好的「' + x.matched.slice(0, 2).map((c) => (base.codeName && base.codeName[c]) || c).join('、') + '」'
      : '高分热门')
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
