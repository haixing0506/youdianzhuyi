// cloudfunctions/adminTagOps/index.js
// 后台标签库运维（S9）：seed 导入种子标签 / list 查询
//
// 权限：仅 ADMIN_OPENIDS 环境变量中的 openid 可调用（云开发控制台配置）
// 操作：action = 'seed' | 'list'
//
// 性能：一次性读取已有 code，只写入缺失项，并行分批插入；
//      避免 62 次串行查重导致 3s 超时（并发上限控制为每批 20）。
const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();

const { SEED_TAGS } = require('./seedData');

const ADMIN_OPENIDS = (process.env.ADMIN_OPENIDS || '').split(',').map((s) => s.trim()).filter(Boolean);

function isAdmin(openid) {
  return ADMIN_OPENIDS.length === 0 || ADMIN_OPENIDS.includes(openid);
}

const META = { level: 'local', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

exports.main = async (event) => {
  const started = Date.now();
  const { OPENID } = cloud.getWXContext();
  const { action = 'list' } = event;

  if (!isAdmin(OPENID)) {
    return { code: 403, data: null, message: '无权限（请配置 ADMIN_OPENIDS）', meta: META };
  }

  if (action === 'seed') {
    try {
      // 1 次查询拿到全部已存在 code（标签总量 62，limit 1000 足够）
      const all = await db.collection('tag_library').limit(1000).get();
      const existing = new Set(all.data.map((t) => t.code));
      const missing = SEED_TAGS.filter((t) => !existing.has(t.code));

      // 已在库的标签更新名称/维度/禁忌（并行，最多 20 个一批）
      const grows = all.data.filter((row) => {
        const seed = SEED_TAGS.find((s) => s.code === row.code);
        if (!seed) return false;
        return seed.name !== row.name || seed.dimension !== row.dimension || !!seed.taboo !== !!row.taboo;
      });

      const CHUNK = 20;
      let updated = 0;
      for (let i = 0; i < grows.length; i += CHUNK) {
        const batch = grows.slice(i, i + CHUNK);
        await Promise.all(batch.map((row) => {
          const seed = SEED_TAGS.find((s) => s.code === row.code);
          return db.collection('tag_library').doc(row._id).update({
            data: { name: seed.name, dimension: seed.dimension, taboo: !!seed.taboo }
          });
        }));
        updated += batch.length;
      }

      let inserted = 0;
      for (let i = 0; i < missing.length; i += CHUNK) {
        const batch = missing.slice(i, i + CHUNK);
        await Promise.all(batch.map((tag) => db.collection('tag_library').add({
          data: {
            code: tag.code,
            name: tag.name,
            dimension: tag.dimension,
            taboo: !!tag.taboo,
            createdAt: db.serverDate()
          }
        })));
        inserted += batch.length;
      }

      return {
        code: 0,
        data: { total: SEED_TAGS.length, inserted, updated, latencyMs: Date.now() - started },
        message: '标签种子导入完成',
        meta: META
      };
    } catch (e) {
      return {
        code: 1,
        data: null,
        message: '导入失败：' + (e.errMsg || e.message) + '（若为超时，请把函数超时时间调到 20~60 秒）',
        meta: META
      };
    }
  }

  // list
  try {
    const res = await db.collection('tag_library').limit(1000).get();
    return { code: 0, data: res.data, message: 'ok', meta: META };
  } catch (e) {
    return { code: 1, data: [], message: e.errMsg || e.message, meta: META };
  }
};
