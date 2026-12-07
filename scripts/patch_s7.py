# -*- coding: utf-8 -*-
import io

ROOT = '.'

def patch(path, pairs):
    t = io.open(path, encoding='utf-8').read()
    ok = 0
    for old, new in pairs:
        if old in t:
            t = t.replace(old, new, 1)
            ok += 1
        else:
            print('  MISS ->', old[:40].replace('\n', ' '))
    io.open(path, 'w', encoding='utf-8').write(t)
    print(path, 'applied', ok, '/', len(pairs))

common = [
 ('const { city = \'\', limit = 100, topN = 10 } = opts || {};',
  'const { city = \'\', limit = 100, topN = 10, excludeIds = [] } = opts || {};'),

 ('''  // 忌口：标签库 taboo=true ∩ 用户已选
  let tabooTags = [];
  try {
    const tr = await db.collection('tag_library').where({ taboo: true }).limit(100).get();
    const tabooCodes = tr.data.map((t) => t.code);
    tabooTags = tabooCodes.filter((c) => profileWeights[c] !== undefined);
  } catch (e) { /* ignore */ }''',
  '''  // 标签字典（编码→中文名）+ 忌口集合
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
  } catch (e) { /* ignore */ }'''),

 ('''  let s = 0.45 * sInt + 0.30 * sProf + 0.15 * sCtx + 0.10 * sSem;
  if (ctx.repeatPenalty) s -= 0.3;
  return s;''',
  '''  let s = 0.45 * sInt + 0.30 * sProf + 0.15 * sCtx + 0.10 * sSem;
  if (ctx.repeatPenalty) s -= 0.3;
  if (ctx.excludeIds && ctx.excludeIds.indexOf(item._id) > -1) s -= 0.35; // 换一批软惩罚
  s += Math.random() * 0.05; // 微小扰动，避免同分永远同序
  return s;'''),

 ('''    repeatPenalty: false
  };''',
  '''    repeatPenalty: false,
    excludeIds
  };'''),

 ('''    return Object.assign(item, {
      score: Math.round(s * 1000) / 1000,
      matched: tags.filter((t) => intentTags.indexOf(t) > -1 || profileTags.indexOf(t) > -1)
    });''',
  '''    const matched = tags.filter((t) => intentTags.indexOf(t) > -1 || profileTags.indexOf(t) > -1);
    return Object.assign(item, {
      score: Math.round(s * 1000) / 1000,
      matched,
      tagNames: tags.map((c) => codeName[c] || c).slice(0, 4)
    });'''),

 ('''  out.tabooTags = tabooTags;
  return out;''',
  '''  out.tabooTags = tabooTags;
  out.codeName = codeName;
  return out;'''),
]

patch('cloudfunctions/recommendFallback/index.js', common + [
 ('''  const { city = '', topN = 10 } = event || {};''',
  '''  const { city = '', topN = 10, excludeIds = [] } = event || {};'''),
 ('''  const r = await buildRanked(openid, { city, topN });''',
  '''  const r = await buildRanked(openid, { city, topN, excludeIds });'''),
 ('''    tags: x.tags, score: x.score,
    reason: x.matched.length ? '与你偏好的「' + x.matched.slice(0, 2).join('、') + '」契合' : '高分热门推荐\'''',
  '''    tags: x.tags, tagNames: x.tagNames, score: x.score,
    reason: x.matched.length
      ? '与你偏好的「' + x.matched.slice(0, 2).map((c) => r.codeName[c] || c).join('、') + '」契合'
      : '高分热门推荐\''''),
])

patch('cloudfunctions/recommendRefresh/index.js', common + [
 ('''  const { scene = 'recommend', city = '', topN = 10 } = event || {};''',
  '''  const { scene = 'recommend', city = '', topN = 10, excludeIds = [] } = event || {};'''),
 ('''  const r = await buildRanked(openid, { city, topN });''',
  '''  const r = await buildRanked(openid, { city, topN, excludeIds });'''),
 ('''    tags: x.tags, score: x.score,
    reason: x.matched.length ? '偏好的「' + x.matched.slice(0, 2).join('、') + '」' : '热门\'''',
  '''    tags: x.tags, tagNames: x.tagNames, score: x.score,
    reason: x.matched.length
      ? '偏好的「' + x.matched.slice(0, 2).map((c) => r.codeName[c] || c).join('、') + '」'
      : '热门\''''),
])

patch('cloudfunctions/rerankLive/index.js', common + [
 ('''  const { city = '', topN = 8 } = event || {};''',
  '''  const { city = '', topN = 8, excludeIds = [] } = event || {};'''),
 ('''  const base = await buildRanked(openid, { city, topN: 20 });''',
  '''  const base = await buildRanked(openid, { city, topN: 20, excludeIds });'''),
 ('''    tags: x.tags, score: x.score,
    reason: reason || (x.matched.length ? '偏好的「' + x.matched.slice(0, 2).join('、') + '」' : '高分热门')''',
  '''    tags: x.tags, tagNames: x.tagNames, score: x.score,
    reason: reason || (x.matched.length
      ? '偏好的「' + x.matched.slice(0, 2).map((c) => (base.codeName && base.codeName[c]) || c).join('、') + '」'
      : '高分热门')'''),
])

print('PATCH DONE')
