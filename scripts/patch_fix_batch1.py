# -*- coding: utf-8 -*-
import io

def patch(path, pairs):
    t = io.open(path, encoding='utf-8').read()
    ok = 0
    for old, new in pairs:
        if old in t:
            t = t.replace(old, new, 1); ok += 1
        else:
            print('  MISS', path, '->', old[:50].replace('\n', ' '))
    io.open(path, 'w', encoding='utf-8').write(t)
    print('%-46s %d/%d' % (path, ok, len(pairs)))

# ============ 1) tagOptions：忌口码工具 ============
patch('utils/tagOptions.js', [
 ("module.exports = { ACT, THM, MOOD, TASTE, TIME, ALL, CODE_NAME, namesOf };",
  "const TABOO_CODES = TASTE.filter((t) => t.taboo).map((t) => t.code);\n\n"
  "// 从画像标签（可能是编码字符串或对象）里筛出忌口编码\n"
  "function tabooOf(list) {\n"
  "  const codes = (list || []).map((t) => ((t && t.code) ? t.code : t));\n"
  "  return TABOO_CODES.filter((c) => codes.indexOf(c) > -1);\n"
  "}\n\n"
  "module.exports = { ACT, THM, MOOD, TASTE, TIME, ALL, CODE_NAME, namesOf, TABOO_CODES, tabooOf };")
])

# ============ 2) 首页：分类筛选 + 忌口码 + 事件名 ============
patch('pages/home/home.js', [
 ("const { ensureLogin } = require('../../utils/auth');",
  "const { ensureLogin } = require('../../utils/auth');\nconst { tabooOf } = require('../../utils/tagOptions');"),
 ("    intentVisible: false, tabooActive: [], imgErr: {}",
  "    intentVisible: false, tabooActive: [], imgErr: {}, activeCat: ''"),
 ("    const tags = getApp().globalData.profileTags || [];\n    const taboo = tags.filter(t => t.taboo);",
  "    const taboo = tabooOf(getApp().globalData.profileTags || []);"),
 ("        page, size: 10, tabooTags: this.data.tabooActive.map(t => t.code)",
  "        page, size: 10, tabooTags: this.data.tabooActive,\n        categoryId: this.data.activeCat || undefined"),
 ("  onCatTap(e) {\n    const id = e.currentTarget.dataset.id;\n    wx.navigateTo({ url: '/pages/foodList/foodList?categoryId=' + id });\n  },",
  "  // 分类改为「就地筛选景点」，再点一次取消筛选\n  onCatTap(e) {\n    const id = e.currentTarget.dataset.id || '';\n    const next = this.data.activeCat === id ? '' : id;\n    this.setData({ activeCat: next, list: [], page: 1, hasMore: true });\n    this.loadAttractions(true);\n  },")
])

patch('pages/home/home.wxml', [
 ('<view class="cat-item" wx:for="{{categories}}" wx:key="_id" bindtap="onCatTap" data-id="{{item._id}}">',
  '<view class="cat-item {{activeCat === item._id ? \'cat-on\' : \'\'}}" wx:for="{{categories}}" wx:key="_id" bindtap="onCatTap" data-id="{{item._id}}">'),
 ('<intent-picker visible="{{intentVisible}}" bind:confirm="onIntentConfirm" bind:cancel="onIntentCancel" />',
  '<intent-picker visible="{{intentVisible}}" bind:confirm="onIntentConfirm" bind:close="onIntentCancel" />')
])

patch('pages/home/home.wxss', [
 ('.cat-name { font-size:24rpx; color:#55606e; margin-top:8rpx; }',
  '.cat-name { font-size:24rpx; color:#55606e; margin-top:8rpx; }\n'
  '.cat-on .cat-name { color:#13b5a6; font-weight:600; }\n'
  '.cat-on .cat-ico { transform:scale(1.12); }')
])

# ============ 3) 美食页：忌口码来源修正 ============
patch('pages/foodList/foodList.js', [
 ("const { namesOf } = require('../../utils/tagOptions');",
  "const { namesOf, tabooOf } = require('../../utils/tagOptions');"),
 ("    const tags = getApp().globalData.profileTags || [];\n    const taboo = tags.filter(t => t.taboo).map(t => t.code);",
  "    const taboo = tabooOf(getApp().globalData.profileTags || []);")
])

# ============ 4) 推荐页：事件名对齐 ============
patch('pages/recommend/recommend.wxml', [
 ('bind:confirm="onIntentConfirm" bind:cancel="onIntentCancel"',
  'bind:confirm="onIntentConfirm" bind:close="onIntentCancel"')
])

# ============ 5) intentPicker：声明 scene 属性 ============
patch('components/intentPicker/intentPicker.js', [
 ("    visible: { type: Boolean, value: false }",
  "    visible: { type: Boolean, value: false },\n    scene: { type: String, value: 'home' }")
])

# ============ 6) getAttractions：忌口服务端兜底 ============
patch('cloudfunctions/getAttractions/index.js', [
 ("exports.main = async (event) => {",
  """// 服务端兜底：客户端没传忌口时，自己从画像+标签库推导
async function deriveTaboo(openid) {
  try {
    const pr = await db.collection('user_profiles').where({ openid }).limit(1).get();
    if (!pr.data.length) return [];
    const picked = Object.keys(pr.data[0].tagWeights || {});
    if (!picked.length) return [];
    const tr = await db.collection('tag_library').where({ taboo: true }).limit(100).get();
    return tr.data.map((t) => t.code).filter((c) => picked.indexOf(c) > -1);
  } catch (e) { return []; }
}

exports.main = async (event) => {"""),
 ("  const { categoryId, city, page = 1, size = 10, tabooTags = [] } = event;",
  "  const { categoryId, city, page = 1, size = 10, tabooTags = [] } = event;\n  const openid = cloud.getWXContext().OPENID;\n  let tb = Array.isArray(tabooTags) ? tabooTags.slice() : [];\n  if (!tb.length && openid) tb = await deriveTaboo(openid);"),
 ("    if (Array.isArray(tabooTags) && tabooTags.length) {\n      list = list.filter(a => !a.tags || !a.tags.some(t => tabooTags.includes(t)));\n    }",
  "    if (tb.length) {\n      list = list.filter(a => !a.tags || !a.tags.some(t => tb.includes(t)));\n    }")
])

# ============ 7) getFoods：忌口服务端兜底 ============
patch('cloudfunctions/getFoods/index.js', [
 ("exports.main = async (event) => {",
  """// 服务端兜底：客户端没传忌口时，自己从画像+标签库推导
async function deriveTaboo(openid) {
  try {
    const pr = await db.collection('user_profiles').where({ openid }).limit(1).get();
    if (!pr.data.length) return [];
    const picked = Object.keys(pr.data[0].tagWeights || {});
    if (!picked.length) return [];
    const tr = await db.collection('tag_library').where({ taboo: true }).limit(100).get();
    return tr.data.map((t) => t.code).filter((c) => picked.indexOf(c) > -1);
  } catch (e) { return []; }
}

exports.main = async (event) => {"""),
 ("  const { id, categoryId, city, page = 1, size = 10, tabooTags = [] } = event;",
  "  const { id, categoryId, city, page = 1, size = 10, tabooTags = [] } = event;\n  const openid = cloud.getWXContext().OPENID;\n  let tb = Array.isArray(tabooTags) ? tabooTags.slice() : [];\n  if (!tb.length && openid) tb = await deriveTaboo(openid);"),
 ("    if (Array.isArray(tabooTags) && tabooTags.length) {\n      list = list.filter(f => !f.tags || !f.tags.some(t => tabooTags.includes(t)));\n    }",
  "    if (tb.length) {\n      list = list.filter(f => !f.tags || !f.tags.some(t => tb.includes(t)));\n    }")
])

# ============ 8) getAttractionDetail：返回收藏/点赞态 ============
patch('cloudfunctions/getAttractionDetail/index.js', [
 ("    const cRes = await db.collection('comments')",
  """    // 当前用户的收藏 / 点赞状态
    const openid = cloud.getWXContext().OPENID;
    let isCollected = false;
    let isLiked = false;
    if (openid) {
      const col = await db.collection('collections')
        .where({ openid, targetType: 'attraction', targetId: id }).count();
      const lik = await db.collection('likes')
        .where({ openid, targetType: 'attraction', targetId: id }).count();
      isCollected = col.total > 0;
      isLiked = lik.total > 0;
    }

    const cRes = await db.collection('comments')"""),
 ("      data: { attraction, tags, commentCount: cRes.total, comments: comRes.data },",
  "      data: { attraction, tags, commentCount: cRes.total, comments: comRes.data, isCollected, isLiked },")
])

# ============ 9) 详情页：初始化收藏/点赞态 ============
patch('pages/spotDetail/spotDetail.js', [
 ("        comments: d.comments || [], loading: false,",
  "        comments: d.comments || [], loading: false,\n        collected: !!d.isCollected, liked: !!d.isLiked,")
])

print('DONE')
