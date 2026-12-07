# -*- coding: utf-8 -*-
# 生成 S5 互动闭环收尾：评论/反馈/路线/收藏列表 + 画像权重回写 + spotDetail 评论 UI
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

# 画像权重回写：30 天半衰、上限 1.5
BUMP = '''// 画像权重回写：收藏+0.6 / 点赞+0.3 / 浏览+0.1，30 天半衰，上限 1.5
async function bumpWeights(openid, poiType, poiId, inc) {
  try {
    const tagRes = await db.collection('poi_tags')
      .where({ poiType, poiId, confirmed: true }).get();
    const codes = tagRes.data.map(t => t.tagCode);
    if (!codes.length) return;
    const profRes = await db.collection('user_profiles').where({ openid }).limit(1).get();
    if (!profRes.data.length) return; // 无画像（未填偏好）则跳过
    const prof = profRes.data[0];
    const weights = prof.weights || {};
    const now = Date.now();
    const HALF = 30 * 24 * 3600 * 1000;
    for (const c of codes) {
      const rec = weights[c] || { v: 0, t: now };
      const decay = Math.pow(0.5, (now - rec.t) / HALF);
      weights[c] = { v: Math.min(1.5, rec.v * decay + inc), t: now };
    }
    await db.collection('user_profiles').doc(prof._id).update({
      data: { weights, updatedAt: db.serverDate() }
    });
  } catch (e) { console.error('bumpWeights失败:', e.message); }
}

'''

def cf(name, body):
    w('cloudfunctions/%s/index.js' % name, HEAD + body)
    w('cloudfunctions/%s/package.json' % name, PKG)

# ---- 升级：详情页带最新评论 ----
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
    // 最新 10 条评论（昵称在提交时冗余存储，避免二次联表）
    const comRes = await db.collection('comments')
      .where({ attractionId: id, status: 'normal' })
      .orderBy('createTime', 'desc').limit(10).get();
    return {
      code: 0,
      data: { attraction, tags, commentCount: cRes.total, comments: comRes.data },
      message: 'ok', meta: {}
    };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
''')

# ---- 升级：收藏/点赞/浏览 → 画像权重回写 ----
cf('toggleCollect', BUMP + '''exports.main = async (event) => {
  const { targetType, targetId } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !targetType || !targetId)
    return { code: 1, data: { collected: false }, message: '参数缺失', meta: {} };
  try {
    const col = db.collection('collections');
    const exist = await col.where({ openid, targetType, targetId }).get();
    if (exist.data.length) {
      await col.doc(exist.data[0]._id).remove();
      return { code: 0, data: { collected: false }, message: '已取消收藏', meta: {} };
    }
    await col.add({ data: { openid, targetType, targetId, createTime: db.serverDate() } });
    await bumpWeights(openid, targetType, targetId, 0.6);
    return { code: 0, data: { collected: true }, message: '已收藏', meta: {} };
  } catch (e) {
    return { code: 1, data: { collected: false }, message: e.message, meta: {} };
  }
};
''')

cf('toggleLike', BUMP + '''exports.main = async (event) => {
  const { targetType, targetId } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !targetType || !targetId)
    return { code: 1, data: { liked: false }, message: '参数缺失', meta: {} };
  try {
    const col = db.collection('likes');
    const exist = await col.where({ openid, targetType, targetId }).get();
    if (exist.data.length) {
      await col.doc(exist.data[0]._id).remove();
      return { code: 0, data: { liked: false }, message: '已取消点赞', meta: {} };
    }
    await col.add({ data: { openid, targetType, targetId, createTime: db.serverDate() } });
    await bumpWeights(openid, targetType, targetId, 0.3);
    return { code: 0, data: { liked: true }, message: '已点赞', meta: {} };
  } catch (e) {
    return { code: 1, data: { liked: false }, message: e.message, meta: {} };
  }
};
''')

cf('recordBrowse', BUMP + '''exports.main = async (event) => {
  const { targetType, targetId } = event;
  if (!targetType || !targetId) return { code: 1, data: null, message: '参数缺失', meta: {} };
  try {
    const openid = cloud.getWXContext().OPENID;
    await db.collection('browseHistory').add({
      data: { openid, targetType, targetId, createTime: db.serverDate() }
    });
    if (openid) await bumpWeights(openid, targetType, targetId, 0.1);
    return { code: 0, data: null, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
''')

# ---- 新增：评论（msgSecCheck 合规红线）----
cf('submitComment', '''// msgSecCheck v2：scene 2=评论；87014=内容违规 → 拒绝（fail-closed）
async function secCheck(openid, content) {
  const res = await cloud.openapi.security.msgSecCheck({
    openid, scene: 2, version: 2, content
  });
  if (res.errCode !== 0) {
    const err = new Error(res.errMsg || '内容安全检测未通过');
    err.errCode = res.errCode;
    throw err;
  }
}

exports.main = async (event) => {
  const { attractionId, content, rating = 5 } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !attractionId) return { code: 1, data: null, message: '参数缺失', meta: {} };
  const text = (content || '').trim();
  if (!text) return { code: 1, data: null, message: '评论不能为空', meta: {} };
  if (text.length > 500) return { code: 1, data: null, message: '评论最多 500 字', meta: {} };
  try {
    try {
      await secCheck(openid, text);
    } catch (e) {
      if (e.errCode === 87014)
        return { code: 1, data: null, message: '评论含违规内容，请修改后重试', meta: {} };
      return { code: 1, data: null, message: '安全检测暂不可用，请稍后再试', meta: {} };
    }
    const uRes = await db.collection('users').where({ openid }).limit(1).get();
    const user = uRes.data[0] || {};
    const add = await db.collection('comments').add({
      data: {
        attractionId, openid, userId: user._id || null,
        nickname: user.nickname || '游客', content: text,
        rating, status: 'normal', createTime: db.serverDate()
      }
    });
    return { code: 0, data: { commentId: add._id }, message: '评论成功', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
''')

cf('deleteComment', '''exports.main = async (event) => {
  const { commentId } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !commentId) return { code: 1, data: null, message: '参数缺失', meta: {} };
  try {
    const res = await db.collection('comments').doc(commentId).get();
    if (!res.data || res.data.openid !== openid)
      return { code: 1, data: null, message: '只能删除自己的评论', meta: {} };
    await db.collection('comments').doc(commentId).update({
      data: { status: 'deleted' }
    });
    return { code: 0, data: null, message: '已删除', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
''')

cf('submitFeedback', '''async function secCheck(openid, content) {
  const res = await cloud.openapi.security.msgSecCheck({
    openid, scene: 2, version: 2, content
  });
  if (res.errCode !== 0) {
    const err = new Error(res.errMsg || '内容安全检测未通过');
    err.errCode = res.errCode;
    throw err;
  }
}

exports.main = async (event) => {
  const { content, contact = '' } = event;
  const openid = cloud.getWXContext().OPENID;
  const text = (content || '').trim();
  if (!text) return { code: 1, data: null, message: '反馈不能为空', meta: {} };
  if (text.length > 300) return { code: 1, data: null, message: '反馈最多 300 字', meta: {} };
  try {
    try {
      await secCheck(openid, text);
    } catch (e) {
      if (e.errCode === 87014)
        return { code: 1, data: null, message: '反馈含违规内容，请修改后重试', meta: {} };
      return { code: 1, data: null, message: '安全检测暂不可用，请稍后再试', meta: {} };
    }
    await db.collection('feedbacks').add({
      data: { openid, content: text, contact, status: 'open', createTime: db.serverDate() }
    });
    return { code: 0, data: null, message: '反馈已提交，感谢你的建议', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
''')

# ---- 新增：路线 / 收藏列表 ----
cf('saveRoute', '''exports.main = async (event) => {
  const { title, date, items = [] } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid || !title || !Array.isArray(items) || !items.length)
    return { code: 1, data: null, message: '参数缺失（title / items 必填）', meta: {} };
  try {
    const add = await db.collection('routes').add({
      data: { openid, title, date: date || '', items, status: 'draft', createdAt: db.serverDate() }
    });
    return { code: 0, data: { routeId: add._id }, message: '路线已保存', meta: {} };
  } catch (e) {
    return { code: 1, data: null, message: e.message, meta: {} };
  }
};
''')

cf('getMyRoutes', '''exports.main = async (event) => {
  const { page = 1, size = 20 } = event;
  const openid = cloud.getWXContext().OPENID;
  if (!openid) return { code: 1, data: [], message: '未登录', meta: {} };
  try {
    const res = await db.collection('routes')
      .where({ openid })
      .orderBy('createdAt', 'desc')
      .skip((page - 1) * size).limit(size).get();
    return { code: 0, data: res.data, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: [], message: e.message, meta: {} };
  }
};
''')

cf('getFavorites', '''exports.main = async (event) => {
  const openid = cloud.getWXContext().OPENID;
  if (!openid) return { code: 1, data: { attractions: [], foods: [] }, message: '未登录', meta: {} };
  try {
    const colRes = await db.collection('collections')
      .where({ openid })
      .orderBy('createTime', 'desc').limit(100).get();
    const attrIds = colRes.data.filter(c => c.targetType === 'attraction').map(c => c.targetId);
    const foodIds = colRes.data.filter(c => c.targetType === 'food').map(c => c.targetId);
    let attractions = [], foods = [];
    if (attrIds.length) {
      const r = await db.collection('attractions').where({ _id: _.in(attrIds) }).get();
      attractions = r.data;
    }
    if (foodIds.length) {
      const r = await db.collection('foods').where({ _id: _.in(foodIds) }).get();
      foods = r.data;
    }
    return { code: 0, data: { attractions, foods }, message: 'ok', meta: {} };
  } catch (e) {
    return { code: 1, data: { attractions: [], foods: [] }, message: e.message, meta: {} };
  }
};
''')

# ---- 页面：myRoutes ----
w('pages/myRoutes/myRoutes.js', '''const { callFunction } = require('../../utils/request');

Page({
  data: { list: [], loading: true },

  onShow() { this.load(); },

  async load() {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getMyRoutes', {});
      this.setData({ list: r.data || [], loading: false });
    } catch (e) { this.setData({ loading: false }); }
  }
});
''')

w('pages/myRoutes/myRoutes.json', '''{ "enablePullDownRefresh": false }''')

w('pages/myRoutes/myRoutes.wxml', '''<view class="mr">
  <view class="route-card" wx:for="{{list}}" wx:key="_id">
    <view class="rc-head">
      <text class="rc-title">{{item.title}}</text>
      <text class="rc-date">{{item.date || '未定日期'}}</text>
    </view>
    <view class="rc-items">
      <text class="rc-item" wx:for="{{item.items}}" wx:for-item="wp" wx:key="order">{{wp.name}}</text>
    </view>
    <view class="rc-foot">{{item.items.length}} 个站点 · {{item.status === 'draft' ? '草稿' : item.status}}</view>
  </view>
  <view class="empty" wx:if="{{!list.length && !loading}}"><text>还没有路线，去「路线」页规划一个吧</text></view>
  <view class="empty" wx:if="{{loading}}"><text>加载中...</text></view>
</view>
''')

w('pages/myRoutes/myRoutes.wxss', '''.mr { padding:24rpx; }
.route-card { background:#fff; border-radius:16rpx; padding:24rpx; margin-bottom:16rpx; box-shadow:0 4rpx 14rpx rgba(0,0,0,.05); }
.rc-head { display:flex; justify-content:space-between; align-items:center; }
.rc-title { font-size:32rpx; font-weight:600; color:#1f2733; }
.rc-date { font-size:24rpx; color:#13b5a6; }
.rc-items { display:flex; flex-wrap:wrap; gap:12rpx; margin-top:16rpx; }
.rc-item { font-size:24rpx; color:#55606e; background:#f0f2f5; padding:8rpx 18rpx; border-radius:24rpx; }
.rc-foot { font-size:22rpx; color:#9aa3b2; margin-top:14rpx; }
.empty { text-align:center; color:#9aa3b2; font-size:26rpx; padding:80rpx 0; }
''')

# ---- 页面：favorites ----
w('pages/favorites/favorites.js', '''const { callFunction } = require('../../utils/request');

Page({
  data: { tab: 'attraction', attractions: [], foods: [], loading: true },

  onShow() { this.load(); },

  async load() {
    this.setData({ loading: true });
    try {
      const r = await callFunction('getFavorites', {});
      const d = r.data || { attractions: [], foods: [] };
      this.setData({ attractions: d.attractions, foods: d.foods, loading: false });
    } catch (e) { this.setData({ loading: false }); }
  },

  onTabTap(e) { this.setData({ tab: e.currentTarget.dataset.tab }); },

  onAttrTap(e) {
    wx.navigateTo({ url: '/pages/spotDetail/spotDetail?id=' + e.currentTarget.dataset.id });
  },
  onFoodTap(e) {
    wx.navigateTo({ url: '/pages/foodDetail/foodDetail?id=' + e.currentTarget.dataset.id });
  }
});
''')

w('pages/favorites/favorites.json', '''{ "enablePullDownRefresh": false }''')

w('pages/favorites/favorites.wxml', '''<view class="fav">
  <view class="tabs">
    <view class="tab {{tab === 'attraction' ? 'tab-on' : ''}}" bindtap="onTabTap" data-tab="attraction">景点</view>
    <view class="tab {{tab === 'food' ? 'tab-on' : ''}}" bindtap="onTabTap" data-tab="food">美食</view>
  </view>

  <block wx:if="{{tab === 'attraction'}}">
    <view class="fav-card" wx:for="{{attractions}}" wx:key="_id" bindtap="onAttrTap" data-id="{{item._id}}">
      <image class="fav-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
      <view class="fav-info">
        <text class="fav-name">{{item.name}}</text>
        <text class="fav-sub">{{item.city}} · ★ {{item.rating}}</text>
      </view>
    </view>
    <view class="empty" wx:if="{{!attractions.length && !loading}}"><text>还没有收藏景点</text></view>
  </block>

  <block wx:else>
    <view class="fav-card" wx:for="{{foods}}" wx:key="_id" bindtap="onFoodTap" data-id="{{item._id}}">
      <image class="fav-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
      <view class="fav-info">
        <text class="fav-name">{{item.name}}</text>
        <text class="fav-sub">{{item.shopName}} · ★ {{item.rating}}</text>
      </view>
    </view>
    <view class="empty" wx:if="{{!foods.length && !loading}}"><text>还没有收藏美食</text></view>
  </block>

  <view class="empty" wx:if="{{loading}}"><text>加载中...</text></view>
</view>
''')

w('pages/favorites/favorites.wxss', '''.fav { padding:24rpx; }
.tabs { display:flex; gap:16rpx; margin-bottom:20rpx; }
.tab { flex:1; text-align:center; padding:16rpx; border-radius:40rpx; background:#f0f2f5; color:#55606e; font-size:28rpx; }
.tab-on { background:#13b5a6; color:#fff; }
.fav-card { display:flex; background:#fff; border-radius:16rpx; padding:16rpx; margin-bottom:16rpx; box-shadow:0 4rpx 14rpx rgba(0,0,0,.05); }
.fav-img { width:140rpx; height:140rpx; border-radius:12rpx; background:#eef1f4; flex-shrink:0; }
.fav-info { flex:1; margin-left:16rpx; display:flex; flex-direction:column; justify-content:center; }
.fav-name { font-size:30rpx; font-weight:600; color:#1f2733; }
.fav-sub { font-size:24rpx; color:#9aa3b2; margin-top:8rpx; }
.empty { text-align:center; color:#9aa3b2; font-size:26rpx; padding:80rpx 0; }
''')

# ---- spotDetail 重写（加评论列表 + 输入框）----
w('pages/spotDetail/spotDetail.js', '''const { callFunction } = require('../../utils/request');

Page({
  data: {
    id: '', attraction: null, tags: [], commentCount: 0, comments: [],
    myOpenid: '', commentDraft: '', submitting: false, loading: true,
    collected: false, liked: false, markers: [], latitude: 23.1291, longitude: 113.2644
  },

  onLoad(options) {
    const id = options.id || '';
    this.setData({ id, myOpenid: getApp().globalData.openid || '' });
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
        comments: d.comments || [], loading: false,
        latitude: loc.latitude, longitude: loc.longitude, markers
      });
      callFunction('recordBrowse', { targetType: 'attraction', targetId: id }, { showError: false }).catch(() => {});
    } catch (e) { this.setData({ loading: false }); }
  },

  onCommentInput(e) { this.setData({ commentDraft: e.detail.value }); },

  async onCommentSubmit() {
    const text = this.data.commentDraft.trim();
    if (!text) { wx.showToast({ title: '先写点内容吧', icon: 'none' }); return; }
    if (this.data.submitting) return;
    this.setData({ submitting: true });
    try {
      await callFunction('submitComment', { attractionId: this.data.id, content: text });
      this.setData({ commentDraft: '', submitting: false });
      wx.showToast({ title: '评论成功', icon: 'success' });
      this.loadDetail(this.data.id);
    } catch (e) { this.setData({ submitting: false }); }
  },

  onDelComment(e) {
    const id = e.currentTarget.dataset.id;
    wx.showModal({
      title: '删除评论',
      content: '确定删除这条评论吗？',
      success: async (res) => {
        if (!res.confirm) return;
        await callFunction('deleteComment', { commentId: id }).catch(() => {});
        this.loadDetail(this.data.id);
      }
    });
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
    <view class="cmt" wx:for="{{comments}}" wx:key="_id">
      <view class="cmt-head">
        <text class="cmt-nick">{{item.nickname || '游客'}}</text>
        <text class="cmt-del" wx:if="{{item.openid === myOpenid}}" bindtap="onDelComment" data-id="{{item._id}}">删除</text>
      </view>
      <text class="cmt-content">{{item.content}}</text>
    </view>
    <text wx:if="{{!comments.length}}" class="d-desc">暂无评论，来抢沙发</text>
    <view class="cmt-input-row">
      <input class="cmt-input" value="{{commentDraft}}" bindinput="onCommentInput" placeholder="说点什么…" maxlength="500" />
      <view class="cmt-send {{submitting ? 'cmt-sending' : ''}}" bindtap="onCommentSubmit">{{submitting ? '发送中' : '发送'}}</view>
    </view>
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
.cmt { background:#f8fafb; border-radius:12rpx; padding:16rpx; margin-bottom:12rpx; }
.cmt-head { display:flex; justify-content:space-between; }
.cmt-nick { font-size:24rpx; color:#13b5a6; font-weight:600; }
.cmt-del { font-size:22rpx; color:#9aa3b2; }
.cmt-content { font-size:26rpx; color:#55606e; line-height:1.6; display:block; margin-top:8rpx; }
.cmt-input-row { display:flex; gap:12rpx; margin-top:16rpx; }
.cmt-input { flex:1; background:#f0f2f5; border-radius:32rpx; padding:14rpx 24rpx; font-size:26rpx; }
.cmt-send { background:linear-gradient(135deg,#7c5cff,#13b5a6); color:#fff; padding:14rpx 30rpx; border-radius:32rpx; font-size:26rpx; }
.cmt-sending { opacity:.6; }
.bottom-bar { position:fixed; left:0; right:0; bottom:0; display:flex; gap:20rpx; padding:16rpx 24rpx; background:#fff; box-shadow:0 -4rpx 16rpx rgba(0,0,0,.06); }
.bb-btn { flex:1; text-align:center; padding:18rpx; border-radius:40rpx; background:#f0f2f5; color:#55606e; font-size:28rpx; }
.bb-on { background:linear-gradient(135deg,#7c5cff,#13b5a6); color:#fff; }
.safe-bottom { padding-bottom: calc(16rpx + env(safe-area-inset-bottom)); }
.empty { text-align:center; color:#9aa3b2; padding:80rpx 0; }
''')

print('DONE')
