// cloudfunctions/initDatabase/index.js
// S2 一键初始化：创建 23 集合 + 灌入 12 个演示景点 + 演示美食 + 全量 poi_tags
//
// 用法（云开发控制台 → 云函数 → initDatabase → 云端测试）：
//   { "action": "all" }    建集合 + 灌/补演示数据（默认）
//   { "action": "init" }   只建集合
//   { "action": "seed" }   只灌/补演示数据
//   { "action": "sync" }   只同步景点内容（图片/标签/描述按 name 覆盖更新）
//
// 说明：
// - 幂等：集合已存在跳过；景点按 name 去重（已存在则更新内容，不重复插入）
// - 图片：全部取自 Wikimedia Commons，文件标题含景点名，可追溯；答辩前可换实拍图
// - 索引无法通过 SDK 创建，仍需按 database/S2建库清单.md 手动建
const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();

const META = { level: 'local', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

const COLLECTIONS = [
  'users', 'categories', 'attractions', 'foods', 'comments', 'collections', 'likes', 'routes',
  'browseHistory', 'searchHistory', 'feedbacks', 'banners',
  'tag_library', 'poi_tags',
  'user_profiles', 'intent_sessions',
  'ai_recommend_pool', 'ai_plans', 'knowledge_chunks', 'llm_call_logs', 'prompt_templates',
  'waypoints', 'waypoint_packs'
];

// 图片来自 Wikimedia Commons（Special:FilePath 会 302 到实际缩略图，width 控制体积）
// 本地图片目录（assets/spots/），文件名见该目录 README；不依赖外网，答辩断网也能显示
const IMG = '/assets/spots/';

const SPOTS = [
  {
    name: '广州塔', cat: '夜景地标', city: '广州', address: '海珠区阅江西路222号',
    location: { latitude: 23.1066, longitude: 113.3245 },
    image: IMG + 'guangzhou-tower.jpg',
    credit: 'Wikimedia Commons · Canton Tower 20241027.jpg',
    ticketPrice: 150, openHours: '09:30-22:30', rating: 4.8,
    tags: ['ACT.11', 'ACT.08', 'THM.02'],
    desc: '广州地标「小蛮腰」，登塔可俯瞰珠江两岸，夜景尤佳。'
  },
  {
    name: '沙面岛', cat: '历史人文', city: '广州', address: '荔湾区沙面南街',
    location: { latitude: 23.1080, longitude: 113.2410 },
    image: IMG + 'shamian.jpg',
    credit: 'Wikimedia Commons · Shamian 001.jpg',
    ticketPrice: 0, openHours: '全天', rating: 4.6,
    tags: ['ACT.03', 'THM.02', 'MOOD.06'],
    desc: '欧陆风情建筑群，梧桐夹道，适合散步与拍照。'
  },
  {
    name: '陈家祠', cat: '历史人文', city: '广州', address: '荔湾区中山七路恩龙里34号',
    location: { latitude: 23.1290, longitude: 113.2460 },
    image: IMG + 'chen-clan.jpg',
    credit: 'Wikimedia Commons · Chen Clan Ancestral Hall 2025.06 04.jpg',
    ticketPrice: 10, openHours: '08:30-17:30', rating: 4.7,
    tags: ['ACT.07', 'THM.03'],
    desc: '岭南建筑艺术代表，木雕、砖雕、灰塑工艺精湛。'
  },
  {
    name: '越秀公园', cat: '自然风光', city: '广州', address: '越秀区解放北路988号',
    location: { latitude: 23.1400, longitude: 113.2640 },
    image: IMG + 'yuexiu-park.jpg',
    credit: 'Wikimedia Commons · 20260120 Five-ram statue.jpg',
    ticketPrice: 0, openHours: '06:00-22:00', rating: 4.5,
    tags: ['ACT.05', 'THM.01'],
    desc: '羊城起源地，五羊石像所在，园内绿荫步道适合亲子。'
  },
  {
    name: '白云山', cat: '自然风光', city: '广州', address: '白云区广园中路801号',
    location: { latitude: 23.1830, longitude: 113.2960 },
    image: IMG + 'baiyun-mountain.jpg',
    credit: 'Wikimedia Commons · Guangzhou Baiyun Mountain 20230515.150422.jpg',
    ticketPrice: 5, openHours: '06:00-21:00', rating: 4.6,
    tags: ['ACT.01', 'THM.07'],
    desc: '城中山林，登摩星岭可俯瞰全城，徒步与观景皆宜。'
  },
  {
    name: '北京路步行街', cat: '美食街区', city: '广州', address: '越秀区北京路',
    location: { latitude: 23.1250, longitude: 113.2700 },
    image: IMG + 'beijing-road.jpg',
    credit: 'Wikimedia Commons · 20250222 Street scene of Beijing Road 03.jpg',
    ticketPrice: 0, openHours: '全天', rating: 4.4,
    tags: ['ACT.09', 'ACT.04', 'THM.11'],
    desc: '千年古道叠加现代商圈，购物与小吃密集。'
  },
  {
    name: '上下九步行街', cat: '美食街区', city: '广州', address: '荔湾区上下九路',
    location: { latitude: 23.1180, longitude: 113.2450 },
    image: IMG + 'shangxiajiu.jpg',
    credit: 'Wikimedia Commons · Shangxiajiu Pedestrian Street Guangzhou 2026 dllu.jpg',
    ticketPrice: 0, openHours: '全天', rating: 4.3,
    tags: ['ACT.04', 'THM.11', 'MOOD.07'],
    desc: '西关骑楼老街，老字号小吃与市井烟火气。'
  },
  {
    name: '珠江夜游', cat: '夜景地标', city: '广州', address: '越秀区沿江码头（天字码头等）',
    location: { latitude: 23.1100, longitude: 113.3100 },
    image: IMG + 'pearl-river.jpg',
    credit: 'Wikimedia Commons · The beautiful night scene near the Pearl River in Guangzhou, China.jpg',
    ticketPrice: 98, openHours: '18:30-22:00', rating: 4.7,
    tags: ['ACT.08', 'MOOD.05'],
    desc: '乘船夜游珠江，两岸灯光与广州塔同框。'
  },
  {
    name: '广东省博物馆', cat: '历史人文', city: '广州', address: '天河区珠江东路2号',
    location: { latitude: 23.1180, longitude: 113.3210 },
    image: IMG + 'guangdong-museum.jpg',
    credit: 'Wikimedia Commons · New Guangdong Provincial Museum overview.JPG',
    ticketPrice: 0, openHours: '09:00-17:00（周一闭馆）', rating: 4.6,
    tags: ['THM.02', 'ACT.05'],
    desc: '免费预约入馆，岭南文化与自然标本馆藏丰富。'
  },
  {
    name: '石室圣心大教堂', cat: '历史人文', city: '广州', address: '越秀区一德路56号',
    location: { latitude: 23.1170, longitude: 113.2560 },
    image: IMG + 'sacred-heart.jpg',
    credit: 'Wikimedia Commons · Sacred Heart Cathedral Guangzhou front facade 2026 dllu.jpg',
    ticketPrice: 0, openHours: '08:30-17:30', rating: 4.7,
    tags: ['ACT.03', 'THM.03'],
    desc: '全花岗岩哥特式教堂，双尖塔与彩色玻璃窗是出片点。'
  },
  {
    name: '中山纪念堂', cat: '历史人文', city: '广州', address: '越秀区东风中路259号',
    location: { latitude: 23.1350, longitude: 113.2650 },
    image: IMG + 'sun-yat-sen-hall.jpg',
    credit: 'Wikimedia Commons · Guangzhou Yuexiu Zhongshan Jinian Tang 2024-09-19 14.55.41.jpg',
    ticketPrice: 10, openHours: '08:00-18:00', rating: 4.5,
    tags: ['THM.03', 'ACT.07'],
    desc: '八角形宫殿式建筑，蓝琉璃瓦与木棉古树相映。'
  },
  {
    name: '岭南印象园', cat: '历史人文', city: '广州', address: '番禺区大学城外环西路',
    location: { latitude: 23.0530, longitude: 113.4210 },
    image: IMG + 'lingnan-impression.jpg',
    credit: 'Wikimedia Commons · LingNaamJanZoengJyun.jpg',
    ticketPrice: 54, openHours: '09:00-17:00', rating: 4.2,
    tags: ['THM.08', 'ACT.05', 'MOOD.03'],
    desc: '复原岭南水乡街巷，镬耳墙、趟栊门与民俗表演。'
  }
];

const FOODS = [
  {
    name: '白切鸡', shopName: '老西关食堂', city: '广州',
    location: { latitude: 23.1250, longitude: 113.2500 },
    image: 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=800',
    priceLevel: '40-60', rating: 4.6, tags: ['TASTE.13'],
    desc: '皮爽肉滑，粤菜经典（蘸料含海鲜成分，忌海鲜者慎选）。'
  },
  {
    name: '竹升面', shopName: '西关面家', city: '广州',
    location: { latitude: 23.1180, longitude: 113.2450 },
    image: 'https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=800',
    priceLevel: '20-35', rating: 4.5, tags: ['TASTE.12'],
    desc: '全蛋竹升压制，爽弹带碱香，汤底微辣。'
  }
];

function errText(e) {
  return String((e && (e.errMsg || e.message)) || '');
}

async function ensureCollection(name) {
  try {
    await db.createCollection(name);
    return 'created';
  } catch (e) {
    const m = errText(e).toLowerCase();
    if (m.indexOf('exist') > -1 || m.indexOf('-501001') > -1) return 'exists';
    return 'fail: ' + errText(e);
  }
}

async function seedIfEmpty(name, rows) {
  const c = await db.collection(name).count();
  if (c.total > 0) return { collection: name, skipped: c.total };
  for (const r of rows) {
    await db.collection(name).add({ data: r });
  }
  return { collection: name, inserted: rows.length };
}

// 景点按 name 幂等 upsert：已存在则更新图片/标签/描述/坐标
async function upsertSpots(catMap) {
  let inserted = 0;
  let updated = 0;
  const idByName = {};
  const existing = await db.collection('attractions').limit(200).get();
  const byName = {};
  existing.data.forEach((a) => { byName[a.name] = a; });

  for (const s of SPOTS) {
    const data = {
      name: s.name, categoryId: (catMap && catMap[s.cat]) || '', city: s.city, address: s.address,
      location: s.location, images: [s.image], imageCredit: s.credit,
      ticketPrice: s.ticketPrice, openHours: s.openHours, rating: s.rating,
      status: 'online', tags: s.tags, desc: s.desc
    };
    if (byName[s.name]) {
      await db.collection('attractions').doc(byName[s.name]._id).update({ data });
      idByName[s.name] = byName[s.name]._id;
      updated += 1;
    } else {
      const add = await db.collection('attractions').add({
        data: Object.assign({ createdAt: db.serverDate() }, data)
      });
      idByName[s.name] = add._id;
      inserted += 1;
    }
  }
  return { inserted, updated, idByName };
}

// 按 name 找到景点 id 后补 poi_tags（已存在同 tag 则跳过）
async function ensurePoiTags(idByName) {
  let inserted = 0;
  let skipped = 0;
  for (const s of SPOTS) {
    const poiId = idByName[s.name];
    if (!poiId) continue;
    const have = await db.collection('poi_tags')
      .where({ poiType: 'attraction', poiId }).limit(50).get();
    const haveCodes = new Set(have.data.map((t) => t.tagCode));
    for (const code of s.tags) {
      if (haveCodes.has(code)) { skipped += 1; continue; }
      await db.collection('poi_tags').add({
        data: { poiType: 'attraction', poiId, tagCode: code, confirmed: true, source: 'human', weight: 1 }
      });
      inserted += 1;
    }
  }
  return { inserted, skipped };
}

exports.main = async (event) => {
  const { action = 'all' } = event;
  const started = Date.now();
  try {
    let collections = [];
    if (action === 'all' || action === 'init' || action === 'seed' || action === 'sync') {
      for (const name of COLLECTIONS) {
        collections.push({ name, result: await ensureCollection(name) });
      }
    }

    const content = [];
    if (action === 'all' || action === 'seed' || action === 'sync') {
      content.push(await seedIfEmpty('categories', [
        { name: '自然风光', icon: '🏞', sort: 1, status: 'online' },
        { name: '历史人文', icon: '🏛', sort: 2, status: 'online' },
        { name: '主题乐园', icon: '🎢', sort: 3, status: 'online' },
        { name: '美食街区', icon: '🍜', sort: 4, status: 'online' },
        { name: '夜景地标', icon: '🌃', sort: 5, status: 'online' }
      ]));
      // 构建 分类名 → _id 映射（供景点/美食写 categoryId）
      const catMap = {};
      try {
        const catRes = await db.collection('categories').limit(20).get();
        catRes.data.forEach((c) => { catMap[c.name] = c._id; });
      } catch (e) { /* ignore */ }

      content.push(await seedIfEmpty('banners', [
        { image: SPOTS[0].image, link: '/pages/foodList/foodList', sort: 1, status: 'online' },
        { image: SPOTS[7].image, link: '/pages/search/search', sort: 2, status: 'online' }
      ]));

      const spots = await upsertSpots(catMap);
      content.push({ collection: 'attractions', inserted: spots.inserted, updated: spots.updated, total: SPOTS.length });

      content.push(await seedIfEmpty('foods', FOODS.map((f) => ({
        name: f.name, shopName: f.shopName, categoryId: (catMap && catMap['美食街区']) || '', city: f.city,
        location: f.location, images: [f.image], priceLevel: f.priceLevel,
        rating: f.rating, status: 'online', tags: f.tags, desc: f.desc
      }))));

      const tagCount = await db.collection('tag_library').count();
      if (tagCount.total === 0) {
        content.push({ collection: 'poi_tags', note: 'tag_library 为空，先跑 adminTagOps(action=seed) 后再执行 sync' });
      } else {
        const pt = await ensurePoiTags(spots.idByName);
        content.push({ collection: 'poi_tags', inserted: pt.inserted, skipped: pt.skipped });
      }
    }

    const created = collections.filter((c) => c.result === 'created').length;
    const failed = collections.filter((c) => String(c.result).indexOf('fail') === 0);
    return {
      code: failed.length ? 1 : 0,
      data: {
        collections,
        summary: {
          total: COLLECTIONS.length, created,
          exists: collections.length - created - failed.length,
          failed: failed.length
        },
        content,
        latencyMs: Date.now() - started
      },
      message: failed.length ? '部分集合创建失败，详见 data.collections' : '数据库初始化/同步完成',
      meta: META
    };
  } catch (e) {
    return { code: 1, data: null, message: '初始化失败：' + errText(e) + '（若超时请把函数超时调到 60 秒）', meta: META };
  }
};
