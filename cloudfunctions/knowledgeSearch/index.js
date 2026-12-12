const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

const OFF = { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

// 轻量分词：空格切分 + 中文二元组（零成本，无需 embedding 服务）
function tokensOf(text) {
  const str = String(text || '').toLowerCase()
    .replace(/[\s，。、；：！？,.!?;:（）()《》"'/\\|\[\]{}<>~`@#$%^&*+=_-]+/g, ' ');
  const parts = str.split(' ').filter(Boolean);
  const set = new Set();
  parts.forEach((p) => {
    set.add(p);
    for (let i = 0; i < p.length - 1; i++) set.add(p.slice(i, i + 2));
  });
  return Array.from(set).filter((t) => t.length > 0);
}

exports.main = async (event) => {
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
