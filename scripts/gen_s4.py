# -*- coding: utf-8 -*-
# 生成 S4 内容消费闭环：5 页面四件套 + 10 云函数
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def w(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(content)
    print('WROTE', rel)

PKG = '''{
  "name": "fn",
  "version": "1.0.0",
  "description": "游点主意云函数",
  "main": "index.js",
  "dependencies": {
    "wx-server-sdk": "~2.6.3"
  }
}
'''

HEAD = ("const cloud = require('wx-server-sdk');\n"
        "cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });\n"
        "const db = cloud.database();\n"
        "const _ = db.command;\n\n")

# ---------------- 云函数 ----------------
def cf(name, body):
    w('cloudfunctions/%s/index.js' % name, HEAD + body)
    w('cloudfunctions/%s/package.json' % name, PKG)

cf('getBanners', '''exports.main = async () => {
  try {
    const res = await db.collection('banners')
      .where({ status: 'online' })
      .orderBy('sort', 'asc')
      .limit(10)
      .get();
    return { code: 0, data: res.data, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: [], message: e.message, meta: {} };
  }
};
''')

cf('getCategories', '''exports.main = async () => {
  try {
    const res = await db.collection('categories')
      .where({ status: 'online' })
      .orderBy('sort', 'asc')
      .limit(20)
      .get();
    return { code: 0, data: res.data, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: [], message: e.message, meta: {} };
  }
};
''')

cf('getAttractions', '''exports.main = async (event) => {
  const { categoryId, city, page = 1, size = 10, tabooTags = [] } = event;
  const where = { status: 'online' };
  if (categoryId) where.categoryId = categoryId;
  if (city) where.city = city;
  try {
    const res = await db.collection('attractions')
      .where(where)
      .orderBy('rating', 'desc')
      .skip((page - 1) * size)
      .limit(size)
      .get();
    const total = await db.collection('attractions').where(where).count();
    // 忌口过滤（美食/景点通用兜底）
    let list = res.data;
    if (Array.isArray(tabooTags) && tabooTags.length) {
      list = list.filter(a => !a.tags || !a.tags.some(t => tabooTags.includes(t)));
    }
    return {
      code: 0,
      data: { list, hasMore: page * size < total.total, total: total.total },
      message: 'ok', meta: {}
    };
  } catch (e) {
    return { code: 1, data: { list: [], hasMore: false, total: 0 }, message: e.message, meta: {} };
  }
};
''')

cf('getAttractionDetail', '''exports.main = async (event) => {
  const { id } = event;
  if (!id) return { code: 1, data: null, message: '缺少 id', meta: {} };
  try {
    const aRes = await db.collection('attractions').doc(id).get();
    const attraction = aRes.data;
    const tagRes = await db.collection('poi_tags')
      .where({ poiType: 'attraction', poiId: id, confirmed: true })
      .get();
    const codes = tagRes.data.map(t => t.tagCode);
    let tags = [];
    if (codes.length) {
      const lib = await db.collection('tag_library').where({ code: _.in(codes) }).get();
      tags = lib.data;
    }
    const cRes = await db.collection('comments')
      .where({ attractionId: id, status: 'normal' })
      .count();
    return {
      code: 0,
      data: { attraction, tags, commentCount: cRes.total },
      message: 'ok', meta: {}
    };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
''')

cf('getFoods', '''exports.main = async (event) => {
  const { id, categoryId, city, page = 1, size = 10, tabooTags = [] } = event;
  if (id) {
    try {
      const fRes = await db.collection('foods').doc(id).get();
      const food = fRes.data;
      const tagRes = await db.collection('poi_tags')
        .where({ poiType: 'food', poiId: id, confirmed: true }).get();
      const codes = tagRes.data.map(t => t.tagCode);
      let tags = [];
      if (codes.length) {
        const lib = await db.collection('tag_library').where({ code: _.in(codes) }).get();
        tags = lib.data;
      }
      return { code: 0, data: { food, tags }, message: 'ok', meta: {} };
    } catch (e) { return { code: 1, data: null, message: e.message, meta: {} }; }
  }
  const where = { status: 'online' };
  if (categoryId) where.categoryId = categoryId;
  if (city) where.city = city;
  try {
    const res = await db.collection('foods')
      .where(where).orderBy('rating', 'desc')
      .skip((page - 1) * size).limit(size).get();
    let list = res.data;
    if (Array.isArray(tabooTags) && tabooTags.length) {
      list = list.filter(f => !f.tags || !f.tags.some(t => tabooTags.includes(t)));
    }
    const total = await db.collection('foods').where(where).count();
    return { code: 0, data: { list, hasMore: page * size < total.total, total: total.total }, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: { list: [], hasMore: false, total: 0 }, message: e.message, meta: {} };
  }
};
''')

cf('searchAttractions', '''exports.main = async (event) => {
  const { keyword = '', page = 1, size = 10 } = event;
  try {
    if (keyword) {
      const openid = cloud.getWXContext().OPENID;
      if (openid) {
        await db.collection('searchHistory').add({
          data: { openid, keyword, createTime: db.serverDate() }
        }).catch(() => {});
      }
      const res = await db.collection('attractions')
        .where({ status: 'online', name: db.RegExp({ regex: keyword, options: 'i' }) })
        .orderBy('rating', 'desc')
        .skip((page - 1) * size).limit(size).get();
      return { code: 0, data: { list: res.data, hasMore: res.data.length >= size }, message: 'ok', meta: {} };
    }
    return { code: 0, data: { list: [], hasMore: false }, message: '请输入关键词', meta: {} };
  } catch (e) {
    return { code: 1, data: { list: [], hasMore: false }, message: e.message, meta: {} };
  }
};
''')

cf('getHotKeywords', '''exports.main = async () => {
  const FALLBACK = ['广州塔', '美食', '亲子', '古镇', '夜景', '爬山', '博物馆', '海岛'];
  try {
    const agg = await db.collection('searchHistory')
      .aggregate()
      .group({ _id: '$keyword', count: _.aggregate.sum(1) })
      .sort({ count: -1 })
      .limit(8)
      .end();
    let list = agg.list.map(x => x._id);
    if (!list.length) list = FALLBACK;
    return { code: 0, data: list, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: FALLBACK, message: e.message, meta: {} };
  }
};
''')

cf('recordBrowse', '''exports.main = async (event) => {
  const { targetType, targetId } = event;
  if (!targetType || !targetId) return { code: 1, data: null, message: '参数缺失', meta: {} };
  try {
    const openid = cloud.getWXContext().OPENID;
    await db.collection('browseHistory').add({
      data: { openid, targetType, targetId, createTime: db.serverDate() }
    });
    return { code: 0, data: null, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
''')

def toggle_fn(name, coll, key):
    cf(name, '''exports.main = async (event) => {
  const { targetType, targetId } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !targetType || !targetId)
    return { code: 1, data: { %s: false }, message: '参数缺失', meta: {} };
  try {
    const col = db.collection('%s');
    const exist = await col.where({ openid, targetType, targetId }).get();
    if (exist.data.length) {
      await col.doc(exist.data[0]._id).remove();
      return { code: 0, data: { %s: false }, message: '已取消', meta: {} };
    }
    await col.add({ data: { openid, targetType, targetId, createTime: db.serverDate() } });
    return { code: 0, data: { %s: true }, message: '已添加', meta: {} };
  } catch (e) {
    return { code: 1, data: { %s: false }, message: e.message, meta: {} };
  }
};
''' % (key, coll, key, key, key))

toggle_fn('toggleCollect', 'collections', 'collected')
toggle_fn('toggleLike', 'likes', 'liked')

# ---------------- 页面 ----------------
# home
w('pages/home/home.js', '''const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');

Page({
  data: {
    banners: [], categories: [], list: [],
    page: 1, hasMore: true, loading: false,
    intentVisible: false, tabooActive: []
  },

  onLoad() {
    this.loadBanners();
    this.loadCategories();
    this.loadAttractions(true);
  },

  onShow() {
    if (!getApp().globalData.openid) {
      ensureLogin().then(() => this.refreshTaboo()).catch(() => {});
    } else {
      this.refreshTaboo();
    }
  },

  refreshTaboo() {
    const tags = getApp().globalData.profileTags || [];
    const taboo = tags.filter(t => t.taboo);
    if (taboo.length !== this.data.tabooActive.length) {
      this.setData({ tabooActive: taboo });
    }
  },

  async loadBanners() {
    try { const r = await callFunction('getBanners', {}); this.setData({ banners: r.data || [] }); } catch (e) {}
  },

  async loadCategories() {
    try { const r = await callFunction('getCategories', {}); this.setData({ categories: r.data || [] }); } catch (e) {}
  },

  async loadAttractions(reset) {
    if (this.data.loading) return;
    const page = reset ? 1 : this.data.page;
    this.setData({ loading: true });
    try {
      const r = await callFunction('getAttractions', {
        page, size: 10, tabooTags: this.data.tabooActive.map(t => t.code)
      });
      const d = r.data || { list: [], hasMore: false };
      const list = reset ? d.list : this.data.list.concat(d.list);
      this.setData({ list, hasMore: d.hasMore, page: page + 1, loading: false });
    } catch (e) { this.setData({ loading: false }); }
  },

  onReachBottom() { if (this.data.hasMore) this.loadAttractions(false); },

  onSearchTap() { wx.navigateTo({ url: '/pages/search/search' }); },
  onBannerTap(e) {
    const link = e.currentTarget.dataset.link;
    if (link) wx.navigateTo({ url: link });
  },
  onCatTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/foodList/foodList?categoryId=' + id });
  },
  onItemTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/spotDetail/spotDetail?id=' + id });
  },
  onIntentTap() { this.setData({ intentVisible: true }); },
  onIntentConfirm() { this.setData({ intentVisible: false }); this.loadAttractions(true); },
  onIntentCancel() { this.setData({ intentVisible: false }); },
  goTab(e) { wx.switchTab({ url: e.currentTarget.dataset.url }); }
});
''')

w('pages/home/home.json', '''{
  "usingComponents": {
    "intent-picker": "/components/intentPicker/intentPicker"
  },
  "enablePullDownRefresh": false
}
''')

w('pages/home/home.wxml', '''<view class="home">
  <view class="search-bar" bindtap="onSearchTap">
    <view class="search-ico">🔍</view>
    <text class="search-ph">搜索景点 / 美食</text>
  </view>

  <swiper class="banner" wx:if="{{banners.length}}" indicator-dots autoplay circular indicator-active-color="#13b5a6">
    <swiper-item wx:for="{{banners}}" wx:key="_id" bindtap="onBannerTap" data-link="{{item.link}}">
      <image class="banner-img" src="{{item.image}}" mode="aspectFill" lazy-load />
    </swiper-item>
  </swiper>

  <view class="cat-grid" wx:if="{{categories.length}}">
    <view class="cat-item" wx:for="{{categories}}" wx:key="_id" bindtap="onCatTap" data-id="{{item._id}}">
      <view class="cat-ico">{{item.icon || '📍'}}</view>
      <text class="cat-name">{{item.name}}</text>
    </view>
  </view>

  <view class="sec-head">
    <text class="sec-title">精选目的地</text>
    <view class="intent-btn" bindtap="onIntentTap">今天想去 ▸</view>
  </view>

  <view class="waterfall">
    <view class="wf-col">
      <view class="spot-card" wx:for="{{list}}" wx:key="_id" wx:if="{{index % 2 === 0}}" bindtap="onItemTap" data-id="{{item._id}}">
        <image class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
        <view class="spot-info">
          <text class="spot-name">{{item.name}}</text>
          <text class="spot-city">{{item.city}}</text>
          <view class="spot-foot">
            <text class="spot-rate">★ {{item.rating}}</text>
            <text class="spot-price">{{item.ticketPrice ? '¥'+item.ticketPrice : '免费'}}</text>
          </view>
        </view>
      </view>
    </view>
    <view class="wf-col">
      <view class="spot-card" wx:for="{{list}}" wx:key="_id" wx:if="{{index % 2 === 1}}" bindtap="onItemTap" data-id="{{item._id}}">
        <image class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
        <view class="spot-info">
          <text class="spot-name">{{item.name}}</text>
          <text class="spot-city">{{item.city}}</text>
          <view class="spot-foot">
            <text class="spot-rate">★ {{item.rating}}</text>
            <text class="spot-price">{{item.ticketPrice ? '¥'+item.ticketPrice : '免费'}}</text>
          </view>
        </view>
      </view>
    </view>
  </view>

  <view class="load-more" wx:if="{{loading}}"><text>加载中...</text></view>
  <view class="load-more" wx:elif="{{!hasMore && list.length}}"><text>没有更多了</text></view>
  <view class="empty" wx:if="{{!list.length && !loading}}"><text>暂无数据，换个意图试试</text></view>

  <view class="tab-quick">
    <view class="tq-btn" bindtap="goTab" data-url="/pages/recommend/recommend">AI 推荐</view>
    <view class="tq-btn" bindtap="goTab" data-url="/pages/aiAssistant/aiAssistant">AI 助手</view>
  </view>

  <intent-picker visible="{{intentVisible}}" bind:confirm="onIntentConfirm" bind:cancel="onIntentCancel" />
</view>
''')

w('pages/home/home.wxss', '''.home { padding: 16rpx 24rpx 40rpx; }
.search-bar { display:flex; align-items:center; background:#fff; border-radius:40rpx; padding:18rpx 28rpx; box-shadow:0 4rpx 16rpx rgba(19,181,166,.08); }
.search-ico { font-size:28rpx; margin-right:12rpx; }
.search-ph { color:#9aa3b2; font-size:28rpx; }
.banner { height:300rpx; border-radius:20rpx; margin-top:20rpx; overflow:hidden; }
.banner-img { width:100%; height:100%; }
.cat-grid { display:flex; flex-wrap:wrap; margin-top:20rpx; }
.cat-item { width:20%; display:flex; flex-direction:column; align-items:center; margin:12rpx 0; }
.cat-ico { font-size:44rpx; }
.cat-name { font-size:24rpx; color:#55606e; margin-top:8rpx; }
.sec-head { display:flex; justify-content:space-between; align-items:center; margin:28rpx 0 16rpx; }
.sec-title { font-size:34rpx; font-weight:600; color:#1f2733; }
.intent-btn { font-size:26rpx; color:#13b5a6; background:rgba(19,181,166,.1); padding:8rpx 20rpx; border-radius:30rpx; }
.waterfall { display:flex; gap:16rpx; }
.wf-col { flex:1; }
.spot-card { background:#fff; border-radius:16rpx; overflow:hidden; margin-bottom:16rpx; box-shadow:0 4rpx 14rpx rgba(0,0,0,.05); }
.spot-img { width:100%; height:240rpx; background:#eef1f4; }
.spot-info { padding:14rpx 16rpx 18rpx; }
.spot-name { font-size:28rpx; font-weight:600; color:#1f2733; display:block; }
.spot-city { font-size:22rpx; color:#9aa3b2; display:block; margin-top:4rpx; }
.spot-foot { display:flex; justify-content:space-between; margin-top:10rpx; }
.spot-rate { font-size:24rpx; color:#ff9f43; }
.spot-price { font-size:24rpx; color:#13b5a6; font-weight:600; }
.load-more { text-align:center; color:#9aa3b2; font-size:24rpx; padding:20rpx; }
.empty { text-align:center; color:#9aa3b2; font-size:26rpx; padding:80rpx 0; }
.tab-quick { display:flex; gap:20rpx; margin-top:24rpx; }
.tq-btn { flex:1; text-align:center; background:linear-gradient(135deg,#7c5cff,#13b5a6); color:#fff; padding:18rpx; border-radius:40rpx; font-size:28rpx; }
''')

# spotDetail
w('pages/spotDetail/spotDetail.js', '''const { callFunction } = require('../../utils/request');

Page({
  data: {
    id: '', attraction: null, tags: [], commentCount: 0, loading: true,
    collected: false, liked: false, markers: [], latitude: 23.1291, longitude: 113.2644
  },

  onLoad(options) {
    const id = options.id || '';
    this.setData({ id });
    this.loadDetail(id);
  },

  async loadDetail(id) {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getAttractionDetail', { id });
      const d = r.data || {};
      const a = d.attraction || {};
      const loc = a.location || { latitude: 23.1291, longitude: 113.2644 };
      const markers = a.location ? [{
        id: 0, latitude: loc.latitude, longitude: loc.longitude,
        title: a.name, width: 32, height: 32
      }] : [];
      this.setData({
        attraction: a, tags: d.tags || [], commentCount: d.commentCount || 0,
        loading: false, latitude: loc.latitude, longitude: loc.longitude, markers
      });
      callFunction('recordBrowse', { targetType: 'attraction', targetId: id }, { showError: false }).catch(() => {});
    } catch (e) { this.setData({ loading: false }); }
  },

  async onCollectTap() {
    const r = await callFunction('toggleCollect', { targetType: 'attraction', targetId: this.data.id })
      .catch(() => ({ data: { collected: this.data.collected } }));
    this.setData({ collected: !!(r.data && r.data.collected) });
    wx.showToast({ title: this.data.collected ? '已收藏' : '已取消', icon: 'none' });
  },

  async onLikeTap() {
    const r = await callFunction('toggleLike', { targetType: 'attraction', targetId: this.data.id })
      .catch(() => ({ data: { liked: this.data.liked } }));
    this.setData({ liked: !!(r.data && r.data.liked) });
    wx.showToast({ title: this.data.liked ? '已点赞' : '已取消', icon: 'none' });
  },

  onShareAppMessage() {
    return { title: (this.data.attraction && this.data.attraction.name) || '游点主意', path: '/pages/spotDetail/spotDetail?id=' + this.data.id };
  }
});
''')

w('pages/spotDetail/spotDetail.json', '''{ "enablePullDownRefresh": false }''')

w('pages/spotDetail/spotDetail.wxml', '''<view class="detail" wx:if="{{attraction}}">
  <swiper class="gal" indicator-dots indicator-active-color="#13b5a6" wx:if="{{attraction.images.length}}">
    <swiper-item wx:for="{{attraction.images}}" wx:key="*this">
      <image class="gal-img" src="{{item}}" mode="aspectFill" lazy-load />
    </swiper-item>
  </swiper>
  <view class="d-head">
    <text class="d-name">{{attraction.name}}</text>
    <text class="d-city">{{attraction.city}} · {{attraction.address}}</text>
  </view>
  <view class="d-meta">
    <text class="d-rate">★ {{attraction.rating}}</text>
    <text class="d-price">{{attraction.ticketPrice ? '¥'+attraction.ticketPrice : '免费'}}</text>
    <text class="d-hours">{{attraction.openHours || '时间待定'}}</text>
  </view>

  <view class="map-wrap">
    <map class="d-map" latitude="{{latitude}}" longitude="{{longitude}}" markers="{{markers}}" scale="15" />
  </view>

  <view class="block">
    <text class="block-t">标签墙</text>
    <view class="tag-list">
      <text wx:for="{{tags}}" wx:key="code" class="tag {{item.taboo ? 'tag-taboo' : ''}}">{{item.name}}</text>
      <text wx:if="{{!tags.length}}" class="tag tag-empty">暂无标签</text>
    </view>
  </view>

  <view class="block">
    <text class="block-t">介绍</text>
    <text class="d-desc">{{attraction.desc || '暂无介绍'}}</text>
  </view>

  <view class="block">
    <text class="block-t">评论 ({{commentCount}})</text>
    <text class="d-desc">互动评论将在 S5 阶段接入</text>
  </view>

  <view class="bottom-bar safe-bottom">
    <view class="bb-btn {{collected ? 'bb-on' : ''}}" bindtap="onCollectTap">{{collected ? '已收藏' : '收藏'}}</view>
    <view class="bb-btn {{liked ? 'bb-on' : ''}}" bindtap="onLikeTap">{{liked ? '已点赞' : '点赞'}}</view>
  </view>
</view>
<view class="empty" wx:else><text>加载中...</text></view>
''')

w('pages/spotDetail/spotDetail.wxss', '''.detail { padding-bottom: 140rpx; }
.gal, .gal-img { width:100%; height:420rpx; }
.d-head { padding:24rpx; }
.d-name { font-size:40rpx; font-weight:700; color:#1f2733; display:block; }
.d-city { font-size:24rpx; color:#9aa3b2; margin-top:8rpx; display:block; }
.d-meta { display:flex; gap:24rpx; padding:0 24rpx 16rpx; }
.d-rate { color:#ff9f43; font-size:28rpx; }
.d-price { color:#13b5a6; font-size:28rpx; font-weight:600; }
.d-hours { color:#9aa3b2; font-size:24rpx; }
.map-wrap { padding:0 24rpx; }
.d-map { width:100%; height:320rpx; border-radius:16rpx; }
.block { padding:24rpx; }
.block-t { font-size:30rpx; font-weight:600; color:#1f2733; display:block; margin-bottom:16rpx; }
.tag-list { display:flex; flex-wrap:wrap; gap:12rpx; }
.tag { font-size:24rpx; color:#13b5a6; background:rgba(19,181,166,.1); padding:8rpx 18rpx; border-radius:24rpx; }
.tag-taboo { color:#ff6b6b; background:rgba(255,107,107,.12); }
.tag-empty { color:#9aa3b2; background:#f0f2f5; }
.d-desc { font-size:28rpx; color:#55606e; line-height:1.7; }
.bottom-bar { position:fixed; left:0; right:0; bottom:0; display:flex; gap:20rpx; padding:16rpx 24rpx; background:#fff; box-shadow:0 -4rpx 16rpx rgba(0,0,0,.06); }
.bb-btn { flex:1; text-align:center; padding:18rpx; border-radius:40rpx; background:#f0f2f5; color:#55606e; font-size:28rpx; }
.bb-on { background:linear-gradient(135deg,#7c5cff,#13b5a6); color:#fff; }
.safe-bottom { padding-bottom: calc(16rpx + env(safe-area-inset-bottom)); }
.empty { text-align:center; color:#9aa3b2; padding:80rpx 0; }
''')

# foodList
w('pages/foodList/foodList.js', '''const { callFunction } = require('../../utils/request');
const { ensureLogin } = require('../../utils/auth');

Page({
  data: {
    categories: [], list: [], activeCat: '', page: 1, hasMore: true, loading: false,
    tabooActive: [], tabooOn: true
  },

  onLoad(options) {
    this.activeCat = options.categoryId || '';
    this.loadCategories();
    this.refreshTabooThenLoad(true);
  },

  async refreshTabooThenLoad(reset) {
    await ensureLogin().catch(() => {});
    const tags = getApp().globalData.profileTags || [];
    const taboo = tags.filter(t => t.taboo).map(t => t.code);
    this.setData({ tabooActive: taboo });
    this.loadFoods(reset);
  },

  async loadCategories() {
    try { const r = await callFunction('getCategories', {}); this.setData({ categories: r.data || [] }); } catch (e) {}
  },

  async loadFoods(reset) {
    if (this.data.loading) return;
    const page = reset ? 1 : this.data.page;
    this.setData({ loading: true });
    try {
      const r = await callFunction('getFoods', {
        categoryId: this.activeCat || undefined, page, size: 10,
        tabooTags: this.data.tabooOn ? this.data.tabooActive : []
      });
      const d = r.data || { list: [], hasMore: false };
      const list = reset ? d.list : this.data.list.concat(d.list);
      this.setData({ list, hasMore: d.hasMore, page: page + 1, loading: false });
    } catch (e) { this.setData({ loading: false }); }
  },

  onReachBottom() { if (this.data.hasMore) this.loadFoods(false); },

  onCatTap(e) {
    this.activeCat = e.currentTarget.dataset.id || '';
    this.setData({ list: [], page: 1 });
    this.loadFoods(true);
  },
  onItemTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/foodDetail/foodDetail?id=' + id });
  },
  onToggleTaboo() {
    const on = !this.data.tabooOn;
    this.setData({ tabooOn: on, list: [], page: 1 });
    this.loadFoods(true);
  }
});
''')

w('pages/foodList/foodList.json', '''{ "enablePullDownRefresh": false }''')

w('pages/foodList/foodList.wxml', '''<view class="flist">
  <view class="filter-bar">
    <scroll-view scroll-x class="cat-scroll">
      <view class="cat-chip {{activeCat === '' ? 'cat-on' : ''}}" bindtap="onCatTap" data-id="">全部</view>
      <view class="cat-chip {{activeCat === item._id ? 'cat-on' : ''}}" wx:for="{{categories}}" wx:key="_id" bindtap="onCatTap" data-id="{{item._id}}">{{item.name}}</view>
    </scroll-view>
    <view class="taboo-switch {{tabooOn ? 'ts-on' : ''}}" bindtap="onToggleTaboo">
      ⚠ 忌口过滤 {{tabooOn ? '开' : '关'}}
    </view>
  </view>

  <view class="food-card" wx:for="{{list}}" wx:key="_id" bindtap="onItemTap" data-id="{{item._id}}">
    <image class="food-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
    <view class="food-info">
      <text class="food-name">{{item.name}}</text>
      <text class="food-shop">{{item.shopName}}</text>
      <view class="food-tags">
        <text wx:for="{{item.tags}}" wx:for-item="tg" wx:key="*this" class="ftag">{{tg}}</text>
      </view>
      <view class="food-foot">
        <text class="food-rate">★ {{item.rating}}</text>
        <text class="food-pl">人均 {{item.priceLevel || '—'}}</text>
      </view>
    </view>
  </view>

  <view class="load-more" wx:if="{{loading}}"><text>加载中...</text></view>
  <view class="load-more" wx:elif="{{!hasMore && list.length}}"><text>没有更多了</text></view>
  <view class="empty" wx:if="{{!list.length && !loading}}"><text>没有符合忌口的菜品</text></view>
</view>
''')

w('pages/foodList/foodList.wxss', '''.flist { padding:16rpx 24rpx 40rpx; }
.filter-bar { display:flex; align-items:center; gap:16rpx; margin-bottom:16rpx; }
.cat-scroll { flex:1; white-space:nowrap; }
.cat-chip { display:inline-block; font-size:26rpx; color:#55606e; background:#f0f2f5; padding:10rpx 24rpx; border-radius:30rpx; margin-right:14rpx; }
.cat-on { background:#13b5a6; color:#fff; }
.taboo-switch { font-size:24rpx; color:#ff6b6b; background:rgba(255,107,107,.12); padding:10rpx 20rpx; border-radius:30rpx; white-space:nowrap; }
.ts-on { background:#ff6b6b; color:#fff; }
.food-card { display:flex; background:#fff; border-radius:16rpx; padding:16rpx; margin-bottom:16rpx; box-shadow:0 4rpx 14rpx rgba(0,0,0,.05); }
.food-img { width:180rpx; height:180rpx; border-radius:12rpx; background:#eef1f4; flex-shrink:0; }
.food-info { flex:1; margin-left:16rpx; display:flex; flex-direction:column; }
.food-name { font-size:30rpx; font-weight:600; color:#1f2733; }
.food-shop { font-size:24rpx; color:#9aa3b2; margin-top:4rpx; }
.food-tags { display:flex; flex-wrap:wrap; gap:8rpx; margin-top:8rpx; }
.ftag { font-size:20rpx; color:#13b5a6; background:rgba(19,181,166,.1); padding:4rpx 12rpx; border-radius:16rpx; }
.food-foot { display:flex; justify-content:space-between; margin-top:auto; }
.food-rate { color:#ff9f43; font-size:24rpx; }
.food-pl { color:#9aa3b2; font-size:24rpx; }
.load-more { text-align:center; color:#9aa3b2; font-size:24rpx; padding:20rpx; }
.empty { text-align:center; color:#9aa3b2; font-size:26rpx; padding:80rpx 0; }
''')

# foodDetail
w('pages/foodDetail/foodDetail.js', '''const { callFunction } = require('../../utils/request');

Page({
  data: { id: '', food: null, tags: [], loading: true, collected: false, liked: false },

  onLoad(options) {
    const id = options.id || '';
    this.setData({ id });
    this.load();
  },

  async load() {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getFoods', { id: this.data.id });
      const d = r.data || {};
      this.setData({ food: d.food || null, tags: d.tags || [], loading: false });
      callFunction('recordBrowse', { targetType: 'food', targetId: this.data.id }, { showError: false }).catch(() => {});
    } catch (e) { this.setData({ loading: false }); }
  },

  async toggle(fn, key) {
    const r = await callFunction(fn, { targetType: 'food', targetId: this.data.id })
      .catch(() => ({ data: {} }));
    const val = key === 'collected' ? (r.data && r.data.collected) : (r.data && r.data.liked);
    if (val !== undefined) {
      this.setData({ [key]: val });
      wx.showToast({ title: val ? '已收藏' : '已取消', icon: 'none' });
    }
  },
  onCollectTap() { this.toggle('toggleCollect', 'collected'); },
  onLikeTap() { this.toggle('toggleLike', 'liked'); }
});
''')

w('pages/foodDetail/foodDetail.json', '''{ "enablePullDownRefresh": false }''')

w('pages/foodDetail/foodDetail.wxml', '''<view class="fdetail" wx:if="{{food}}">
  <swiper class="gal" indicator-dots indicator-active-color="#13b5a6" wx:if="{{food.images.length}}">
    <swiper-item wx:for="{{food.images}}" wx:key="*this">
      <image class="gal-img" src="{{item}}" mode="aspectFill" lazy-load />
    </swiper-item>
  </swiper>
  <view class="d-head">
    <text class="d-name">{{food.name}}</text>
    <text class="d-city">{{food.shopName}}</text>
  </view>
  <view class="d-meta">
    <text class="d-rate">★ {{food.rating}}</text>
    <text class="d-price">人均 {{food.priceLevel || '—'}}</text>
  </view>
  <view class="block">
    <text class="block-t">标签墙</text>
    <view class="tag-list">
      <text wx:for="{{tags}}" wx:key="code" class="tag {{item.taboo ? 'tag-taboo' : ''}}">{{item.name}}</text>
      <text wx:if="{{!tags.length}}" class="tag tag-empty">暂无标签</text>
    </view>
  </view>
  <view class="block">
    <text class="block-t">介绍</text>
    <text class="d-desc">{{food.desc || '暂无介绍'}}</text>
  </view>
  <view class="bottom-bar safe-bottom">
    <view class="bb-btn {{collected ? 'bb-on' : ''}}" bindtap="onCollectTap">{{collected ? '已收藏' : '收藏'}}</view>
    <view class="bb-btn {{liked ? 'bb-on' : ''}}" bindtap="onLikeTap">{{liked ? '已点赞' : '点赞'}}</view>
  </view>
</view>
<view class="empty" wx:else><text>加载中...</text></view>
''')

w('pages/foodDetail/foodDetail.wxss', '''.fdetail { padding-bottom:140rpx; }
.gal, .gal-img { width:100%; height:420rpx; }
.d-head { padding:24rpx; }
.d-name { font-size:40rpx; font-weight:700; color:#1f2733; display:block; }
.d-city { font-size:24rpx; color:#9aa3b2; margin-top:8rpx; display:block; }
.d-meta { display:flex; gap:24rpx; padding:0 24rpx 16rpx; }
.d-rate { color:#ff9f43; font-size:28rpx; }
.d-price { color:#13b5a6; font-size:28rpx; font-weight:600; }
.block { padding:24rpx; }
.block-t { font-size:30rpx; font-weight:600; color:#1f2733; display:block; margin-bottom:16rpx; }
.tag-list { display:flex; flex-wrap:wrap; gap:12rpx; }
.tag { font-size:24rpx; color:#13b5a6; background:rgba(19,181,166,.1); padding:8rpx 18rpx; border-radius:24rpx; }
.tag-taboo { color:#ff6b6b; background:rgba(255,107,107,.12); }
.tag-empty { color:#9aa3b2; background:#f0f2f5; }
.d-desc { font-size:28rpx; color:#55606e; line-height:1.7; }
.bottom-bar { position:fixed; left:0; right:0; bottom:0; display:flex; gap:20rpx; padding:16rpx 24rpx; background:#fff; box-shadow:0 -4rpx 16rpx rgba(0,0,0,.06); }
.bb-btn { flex:1; text-align:center; padding:18rpx; border-radius:40rpx; background:#f0f2f5; color:#55606e; font-size:28rpx; }
.bb-on { background:linear-gradient(135deg,#7c5cff,#13b5a6); color:#fff; }
.safe-bottom { padding-bottom: calc(16rpx + env(safe-area-inset-bottom)); }
.empty { text-align:center; color:#9aa3b2; padding:80rpx 0; }
''')

# search
w('pages/search/search.js', '''const { callFunction } = require('../../utils/request');

Page({
  data: { keyword: '', results: [], hot: [], loading: false, searched: false },

  onLoad() { this.loadHot(); },

  async loadHot() {
    try { const r = await callFunction('getHotKeywords', {}); this.setData({ hot: r.data || [] }); } catch (e) {}
  },

  onInput(e) { this.setData({ keyword: e.detail.value }); },

  async onSearch() {
    const kw = this.data.keyword.trim();
    if (!kw) { wx.showToast({ title: '请输入关键词', icon: 'none' }); return; }
    this.setData({ loading: true, searched: true });
    try {
      const r = await callFunction('searchAttractions', { keyword: kw });
      this.setData({ results: r.data.list || [], loading: false });
    } catch (e) { this.setData({ loading: false }); }
  },

  onHotTap(e) {
    const kw = e.currentTarget.dataset.kw;
    this.setData({ keyword: kw });
    this.onSearch();
  },

  onItemTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/spotDetail/spotDetail?id=' + id });
  }
});
''')

w('pages/search/search.json', '''{ "enablePullDownRefresh": false }''')

w('pages/search/search.wxml', '''<view class="search-page">
  <view class="search-row">
    <input class="s-input" value="{{keyword}}" bindinput="onInput" placeholder="输入景点名" confirm-type="search" bindconfirm="onSearch" />
    <view class="s-btn" bindtap="onSearch">搜索</view>
  </view>

  <block wx:if="{{!searched}}">
    <view class="hot-head">热门搜索</view>
    <view class="hot-list">
      <view class="hot-chip" wx:for="{{hot}}" wx:key="*this" bindtap="onHotTap" data-kw="{{item}}">{{item}}</view>
    </view>
  </block>

  <block wx:else>
    <view class="res-card" wx:for="{{results}}" wx:key="_id" bindtap="onItemTap" data-id="{{item._id}}">
      <image class="res-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
      <view class="res-info">
        <text class="res-name">{{item.name}}</text>
        <text class="res-city">{{item.city}}</text>
      </view>
    </view>
    <view class="empty" wx:if="{{!results.length && !loading}}"><text>没有找到相关景点</text></view>
  </block>
</view>
''')

w('pages/search/search.wxss', '''.search-page { padding:24rpx; }
.search-row { display:flex; gap:16rpx; align-items:center; }
.s-input { flex:1; background:#fff; border-radius:40rpx; padding:18rpx 28rpx; font-size:28rpx; }
.s-btn { background:linear-gradient(135deg,#7c5cff,#13b5a6); color:#fff; padding:18rpx 36rpx; border-radius:40rpx; font-size:28rpx; }
.hot-head { font-size:30rpx; font-weight:600; color:#1f2733; margin:32rpx 0 16rpx; }
.hot-list { display:flex; flex-wrap:wrap; gap:14rpx; }
.hot-chip { font-size:26rpx; color:#55606e; background:#f0f2f5; padding:12rpx 26rpx; border-radius:30rpx; }
.res-card { display:flex; background:#fff; border-radius:16rpx; padding:16rpx; margin-bottom:16rpx; box-shadow:0 4rpx 14rpx rgba(0,0,0,.05); }
.res-img { width:140rpx; height:140rpx; border-radius:12rpx; background:#eef1f4; flex-shrink:0; }
.res-info { flex:1; margin-left:16rpx; display:flex; flex-direction:column; justify-content:center; }
.res-name { font-size:30rpx; font-weight:600; color:#1f2733; }
.res-city { font-size:24rpx; color:#9aa3b2; margin-top:8rpx; }
.empty { text-align:center; color:#9aa3b2; font-size:26rpx; padding:80rpx 0; }
''')

print('DONE')
