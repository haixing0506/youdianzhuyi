# -*- coding: utf-8 -*-
# P0-2：隐私授权 + 位置能力（附近排序 / 导航）
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def w(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(content)
    print('WROTE', rel)

def patch(path, pairs):
    p = os.path.join(ROOT, path)
    t = open(p, encoding='utf-8').read()
    ok = 0
    for old, new in pairs:
        if old in t:
            t = t.replace(old, new, 1); ok += 1
        else:
            print('  MISS', path, '->', old[:48].replace('\n', ' '))
    open(p, 'w', encoding='utf-8').write(t)
    print('%-42s %d/%d' % (path, ok, len(pairs)))

# ---------------- 隐私授权封装 ----------------
w('utils/privacy.js', '''// utils/privacy.js
// 隐私授权：调用隐私接口（如位置）前先确保用户已同意
// 说明：app.json 已开启 __usePrivacyCheck__，平台会在未同意时展示标准隐私弹窗
function ensurePrivacy() {
  return new Promise((resolve) => {
    if (!wx.requirePrivacyAuthorize) { resolve(true); return; } // 低版本基础库直接放行
    wx.requirePrivacyAuthorize({
      success: () => resolve(true),
      fail: () => resolve(false)
    });
  });
}

module.exports = { ensurePrivacy };
''')

# ---------------- app.json：开启隐私检查、去掉未用声明 ----------------
patch('app.json', [
 ('''  "requiredPrivateInfos": [
    "getLocation",
    "chooseLocation"
  ],''',
  '''  "requiredPrivateInfos": [
    "getLocation"
  ],
  "__usePrivacyCheck__": true,'''),
])

# ---------------- 首页：附近排序 ----------------
patch('pages/home/home.js', [
 ("const { tabooOf } = require('../../utils/tagOptions');",
  "const { tabooOf } = require('../../utils/tagOptions');\nconst { haversine } = require('../../utils/haversine');\nconst { ensurePrivacy } = require('../../utils/privacy');"),
 ("    intentVisible: false, tabooActive: [], imgErr: {}, activeCat: ''",
  "    intentVisible: false, tabooActive: [], imgErr: {}, activeCat: '', nearOn: false"),
 ("""      const d = r.data || { list: [], hasMore: false };
      const list = reset ? d.list : this.data.list.concat(d.list);
      this.setData({ list, hasMore: d.hasMore, page: page + 1, loading: false });""",
  """      const d = r.data || { list: [], hasMore: false };
      let list = reset ? d.list : this.data.list.concat(d.list);
      // 附近模式：按当前定位算直线距离并升序
      if (this.data.nearOn && this._loc) {
        list = list.map((a) => {
          const loc = a.location;
          const km = loc ? haversine(this._loc.latitude, this._loc.longitude, loc.latitude, loc.longitude) : 999;
          return Object.assign({}, a, { distKm: Math.round(km * 10) / 10 });
        }).sort((x, y) => x.distKm - y.distKm);
      }
      this.setData({ list, hasMore: d.hasMore, page: page + 1, loading: false });"""),
 ("  onSearchTap() { wx.navigateTo({ url: '/pages/search/search' }); },",
  """  // 附近：先隐私授权，再取定位（gcj02），按距离排序
  async onNearTap() {
    if (this.data.nearOn) {
      this.setData({ nearOn: false, list: [], page: 1 });
      this.loadAttractions(true);
      return;
    }
    const ok = await ensurePrivacy();
    if (!ok) { wx.showToast({ title: '需同意隐私协议才能使用定位', icon: 'none' }); return; }
    wx.getLocation({
      type: 'gcj02',
      success: (res) => {
        this._loc = { latitude: res.latitude, longitude: res.longitude };
        this.setData({ nearOn: true, list: [], page: 1 });
        this.loadAttractions(true);
      },
      fail: () => wx.showToast({ title: '定位失败，请检查定位权限', icon: 'none' })
    });
  },

  onSearchTap() { wx.navigateTo({ url: '/pages/search/search' }); },""")
])

patch('pages/home/home.wxml', [
 ('''    <text class="sec-title">精选目的地</text>
    <view class="intent-btn" bindtap="onIntentTap">今天想去 ▸</view>''',
  '''    <text class="sec-title">精选目的地</text>
    <view class="head-ops">
      <view class="near-btn {{nearOn ? 'near-on' : ''}}" bindtap="onNearTap">{{nearOn ? '附近 ✓' : '附近'}}</view>
      <view class="intent-btn" bindtap="onIntentTap">今天想去 ▸</view>
    </view>'''),
 ('<text class="spot-city">{{item.city}}</text>',
  '<text class="spot-city">{{item.city}}{{nearOn && item.distKm ? " · " + item.distKm + "km" : ""}}</text>')
])

patch('pages/home/home.wxss', [
 ('.intent-btn { font-size:26rpx;',
  '.head-ops { display:flex; align-items:center; gap:14rpx; }\n'
  '.near-btn { font-size:24rpx; color:#8a94a6; background:#f0f2f5; padding:8rpx 20rpx; border-radius:30rpx; }\n'
  '.near-on { color:#fff; background:#13b5a6; }\n'
  '.intent-btn { font-size:26rpx;')
])

# ---------------- 详情页：导航 ----------------
patch('pages/spotDetail/spotDetail.js', [
 ("  onImgErr() { this.setData({ imgErr: true }); },",
  """  onImgErr() { this.setData({ imgErr: true }); },

  // 打开内置地图导航（openLocation 不需要位置授权）
  onNavigate() {
    const a = this.data.attraction || {};
    const loc = a.location;
    if (!loc) { wx.showToast({ title: '暂无坐标', icon: 'none' }); return; }
    wx.openLocation({
      latitude: loc.latitude,
      longitude: loc.longitude,
      name: a.name || '',
      address: a.address || '',
      scale: 16
    });
  },""")
])

patch('pages/spotDetail/spotDetail.wxml', [
 ('''  <view class="map-wrap">
    <map class="d-map" latitude="{{latitude}}" longitude="{{longitude}}" markers="{{markers}}" scale="15" />
  </view>''',
  '''  <view class="map-wrap">
    <map class="d-map" latitude="{{latitude}}" longitude="{{longitude}}" markers="{{markers}}" scale="15" />
    <view class="nav-btn" bindtap="onNavigate">导航到这里 ▸</view>
  </view>''')
])

patch('pages/spotDetail/spotDetail.wxss', [
 ('.map-wrap { padding:0 24rpx; }',
  '.map-wrap { padding:0 24rpx; position:relative; }\n'
  '.nav-btn { position:absolute; right:44rpx; bottom:28rpx; font-size:24rpx; color:#fff;'
  ' background:rgba(19,181,166,.92); padding:12rpx 24rpx; border-radius:30rpx; }')
])

print('DONE')
