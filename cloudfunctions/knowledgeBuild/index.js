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

const CHUNK_LIMIT = 300;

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
