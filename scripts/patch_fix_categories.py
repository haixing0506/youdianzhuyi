# -*- coding: utf-8 -*-
import io

p = 'cloudfunctions/initDatabase/index.js'
t = io.open(p, encoding='utf-8').read()
ok = 0

# 1) 给 12 个景点补 cat 字段（分类名）
CAT_MAP = {
    '广州塔': '夜景地标',
    '沙面岛': '历史人文',
    '陈家祠': '历史人文',
    '越秀公园': '自然风光',
    '白云山': '自然风光',
    '北京路步行街': '美食街区',
    '上下九步行街': '美食街区',
    '珠江夜游': '夜景地标',
    '广东省博物馆': '历史人文',
    '石室圣心大教堂': '历史人文',
    '中山纪念堂': '历史人文',
    '岭南印象园': '历史人文',
}
for name, cat in CAT_MAP.items():
    old = "name: '%s', city: '广州'," % name
    new = "name: '%s', cat: '%s', city: '广州'," % (name, cat)
    if old in t:
        t = t.replace(old, new, 1); ok += 1
    else:
        print('MISS cat', name)

# 2) upsertSpots 接收分类映射
old = 'async function upsertSpots() {'
new = 'async function upsertSpots(catMap) {'
if old in t: t = t.replace(old, new, 1); ok += 1
else: print('MISS signature')

old = "      name: s.name, categoryId: '', city: s.city, address: s.address,"
new = "      name: s.name, categoryId: (catMap && catMap[s.cat]) || '', city: s.city, address: s.address,"
if old in t: t = t.replace(old, new, 1); ok += 1
else: print('MISS spot categoryId')

# 3) 分类写入后构建 name -> _id 映射
old = """      content.push(await seedIfEmpty('banners', ["""
new = """      // 构建 分类名 → _id 映射（供景点/美食写 categoryId）
      const catMap = {};
      try {
        const catRes = await db.collection('categories').limit(20).get();
        catRes.data.forEach((c) => { catMap[c.name] = c._id; });
      } catch (e) { /* ignore */ }

      content.push(await seedIfEmpty('banners', ["""
if old in t: t = t.replace(old, new, 1); ok += 1
else: print('MISS catMap insert')

# 4) 调用处传参
old = 'const spots = await upsertSpots();'
new = 'const spots = await upsertSpots(catMap);'
if old in t: t = t.replace(old, new, 1); ok += 1
else: print('MISS call')

# 5) 美食归到「美食街区」
old = "        name: f.name, shopName: f.shopName, categoryId: '', city: f.city,"
new = "        name: f.name, shopName: f.shopName, categoryId: (catMap && catMap['美食街区']) || '', city: f.city,"
if old in t: t = t.replace(old, new, 1); ok += 1
else: print('MISS food categoryId')

io.open(p, 'w', encoding='utf-8').write(t)
print('initDatabase applied %d' % ok)
