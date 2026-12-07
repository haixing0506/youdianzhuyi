# -*- coding: utf-8 -*-
import io

def patch(path, pairs):
    t = io.open(path, encoding='utf-8').read()
    ok = 0
    for old, new in pairs:
        if old in t:
            t = t.replace(old, new, 1); ok += 1
        else:
            print('  MISS', path, '->', old[:46].replace('\n', ' '))
    io.open(path, 'w', encoding='utf-8').write(t)
    print(path, ok, '/', len(pairs))

# ---------- recommend ----------
patch('pages/recommend/recommend.js', [
 ("""    intentNames: [], intentVisible: false, tip: ''
  },""",
  """    intentNames: [], intentVisible: false, tip: '', imgErr: {}
  },"""),
 ("""  onIntentTap() { this.setData({ intentVisible: true }); },""",
  """  // 图片加载失败 → 说明该图床在你的网络不可达，降级为色块占位（不显示破图）
  onImgErr(e) {
    const id = e.currentTarget.dataset.id;
    if (!id) return;
    this.setData({ ['imgErr.' + id]: true });
  },

  onIntentTap() { this.setData({ intentVisible: true }); },""")
])

patch('pages/recommend/recommend.wxml', [
 ('<image class="cover" src="{{item.images[0]}}" mode="aspectFill" lazy-load />',
  '<image wx:if="{{!imgErr[item._id]}}" class="cover" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />\n        <view wx:else class="cover cover-ph">{{item.name}}</view>')
])

patch('pages/recommend/recommend.wxss', [
 ('.empty-tip { display:block; font-size:22rpx; color:#b3bcc9; margin-top:12rpx; line-height:1.6; }',
  '.empty-tip { display:block; font-size:22rpx; color:#b3bcc9; margin-top:12rpx; line-height:1.6; }\n'
  '.cover-ph { display:flex; align-items:center; justify-content:center; font-size:24rpx; color:#fff;'
  ' background:linear-gradient(135deg,#7c5cff,#13b5a6); text-align:center; padding:0 8rpx; line-height:1.3; }')
])

# ---------- home ----------
patch('pages/home/home.js', [
 ("""    intentVisible: false, tabooActive: []
  },""",
  """    intentVisible: false, tabooActive: [], imgErr: {}
  },"""),
 ("""  onSearchTap() { wx.navigateTo({ url: '/pages/search/search' }); },""",
  """  onImgErr(e) {
    const id = e.currentTarget.dataset.id;
    if (!id) return;
    this.setData({ ['imgErr.' + id]: true });
  },

  onSearchTap() { wx.navigateTo({ url: '/pages/search/search' }); },""")
])

patch('pages/home/home.wxml', [
 ("""        <image class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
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
    <view class="wf-col">""",
  """        <image wx:if="{{!imgErr[item._id]}}" class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />
        <view wx:else class="spot-img spot-ph">{{item.name}}</view>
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
    <view class="wf-col">"""),
 ("""        <image class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load />
        <view class="spot-info">""",
  """        <image wx:if="{{!imgErr[item._id]}}" class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />
        <view wx:else class="spot-img spot-ph">{{item.name}}</view>
        <view class="spot-info">""")
])

patch('pages/home/home.wxss', [
 ('.spot-img { width:100%; height:240rpx; background:#eef1f4; }',
  '.spot-img { width:100%; height:240rpx; background:#eef1f4; }\n'
  '.spot-ph { display:flex; align-items:center; justify-content:center; font-size:24rpx; color:#fff;'
  ' background:linear-gradient(135deg,#7c5cff,#13b5a6); text-align:center; padding:0 10rpx; line-height:1.3; }')
])

# ---------- spotDetail ----------
patch('pages/spotDetail/spotDetail.js', [
 ("""    collected: false, liked: false, markers: [], latitude: 23.1291, longitude: 113.2644
  },""",
  """    collected: false, liked: false, markers: [], latitude: 23.1291, longitude: 113.2644,
    imgErr: false
  },"""),
 ("""  onCommentInput(e) { this.setData({ commentDraft: e.detail.value }); },""",
  """  onImgErr() { this.setData({ imgErr: true }); },

  onCommentInput(e) { this.setData({ commentDraft: e.detail.value }); },""")
])

patch('pages/spotDetail/spotDetail.wxml', [
 ("""  <swiper class="gal" indicator-dots indicator-active-color="#13b5a6" wx:if="{{attraction.images.length}}">
    <swiper-item wx:for="{{attraction.images}}" wx:key="*this">
      <image class="gal-img" src="{{item}}" mode="aspectFill" lazy-load />
    </swiper-item>
  </swiper>""",
  """  <swiper class="gal" indicator-dots indicator-active-color="#13b5a6" wx:if="{{attraction.images.length && !imgErr}}">
    <swiper-item wx:for="{{attraction.images}}" wx:key="*this">
      <image class="gal-img" src="{{item}}" mode="aspectFill" lazy-load binderror="onImgErr" />
    </swiper-item>
  </swiper>
  <view wx:elif="{{imgErr}}" class="gal gal-ph">{{attraction.name}}</view>""")
])

patch('pages/spotDetail/spotDetail.wxss', [
 ('.gal, .gal-img { width:100%; height:420rpx; }',
  '.gal, .gal-img { width:100%; height:420rpx; }\n'
  '.gal-ph { display:flex; align-items:center; justify-content:center; font-size:40rpx; color:#fff;'
  ' background:linear-gradient(135deg,#7c5cff,#13b5a6); letter-spacing:4rpx; }')
])

print('DONE')
